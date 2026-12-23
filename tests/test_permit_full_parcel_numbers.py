"""permit-full-parcel-numbers: a permit witnesses a project only through a parcel that both name.

The permit files write every parcel as `0233-0000`. The matcher dropped the 子號, so 雙連208, which holds
233-2 and 233-20, took the permit of the building on 233. Eleven projects of 681 held a neighbour's permit
or stood undecided between their own and a neighbour's.
"""

import xml.etree.ElementTree as ET

import pytest

import urtpe.links as L
from urtpe.models import CleanRecord, Project
from urtpe.permit_sources import build_permit_index, match_project_permits, parse_permit_xml


def _index(*permits):
    """Permits as the building authority writes them: (number, date, licence, start, section, [parcels])."""
    rows = "".join(
        f"<Data><執照號碼>{no}</執照號碼><發照日期>{date}</發照日期><原核發執照>{lic}</原核發執照><開工日期>{start}</開工日期>"
        f"<地段地號>{''.join(f'<地段號>{sec}{p}號</地段號>' for p in parcels)}</地段地號></Data>"
        for no, date, lic, start, sec, parcels in permits)
    return build_permit_index(parse_permit_xml(ET.fromstring(f"<Datas>{rows}</Datas>")))


SHUANGLIAN = ("110使字第0179號", "1101227", "107建字第0113號", "1071225", "臺北市大同區雙連段二小段", ["0233-0000"])
OWN_384 = ("101使字第0022號", "1010119", "098建字第0309號", "0981020", "臺北市南港區南港段一小段", ["0384-0000"])
NEXT_384 = ("102使字第0130號", "1020521", "099建字第0239號", "0990906", "臺北市南港區南港段一小段",
            ["0525-0003", "0526-0002", "0527-0000", "0526-0004"])
PARCELS_384 = ["384", "384-1", "407", "407-1", "523", "523-1", "523-2", "524", "524-1", "525", "526"]


def _numbers(index, district, section, parcels):
    return [p.permit_no for p in match_project_permits(index, [(district, section, x) for x in parcels])]


@pytest.mark.parametrize("parcels, found", [
    (["233-2", "233-20"], []),                       # 雙連208: another 子號 is another parcel
    (["233"], ["110使字第0179號"]),                  # 0233-0000 is the 母號 itself
])
def test_another_sub_number_is_another_parcel(parcels, found):
    assert _numbers(_index(SHUANGLIAN), "大同區", "雙連段二小段", parcels) == found


def test_a_full_width_sub_number_is_kept():
    index = _index((*SHUANGLIAN[:5], ["０２３３－００２０"]))
    assert _numbers(index, "大同區", "雙連段二小段", ["233-20"]) == ["110使字第0179號"]
    assert _numbers(index, "大同區", "雙連段二小段", ["233"]) == []


def test_the_own_permit_wins_over_a_neighbour_with_more_shared_mother_numbers():
    assert _numbers(_index(OWN_384, NEXT_384), "南港區", "南港段一小段", PARCELS_384) == ["101使字第0022號"]


# --- the emission step ------------------------------------------------------

def _emit(index, district, section, parcels, date):
    row = CleanRecord(recno=1, date=date, iso_date=date, ymd=tuple(int(x) for x in date.split("-")), district=district,
                      district_land=district, name=f"擬訂臺北市{district}{section}{parcels[0]}地號等{len(parcels)}筆土地都市更新事業計畫案",
                      name_raw="", land="", section=section, section_land="", first_parcel=parcels[0],
                      parcels=list(parcels), aliases={}, land_count=len(parcels), orig_count=None, named_anchor="",
                      area_section="", stage="擬訂", stage_index=0, track="事業計畫", implementer="", planner="",
                      auto_fixes=[], review_flags=[])
    p = Project(project_id="p", anchor_recno=1, members=[row])
    disc = L.DiscoveryResult(project_id="p", status="resolved", land_core="", city_case_ids=["10000001"],
                             taipei_milestones={}, case_milestones={}, national_milestones={})
    L.attach_links_to_projects([p], {"p": disc}, permit_index_getter=lambda: index)
    return p.links.get("permit")


def test_the_project_page_does_not_name_a_neighbours_permit():
    assert _emit(_index(SHUANGLIAN), "大同區", "雙連段二小段", ["208", "233-2", "233-20"], "2015-05-28") is None


def test_the_project_page_names_the_permit_of_a_sub_numbered_parcel():
    index = _index((*SHUANGLIAN[:5], ["0233-0002"]))
    got = _emit(index, "大同區", "雙連段二小段", ["208", "233-2"], "2015-05-28")
    assert got["permit_no"] == "110使字第0179號"
