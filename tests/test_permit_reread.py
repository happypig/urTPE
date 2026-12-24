# -*- coding: utf-8 -*-
"""last-asked-record, goal 2 (board A14): a held permit is read again while the case can still change.

On 2026-12-24, 334 cases were under construction with no 使照 date, and no job asked for them again. The
refresh is a step of the gazette cycle, which stops at the first failed step: a second reading must never
be the reason for that.
"""
import importlib
import json
import sys
from pathlib import Path

import pytest

from tests.fake_portals import BLOCK, FakePortals
from tests.test_last_answered import CASES, KEY, NAME, PID, make
from urtpe import answers as A
from urtpe import links as L

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
STARTED = {"Eng_Start_Date": "2023/05/02", "Base_Area": "900"}
DONE = {**STARTED, "Ulic_Date": "2026/12/01"}


@pytest.fixture
def portals(monkeypatch):
    p = FakePortals().install(monkeypatch)
    p.say["headers"] = [{"CASE_NAME": NAME, "NAME": "事業計畫階段─施工中"}]
    p.say["dates"] = [{"Uro_Chk_Date": "2021/01/05"}]
    p.say["permits"] = [DONE]
    return p


def held(cache, entries, **fields):
    return make(cache, city_case_ids=list(entries), implementation={c: dict(e) for c, e in entries.items() if e}, **fields)


def saved(folder):
    return json.loads((folder / "result.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("status, dates, entry, again", [
    ("施工中", {"核定日期": "2021/01/05"}, STARTED, True),
    ("已核准", {"權變核定日期": "2021/01/05"}, {"Base_Area": "1"}, True),
    ("", {"核定日期": "2021/01/05"}, STARTED, True),
    ("施工中", {"核定日期": "2021/01/05"}, DONE, False),          # 128 cases with a 使照 still read 施工中
    ("已完工", {"核定日期": "2021/01/05"}, STARTED, False),
    ("完成成果備查", {"核定日期": "2021/01/05"}, STARTED, False),
    ("已撤銷", {"核定日期": "2021/01/05"}, STARTED, False),
    ("無", {"核定日期": "2021/01/05"}, STARTED, False),
    ("審查中", {"申請核定日期": "2021/01/05"}, STARTED, False),
])
def test_when_a_permit_can_change(status, dates, entry, again):
    assert A.permit_can_change(status, dates, entry) is again


def test_the_use_permit_arrives_once(tmp_path, portals):
    folder = held(tmp_path, {CASES[0]: STARTED}, rewards={CASES[0]: {"F": "1"}})
    rep = L.refresh_project(tmp_path, PID, search_key=KEY)
    assert saved(folder)["implementation"][CASES[0]] == DONE
    assert rep["permit_changes"] == [{"case_id": CASES[0], "label": "使照核發日期", "was": "", "now": "2026/12/01"}]
    assert portals.count("permits") == 1 and portals.count("rewards") == 0
    rep = L.refresh_project(tmp_path, PID, search_key=KEY)
    assert portals.count("permits") == 1 and rep["permits_finished"] == 1


def test_a_date_that_the_city_withdrew_is_named(tmp_path, portals):
    portals.say["permits"] = [{"Base_Area": "900"}]
    folder = held(tmp_path, {CASES[0]: STARTED})
    rep = L.refresh_project(tmp_path, PID, search_key=KEY)
    assert saved(folder)["implementation"][CASES[0]] == {"Base_Area": "900"}
    assert rep["permit_changes"] == [{"case_id": CASES[0], "label": "開工日期", "was": "2023/05/02", "now": ""}]


@pytest.mark.parametrize("reply, answered", [([], True), ("", True), (BLOCK, False), (OSError("stall"), False)])
def test_a_reply_without_data_keeps_the_held_permit(tmp_path, portals, reply, answered):
    portals.say[("permits", CASES[0])] = reply
    folder = held(tmp_path, {CASES[0]: STARTED, CASES[1]: STARTED})
    rep = L.refresh_project(tmp_path, PID, search_key=KEY)
    assert rep["error"] == ""                                    # the project does not fail
    now = saved(folder)["implementation"]
    assert now[CASES[0]] == STARTED and now[CASES[1]] == DONE     # the other case is read
    assert [k["case_id"] for k in rep["permits_kept"]] == [CASES[0]]
    assert ("permits" in A.read(folder)) is answered and ("permits" in rep["not_answered"]) is not answered


def test_a_first_reading_that_fails_still_fails_the_project(tmp_path, portals):
    portals.say["permits"] = OSError("stall")
    held(tmp_path, {CASES[0]: None})
    assert "implementation" in L.refresh_project(tmp_path, PID, search_key=KEY)["error"]


def test_three_failures_end_the_second_readings_of_the_run(tmp_path, portals):
    portals.say["permits"] = OSError("stall")
    budget = L.RereadBudget(max_failures=3)
    folder = held(tmp_path, {f"1100000{i}": STARTED for i in range(1, 6)})
    rep = L.refresh_project(tmp_path, PID, search_key=KEY, permit_budget=budget)
    assert len({c for s, c in portals.asked if s == "permits"}) == 3
    assert rep["permits_left_out"] == 2 and rep["error"] == "" and "permits" not in A.read(folder)
    other = "大安區-測試段一小段-9地號等3筆"
    make(tmp_path, other, city_case_ids=["11000008"], implementation={"11000008": STARTED})
    assert L.refresh_project(tmp_path, other, permit_budget=budget)["permits_left_out"] == 1
    assert "3 failed" in budget.summary() and "3 left out" in budget.summary()


def test_the_time_limit_counts_answered_readings_too(tmp_path, portals):
    now = [0.0]

    def slow(fields):
        now[0] += 200
        return [DONE]
    portals.say["permits"] = slow
    held(tmp_path, {c: STARTED for c in CASES})
    rep = L.refresh_project(tmp_path, PID, permit_budget=L.RereadBudget(max_seconds=300, clock=lambda: now[0]))
    assert portals.count("permits") == 2 and rep["permits_left_out"] == 1


def test_the_refresh_step_of_the_cycle_ends_with_0_when_the_permits_stall(tmp_path, portals, capsys):
    step = importlib.import_module("refresh_awaiting_caches")
    cache = tmp_path / "data" / ".link_cache"
    pids = [f"大安區-測試段一小段-{i}地號等3筆" for i in (1, 2, 3, 4)]
    for i, pid in enumerate(pids):
        a, b = f"1100000{i}", f"1200000{i}"                      # one waits for an approval, one is under construction
        make(cache, pid, city_case_ids=[a, b], case_headers={a: "審查", b: "施工中"},
             case_milestones={a: {"申請核定日期": "2026/07/30"}, b: {"核定日期": "2021/01/05"}}, implementation={b: STARTED})
        portals.say[("dates", a)] = [{"App_Chk_Date": "2026/07/30"}]
    portals.say["permits"] = OSError("stall")
    portals.say["list"] = [{"case_id": "10000001", "T_name": "x", "TotalCount": 1}]
    payload = tmp_path / "p.js"
    payload.write_text("window.PROJECTS = " + json.dumps({"projects": [
        {"project_id": p, "anchor_recno": 1, "nodes": [{"recno": 1, "section": "測試段一小段", "first_parcel": str(i + 1),
                                                         "parcels": [str(i + 1)], "land": ""}]}
        for i, p in enumerate(pids)]}) + ";", encoding="utf-8")
    assert step.main(["--cache", str(cache), "--payload", str(payload)]) == 0
    out = capsys.readouterr().out
    assert "4 project(s)" in out and "3 failed" in out and "1 left out" in out
    assert step.PERMIT_SECONDS + step.MAX_SECONDS <= 1800 / 2    # both limits fit in the step of the cycle
