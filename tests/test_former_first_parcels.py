# -*- coding: utf-8 -*-
"""former-approval-parcels (board step 7h, M6 fix 2): the first parcel of an earlier approval is the unit's own.

The gazette named 犁和102 "165地號等20筆" in 2009, and its latest 案名 has no 原. The refresh gate read the unit's first
case, 09608220, as a foreign one. All parcels of the old approvals would be too many: 福和165 had 10-1 in 2007, and
10-1地號等26筆 is a neighbour today, with a count that 福和165 had too. The fixture is frozen; no test reads the payload.
"""
import copy
import json
import random
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from urtpe import links as L

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
FIX = json.loads((ROOT / "tests" / "fixtures" / "former_first_parcels.json").read_text(encoding="utf-8"))
LH, FH, MZ = (FIX["projects"][k] for k in ("LH", "FH", "MZ"))
CID, NAMES = "09608220", FIX["cache"]["case_case_names"]


def _project(nodes, anchor=1, **more):
    return {"project_id": "p", "anchor_recno": anchor, "nodes": nodes, "member_recnos": [n["recno"] for n in nodes], **more}


def _node(recno, first, parcels, section="甲段一小段", name=""):
    return {"recno": recno, "date": f"20{30 - recno}-01-01", "section": section, "first_parcel": first, "parcels": parcels,
            "case_name": name or f"擬訂臺北市士林區{section}{first}地號等{len(parcels)}筆土地都市更新事業計畫案", "land": "",
            "land_count": len(parcels), "orig_count": None}


def _by_record(project):
    recs = [SimpleNamespace(recno=n["recno"], first_parcel=n["first_parcel"], parcels=n["parcels"], name=n["case_name"],
                            section=n["section"]) for n in project["nodes"]]
    return L.own_parcels_of(next(r for r in recs if r.recno == project["anchor_recno"]), recs)


def _builders(project):
    import backfill_own_parcels as bf
    return {"record": _by_record(project), "search key": L.anchor_search_key(project)[3], "backfill": bf.anchor_parcels(project)}


def _all(project):
    lists = _builders(project)
    assert len({tuple(v) for v in lists.values()}) == 1, lists
    return lists["record"]


# ── the list ─────────────────────────────────────────────────────────────────

def test_the_first_parcel_of_an_earlier_approval_stands_last():
    assert _all(LH) == ["102", "159", "161", "165"]


def test_no_other_parcel_of_an_earlier_approval_is_added():
    own = _all(FH)
    assert "10-1" in FH["nodes"][0]["parcels"] and "10-1" not in own
    assert own == L.own_parcels_of(SimpleNamespace(first_parcel="165", parcels=FH["nodes"][-1]["parcels"]))


def test_a_misprinted_first_parcel_is_not_added():
    """The gazette of 2017 prints 385 in the 案名 and 389 in the cell of the same row; the city names the case 389."""
    assert "385" in {n["first_parcel"] for n in MZ["nodes"]}
    assert _all(MZ) == ["389", "390", "391", "398", "412"]


def test_another_section_and_a_second_mention_add_nothing():
    now = _node(1, "5", ["5", "6"])
    assert _all(_project([now, _node(2, "9", ["9"], section="乙段")])) == ["5", "6"]
    assert _all(_project([now, _node(2, "6", ["6"]), _node(3, "5", ["5"])])) == ["5", "6"]


def test_the_former_parcels_of_the_name_stay_before_them():
    now = _node(1, "5", ["5"], name="變更臺北市士林區甲段一小段5地號(原7地號)等1筆土地都市更新事業計畫案")
    assert _all(_project([now, _node(2, "3", ["3", "4"]), _node(3, "7", ["7"])])) == ["5", "7", "3"]


def test_the_order_of_the_records_does_not_matter():
    nodes = [_node(1, "5", ["5"]), _node(2, "31", ["31"]), _node(3, "8-1", ["8-1"]), _node(4, "12", ["12"])]
    want = _all(_project(nodes))
    assert want[0] == "5" and set(want) == {"5", "31", "8-1", "12"}
    for seed in range(5):
        mixed = nodes[:]
        random.Random(seed).shuffle(mixed)
        assert _all(_project(mixed)) == want


def test_a_node_that_is_no_approval_adds_nothing():
    """A node made from a wrongly held city case would add its own parcel and prove itself."""
    import backfill_own_parcels as bf
    p = _project([_node(1, "5", ["5"]), _node(9, "77", ["77"])], member_recnos=[1])
    assert L.anchor_search_key(p)[3] == bf.anchor_parcels(p) == ["5"]
    del p["member_recnos"]
    assert L.anchor_search_key(p)[3] == ["5", "77"], "an older payload without the field: every node is an approval"


def test_a_record_alone_gives_its_own_parcels_only():
    n = LH["nodes"][-1]
    assert L.own_parcels_of(SimpleNamespace(first_parcel="102", parcels=n["parcels"], name=n["case_name"], section=n["section"])) == n["parcels"]


# ── the rules that read it ───────────────────────────────────────────────────

def _verdict(project, name, policy):
    counts = tuple({n[k] for n in project["nodes"] for k in ("land_count", "orig_count") if n[k]})
    key = L.anchor_search_key(project)
    unit = L.Unit(L.expected_land_core_of_project_id(project["project_id"]), tuple(key[3]), counts, key[2])
    return L.membership_verdict(name, unit, policy, searched_parcel=key[1])


@pytest.mark.parametrize("policy", ["gate", "search_guard"])
def test_the_units_first_case_passes_and_a_foreign_count_does_not(policy):
    assert _verdict(LH, NAMES[CID], policy).reason == "own_parcel"
    assert not _verdict(LH, NAMES[CID].replace("20筆", "9筆"), policy).accept


@pytest.mark.parametrize("policy", ["gate", "search_guard"])
@pytest.mark.parametrize("cid", sorted(FIX["neighbour_names"]))
def test_the_cases_of_a_neighbour_on_a_former_parcel_stay_refused(cid, policy):
    assert not _verdict(FH, FIX["neighbour_names"][cid], policy).accept


# ── the emission and the refresh ─────────────────────────────────────────────

@pytest.fixture
def cache(tmp_path):
    f = tmp_path / "data" / ".link_cache" / LH["project_id"] / "result.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps(FIX["cache"], ensure_ascii=False), encoding="utf-8")
    return f.parents[1]


def test_the_emission_writes_the_list_from_all_approvals(cache):
    recs = [SimpleNamespace(recno=n["recno"], first_parcel=n["first_parcel"], parcels=n["parcels"], name=n["case_name"],
                            section=n["section"], district="信義區", district_land="信義區", land_count=n["land_count"], orig_count=n["orig_count"])
            for n in LH["nodes"]]
    disc = L.discover_project_links(SimpleNamespace(project_id=LH["project_id"], anchor_recno=LH["anchor_recno"], members=recs), cache)
    assert disc.own_parcels == ["102", "159", "161", "165"]


def test_the_refresh_lifts_the_wrong_record_and_keeps_the_case(cache):
    held = copy.deepcopy(FIX["cache"])
    assert CID in held["view_rejected"] and CID in held["city_case_ids"]
    rep = L.refresh_project(
        cache, LH["project_id"], search_key=L.anchor_search_key(LH), fetch=lambda c: dict(held["case_milestones"].get(c) or {}),
        fetch_status=lambda c: {"CASE_NAME": NAMES.get(c, ""), "NAME": held["case_schedules"].get(c, "")},
        search=lambda *a, **k: [], fetch_list=lambda: [], fetch_portal=lambda *a, **k: [],
        fetch_implementation=lambda c: {}, fetch_rewards=lambda c: {})
    saved = json.loads((cache / LH["project_id"] / "result.json").read_text(encoding="utf-8"))
    assert not rep["error"] and rep["view_rejection_lifted"] == [CID]
    assert saved["view_rejected"] == {} and CID in saved["city_case_ids"]
    assert saved["case_milestones"][CID] == held["case_milestones"][CID] != {}
