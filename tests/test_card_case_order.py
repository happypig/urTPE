# -*- coding: utf-8 -*-
"""approved-case-supplies-card (board step 5k): an application that is not approved supplies a card last.

The city fills in a new application early, and the card took the payload with the most fields. So
文德232 showed F 1,104.19 of an application under review instead of the approved 4,965.93.
"""
import copy
import json
from dataclasses import asdict
from pathlib import Path

import pytest

from urtpe import cli
from urtpe import links as L

ROOT = Path(__file__).resolve().parents[1]
FIX = json.loads((ROOT / "tests" / "fixtures" / "foreign_cases.json").read_text(encoding="utf-8"))
PID = FIX["names"]["玉成253"]
UNAPPROVED = ("審查中", "自行撤回", "已駁回", "已失效", "已撤銷")


def _fields(n, **known):
    return known | {f"k{i}": i for i in range(n - len(known))}


@pytest.mark.parametrize("status", UNAPPROVED)
def test_an_unapproved_case_is_out_when_another_case_has_figures(status):
    assert L.cases_not_for_card({"new": _fields(9), "old": _fields(1)}, {"new": status, "old": "已核准"}) == {"new"}


def test_an_unapproved_case_stays_when_nothing_else_has_figures():
    pay = {"new": _fields(9), "old": {}}
    assert L.cases_not_for_card(pay, {"new": "審查中", "old": "已核准"}) == set()
    assert L.cases_not_for_card({"a": _fields(2), "b": _fields(3)}, {"a": "審查中", "b": "自行撤回"}) == set()


def test_a_wu_case_is_always_out_and_is_no_other_figure():
    assert L.cases_not_for_card({"wu": _fields(9), "new": _fields(1)}, {"wu": "無", "new": "審查中"}) == {"wu"}


@pytest.mark.parametrize("status", ["", "已核准", "施工中", "已核定", "已完工", "其它", "完成成果備查"])
def test_other_statuses_keep_their_place(status):
    assert L.cases_not_for_card({"a": _fields(1), "b": _fields(9)}, {"a": status, "b": "已核准"}) == set()
    assert L.cases_not_for_card({"a": _fields(1), "b": _fields(9)}, {}) == set()


def _emit(tmp_path, disc):
    js = tmp_path / "in.js"
    project = next(p for p in FIX["projects"] if p["project_id"] == PID)
    js.write_text("window.PROJECTS = " + json.dumps({"schema_version": 2, "projects": [project]},
                                                    ensure_ascii=False) + ";", encoding="utf-8")
    (p,), _ = cli._load_projects_from_js(str(js))
    L.attach_links_to_projects([p], {PID: disc})
    return p


def _disc(rewards=None, implementation=None, **schedules):
    """玉成253's two cases with chosen payloads: 10405041 (擬訂) and 10405043 (變更)."""
    data = copy.deepcopy(FIX["caches"][PID])
    data |= {"rewards": rewards or {}, "implementation": implementation or {}}
    data["case_schedules"] = {k[1:]: v for k, v in schedules.items()}
    return L.DiscoveryResult(**data)


OLD, NEW = "10405041", "10405043"


def test_the_approved_rewards_are_on_the_card(tmp_path):
    p = _emit(tmp_path, _disc({NEW: _fields(24, F="1104.19"), OLD: _fields(20, F="4965.93")},
                              c10405043="審查中", c10405041="施工中"))
    assert (p.rewards["case_id"], p.rewards["F"]) == (OLD, "4965.93")
    assert any("F conflicts" in f and "1104.19" in f for f in p.rewards["review_flags"])


def test_a_case_without_a_status_outranks_a_withdrawn_one(tmp_path):
    p = _emit(tmp_path, _disc({NEW: _fields(26, F="16839.2"), OLD: _fields(20, F="4819.16")}, c10405043="自行撤回"))
    assert p.rewards["case_id"] == OLD


def test_each_card_is_decided_on_its_own(tmp_path):
    p = _emit(tmp_path, _disc({NEW: _fields(9), OLD: _fields(3)}, {NEW: _fields(28), OLD: {}},
                              c10405043="審查中", c10405041="已核准"))
    assert p.rewards["case_id"] == OLD and p.implementation["case_id"] == NEW


def test_a_short_answer_of_the_approved_case_stands(tmp_path):
    p = _emit(tmp_path, _disc({}, {NEW: _fields(28, Base_Area="2967.0"), OLD: {"Base_Area": "2967.0"}},
                              c10405043="審查中", c10405041="已核准"))
    assert p.implementation["case_id"] == OLD and "k0" not in p.implementation


def test_a_rejected_plan_case_supplies_no_construction_date(tmp_path):
    disc = _disc({}, {NEW: _fields(9, Eng_Start_Date="2010/01/01"), OLD: _fields(3, Eng_Start_Date="2020/02/02")},
                 c10405043="已駁回", c10405041="施工中")
    disc.candidate_names[NEW] = disc.candidate_names[OLD]        # both are 擬訂 plan cases
    p = _emit(tmp_path, disc)
    assert p.links["milestones_taipei"]["開工日期"] == "2020/02/02"
    assert p.links["milestones_source"]["開工日期"] == OLD


def test_the_order_holds_when_the_discovery_comes_as_a_dict(tmp_path):
    """The rebuild passes links as plain dicts as well as DiscoveryResult objects."""
    disc = _disc({NEW: _fields(24), OLD: _fields(20)}, c10405043="審查中", c10405041="施工中")
    assert _emit(tmp_path, asdict(disc)).rewards["case_id"] == OLD
