"""A permit is found under the other way of writing its section (openspec change permit-section-names, board step 8u).

犁和段三小段302 and 崇仁新村711-3 showed a use-permit day and no number. Their permits stand in the files of the building
authority, under 犂和段 and under 青年段一小段. The permit records and the 案名 below are the real texts.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from urtpe import links as L
from urtpe.models import CleanRecord, Project
from urtpe.permit_sources import build_permit_index, held_facts, parse_permit_xml

LI = ("112使字第0183號", "1121220", "108建字第0103號", "1090102",
      ["臺北市信義區犂和段三小段0302-0000號", "臺北市信義區犂和段三小段0303-0000號"])
CHONGREN = ("097使字第0005號", "0970103", "094建字第0162號", "0940510",
            ["臺北市萬華區青年段一小段0711-0000號", "臺北市萬華區青年段一小段0711-0003號",
             "臺北市萬華區青年段一小段0018-0000號", "臺北市萬華區青年段一小段0018-0039號"])
LI_NAME = "擬訂臺北市信義區犁和段三小段302地號等2筆土地都市更新事業計畫及權利變換計畫案"
CHONGREN_NAME = "擬訂臺北市萬華區崇仁新村土地都市更新事業計畫及權利變換計畫案"
LONG = "崇仁新村青年段一小段"


def _records(*permits):
    rows = "".join(
        f"<Data><執照號碼>{no}</執照號碼><發照日期>{day}</發照日期><原核發執照>{licence}</原核發執照><開工日期>{start}</開工日期>"
        f"<地段地號>{''.join(f'<地段號>{lot}</地段號>' for lot in lots)}</地段地號></Data>"
        for no, day, licence, start, lots in permits)
    return parse_permit_xml(ET.fromstring(f"<Datas>{rows}</Datas>"))


def _project(pid, district, section, parcels, name, approval):
    row = CleanRecord(recno=1, date=approval, iso_date=approval, ymd=tuple(int(x) for x in approval.split("-")), district=district,
                      district_land=district, name=name, name_raw="", land="", section=section, section_land="", first_parcel=parcels[0],
                      parcels=list(parcels), aliases={}, land_count=len(parcels), orig_count=None, named_anchor="", area_section="",
                      stage="擬訂", stage_index=0, track="事業計畫", implementer="", planner="", auto_fixes=[], review_flags=[])
    return Project(project_id=pid, anchor_recno=1, members=[row])


def _emit(projects, permits, dates=None):
    """The permit number that the emission step gives each project; None for no permit."""
    found = {p.project_id: L.DiscoveryResult(
        project_id=p.project_id, status="resolved", land_core=p.project_id, city_case_ids=["case " + p.project_id],
        taipei_milestones=(dates or {}).get(p.project_id, {}), case_milestones={"case " + p.project_id: (dates or {}).get(p.project_id, {})},
        national_milestones={}) for p in projects}
    L.attach_links_to_projects(projects, found, permit_index_getter=lambda: build_permit_index(_records(*permits)))
    return {p.project_id: (p.links.get("permit") or {}).get("permit_no") for p in projects}


def _li(section="犁和段三小段", district="信義區"):
    return _project("302", district, section, ["302"], LI_NAME, "2017-08-01")


def _chongren(section=LONG, name=CHONGREN_NAME, parcels=("711-3",)):
    return _project("711-3", "萬華區", section, parcels, name, "2004-10-01")


# --- the other letter -------------------------------------------------------

def test_the_files_write_the_other_letter():
    assert _emit([_li()], [LI]) == {"302": "112使字第0183號"}


@pytest.mark.parametrize("gazette, file", [("犂", "犁"), ("犂", "犂"), ("犁", "犁")])
def test_either_source_may_write_either_letter(gazette, file):
    permit = (*LI[:4], [lot.replace("犂", file) for lot in LI[4]])
    assert _emit([_li(gazette + "和段三小段")], [permit]) == {"302": "112使字第0183號"}


def test_the_same_letter_in_another_district_is_another_place():
    assert _emit([_li(district="大安區")], [LI]) == {"302": None}


# --- the leading place name -------------------------------------------------

def test_the_gazette_prints_a_place_name_before_the_section():
    assert _emit([_chongren()], [CHONGREN]) == {"711-3": "097使字第0005號"}


def test_a_section_that_the_files_know_is_not_shortened():
    known = ("100使字第0001號", "1000101", "098建字第0001號", "0980101", [f"臺北市萬華區{LONG}0005-0000號"])
    assert _emit([_chongren()], [CHONGREN, known]) == {"711-3": None}


def test_the_files_know_it_and_it_holds_the_parcel():
    known = ("100使字第0001號", "1000101", "098建字第0001號", "0980101", [f"臺北市萬華區{LONG}0711-0003號"])
    assert _emit([_chongren()], [CHONGREN, known]) == {"711-3": "100使字第0001號"}


def test_a_case_name_without_the_place_gives_no_shorter_name():
    name = "擬訂臺北市萬華區711-3地號等2筆土地都市更新事業計畫案"
    assert _emit([_chongren(name=name)], [CHONGREN]) == {"711-3": None}


@pytest.mark.parametrize("lot", ["臺北市萬華區青年段二小段0711-0003號", "臺北市中正區青年段一小段0711-0003號",
                                 "臺北市萬華區青年段一小段0711-0004號"], ids=["small-section", "district", "parcel"])
def test_district_small_section_and_parcel_still_agree(lot):
    assert _emit([_chongren()], [(*CHONGREN[:4], [lot])]) == {"711-3": None}


def test_the_neighbour_is_compared_with_the_holder_of_the_longer_name():
    """The licence (094, that is 2005) is later than the neighbour's own building, which holds one of the four parcels."""
    neighbour = _project("18", "萬華區", "青年段一小段", ["18", "19"], "擬訂臺北市萬華區青年段一小段18地號等2筆土地都市更新事業計畫案", "2001-01-01")
    built = {"18": {"建照核發日期": "2002/03/01", "開工日期": "2002/06/01"}}
    assert _emit([neighbour], [CHONGREN], built) == {"18": "097使字第0005號"}       # nobody else holds it
    holder = _chongren(parcels=("711-3", "711", "18-39"))
    assert _emit([neighbour, holder], [CHONGREN], built) == {"18": None, "711-3": "097使字第0005號"}


# --- the renewal of the files -----------------------------------------------

def test_a_permit_whose_section_changes_its_letter_is_not_lost():
    other = (*LI[:4], [lot.replace("犂", "犁") for lot in LI[4]])
    assert held_facts(_records(LI)) == held_facts(_records(other))
