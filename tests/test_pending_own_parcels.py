# -*- coding: utf-8 -*-
"""The pending lane and the identity draft read the own parcels of a unit as every other rule does
(openspec pending-reads-own-parcels, board step 24).

`identity.unit_of` gave a unit the parcels of all its approvals. 福和165 had parcel 10-1 and the count 26 in 2007, so
four cases of its neighbour 福和10-1 waited for a person. The fixture holds real rows and trimmed projects of 2026-12-24;
no count of live data is pinned."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from urtpe import applications as A
from urtpe import identity as I
from urtpe import links as L
from urtpe import pending as P

FROZEN = json.loads((Path(__file__).parent / "fixtures/application_units.json").read_text(encoding="utf-8"))
PROJECTS = FROZEN["projects"]
FUHE, FUHE165 = "中正區-福和段一小段-10-1地號等26筆", "中正區-福和段一小段-165地號等34筆"
WANLONG519, WANLONG623 = "文山區-萬隆段二小段-519地號等56筆", "文山區-萬隆段二小段-623地號等1筆"
FOUR = {"09908111": "擬訂臺北市中正區福和段一小段10-1地號等26筆土地都市更新事業計畫案",
        "09908113": "變更臺北市中正區福和段一小段10-1地號等26筆土地都市更新事業計畫及擬訂權利變換計畫案",
        "10212171": "變更臺北市中正區福和段一小段10-1地號等26筆土地都市更新事業計畫及擬訂權利變換計畫案",
        "10212172": "變更臺北市中正區福和段一小段10-1地號等26筆土地都市更新權利變換計畫案"}


def project(pid):
    return next(p for p in PROJECTS if p["project_id"] == pid)


def approval(recno, day, first, parcels, count=None, section="甲段", name=""):
    count = count or len(parcels)
    return {"recno": recno, "date": day, "section": section, "first_parcel": first, "parcels": list(parcels),
            "case_name": name or f"擬訂臺北市中正區甲段{first}地號等{count}筆土地都市更新事業計畫案", "land": "",
            "land_count": count, "orig_count": None, "implementer": "甲"}


def unit(*nodes, pid="中正區-甲段-1地號等3筆"):
    return {"project_id": pid, "links": {}, "nodes": list(nodes), "anchor_recno": nodes[0]["recno"],
            "member_recnos": [n["recno"] for n in nodes]}


def place(name, projects, case_id="11001011", district="中正區"):
    (a,) = A.applications([A.DistrictRow(district, case_id, name, "", "甲", "無")], projects)
    return P.Places(projects).place(a)


# ── the unit ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("p", PROJECTS, ids=lambda p: "recno-%d" % p["anchor_recno"])
def test_a_unit_has_the_parcels_that_the_other_rules_read(p):
    anchor = next(n for n in p["nodes"] if n["recno"] == p["anchor_recno"])
    assert list(I.unit_of(p).own_parcels) == L.own_parcels_of_node(anchor, p)


def test_a_parcel_that_left_the_unit_is_the_neighbours_now():
    assert "10-1" in project(FUHE165)["nodes"][0]["parcels"]                       # it had the parcel in 2007
    assert "10-1" not in I.unit_of(project(FUHE165)).own_parcels
    assert "10-1" in I.unit_of(project(FUHE)).own_parcels


def test_the_counts_of_every_approval_stay():
    assert set(I.unit_of(project(FUHE165)).own_counts) == {26, 34}


def test_the_first_parcel_of_an_earlier_approval_still_counts_and_no_other_does():
    u = unit(approval(2, "2020-01-01", "1", ["1", "2", "3"]), approval(1, "2010-01-01", "7", ["7", "8", "9"]))
    assert set(I.unit_of(u).own_parcels) == {"1", "2", "3", "7"}


def test_the_former_parcel_of_the_latest_name_still_counts():
    assert "519" in I.unit_of(project(WANLONG623)).own_parcels


def test_a_project_that_does_not_name_its_latest_approval_is_refused():
    p = copy.deepcopy(project(FUHE))
    del p["anchor_recno"]
    with pytest.raises(I.IdentityError, match="anchor_recno"):
        I.unit_of(p)


# ── the placement ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("case_id", FOUR)
def test_the_four_cases_of_fuhe_10_1_are_placed(case_id):
    p = place(FOUR[case_id], PROJECTS, case_id)
    assert (p.action, p.project_id, p.reason, p.fits) == ("unit", FUHE, "land_core", (FUHE,))


def test_two_units_that_own_the_parcel_today_still_go_to_a_person():
    p = place("變更臺北市文山區萬隆段二小段519地號等23筆土地都市更新權利變換計畫案", PROJECTS, "10303242", "文山區")
    assert (p.action, p.project_id, set(p.fits)) == ("person", "", {WANLONG519, WANLONG623})


def test_a_case_that_names_the_first_parcel_of_an_earlier_approval_is_placed():
    u = unit(approval(2, "2020-01-01", "1", ["1", "2", "3"]), approval(1, "2010-01-01", "7", ["7", "8", "9"]))
    p = place("擬訂臺北市中正區甲段7地號等3筆土地都市更新事業計畫案", [u])
    assert (p.action, p.project_id, p.reason) == ("unit", u["project_id"], "full_parcel")
    assert place("擬訂臺北市中正區甲段8地號等3筆土地都市更新事業計畫案", [u]).action == "pending"


# ── the draft of the identity ledger ─────────────────────────────────────────

def test_the_draft_no_longer_asks_about_fuhe_10_1():
    made = I.draft(PROJECTS, I.replay([]), only=(FUHE,))
    (e,) = made.entries
    assert set(e.members) == {I.approval(n) for n in project(FUHE)["nodes"]} and made.review == []


def test_the_draft_still_asks_about_wanlong_623():
    made = I.draft(PROJECTS, I.replay([]), only=(WANLONG623,))
    asked = [r for r in made.review if WANLONG519 in r.reason]
    assert {r.recno for r in asked} == {983, 423} and {r.project_id for r in made.review} == {WANLONG623}
