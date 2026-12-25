# -*- coding: utf-8 -*-
"""A line of the correction ledger that cannot be read stops the ingest (openspec change stop-on-unreadable-ledger-line).

The reader went on to the next line, so the correction was lost and the ingest ended with 0. When the lost line
superseded an older entry, the older and wrong value came back, and the cycle would have published it.
"""
from __future__ import annotations

import html as _html
import json
import re
import sys
from dataclasses import asdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import release_diff_report as report  # noqa: E402
from scripts import cycle_status as cs  # noqa: E402
from tests.gazette_fixtures import ROC_ROWS, write_gazette  # noqa: E402
from tests.test_run_cycle import NEW, h, rc  # noqa: E402,F401
from urtpe import cli, cycle, ledger as ledger_mod  # noqa: E402
from urtpe.ledger import Correction, CorrectionLedger  # noqa: E402

LAST = "臺北市中正區永昌段三小段159、161、162地號等113筆土地"      # row 5 of the fixture, 2026-08-11
NOW = "2026-12-25T07:00:00+08:00"


def entry(to="變更", **kw):
    return Correction(**{"match_land_core": LAST, "match_iso_date": "2026-08-11", "field": "stage", "to": to,
                         "why": "read in the case", "by": "a person", "at": "2026-11-10T10:00:00+08:00", **kw})


def line(correction=None, **changes):
    return json.dumps({**asdict(correction or entry()), **changes}, ensure_ascii=False)


GOOD, CUT = line(), line()[:60]


@pytest.fixture
def book(tmp_path):
    """A ledger file with exactly these lines."""
    def write(*lines, end="\n"):
        path = tmp_path / "corrections.jsonl"
        path.write_bytes(("\n".join(lines) + end).encode("utf-8"))
        return CorrectionLedger(path)
    return write


def named(text):
    """The numbers of the lines that a message names."""
    found = re.search(r"\blines? (\d+(?:, \d+)*) of the correction ledger", text)
    return [int(n) for n in found.group(1).split(", ")] if found else []


# ── the reader ───────────────────────────────────────────────────────────────

BAD = {"cut": CUT, "no json": "{oops", "a list": "[]", "a number": "5", "a text": '"x"', "null": "null",
       "an unknown field": line(note="x"), "a missing field": json.dumps({"match_land_core": LAST}),
       "a field that no entry may set": line(field="recno"), "a day that is no day": line(field="iso_date", to="2026/8/11"),
       "a number for a text": line(match_land_core=5), "a text for a flag": line(accept_removal="false"),
       "a number for a superseded entry": line(supersedes=7), "two entries on one line": GOOD + GOOD}


@pytest.mark.parametrize("bad", BAD.values(), ids=BAD)
def test_a_line_that_cannot_be_read_is_named(book, bad):
    with pytest.raises(ledger_mod.UnreadableLedgerError) as stop:
        book(GOOD, GOOD, bad, GOOD).entries()
    assert named(str(stop.value)) == [3] and "corrections.jsonl" in str(stop.value)
    assert "\n" not in str(stop.value), "the cycle and the page show it on one line"


def test_every_line_is_named_at_once_and_blank_lines_count(book):
    with pytest.raises(ledger_mod.UnreadableLedgerError) as stop:
        book(GOOD, CUT, "", "  ", "[]", GOOD).entries()
    assert named(str(stop.value)) == [2, 5]


def test_bytes_that_are_no_text_are_named(tmp_path):
    path = tmp_path / "corrections.jsonl"
    path.write_bytes(GOOD.encode("utf-8") + b"\n" + GOOD.encode("big5", "replace") + b"\n")
    with pytest.raises(ledger_mod.UnreadableLedgerError) as stop:
        CorrectionLedger(path).entries()
    assert named(str(stop.value)) == [2]


def test_a_lost_superseding_line_does_not_bring_the_wrong_value_back(book):
    wrong = entry("wrong")
    right = line(entry("right", supersedes=wrong.describe()))
    assert [e.to for e in book(line(wrong), right).effective()] == ["right"]
    damaged = book(line(wrong), right[:60])
    for read in (damaged.effective, damaged.accepted_removals, lambda: damaged.apply([])):
        with pytest.raises(ledger_mod.UnreadableLedgerError):
            read()


def test_a_readable_ledger_reads_as_before(book, tmp_path):
    assert [e.to for e in book(GOOD, "", line(entry("擬訂")), end="").entries()] == ["變更", "擬訂"]
    windows = tmp_path / "windows.jsonl"
    windows.write_bytes((GOOD + "\r\n" + GOOD + "\r\n").encode("utf-8"))
    assert len(CorrectionLedger(windows).entries()) == 2
    assert len(book(line(at=None)).entries()) == 1, "an old line without a time"
    assert CorrectionLedger(tmp_path / "none.jsonl").entries() == []


def test_a_separator_inside_a_text_is_no_end_of_a_line(book):
    """`append` writes the character itself, and `str.splitlines` cuts the entry there."""
    ledger = book(GOOD)
    ledger.append(entry(why="one\u2028two\x85three"))
    assert ledger.entries()[1].why == "one\u2028two\x85three"


# ── the append ───────────────────────────────────────────────────────────────

def test_an_append_after_a_line_without_its_end_keeps_both(book):
    ledger = book(GOOD, line(entry("擬訂")), end="")
    before = ledger.path.read_bytes()
    ledger.append(entry("第三"))
    assert [e.to for e in ledger.entries()] == ["變更", "擬訂", "第三"]
    assert ledger.path.read_bytes().startswith(before)


def test_an_append_adds_no_blank_line(book, tmp_path):
    for ledger in (book(GOOD), CorrectionLedger(tmp_path / "new.jsonl")):
        ledger.append(entry())
        ledger.append(entry())
        assert b"" not in [x.strip() for x in ledger.path.read_bytes().split(b"\n")[:-1]]


# ── the ingest ───────────────────────────────────────────────────────────────

@pytest.fixture
def ingest(tmp_path, book):
    out = tmp_path / "out"
    out.mkdir()

    def run(*lines, published="統計至115年8月27日", ledger=None, rows=ROC_ROWS):
        pdf = tmp_path / ("%d.pdf" % len(list(tmp_path.glob("*.pdf"))))
        write_gazette(str(pdf), rows, published=published)
        path = str(book(*lines).path) if ledger is None else ledger
        return cli.main([str(pdf), "-o", str(out), "--viewer", str(tmp_path / "viewer"), "--archive-root",
                         str(tmp_path / "archive"), "--ledger", path])
    run.files = lambda: {p.relative_to(tmp_path).as_posix(): p.read_bytes() for d in ("out", "viewer", "archive")
                         for p in (tmp_path / d).rglob("*") if p.is_file()}
    run.root = tmp_path
    return run


def test_the_ingest_stops_and_writes_nothing(ingest, capsys):
    assert ingest(GOOD) == 0
    before = ingest.files()
    assert "out/projects.json" in before and "out/ledger_outcome.json" in before
    capsys.readouterr()
    assert ingest(GOOD, GOOD, GOOD, CUT, published="統計至115年9月24日") == 8
    message = capsys.readouterr().err.strip().splitlines()[-1]
    assert message.startswith("[ERROR]") and named(message) == [4]
    assert ingest.files() == before


def test_the_ingest_stops_before_it_reads_the_gazette(ingest, monkeypatch):
    """A stop costs seconds, and no recovery request is sent for a run that cannot end."""
    def read(*a, **kw):
        raise AssertionError("the gazette was read")
    monkeypatch.setattr(cli.extract_mod, "extract_pdf_with_meta", read)
    assert ingest(CUT) == 8


def test_a_line_that_breaks_during_the_ingest_stops_it_too(ingest, monkeypatch, tmp_path):
    real = cli.extract_mod.extract_pdf_with_meta

    def read(*a, **kw):
        (tmp_path / "corrections.jsonl").write_text(CUT, encoding="utf-8")
        return real(*a, **kw)
    monkeypatch.setattr(cli.extract_mod, "extract_pdf_with_meta", read)
    assert ingest(GOOD) == 8
    assert not [f for f in ingest.files() if f.startswith(("out/", "viewer/"))]


def test_a_run_that_reads_no_ledger_goes_on(ingest, book):
    assert ingest(GOOD) == 0
    book(CUT)
    js = str(ingest.root / "viewer" / "projects.data.js")
    assert cli.main(["--from-js", js, "-o", str(ingest.root / "out")]) == 0
    assert ingest(ledger="") == 0, "the explicit opt-out"


def test_the_exit_code_means_one_thing():
    others = {cycle.EXIT_OK, cycle.EXIT_FAILED, cycle.EXIT_USAGE, 3, 4, cycle.EXIT_LOCKED, cycle.EXIT_DIRTY, cycle.EXIT_CITY}
    assert cycle.EXIT_LEDGER == 8 and cycle.EXIT_LEDGER not in others


# ── the release-diff report ──────────────────────────────────────────────────

def test_the_report_refuses_and_keeps_the_old_one(tmp_path, book, monkeypatch, capsys):
    ledger = book(GOOD, CUT)
    archive, out = tmp_path / "archive", tmp_path / "release-diff.html"
    archive.mkdir()
    out.write_text("the old report", encoding="utf-8")
    monkeypatch.setenv("URTPE_LEDGER", str(ledger.path))
    monkeypatch.setattr(report, "discover_releases", lambda root: ([object()], []))

    def too_far(*a, **kw):
        raise AssertionError("a gazette was read, or a request was sent")
    for name in ("fetch_live_publisher_url", "build_corpus", "read_release"):
        monkeypatch.setattr(report, name, too_far)
    assert report.main(["--out", str(out), "--archive-root", str(archive)]) == 2
    assert named(capsys.readouterr().err) == [2]
    assert out.read_text(encoding="utf-8") == "the old report"


# ── the cycle ────────────────────────────────────────────────────────────────

MESSAGE = r"[ERROR] line 4 of the correction ledger D:\x\corrections.jsonl cannot be read: 4 (character 9: Expecting ',' delimiter)"


def test_the_record_names_the_line(h, rc):  # noqa: F811
    h.results["ingest"] = rc.RunResult(8, stderr="[WARN] archive: something\n" + MESSAGE + "\n\n")
    assert h.run() == 1
    assert h.names() == ["poll_gazette", "poll_p168", "ingest"]
    (rec,) = h.records()
    assert (rec["outcome"], rec["failed_stage"], rec["exit_code"]) == ("refused", "ingest", 8)
    assert named(rec["reason"]) == [4] and "ingest exited 8" in rec["reason"] and "something" not in rec["reason"]
    assert h.state()["hashes"][NEW.sha256]["status"] == "stopped"


def test_the_record_keeps_the_number_of_every_line(book):
    """The record cuts a long reason. A file that was saved in another encoding damages every line at once."""
    with pytest.raises(ledger_mod.UnreadableLedgerError) as stop:
        book(line(field="recno"), *[CUT] * 14).entries()
    reason = cycle.step_reason("ingest", 8, "[ERROR] %s" % stop.value)
    assert len(str(stop.value)) > cycle.CAUSE_LIMIT and named(reason) == list(range(1, 16))


def test_after_the_repair_the_hash_starts_at_the_ingest(h, rc):  # noqa: F811
    h.results["ingest"] = rc.RunResult(8, stderr=MESSAGE)
    assert h.run() == 1
    h.calls.clear()
    h.results.clear()
    assert h.run(resume=NEW.sha256) == 0
    assert "ingest" in h.names() and h.records()[-1]["outcome"] == "ingested"


@pytest.mark.parametrize("code,stderr", [(8, ""), (8, "  \n"), (4, "a tripwire text\nof two lines"), (1, MESSAGE)])
def test_every_other_reason_is_as_before(h, rc, code, stderr):  # noqa: F811
    h.results["ingest"] = rc.RunResult(code, stderr=stderr)
    assert h.run() == 1
    assert h.records()[0]["reason"] == "ingest exited %d" % code


# ── the page ─────────────────────────────────────────────────────────────────

def _warning(html):
    found = re.search(r'<div id="ledger-lines" class="([^"]*)">(.*?)</div>', html, re.S)
    return found and (found.group(1).split(), _html.unescape(re.sub(r"<[^>]+>", " ", found.group(2))))


@pytest.fixture
def page(tmp_path):
    root = tmp_path / "gazettes"
    root.mkdir()
    return lambda ledger: cs.write_page(root, now_iso=NOW, ledger_path=ledger).read_text(encoding="utf-8")


def test_the_page_names_the_line_before_a_gazette_comes(book, page):
    ledger = book(GOOD, GOOD, GOOD, CUT, GOOD, "[]")
    before = ledger.path.read_bytes()
    html = page(ledger.path)
    classes, text = _warning(html)
    assert "show" in classes and re.findall(r"第 (\d+) 行", text) == ["4", "6"] and "公報" in text
    places = [html.index(x) for x in ("<h1>", 'id="ledger-lines"', 'class="run-table', 'id="new-cases"')]
    assert places == sorted(places) and ledger.path.read_bytes() == before


def test_a_readable_or_a_missing_ledger_adds_nothing(book, page, tmp_path):
    pages = {page(book(GOOD).path), page(tmp_path / "none.jsonl"), cs.render([], NOW)}
    assert not any(_warning(p) for p in pages)
    assert page(book(GOOD).path) == page(tmp_path / "none.jsonl")
    assert sorted(p.name for p in tmp_path.rglob("*") if p.is_file()) == sorted(["corrections.jsonl", cs.PAGE_NAME])


def test_a_ledger_that_cannot_be_opened_is_shown(page, tmp_path):
    folder = tmp_path / "a folder"
    folder.mkdir()
    html = page(folder)
    assert "show" in _warning(html)[0] and html.rstrip().endswith("</html>")


def test_markup_of_the_line_is_shown_as_text(book, page):
    html = page(book(line(field="<img src=x>")).path)
    assert "<img" not in html and "<img src=x>" in _html.unescape(html)


def test_the_call_of_the_coordinator_reads_the_live_path(book, tmp_path, monkeypatch):
    assert cs.LEDGER == ledger_mod.DEFAULT_LEDGER_PATH
    monkeypatch.setattr(cs, "LEDGER", book(CUT).path)
    assert _warning(cs.write_page(tmp_path).read_text(encoding="utf-8"))
