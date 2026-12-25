# -*- coding: utf-8 -*-
"""finished-case-status (board step 8i): a building that stands does not read 施工中.

The rule read every 備查 as 施工中 and had no word for 已完工. On 2026-12-25, 557 of 563 finished cases had the wrong status
or none, 142 projects said 施工中 in the graph, and each refresh asked for the permit data of 206 finished cases.
"""
import importlib
import json
import os
import sys
from pathlib import Path

import pytest

from tests.fake_portals import FakePortals
from tests.test_last_answered import CASES, KEY, NAME, PID, make
from urtpe import links as L
from urtpe.lock import SingleWriterLock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
COMPLETE, FILED, BUILDING = "執行階段_更新案已完工", "執行階段_更新案完成成果備查", "執行階段_更新案施工中"
STARTED = {"Eng_Start_Date": "2023/05/02", "Base_Area": "900"}
READ = 1_700_000_000


# ── the rule ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("header, status", [
    (COMPLETE, "已完工"),
    (FILED, "完成成果備查"),
    (BUILDING, "施工中"),
    ("執行階段_更新案申請成果備查", "施工中"),                     # a request and no result
    # the other headers of the city, as the caches held them on 2026-12-25: none of them moves
    ("事業計畫及權利變換計畫階段─業經本府核定", "已核准"),
    ("權利變換計畫階段─申請報府核定中", "審查中"),
    ("事業計畫階段─業已提出申請審查", "審查中"),
    ("事業計畫及權利變換計畫階段─業經審議會審議通過", "審查中"),
    ("事業計畫階段─業經本府駁回", "已駁回"),
    ("權利變換計畫階段─實施者自行撤回", "自行撤回"),
    ("事業概要階段─事業概要業已失效", "已失效"),
    ("業經本府撤銷核准", "已撤銷"),
    ("事業概要階段─業經本府核准", ""),
    ("事業計畫及權利變換計畫階段─業已辦理公開展覽", ""),
    ("事業計畫及權利變換計畫階段─業申請聽證", ""),
    ("無", ""),
    ("", ""),
])
def test_the_status_of_each_header(header, status):
    assert L.schedule_from_top({"NAME": header}) == status


# ── the refresh ──────────────────────────────────────────────────────────────

@pytest.fixture
def portals(monkeypatch):
    p = FakePortals().install(monkeypatch)
    p.say["dates"] = [{"Uro_Chk_Date": "2021/01/05"}]
    p.say["permits"] = [{**STARTED, "Ulic_Date": "2026/12/01"}]
    return p


def says(portals, header):
    portals.say["headers"] = [{"CASE_NAME": NAME, "NAME": header}]


def refresh(cache):
    portals_report = L.refresh_project(cache, PID, search_key=KEY)
    assert not portals_report["error"]
    return json.loads((L._project_cache_dir(cache, PID) / "result.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("held", ["施工中", "已核准", ""])
@pytest.mark.parametrize("header, status", [(COMPLETE, "已完工"), (FILED, "完成成果備查")])
def test_a_finished_header_ends_the_questions(tmp_path, portals, held, header, status):
    cid = CASES[0]
    make(tmp_path, city_case_ids=[cid], implementation={cid: dict(STARTED)}, case_schedules={cid: held} if held else {})
    says(portals, header)
    for _ in range(2):                                              # the same run, and the next one
        assert refresh(tmp_path)["case_schedules"] == {cid: status}
    asked = [service for service, _ in portals.asked]
    assert "permits" not in asked and asked.count("headers") == 2


def test_the_city_takes_the_word_back(tmp_path, portals):
    cid = CASES[0]
    make(tmp_path, city_case_ids=[cid], implementation={cid: dict(STARTED)}, case_schedules={cid: "已完工"})
    says(portals, BUILDING)
    saved = refresh(tmp_path)
    assert saved["case_schedules"] == {cid: "施工中"}
    assert saved["implementation"][cid]["Ulic_Date"] == "2026/12/01"


# ── the held statuses ────────────────────────────────────────────────────────

OTHER = "大安區-測試段一小段-9地號等3筆"
HEADERS = {"1": FILED, "2": {"NAME": COMPLETE, "uro_chk_date": "2021/01/05"}, "3": COMPLETE, "4": FILED, "5": COMPLETE,
           "6": COMPLETE, "7": FILED, "8": BUILDING, "9": "事業概要階段─業經本府核准"}
STATUS = {"1": "施工中", "3": "已核定", "4": "完成成果備查", "5": "無", "6": "自行撤回", "7": "已完工", "8": "施工中"}
RIGHT = {**STATUS, "1": "完成成果備查", "2": "已完工", "3": "已完工", "7": "完成成果備查"}


@pytest.fixture
def tree(tmp_path):
    """(cache, payload): one project of the payload, and a folder that no project uses."""
    cache = tmp_path / "data" / ".link_cache"
    for pid in (PID, OTHER):
        folder = make(cache, pid, city_case_ids=list(HEADERS), case_headers=HEADERS, case_schedules=dict(STATUS))
        rf = folder / "result.json"
        data = {**json.loads(rf.read_text(encoding="utf-8")), "a_newer_field": [1]}      # the command knows only the status
        rf.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.utime(rf, (READ, READ))
    payload = tmp_path / "data" / "projects.json"
    payload.write_text(json.dumps({"projects": [{"project_id": PID}]}, ensure_ascii=False), encoding="utf-8")
    return cache, payload


def run(tree, *flags):
    command = importlib.import_module("correct_finished_statuses")
    return command.main(["--cache", str(tree[0]), "--payload", str(tree[1]), *flags])


def files(root):
    return {p.relative_to(root).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}


def test_a_look_names_the_cases_and_writes_nothing(tree, capsys):
    before = files(tree[0].parent)
    assert run(tree) == 0
    out = capsys.readouterr().out
    assert files(tree[0].parent) == before
    assert [line.split()[0] for line in out.splitlines() if line.startswith("  ")] == ["1", "2", "3", "7"]
    assert "施工中 -> 完成成果備查: 1" in out and "4 finished case(s) in 1 project(s)" in out and "nothing written" in out


def test_the_correction_changes_the_statuses_and_nothing_else(tree):
    cache = tree[0]
    rf = L._project_cache_dir(cache, PID) / "result.json"
    other = files(L._project_cache_dir(cache, OTHER))
    was = rf.read_bytes()
    assert run(tree, "--apply") == 0
    before, after = json.loads(was), json.loads(rf.read_text(encoding="utf-8"))
    assert after.pop("case_schedules") == RIGHT and before.pop("case_schedules") == STATUS
    assert after == before and list(after) == list(before)
    assert rf.stat().st_mtime == READ
    assert files(L._project_cache_dir(cache, OTHER)) == other
    (copy,) = cache.parent.glob(".link_cache_backup_*_finishedstatus/*/result.json")
    assert copy.read_bytes() == was
    assert not (cache.parent / ".pipeline.lock").exists()


def test_a_second_run_finds_nothing(tree, capsys):
    run(tree, "--apply")
    before = files(tree[0].parent)
    capsys.readouterr()
    assert run(tree, "--apply") == 0
    assert files(tree[0].parent) == before
    assert capsys.readouterr().out.startswith("0 ")


def test_a_held_lock_stops_the_correction(tree):
    before = files(tree[0])
    lock = SingleWriterLock(tree[0].parent)
    lock.acquire()
    try:
        assert run(tree, "--apply") == 5
    finally:
        lock.release()
    assert files(tree[0]) == before


def test_a_file_that_cannot_be_read_is_named(tree, capsys):
    (L._project_cache_dir(tree[0], PID) / "result.json").write_text("{broken", encoding="utf-8")
    assert run(tree) == 1
    assert PID in capsys.readouterr().err
