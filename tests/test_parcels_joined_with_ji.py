"""A parcel that the 地號 cell joins with 及 is in the record's list (openspec change
parcels-joined-with-ji, optimization board step 8q).

The city ends many cells with 及: `516、543、546 及 546-1地號等4筆`. The cleanser split at `、` only, so
`546及546-1` was one token that no rule could read, and both parcels were dropped without a word. Two
applications of 學府516 were then refused, because the latest approval did not name 546. The cells are
the city's own, some of them shortened.
"""

from __future__ import annotations

import json

import pytest

from urtpe.cleanse import cleanse, own_section_parcels
from urtpe.links import own_parcels_of
from urtpe.models import RawRecord

CELL_516 = "臺北市大安區學府段一小段 516、543、546 及 546-1地號等4筆土地"
CELL_302 = "臺北市信義區犁和段三小段 302 及 303 地號等2筆土地"
NAME_302 = "變更臺北市信義區犁和段三小段302地號等2筆土地都市更新權利變換計畫案"
MISSING_LIST = "缺少地號清單"


def _clean(land, name="擬訂臺北市某某案", district="大安區"):
    return cleanse(RawRecord(1, "113/2/6", district, name, land, "某建設", "某規劃"))


# --- red before the change --------------------------------------------------

@pytest.mark.parametrize("cell, parcels", [
    pytest.param(CELL_516, ["516", "543", "546", "546-1"], id="1008-the-last-two"),
    pytest.param("臺北市中山區中山段一小段 614、615、616、617、618、及 620 地號等6筆土地",
                 ["614", "615", "616", "617", "618", "620"], id="921-a-comma-before-it"),
    pytest.param("臺北市南港區南港段一小段531-4地號及537地號等2筆土地", ["531-4", "537"], id="1340-地號-after-each"),
    pytest.param(CELL_302, ["302", "303"], id="296-nothing-but-the-pair"),
    pytest.param("臺北市萬華區漢中段三小段 24、72-1、73、75 及 73 地號等 5 筆土地", ["24", "72-1", "73", "75"],
                 id="961-a-parcel-printed-twice"),
    pytest.param("臺北市內湖區康寧段三小段 430-48、549-5 及 550-2 及康寧段四小段 11、15 地號等5筆土地",
                 ["430-48", "549-5", "550-2"], id="in-the-own-part-of-two-sections"),
])
def test_both_parcels_are_in_the_list(cell, parcels):
    assert _clean(cell).parcels == parcels


def test_a_cell_with_nothing_but_the_pair_is_no_missing_list():
    """The 案名 gave 302 alone, under a flag that called a complete cell unreadable."""
    r = _clean(CELL_302, NAME_302, "信義區")
    assert (r.section, r.first_parcel, r.land_count) == ("犁和段三小段", "302", 2)
    assert r.parcels == ["302", "303"]
    assert not any(MISSING_LIST in f for f in r.review_flags)


def test_the_later_steps_read_both_parcels():
    """The search, the unit rule, the permit match and the pending lane take the parcels from here."""
    assert {"546", "546-1"} <= set(own_parcels_of(_clean(CELL_516)))


# --- guards: true before the change too -------------------------------------

@pytest.mark.parametrize("cell", [
    pytest.param("臺北市北投區崇仰段三小段68、69、95、96地號等4筆土地(現況整併為68及92地號等2筆)", id="821-after-the-list"),
    pytest.param("臺北市北投區崇仰段三小段69、96(現況為68及92)、97地號等3筆土地", id="between-two-parcels"),
    # the text is cut at the first 地號等N筆, so here the parenthesis has no end
    pytest.param("臺北市北投區崇仰段三小段69、96(現況整併為68及92地號等2筆)、97地號等3筆土地", id="the-end-is-cut-away"),
    pytest.param("臺北市北投區崇仰段三小段69、96（現況整併為68及92地號等2筆）、97地號等3筆土地", id="full-width"),
])
def test_a_remark_in_parentheses_adds_no_parcel(cell):
    parcels = _clean(cell).parcels
    assert "69" in parcels
    assert "92" not in parcels


def test_a_remark_with_ji_takes_no_parcel_away():
    assert _clean("臺北市北投區崇仰段三小段69、96(部分及全部)、97地號等3筆土地").parcels == ["69", "96", "97"]


def test_another_section_still_ends_the_list():
    r = _clean("臺北市內湖區康寧段三小段 430-48、549-5、550-2 及康寧段四小段 11、15、37 地號等66 筆土地")
    assert (r.parcels, r.land_count) == (["430-48", "549-5", "550-2"], 66)


def test_a_rebuild_keeps_the_list_as_emitted(tmp_path):
    """The parcels arrive with an ingest. A rebuild that added them would give the sweep a difference that
    no gazette explains, and its publisher refuses such a night."""
    from urtpe import cli

    assert own_section_parcels(CELL_302) is None
    doc = {"projects": [{"project_id": "p", "anchor_recno": 1, "nodes": [
        {"recno": 1, "date": "2024-02-06", "district": "信義區", "case_name": NAME_302,
         "land": CELL_302, "parcels": ["302"]}]}], "published_date": "2026-01-01"}
    js = tmp_path / "projects.data.js"
    js.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    (project,), _ = cli._load_projects_from_js(str(js))
    assert [m.parcels for m in project.members] == [["302"]]
