# -*- coding: utf-8 -*-
"""The check of the gazette page asks again before it fails (openspec gazette-poll-retry, board step 8l).

2 of 34 polls failed between 2026-11-23 and 2026-12-25 (a name that was not found, a closed connection), and each one
ended the cycle of its day, because each request was sent once.

The publisher is a stub and the clock is one that never waits: the cycle runs this suite before it publishes. The one
real wait is a server on 127.0.0.1 that answers too slowly, with a limit below a second.
"""
from __future__ import annotations

import http.server
import importlib.util
import json
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from urtpe import cycle, poller as P  # noqa: E402
from urtpe.archive import GazetteArchive  # noqa: E402
from tests.test_run_cycle import h, rc  # noqa: E402,F401  (the coordinator with every outward call replaced)

PAGE_URL = "https://example.invalid/cp.aspx"
PDF_URL = "https://example.invalid/a.pdf"
MOVED_URL = "https://example.invalid/b.pdf"
RESET = "URLError: <urlopen error [WinError 10054] closed by the remote host>"
MAINTENANCE = "<html><body>系統維護中</body></html>".encode("utf-8")


def _page(url=PDF_URL, stamp="115-12-29 14:00") -> bytes:
    return ('<html><body><li><i class="mark">資料更新：</i>%s</span></li><a href="%s">下載</a></body></html>'
            % (stamp, url)).encode("utf-8")


@pytest.fixture(scope="module")
def pdf(tmp_path_factory) -> bytes:
    from tests.gazette_fixtures import ROC_ROWS, write_gazette
    path = tmp_path_factory.mktemp("g") / "g.pdf"
    write_gazette(str(path), ROC_ROWS)
    return path.read_bytes()


class Clock:
    """Time that passes only when somebody waits."""

    def __init__(self):
        self.now, self.pauses = 0.0, []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.pauses.append(seconds)
        self.now += seconds


class Net:
    """A publisher with a script: one entry for each request, and the last one repeats. An exception is raised, and
    `costs` is the time that each request takes."""

    def __init__(self, clock, pages, pdfs=(), costs=0.0):
        self.clock, self.costs, self.asked = clock, costs, []
        self.script = {"page": list(pages), "pdf": list(pdfs)}

    def _next(self, kind, url):
        self.asked.append(url)
        self.clock.now += self.costs
        queue = self.script[kind]
        item = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(item, Exception):
            raise item
        return item

    def fetch_page(self, url):
        return self._next("page", url)

    def fetch_pdf(self, url):
        return self._next("pdf", url)


class Check:
    def __init__(self, root):
        self.archive, self.clock = GazetteArchive(root), Clock()

    def __call__(self, pages, pdfs=(), costs=0.0, **kw):
        self.net = Net(self.clock, pages, pdfs, costs)
        return P.Poller(self.archive, page_url=PAGE_URL, net=self.net, sleep=self.clock.sleep, clock=self.clock,
                        **kw).poll()

    def rows(self) -> list[dict]:
        return P.Poller.read_records(self.archive)


@pytest.fixture
def check(tmp_path) -> Check:
    return Check(tmp_path / "gazettes")


def no_answer(text=RESET) -> P.PollerError:
    return P.PollerError(text)


# --- 1.1 it asks again ------------------------------------------------------------------------------------------------

def test_a_closed_connection_costs_one_try_and_not_the_day(check, pdf):
    out = check([no_answer(), _page()], [pdf])
    assert out.status == "new_gazette", out
    assert len(check.archive.entries()) == 1
    (row,) = check.rows()                                     # one check is one row
    assert (row["status"], row["tries"], row["failed_tries"]) == ("new_gazette", 2, [RESET])
    assert "error" not in row                                 # the check itself did not fail


def test_the_third_try_can_be_the_good_one(check, pdf):
    out = check([no_answer("a"), no_answer("b"), _page()], [pdf])
    assert (out.status, out.tries, out.failed_tries) == ("new_gazette", 3, ["a", "b"])


def test_a_try_that_failed_at_the_document_starts_again_at_the_page(check, pdf):
    """The publisher repoints its one link on every publication."""
    out = check([_page(PDF_URL), _page(MOVED_URL)], [no_answer("HTTPError: 404"), pdf])
    assert out.status == "new_gazette" and out.publisher_url == MOVED_URL
    assert check.net.asked == [PAGE_URL, PDF_URL, PAGE_URL, MOVED_URL]
    assert check.rows()[0]["failed_tries"] == ["HTTPError: 404"]


def test_a_page_without_a_link_is_asked_again(check, pdf):
    out = check([MAINTENANCE, _page()], [pdf])
    assert (out.status, out.tries) == ("new_gazette", 2)
    assert out.failed_tries == ["page carried no PDF link"]


def test_a_web_page_in_place_of_the_document_is_asked_again(check, pdf):
    out = check([_page()], [MAINTENANCE, pdf])
    assert (out.status, out.tries) == ("new_gazette", 2)
    assert "not a PDF" in out.failed_tries[0]
    assert len(check.archive.entries()) == 1


def test_a_check_that_fails_every_try_is_one_failed_row(check):
    out = check([no_answer("first"), no_answer("second"), no_answer("third")])
    assert (out.status, out.detail, out.tries) == ("failed", "third", 3)
    (row,) = check.rows()
    assert (row["status"], row["error"], row["tries"]) == ("failed", "third", 3)
    assert row["failed_tries"] == ["first", "second", "third"]
    assert len(check.net.asked) == 3


def test_a_failed_check_changes_nothing_that_the_next_check_compares_with(check, pdf):
    check([_page()], [pdf])
    state = (check.archive.root / P.STATE_NAME).read_bytes()
    check([_page(MOVED_URL, "115-12-30 09:00")], [no_answer()])
    assert (check.archive.root / P.STATE_NAME).read_bytes() == state
    assert len(check.archive.entries()) == 1
    assert check([_page()], [pdf]).status == "unchanged"


def test_a_failed_document_keeps_the_date_that_the_page_gave(check):
    assert check([_page()], [no_answer()]).publisher_stamp == "115-12-29 14:00"


# --- 1.2 it does not ask again ----------------------------------------------------------------------------------------

def test_a_good_first_try_asks_once_and_does_not_wait(check, pdf):
    out = check([_page()], [pdf])
    assert (out.tries, out.failed_tries, check.clock.pauses) == (1, [], [])
    assert check.net.asked == [PAGE_URL, PDF_URL]
    assert check.rows()[0]["tries"] == 1


def test_a_document_without_a_date_is_not_retrieved_again(check):
    import pymupdf
    with pymupdf.open() as doc:
        doc.new_page()
        blank = doc.tobytes()
    with pytest.raises(P.PollerError, match="gazette id"):
        check([_page(stamp="")], [blank])
    assert check.net.asked == [PAGE_URL, PDF_URL] and check.clock.pauses == []


def test_an_error_that_no_answer_caused_is_not_asked_again(check):
    with pytest.raises(RuntimeError):
        check([RuntimeError("the network layer fell over"), _page()])
    assert len(check.net.asked) == 1 and check.clock.pauses == []


def test_an_archive_that_cannot_be_written_is_not_asked_again(check, pdf, monkeypatch):
    def full(*a, **k):
        raise OSError("no space left on device")
    monkeypatch.setattr(check.archive, "record_ingest_bytes", full)
    with pytest.raises(OSError):
        check([_page()], [pdf])
    assert check.net.asked == [PAGE_URL, PDF_URL] and check.clock.pauses == []


# --- 1.3 the time -----------------------------------------------------------------------------------------------------

def test_the_pauses_are_long_enough_for_a_short_fault(check):
    check([no_answer()])
    assert len(check.clock.pauses) == 2 and check.clock.pauses == sorted(check.clock.pauses)
    assert 10 <= check.clock.pauses[0] and sum(check.clock.pauses) <= 90


def test_three_silent_waits_end_at_the_limit(check):
    """60 seconds is what one silent wait can take (`urlopen(timeout=60)`)."""
    out = check([no_answer("timed out")], costs=60.0)
    assert out.tries == 3
    assert check.clock.now <= P.POLL_LIMIT


@pytest.mark.parametrize("costs", [1.0, 30.0, 61.0, 90.0, 119.0, 200.0, 400.0])
def test_no_try_starts_without_time_for_it(check, costs):
    out = check([no_answer("slow")], costs=costs)
    last_start = check.clock.now - costs
    assert last_start <= P.POLL_LIMIT - 10
    assert out.tries == len(check.net.asked) == len(out.failed_tries) <= 3
    assert len(check.clock.pauses) == out.tries - 1          # it never waits for a try that does not come


def test_the_limit_ends_the_check_before_the_cycle_does():
    """A poll that the cycle kills writes no row. Neither number moves alone."""
    step = next(s for s in cycle.build_steps("python") if s.name == "poll_gazette")
    assert P.POLL_LIMIT + 45 <= step.timeout


def _serve(handler) -> http.server.ThreadingHTTPServer:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def test_a_real_connection_that_the_server_closes(tmp_path, monkeypatch, pdf):
    """The fault of 2026-12-25 00:30 through the real network code: the first connection gets no answer."""
    seen = []

    class Closes(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            if len(seen) == 1:
                self.close_connection = True
                return
            body = pdf if self.path == "/a.pdf" else _page("http://127.0.0.1:%d/a.pdf" % self.server.server_port)
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    server = _serve(Closes)
    monkeypatch.setattr(P, "PAUSES", (0, 0))
    try:
        archive = GazetteArchive(tmp_path / "gazettes")
        out = P.Poller(archive, page_url="http://127.0.0.1:%d/" % server.server_port).poll()
    finally:
        server.shutdown()
        server.server_close()
    assert (out.status, out.tries) == ("new_gazette", 2), out
    assert "RemoteDisconnected" in out.failed_tries[0]
    assert seen == ["/", "/", "/a.pdf"]


def test_an_answer_in_small_pieces_ends_at_the_limit(tmp_path, monkeypatch):
    """Each piece comes well inside the limit of one wait, so only a limit of the whole poll ends it."""
    stop = threading.Event()

    class Slow(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "100000")
            self.end_headers()
            try:
                while not stop.wait(0.05):
                    self.wfile.write(b"x")
                    self.wfile.flush()
            except OSError:
                pass

        def log_message(self, *a):
            pass

    server = _serve(Slow)
    monkeypatch.setattr(P, "POLL_LIMIT", 0.5)
    try:
        archive = GazetteArchive(tmp_path / "gazettes")
        start = time.monotonic()
        out = P.Poller(archive, page_url="http://127.0.0.1:%d/" % server.server_port).poll()
        took = time.monotonic() - start
    finally:
        stop.set()
        server.shutdown()
        server.server_close()
    assert (out.status, out.tries) == ("failed", 1), out
    assert took < 30, "the check waited %.1f s" % took         # the server never ends; a busy computer may be slow
    assert P.Poller.read_records(archive)[0]["tries"] == 1


# --- 1.4 the command line ---------------------------------------------------------------------------------------------

@pytest.fixture
def command(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("poll_gazette_retry", ROOT / "scripts" / "poll_gazette.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    clock, root = Clock(), tmp_path / "gazettes"

    def run(pages, pdfs, *flags):
        run.net = Net(clock, pages, pdfs)
        monkeypatch.setattr(mod, "Poller", type("Scripted", (P.Poller,), {
            "__init__": lambda self, archive, **kw: P.Poller.__init__(self, archive, net=run.net, sleep=clock.sleep,
                                                                      clock=clock, **kw)}))
        return mod.main(["--archive-root", str(root), *flags])
    run.root = root
    return run


def test_json_gives_the_tries(command, pdf, capsys):
    assert command([no_answer(), _page()], [pdf], "--json") == 0
    out = json.loads(capsys.readouterr().out)
    assert (out["status"], out["tries"], out["failed_tries"]) == ("new_gazette", 2, [RESET])


def test_json_of_a_failed_check_keeps_the_plain_cause(command, capsys):
    assert command([no_answer()], [], "--json") == 1
    out = json.loads(capsys.readouterr().out)
    assert (out["status"], out["error"], out["tries"]) == ("failed", RESET, 3)


def test_an_error_of_its_own_at_the_second_try_still_gives_the_tries(command, capsys):
    assert command([no_answer(), RuntimeError("fell over")], [], "--json") == 1
    out = json.loads(capsys.readouterr().out)
    assert "RuntimeError" in out["error"]
    assert (out["tries"], out["failed_tries"]) == (2, [RESET])


def test_the_text_names_the_tries_only_after_a_failed_one(command, pdf, capsys):
    command([_page()], [pdf])
    assert "  tries  " not in capsys.readouterr().out
    command([no_answer(), _page()], [pdf])
    assert "  tries               : 2\n" in capsys.readouterr().out


def test_a_dry_run_asks_again_and_writes_nothing(command, capsys):
    assert command([no_answer(), _page()], [], "--json", "--dry-run") == 0
    out = json.loads(capsys.readouterr().out)
    assert (out["status"], out["tries"]) == ("would_download", 2)
    assert not (command.root / P.RECORD_NAME).exists() and not (command.root / P.STATE_NAME).exists()


# --- 1.5 the record of the cycle --------------------------------------------------------------------------------------

def _said(**body) -> str:
    return json.dumps({"status": "failed", **body}, ensure_ascii=False)


@pytest.mark.parametrize("word, stdout, reason", [
    ("failed", _said(error="down", tries=3), "poll_gazette: failed after 3 tries: down"),
    ("failed", _said(error="down", tries=1), "poll_gazette: failed after 1 try: down"),
    ("failed", _said(error="down"), "poll_gazette: failed: down"),                       # it did not say how often
    ("failed", _said(tries=2), "poll_gazette: failed after 2 tries"),
    ("failed", _said(error="a\n  b", tries="many"), "poll_gazette: failed: a b"),
    ("timeout", "", "poll_gazette: timeout"),
    ("malformed", "this is not json", "poll_gazette: malformed"),
    ("malformed", "[1, 2]", "poll_gazette: malformed"),
    ("unchanged", json.dumps({"status": "unchanged", "tries": 1}), "poll_gazette: unchanged"),   # exit 1 all the same
])
def test_the_reason_of_a_stop_at_the_gazette_poll(word, stdout, reason):
    assert cycle.gazette_poll_reason(word, stdout) == reason


def test_the_reason_is_one_short_line():
    text = cycle.gazette_poll_reason("failed", _said(error="長" * 2000, tries=3))
    assert "\n" not in text and len(text) <= cycle.CAUSE_LIMIT + 60


def test_the_record_of_the_cycle_holds_the_tries_and_the_poll_is_started_once(h, rc):  # noqa: F811
    h.results["poll_gazette"] = rc.RunResult(1, stdout=_said(error=RESET, tries=3))
    assert h.run() == 1
    assert h.names() == ["poll_gazette"]
    (rec,) = h.records()
    assert (rec["outcome"], rec["failed_stage"], rec["polls"]) == ("stopped", "poll_gazette", {"gazette": "failed"})
    assert rec["reason"] == "poll_gazette: failed after 3 tries: " + RESET
    assert rec["poll_causes"] == {}                           # the causes of polls that did not stop the run


def test_a_poll_that_the_cycle_ended_states_no_number(h, rc):  # noqa: F811
    h.results["poll_gazette"] = rc.RunResult(124, timed_out=True)
    assert h.run() == 1
    assert h.records()[0]["reason"] == "poll_gazette: timeout"
