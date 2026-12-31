# -*- coding: utf-8 -*-
"""The two files of the building licences get newer by the rule of the use permits, as a pair of their own.

openspec building-licence-numbers (board step 8v), design D7. The rule itself is tested in `tests/test_permit_files_renewed.py`;
this file proves that it holds for the second pair, and that neither pair touches the other.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.test_building_licences import CURRENT, PAST, RONG, doc, licence, lots, permit  # noqa: E402
from urtpe import building_licences as B  # noqa: E402
from urtpe import permit_sources as P  # noqa: E402
from urtpe.lock import SingleWriterLock  # noqa: E402

PERMIT_PAST, PERMIT_CURRENT = P.PERMIT_DATASET_HISTORIC, P.PERMIT_DATASET_CURRENT


def of(year, n, day="0105", where=(53,), **kw):
    return licence("%d建字第%04d號" % (year, n), "%d%s" % (year, day), lots(RONG, *where), **kw)


OLD_PAST, OLD_CURRENT = doc(of(113, 1), of(114, 1)), doc(of(115, 1, "0106", (57, 58)), of(115, 2, "1127"))
NEWER = doc(of(115, 1, "0106", (58, 57)), of(115, 2, "1127"), of(115, 3, "1215"))
YEAR_2027, PAST_WITH_2026 = doc(of(116, 1)), doc(of(113, 1), of(114, 1), of(115, 1), of(115, 2), of(115, 3))
PERMITS = {PERMIT_PAST: doc(permit("114使字第0001號", "110建字第0001號", lots(RONG, 9))),
           PERMIT_CURRENT: doc(permit("115使字第0001號", "111建字第0001號", lots(RONG, 9), "1150105"))}


class Publisher:
    def __init__(self, **says):
        self.says, self.asked = {CURRENT: OLD_CURRENT, PAST: OLD_PAST, **PERMITS, **{globals()[k]: v for k, v in says.items()}}, []

    def __call__(self, rid, _unless=None):
        self.asked.append(rid)
        if isinstance(self.says[rid], Exception):
            raise self.says[rid]
        return self.says[rid]


@pytest.fixture
def root(tmp_path):
    for folder, files in (("licences", {CURRENT: OLD_CURRENT, PAST: OLD_PAST}), ("permits", PERMITS)):
        (tmp_path / "gazettes" / folder).mkdir(parents=True)
        for rid, body in files.items():
            (tmp_path / "gazettes" / folder / (rid + ".xml")).write_bytes(body)
    return tmp_path / "gazettes"


def held(root, folder="licences"):
    return {p.stem: p.read_bytes() for p in (root / folder).iterdir()}


@pytest.fixture
def call(root, tmp_path, monkeypatch, capsys):
    """The real command. Gives (exit code, the answer, what was asked)."""
    spec = importlib.util.spec_from_file_location("renew_permit_files_for_licences", ROOT / "scripts" / "renew_permit_files.py")
    command = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(command)
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setattr(command, "DATA", data)

    def run(site, *args, files="licences"):
        monkeypatch.setattr(P, "fetch_permit_file", site)
        code = command.main(["--archive-root", str(root), *(["--files", files] if files else []), *args])
        out = capsys.readouterr().out
        return code, json.loads(out) if "--json" in args else out, site.asked
    run.data = data
    return run


def test_new_licences_arrive_and_the_past_years_are_not_asked_for(call, root):
    code, said, asked = call(Publisher(CURRENT=NEWER), "--apply", "--json")
    assert code == 0 and said == {"status": "renewed", "cause": "", "new": 1, "numbers": ["115建字第0003號"], "newest": "2026-12-15"}
    assert held(root) == {CURRENT: NEWER, PAST: OLD_PAST} and asked == [CURRENT]
    assert held(root, "permits") == PERMITS


def test_equal_files_say_the_day_of_the_newest_licence(call, root):
    """The status page needs that day: a dataset that is not updated any more says `unchanged` for ever."""
    code, said, _ = call(Publisher(), "--apply", "--json")
    assert (code, said["status"], said["newest"]) == (0, "unchanged", "2026-11-27")


def test_after_new_year_the_pair_waits_for_the_past_years(call, root):
    code, said, asked = call(Publisher(CURRENT=YEAR_2027), "--apply", "--json")
    assert code == 1 and said["status"] == "refused" and "2 held licences" in said["cause"] and "115建字第0001號" in said["cause"]
    assert held(root) == {CURRENT: OLD_CURRENT, PAST: OLD_PAST} and asked == [CURRENT, PAST]
    code, said, _ = call(Publisher(CURRENT=YEAR_2027, PAST=PAST_WITH_2026), "--apply", "--json")
    assert code == 0 and said["numbers"] == ["115建字第0003號", "116建字第0001號"]
    assert held(root) == {CURRENT: YEAR_2027, PAST: PAST_WITH_2026}


@pytest.mark.parametrize("body", [doc(of(115, 1, "0106", ()), of(115, 2, "1127")), doc(of(115, 1, "9999", (57, 58)), of(115, 2, "1127")),
                                  doc(of(115, 1, "0106", (57, 58), kind=""), of(115, 2, "1127"))], ids=["parcels", "day", "kind"])
def test_a_field_that_reads_empty_now_is_a_loss(call, root, body):
    code, said, _ = call(Publisher(CURRENT=body), "--apply", "--json")
    assert said["status"] == "refused" and "115建字第0001號" in said["cause"] and "115建字第0002號" not in said["cause"]
    assert held(root)[CURRENT] == OLD_CURRENT


@pytest.mark.parametrize("answer", [OSError("no route"), b"<html>busy</html>", NEWER[:-40], PERMITS[PERMIT_CURRENT]],
                         ids=["no answer", "error page", "cut", "a file of the use permits"])
def test_a_bad_answer_keeps_the_files(call, root, answer):
    code, said, _ = call(Publisher(CURRENT=answer), "--apply", "--json")
    assert code == 1 and said["status"] in ("failed", "refused") and said["cause"]
    assert held(root) == {CURRENT: OLD_CURRENT, PAST: OLD_PAST}


def test_the_first_files_are_placed_by_the_same_command(call, root):
    for f in (root / "licences").iterdir():
        f.unlink()
    (root / "licences").rmdir()
    code, said, asked = call(Publisher(), "--apply", "--json")
    assert code == 0 and said["new"] == 4 and asked == [CURRENT, PAST] and held(root) == {CURRENT: OLD_CURRENT, PAST: OLD_PAST}


def test_a_look_writes_nothing(call, root):
    code, text, _ = call(Publisher(CURRENT=NEWER))
    assert code == 0 and "licence files: renewed, 1 new" in text and "nothing written" in text and held(root)[CURRENT] == OLD_CURRENT


def test_a_person_accepts_a_loss_by_number(call, root):
    gone = doc(of(115, 1, "0106", (57, 58)))
    assert call(Publisher(CURRENT=gone), "--apply")[0] == 1
    assert call(Publisher(CURRENT=gone), "--apply", "--accept-loss", "115建字第0002號")[0] == 0 and held(root)[CURRENT] == gone


def test_a_held_lock_of_the_data_keeps_the_files(call, root):
    with SingleWriterLock(call.data):
        code, said, _ = call(Publisher(CURRENT=NEWER), "--apply", "--json")
    assert code == 5 and said["status"] == "failed" and held(root)[CURRENT] == OLD_CURRENT


@pytest.mark.parametrize("files", ["permits", None])
def test_the_use_permits_stay_the_default_and_do_not_touch_the_licences(call, root, files):
    code, text, asked = call(Publisher(CURRENT=OSError("nobody may ask")), "--apply", files=files)
    assert code == 0 and "permit files: unchanged" in text and asked == [PERMIT_CURRENT]
    assert held(root) == {CURRENT: OLD_CURRENT, PAST: OLD_PAST}


def test_another_pair_is_a_wrong_call(call):
    with pytest.raises(SystemExit) as stop:
        call(Publisher(), files="everything")
    assert stop.value.code == 2


def test_the_four_datasets_are_different_ones():
    assert len({PAST, CURRENT, PERMIT_PAST, PERMIT_CURRENT}) == 4
    assert B.LICENCE_FILES.folder != P.PERMIT_FILES.folder
