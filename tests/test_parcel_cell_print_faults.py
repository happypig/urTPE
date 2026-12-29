"""Two print forms of the city that made a false parcel or took the last one away (openspec change
parcel-cell-print-faults, optimization board step 8r).

The cleanser took every blank out of a 地號 cell before it read the parcels, so `298 298-1` was the parcel
298298-1, and it knew only one closing phrase, so `383-3 號等26筆` dropped 383-3. The cells are the
city's own print, blanks included; most of them are shortened, and 編號 is the one of the 2026-12-17 gazette.
"""

from __future__ import annotations

import json

import pytest

from urtpe.cleanse import cleanse, own_section_parcels
from urtpe.links import own_parcels_of
from urtpe.models import RawRecord

MISSING_LIST = "缺少地號清單"
CELL_377 = "臺北市文山區興隆段二小段296 -1、297 -1、298 298-1、377、 377 -1地號等 5 筆土地"
CELL_140 = "臺北市中山區長安段四小段 140、161、162、163 164、165地號等6筆土地"
CELL_360 = ("臺北市文山區公訓段三小段360 、 361 、361 361-1、361 -3、411 地號等 5 筆土地及臺北市文山區萬芳段 三小段838 -1地號等 "
            "1筆土地")


def _clean(land, name="擬訂臺北市某某案", district="中山區"):
    return cleanse(RawRecord(1, "2013/7/25", district, name, land, "某建設", "某規劃"))


# --- a blank between two numbers --------------------------------------------

@pytest.mark.parametrize("cell, parcels", [
    pytest.param(CELL_377, ["296-1", "297-1", "298-1", "377", "377-1"], id="1365-the-start-printed-twice"),
    pytest.param("臺北市中山區長春段二小段127 -23 、127 127-24 、127 -25 、 127 -26 地號等4筆土地",
                 ["127-23", "127-24", "127-25", "127-26"], id="1171-between-parts-of-one-number"),
    # 708 is a parcel too, and the cell prints it by itself as well
    pytest.param("臺北市中山區吉林段四小段603 、708 、709 、707 -3、 707-4、708 708-1、 708 -2地號等7筆土地",
                 ["603", "708", "709", "707-3", "707-4", "708-1", "708-2"], id="1207-the-number-is-a-parcel-too"),
    pytest.param("臺北市中山區吉林段三小段 811 、812 、813 、814 814、 815 、816 地號等6筆土地",
                 ["811", "812", "813", "814", "815", "816"], id="1201-a-parcel-printed-twice"),
    pytest.param("臺北市松山區寶清段一小段344 344-11 、344 -12 、 345、346 、347 、348 348、 392 地號等7 筆土地",
                 ["344-11", "344-12", "345", "346", "347", "348", "392"], id="1277-both-in-one-cell"),
    pytest.param(CELL_140, ["140", "161", "162", "163", "164", "165"], id="75-a-lost-separator"),
])
def test_a_blank_between_two_numbers_makes_no_false_parcel(cell, parcels):
    assert _clean(cell).parcels == parcels


def test_a_lost_hyphen_makes_no_parcel_at_all():
    """The gazettes from September 2026 on print 680-11 here. This cell does not say so, and nothing is guessed."""
    cell = "臺北市大同區橋北段二小段636、680-5、680-10、680 11、680 12地號等79筆土地"
    assert _clean(cell, district="大同區").parcels == ["636", "680-5", "680-10"]


# --- the closing phrase -----------------------------------------------------

@pytest.mark.parametrize("cell, parcels", [
    pytest.param("臺北市中山區長安段二小段 356、380、381、382及383-3 號等26筆土地", ["356", "380", "381", "382", "383-3"],
                 id="839-no-地"),
    pytest.param("臺北市南港區玉成段一小段374、375號等 2 筆土地", ["374", "375"], id="4-no-地-two-parcels"),
    pytest.param("臺北市萬華區萬華段二小段 894、912 、913、914、915、916 地號等22土地",
                 ["894", "912", "913", "914", "915", "916"], id="29-no-筆"),
    pytest.param("臺北市北投區振興段三小段 707、766、767、768 地號等共 57筆土地", ["707", "766", "767", "768"], id="450-共"),
    pytest.param("臺北市中山區吉林段四小段603 、 708 -2、709 -1、713 -1等 40筆土地", ["603", "708-2", "709-1", "713-1"],
                 id="1207-no-地號"),
    pytest.param("臺北市內湖區文德段一小段 3、87 -1、 88、89 地號等 地號等 24 筆土地", ["3", "87-1", "88", "89"],
                 id="1310-printed-twice"),
    # until the gazette of 2026-11-25; the later ones print the whole phrase
    pytest.param("臺北市大同區雙連段二小段203-1、299、300、300-1地", ["203-1", "299", "300", "300-1"], id="930-cut"),
])
def test_the_closing_phrase_takes_no_parcel_away(cell, parcels):
    assert _clean(cell).parcels == parcels


def test_a_cell_with_one_parcel_is_no_missing_list():
    r = _clean("臺北市中山區中山段二小段 202 等 1 筆土地",
               "擬訂臺北市中山區中山段二小段202地號等1筆(原12筆)土地都市更新事業計畫案")
    assert (r.parcels, r.first_parcel, r.land_count) == (["202"], "202", 1)
    assert not any(MISSING_LIST in f for f in r.review_flags)


# --- the readers of the list ------------------------------------------------

def test_the_later_steps_read_the_right_parcels():
    """The search, the unit rule, the permit match and the pending lane take the parcels from here."""
    assert {"163", "164"} <= set(own_parcels_of(_clean(CELL_140)))


def _load(tmp_path, land, parcels):
    from urtpe import cli

    doc = {"projects": [{"project_id": "p", "anchor_recno": 1, "nodes": [
        {"recno": 1, "date": "2013-02-26", "district": "文山區", "case_name": "擬訂臺北市某某案", "land": land,
         "parcels": parcels}]}], "published_date": "2026-01-01"}
    js = tmp_path / "projects.data.js"
    js.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    (project,), _ = cli._load_projects_from_js(str(js))
    return project.members[0].parcels


def test_a_rebuild_corrects_a_cell_with_two_sections(tmp_path):
    """公訓360. So the merge of this change and its ingest belong in one sitting: a rebuild between them
    changes this list, and the publisher of the weekly sweep refuses such a night."""
    assert _load(tmp_path, CELL_360, ["360", "361", "361361-1", "361-3", "411"]) == ["360", "361", "361-1", "361-3", "411"]


# --- guards: true before the change too -------------------------------------

def test_a_blank_beside_a_hyphen_separates_nothing():
    cell = "臺北市萬華區雙園段二小段573-4、573-5、 573 -6、573 -7、574、574- 1、 575 - 1地號等77筆土地"
    assert _clean(cell, district="萬華區").parcels == ["573-4", "573-5", "573-6", "573-7", "574", "574-1", "575-1"]


@pytest.mark.parametrize("cell, count", [
    pytest.param(CELL_140, 6, id="a-lost-separator"),
    pytest.param("臺北市中山區中山段一小段 614、615 地號等 2 筆土地", 2, id="blanks-in-the-phrase"),
])
def test_the_count_of_the_record_does_not_change(cell, count):
    assert _clean(cell).land_count == count


@pytest.mark.parametrize("cell", [
    "臺北市中山區中山段一小段614、615地號等2筆土地",
    "臺北市中山區中山段一小段 614、615 地號 2 筆土地",
    "臺北市中山區中山段一小段614、615地號土地",
    "臺北市中山區中山段一小段614(部分)、615(部分)地號等2筆土地",
])
def test_the_usual_closing_phrase_reads_as_before(cell):
    assert _clean(cell).parcels == ["614", "615"]


def test_a_rebuild_keeps_the_list_of_one_section_as_emitted(tmp_path):
    assert own_section_parcels(CELL_377) is None
    assert _load(tmp_path, CELL_377, ["296-1", "297-1", "298298-1"]) == ["296-1", "297-1", "298298-1"]
