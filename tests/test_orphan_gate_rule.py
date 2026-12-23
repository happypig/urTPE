# -*- coding: utf-8 -*-
"""orphan-branch-gate-rule (board step 7, S5-2): an orphan case is drawn by the unit rule.

The gazette's cell and the city's case name can start at different parcels of one unit. The
orphan place compared the first parcel only, so 華中247's 概要 case (201-2, 0.45) was held by the
project and not drawn. The units are the hand-checked ones of the membership tests.
"""
import json
from pathlib import Path

import pytest

from urtpe import links as L
from urtpe.cleanse import cleanse
from urtpe.models import Project, RawRecord

TIER1 = json.loads((Path(__file__).parent / "fixtures" / "membership_tier1.json")
                   .read_text(encoding="utf-8"))["units"]
OWN, CID = "09305083", "09305080"      # the row's own case, and the one that no row carries


def _emit(unit, name, **change):
    """The orphan case ids and the anchor's orphan flags of a one-row project that holds one
    more case, `name`, which no row carries."""
    u = TIER1[unit]
    core = u["land_core"]
    raw = RawRecord(1, "115/8/11", core[:3], u["anchor_name"], core, "某建設", "某規劃")
    project = Project(project_id=unit, anchor_recno=1, members=[cleanse(raw)])
    names = {OWN: u["anchor_name"], CID: name}
    disc = L.DiscoveryResult(project_id=unit, land_core=core, city_case_ids=[OWN, CID],
                             own_parcels=list(u["own_parcels"]), own_counts=list(u["own_counts"]),
                             candidate_names=dict(names), case_case_names=dict(names),
                             case_milestones={OWN: {"核定日期": "2026/08/11"},
                                              CID: {"申請概要日期": "2004/07/12"}})
    for key, value in change.items():
        setattr(disc, key, value)
    L.attach_links_to_projects([project], {project.project_id: disc})
    drawn = [o["case_id"] for o in (project.links.get("orphan_nodes") or [])]
    flags = [f for m in project.members for f in (m.review_flags or []) if f.startswith("孤兒案件")]
    return drawn, flags


def _name(unit, start):
    core = TIER1[unit]["land_core"]
    return f"擬訂臺北市{core[:core.rindex('段') + 1]}{start}土地都市更新事業概要案"


@pytest.mark.parametrize("unit, start", [("華中247", "201-2、352地號等26筆"), ("吳興163-2", "247地號等2筆")])
def test_a_case_that_starts_at_another_parcel_of_the_unit_is_drawn(unit, start):
    drawn, flags = _emit(unit, _name(unit, start))
    assert drawn == [CID] and flags == []


@pytest.mark.parametrize("start", ["201-2地號等9筆",       # an own parcel, a count never declared
                                   "9999地號等26筆"])      # no parcel of the unit
def test_a_name_of_another_unit_is_refused_and_flagged(start):
    drawn, [flag] = _emit("華中247", _name("華中247", start))
    assert drawn == [] and CID in flag and "未達相似度門檻" in flag


def test_a_cache_without_a_land_core_uses_the_anchor_record():
    drawn, flags = _emit("華中247", _name("華中247", "247地號等26筆"), land_core="", own_parcels=[], own_counts=[])
    assert drawn == [CID] and flags == []
