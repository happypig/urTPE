# -*- coding: utf-8 -*-
"""The two use-permit files of data.taipei get newer, and no held permit is lost.

openspec permit-files-renewed (board step 8n), capability `official-link-discovery`. The held files were of 2026-11-04 and
nothing replaced them, so 玉泉40 had no permit although the authority printed it. Only the publisher is a double here; the
files, the lock and the command are the real ones, in temporary folders.
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import permit_sources as P  # noqa: E402
from urtpe.lock import LOCK_NAME, SingleWriterLock  # noqa: E402

PAST, CURRENT = P.PERMIT_DATASET_HISTORIC, P.PERMIT_DATASET_CURRENT
ERROR_PAGE = b"<html><body>busy</body></html>"
CUT = "<Datas><Data><執照號碼>115使字第0001號".encode("utf-8")
EMPTY = b"<Datas></Datas>"


def permit(year, n, parcels=("0040-0000",), day="0105", licence="110建字第0001號", start="1100305", land="臺北市大同區玉泉段二小段%s號"):
    return ("<Data><執照號碼>%d使字第%04d號</執照號碼><發照日期>%d%s</發照日期><原核發執照>%s</原核發執照><開工日期>%s</開工日期>"
            "<地段地號>%s</地段地號></Data>" % (year, n, year, day, licence, start,
                                       "".join("<地段號>%s</地段號>" % (land % p) for p in parcels)))


def doc(*permits):
    return ("<Datas>%s</Datas>" % "".join(permits)).encode("utf-8")


def no(year, n):
    return "%d使字第%04d號" % (year, n)


OLD_PAST = doc(permit(113, 1), permit(114, 1))
OLD_CURRENT = doc(permit(115, 1, ("0041-0000", "0042-0001")), permit(115, 2))
YEAR_2027 = doc(permit(116, 1))
PAST_WITH_2026 = doc(permit(113, 1), permit(114, 1), permit(115, 1), permit(115, 2), permit(115, 3))


class Publisher:
    """data.taipei: what it answers for each file, and what it was asked."""

    def __init__(self, current, past=OLD_PAST):
        self.says, self.asked = {CURRENT: current, PAST: past}, []

    def __call__(self, rid, _unless=None):
        self.asked.append(rid)
        if isinstance(self.says[rid], Exception):
            raise self.says[rid]
        return self.says[rid]


class Files:
    def __init__(self, root):
        self.root, self.folder = root, root / "permits"
        self.folder.mkdir(parents=True)
        self.put(OLD_CURRENT, OLD_PAST)

    def put(self, current, past):
        for rid, body in ((CURRENT, current), (PAST, past)):
            if body is None:
                (self.folder / (rid + ".xml")).unlink(missing_ok=True)
            else:
                (self.folder / (rid + ".xml")).write_bytes(body)

    def held(self):
        """(current, past), and nothing else may lie in the folder."""
        assert {p.name for p in self.folder.iterdir()} <= {CURRENT + ".xml", PAST + ".xml"}
        return tuple((self.folder / (rid + ".xml")).read_bytes() for rid in (CURRENT, PAST))

    def numbers(self):
        return {r.permit_no for body in self.held() for r in P.permit_records(body)}

    def renew(self, publisher, **kw):
        return P.renew_permit_files(self.root, fetch=publisher, write=True, **kw)


@pytest.fixture
def files(tmp_path):
    return Files(tmp_path / "gazettes")


# --- 1.1 what an answer holds ---------------------------------------------------------------------------

def test_a_good_document_gives_its_permits():
    assert [r.permit_no for r in P.permit_records(OLD_CURRENT)] == [no(115, 1), no(115, 2)]


@pytest.mark.parametrize("body", [ERROR_PAGE, CUT, EMPTY, b"", b'{"error": "busy"}'])
def test_an_answer_without_permits_is_no_permit_file(body):
    with pytest.raises(ValueError):
        P.permit_records(body)


# --- 1.2 the rule ---------------------------------------------------------------------------------------

def test_new_permits_arrive_and_the_past_years_are_not_asked_for(files):
    new = doc(permit(115, 1, ("0041-0000", "0042-0001")), permit(115, 2), permit(115, 206, day="1112"), permit(115, 207))
    site = Publisher(new)
    got = files.renew(site)
    assert (got["status"], got["new"], got["numbers"]) == ("renewed", 2, [no(115, 206), no(115, 207)])
    assert got["newest"] == "2026-11-12" and got["cause"] == ""
    assert files.held() == (new, OLD_PAST) and site.asked == [CURRENT]


def test_another_order_of_the_parcels_is_no_new_permit(files):
    new = doc(permit(115, 1, ("0042-0001", "0041-0000")), permit(115, 2))
    got = files.renew(Publisher(new))
    assert (got["status"], got["new"], got["numbers"]) == ("renewed", 0, []) and files.held()[0] == new


def test_equal_bytes_change_no_file(files):
    before = {p.name: p.stat().st_mtime_ns for p in files.folder.iterdir()}
    got = files.renew(Publisher(OLD_CURRENT))
    assert (got["status"], got["new"]) == ("unchanged", 0)
    assert {p.name: p.stat().st_mtime_ns for p in files.folder.iterdir()} == before


def test_a_corrected_value_is_no_loss(files):
    new = doc(permit(115, 1, ("0099-0000",), day="0106"), permit(115, 2, licence="111建字第0009號"))
    assert files.renew(Publisher(new))["status"] == "renewed" and files.held()[0] == new


@pytest.mark.parametrize("field", [{"land": "臺北市 大同區 玉泉段二小段 地號%s"}, {"licence": ""}, {"start": ""}, {"day": "9999"}],
                         ids=["parcels", "licence", "start", "day"])
def test_a_field_that_reads_empty_now_is_a_loss(files, field):
    """The numbers are all there. With a rule on numbers alone every project would lose its permit."""
    got = files.renew(Publisher(doc(permit(115, 1, **field), permit(115, 2))))
    assert got["status"] == "refused" and no(115, 1) in got["cause"] and no(115, 2) not in got["cause"]
    assert files.held() == (OLD_CURRENT, OLD_PAST)


@pytest.mark.parametrize("broken", [CUT, ERROR_PAGE, None], ids=["cut", "error page", "absent"])
def test_a_held_file_that_cannot_be_read_holds_nothing_and_is_replaced(files, broken):
    files.put(broken, OLD_PAST)
    assert files.renew(Publisher(OLD_CURRENT))["status"] == "renewed"
    assert files.held() == (OLD_CURRENT, OLD_PAST)


# --- 1.3 the change of the year --------------------------------------------------------------------------

@pytest.mark.parametrize("closed", [CURRENT, PAST], ids=["current", "past"])
def test_a_held_file_that_windows_does_not_open_is_not_an_absent_one(files, monkeypatch, closed):
    """Another program has the file open. Read as absent, its permits would lose their protection, and a current file that
    starts again would replace it with the word `renewed`."""
    before, real, publisher = files.held(), Path.read_bytes, Publisher(YEAR_2027)

    def read_bytes(self):
        if self.name == closed + ".xml":
            raise PermissionError(13, "Permission denied", str(self))
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    out = files.renew(publisher)
    monkeypatch.undo()
    assert (out["status"], out["new"], publisher.asked) == ("failed", 0, []) and "PermissionError" in out["cause"]
    assert files.held() == before


def test_a_current_file_that_starts_again_is_refused_while_the_past_years_end_before(files):
    site = Publisher(YEAR_2027)
    got = files.renew(site)
    assert got["status"] == "refused" and "2 held permits" in got["cause"] and no(115, 1) in got["cause"]
    assert files.held() == (OLD_CURRENT, OLD_PAST) and site.asked == [CURRENT, PAST]


def test_it_is_accepted_when_the_past_years_hold_the_old_year(files):
    got = files.renew(Publisher(YEAR_2027, PAST_WITH_2026))
    assert files.held() == (YEAR_2027, PAST_WITH_2026)
    assert (got["status"], got["numbers"]) == ("renewed", [no(115, 3), no(116, 1)])


@pytest.mark.parametrize("broken", [CUT, None], ids=["cut", "absent"])
def test_the_past_years_are_asked_for_when_no_readable_file_is_held(files, broken):
    files.put(OLD_CURRENT, broken)
    site = Publisher(OLD_CURRENT)
    assert files.renew(site)["status"] == "renewed"
    assert files.held() == (OLD_CURRENT, OLD_PAST) and site.asked == [CURRENT, PAST]


# --- 1.4 the files ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("answer", [OSError("no route"), ERROR_PAGE, CUT, EMPTY], ids=["no answer", "error page", "cut", "no permit"])
@pytest.mark.parametrize("which", ["current", "past"])
def test_a_failed_request_keeps_both_files_and_says_why(files, which, answer):
    site = Publisher(answer) if which == "current" else Publisher(YEAR_2027, answer)
    got = files.renew(site)
    assert got["status"] == "failed" and got["cause"] and files.held() == (OLD_CURRENT, OLD_PAST)
    if isinstance(answer, OSError):
        assert "no route" in got["cause"]


def test_a_stop_between_the_two_moves_loses_no_permit(files, monkeypatch):
    real, moved = os.replace, []

    def one_move(src, dst):
        if moved:
            raise PermissionError("the file is open in another program")
        moved.append(Path(dst).name)
        real(src, dst)
    before = files.numbers()
    monkeypatch.setattr(P.os, "replace", one_move)
    got = files.renew(Publisher(YEAR_2027, PAST_WITH_2026))
    assert moved == [PAST + ".xml"], "the past years go first"
    assert got["status"] == "failed" and "open in another program" in got["cause"]
    assert files.held() == (OLD_CURRENT, PAST_WITH_2026) and before <= files.numbers()
    monkeypatch.setattr(P.os, "replace", real)                   # the next gazette night ends the work
    assert files.renew(Publisher(YEAR_2027, PAST_WITH_2026))["status"] == "renewed"
    assert files.held() == (YEAR_2027, PAST_WITH_2026)


# --- 1.5 an accepted loss, and the length of the report -----------------------------------------------------

def test_a_person_accepts_a_loss_by_number(files):
    gone = doc(permit(115, 3))
    got = files.renew(Publisher(gone), accept_loss=[no(115, 1)])
    assert got["status"] == "refused" and no(115, 2) in got["cause"] and no(115, 1) not in got["cause"]
    assert files.held() == (OLD_CURRENT, OLD_PAST)
    assert files.renew(Publisher(gone), accept_loss=[no(115, 1), no(115, 2)])["status"] == "renewed"
    assert files.held() == (gone, OLD_PAST)


def test_the_report_names_at_most_100_permits_and_counts_them_all(files):
    got = files.renew(Publisher(doc(*(permit(115, n) for n in range(1, 151)))))
    assert got["new"] == 148 and len(got["numbers"]) == 100
    lost = files.renew(Publisher(doc(permit(115, 1))))
    assert "149 held permits" in lost["cause"] and len(lost["cause"]) < 300


# --- 1.6 a run that needs the permits --------------------------------------------------------------------------

def test_a_run_reads_the_held_files_and_asks_nothing(files, monkeypatch):
    site = Publisher(OSError("nobody may ask"))
    monkeypatch.setattr(P, "fetch_permit_file", site)
    index = P.load_permit_index(files.root)
    assert {r.permit_no for r in P.records_of(index)} == files.numbers() and site.asked == []


def test_an_absent_file_is_asked_for_and_kept(files, monkeypatch):
    files.put(None, OLD_PAST)
    site = Publisher(OLD_CURRENT)
    monkeypatch.setattr(P, "fetch_permit_file", site)
    assert no(115, 1) in {r.permit_no for r in P.records_of(P.load_permit_index(files.root))}
    assert files.held() == (OLD_CURRENT, OLD_PAST) and site.asked == [CURRENT]


@pytest.mark.parametrize("answer", [OSError("no route"), ERROR_PAGE, CUT, EMPTY], ids=["no answer", "error page", "cut", "no permit"])
def test_a_damaged_first_download_leaves_no_file_and_the_next_run_asks_again(files, monkeypatch, capsys, answer):
    files.put(None, OLD_PAST)
    site = Publisher(answer)
    monkeypatch.setattr(P, "fetch_permit_file", site)
    assert P.load_permit_index(files.root) is None
    assert "[WARN] permits" in capsys.readouterr().out
    assert [p.name for p in files.folder.iterdir()] == [PAST + ".xml"]
    site.says[CURRENT] = OLD_CURRENT
    assert P.load_permit_index(files.root)


def test_the_request_goes_to_the_dataset_of_the_file(monkeypatch):
    asked = []

    def urlopen(url, timeout=None):
        asked.append((url, timeout))
        return io.BytesIO(OLD_CURRENT)
    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    assert P.fetch_permit_file(CURRENT) == OLD_CURRENT
    assert asked[0][0] == P.PERMIT_DOWNLOAD_URL.format(rid=CURRENT) and asked[0][1]


# --- 1.7 the command --------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def command():
    spec = importlib.util.spec_from_file_location("renew_permit_files_under_test", ROOT / "scripts" / "renew_permit_files.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def call(command, files, tmp_path, monkeypatch, capsys):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setattr(command, "DATA", data)

    def run(publisher, *args):
        monkeypatch.setattr(P, "fetch_permit_file", publisher)
        code = command.main(["--archive-root", str(files.root), *args])
        return code, capsys.readouterr().out
    run.data = data
    return run


NEWER = doc(permit(115, 1), permit(115, 2), permit(115, 206, day="1112"))


def test_a_look_says_what_a_run_would_do_and_writes_nothing(call, files):
    code, out = call(Publisher(NEWER))
    assert code == 0 and "renewed" in out and "1 new" in out and "nothing written" in out
    assert files.held() == (OLD_CURRENT, OLD_PAST)


@pytest.mark.parametrize("site,word,code", [(Publisher(NEWER), "renewed", 0), (Publisher(OLD_CURRENT), "unchanged", 0),
                                            (Publisher(YEAR_2027), "refused", 1), (Publisher(OSError("down")), "failed", 1)],
                         ids=["renewed", "unchanged", "refused", "failed"])
def test_the_answer_for_the_cycle(call, files, site, word, code):
    got, out = call(site, "--apply", "--json")
    body = json.loads(out)
    assert (got, body["status"]) == (code, word) and out.isascii()
    assert bool(body["cause"]) == bool(code)
    assert files.held()[0] == (NEWER if word == "renewed" else OLD_CURRENT)
    assert not (call.data / LOCK_NAME).exists()


def test_a_held_lock_of_the_data_keeps_the_files(call, files):
    with SingleWriterLock(call.data):
        code, out = call(Publisher(NEWER), "--apply", "--json")
        assert (call.data / LOCK_NAME).exists()
    assert code == 5 and json.loads(out)["status"] == "failed" and "another run holds" in json.loads(out)["cause"]
    assert files.held() == (OLD_CURRENT, OLD_PAST)


def test_the_lock_of_the_archive_root_does_not_matter(call, files):
    """The cycle holds it while the command runs."""
    with SingleWriterLock(files.root):
        assert call(Publisher(NEWER), "--apply")[0] == 0
    assert files.held()[0] == NEWER


def test_a_loss_is_accepted_on_the_command_line(call, files):
    gone = doc(permit(115, 3))
    assert call(Publisher(gone), "--apply", "--accept-loss", no(115, 1))[0] == 1
    assert call(Publisher(gone), "--apply", "--accept-loss", no(115, 1), "--accept-loss", no(115, 2))[0] == 0
    assert files.held()[0] == gone
