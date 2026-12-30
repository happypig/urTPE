"""A record's parcel list holds the parcels of its own section (openspec change
parcels-of-own-section, optimization board step 5i).

The city prints some units with land in two sections. The cleanser kept one section name and put
every parcel under it, so 中正段一小段 446-1 (approved in 2024) held 21 of 中正段三小段, and the permit
096使字第0025號 of 2007, of a building on 中正段一小段 21, was attached to it. The cells are the
city's own, some of them shortened.
"""

from __future__ import annotations

import json

import pytest

from urtpe.cleanse import cleanse
from urtpe.links import own_parcels_of, unit_accepts_case_name
from urtpe.models import RawRecord
from urtpe.permit_sources import PermitRecord, build_permit_index, match_project_permits

NAME_446 = "擬訂臺北市中正區中正段一小段446-1地號1筆土地及中正段三小段21地號等39筆土地都市更新事業計畫案"
CELL_446 = ("臺北市中正區中正段一小段 446-1地號、臺北市中正區中正段三小段 21、21-1、22-1、25 、82、"
            "82-9 地號等40筆土地")


def _clean(land, name="擬訂臺北市某某案", district="中正區"):
    return cleanse(RawRecord(1, "113/2/6", district, name, land, "某建設", "某規劃"))


# --- the list ---------------------------------------------------------------

@pytest.mark.parametrize("cell, parcels", [
    pytest.param(CELL_446, ["446-1"], id="284-comma-and-repeated-district"),
    pytest.param("臺北市內湖區康寧段三小段 430-48、549-5、550-2 及康寧段四小段 11、15、37 地號等66 筆土地",
                 ["430-48", "549-5", "550-2"], id="872-the-parcel-at-the-joint"),
    pytest.param("臺北市內湖區康寧段二小段184-1、261、262地號及碧湖段一小段297-6、298、299地號等29筆土地",
                 ["184-1", "261", "262"], id="824-closing-phrase-at-the-joint"),
    pytest.param("臺北市南港區玉成段三小段 545、545-3、546-1、564，南港區南港段四小段 474-1、545(部分)、546-1、547 "
                 "地號共20筆土地", ["545", "545-3", "546-1", "564"], id="745-the-same-number-in-both"),
    pytest.param("臺北市萬華區崇仁新村青年段一小段711-3、青年段二小段18地號等2筆土地", ["711-3"],
                 id="1438-named-anchor"),
    pytest.param("臺北市中正區中正段一小段 44、44-1、45-1地號等5筆及臨沂段二小段 224-1、227地號等 18 筆土地",
                 ["44", "44-1", "45-1"], id="964-a-count-for-each-section"),
    pytest.param("臺北市中正區中正段一小段44地號1筆土地(原核定地號為44、44-1地號等5筆土地)及臨沂段二小段227、"
                 "227-1地號等3筆土地(原核定地號為224-1地號等 18 筆土地)等 4 筆土地", ["44"], id="500-former-lists"),
    pytest.param("臺北市大安區懷生段二小段16、17-1、17-5(B區段)、44、45、45-2(A區段)地號等6筆土地",
                 ["16", "17-1", "17-5", "44", "45", "45-2"], id="a-district-part-is-no-section"),
    pytest.param("臺北市中正區中正段一小段1、2、臺北市中正區中正段一小段3、4地號等4筆土地及臨沂段二小段9地號等1筆土地",
                 ["1", "2", "3", "4"], id="the-same-section-named-twice"),
])
def test_the_list_holds_the_parcels_of_the_first_section(cell, parcels):
    assert _clean(cell).parcels == parcels


def test_the_parcel_count_does_not_change():
    """The count is the cell's statement about the unit, not the length of the list."""
    assert _clean("臺北市內湖區康寧段三小段 430-48、550-2 及康寧段四小段 11、37 地號等66 筆土地").land_count == 66


def test_a_two_section_cell_is_not_a_typing_error_of_one_parcel():
    """The repair of 編號 759 reads "one parcel in the list, another in the 案名". A two-section
    cell can hold one parcel now, and it must not be rewritten."""
    r = _clean(CELL_446.replace("446-1", "446-2"), NAME_446)
    assert r.parcels == ["446-2"]
    assert not any("地號欄單筆地號與案名矛盾" in f for f in [*r.auto_fixes, *r.review_flags])


def test_the_agreeing_two_section_row_gets_no_flag():
    r = _clean(CELL_446, NAME_446)
    assert (r.first_parcel, r.land_count, r.parcels) == ("446-1", 1, ["446-1"])
    assert not any("地號欄單筆" in f for f in [*r.auto_fixes, *r.review_flags])


# --- the readers of the list ------------------------------------------------

def test_a_permit_of_the_same_number_in_the_first_section_does_not_match():
    permit = PermitRecord("096使字第0025號", "2007-01-17", "093建字第0001號",
                          [("中正區", "中正段一小段", "21")], True)
    r = _clean(CELL_446, NAME_446)
    keys = [(r.district, r.section, p.partition("-")[0]) for p in r.parcels]
    assert match_project_permits(build_permit_index([permit]), keys) == []


def test_the_unit_rule_refuses_a_neighbour_with_a_second_section_number():
    r = _clean(CELL_446, NAME_446)
    neighbour = "擬訂臺北市中正區中正段一小段21地號等40筆土地都市更新事業計畫案"
    assert not unit_accepts_case_name("中正區中正段一小段446-1地號等1筆", neighbour, own_parcels_of(r), (40, 1))


# --- the rebuild from a payload ---------------------------------------------

def _load(tmp_path, *nodes):
    from urtpe import cli

    doc = {"projects": [{"project_id": "p", "anchor_recno": 1, "nodes": [
        {"recno": i, "date": "2024-02-06", "district": "中正區", "case_name": NAME_446, **n}
        for i, n in enumerate(nodes, 1)]}], "published_date": "2026-01-01"}
    js = tmp_path / "projects.data.js"
    js.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    (project,), _ = cli._load_projects_from_js(str(js))
    return [m.parcels for m in project.members]


def test_a_rebuild_corrects_a_two_section_list(tmp_path):
    assert _load(tmp_path, {"land": CELL_446, "parcels": ["446-1", "21-1", "22-1", "25", "82"]}) == [["446-1"]]


def test_a_rebuild_keeps_every_other_list_as_emitted(tmp_path):
    """犁和302 was emitted with 302 from its 案名. The cell gives 302 and 303 since `parcels-joined-with-ji`, but
    only an ingest brings them. An absent list stays absent."""
    assert _load(tmp_path,
                 {"land": "臺北市信義區犁和段三小段302及303地號等2筆土地", "parcels": ["302"]},
                 {"land": "臺北市中正區中正段一小段 1、2 地號等2筆土地"}) == [["302"], []]
