"""A use permit of a later building belongs to the project that holds more of its parcels (openspec
change permit-of-another-project, optimization board step 8m).

福和165 gave land to its neighbour 福和10-1 and kept the parcels of its old approvals, so 8 of the 26
parcels of the neighbour's permit counted for it. No other permit lies on its land, and its page
showed the neighbour's. The dates are those of the projects named; the parcels are shortened.
"""

from __future__ import annotations

import pytest

from urtpe import links as L
from urtpe.models import CleanRecord, Project
from urtpe.permit_sources import PermitRecord, build_permit_index

SECTION = "福和段一小段"
NEIGHBOURS = PermitRecord("110使字第0068號", "2021-05-20", "106建字第0107號",
                          [("中正區", SECTION, str(n)) for n in range(1, 7)], True, "")


def _permit(no, date, licence, parcels):
    return PermitRecord(no, date, licence, [("中正區", SECTION, str(n)) for n in parcels], True, "")


def _project(pid, approval, parcels, flags=()):
    held = [str(n) for n in parcels]
    row = CleanRecord(recno=1, date=approval, iso_date=approval, ymd=tuple(int(x) for x in approval.split("-")),
                      district="中正區", district_land="中正區",
                      name=f"擬訂臺北市中正區{SECTION}{held[0]}地號等{len(held)}筆土地都市更新事業計畫案",
                      name_raw="", land="", section=SECTION, section_land="", first_parcel=held[0], parcels=held,
                      aliases={}, land_count=len(held), orig_count=None, named_anchor="", area_section="",
                      stage="擬訂", stage_index=0, track="事業計畫", implementer="", planner="", auto_fixes=[],
                      review_flags=list(flags))
    return Project(project_id=pid, anchor_recno=1, members=[row])


def _found(pid, licence="", start="", used="", national=""):
    dates = {k: v for k, v in (("建照核發日期", licence), ("開工日期", start), ("使照核發日期", used)) if v}
    return L.DiscoveryResult(project_id=pid, status="resolved", land_core=pid, city_case_ids=[f"case of {pid}"],
                             taipei_milestones=dates, case_milestones={f"case of {pid}": dates},
                             national_milestones={"使用核發日期": national} if national else {})


def _permits(projects, found, permits=(NEIGHBOURS,)):
    """The permit number that the emission step gives each project; None for no permit."""
    L.attach_links_to_projects(projects, {d.project_id: d for d in found},
                               permit_index_getter=lambda: build_permit_index(list(permits)))
    return {p.project_id: (p.links.get("permit") or {}).get("permit_no") for p in projects}


def _pair(own=(5, 6, 7), other=range(1, 7), **flags):
    """165 holds some parcels of the permit from an old approval; 10-1 holds all of them."""
    return [_project("165", "2007-10-01", own, **flags), _project("10-1", "2013-07-16", other)]


NEIGHBOUR_FOUND = _found("10-1", "2017/06/19", "2017/09/30")


@pytest.mark.parametrize("turned", [False, True], ids=["165-first", "10-1-first"])
def test_the_permit_goes_to_the_neighbour_that_got_the_land(turned):
    projects = _pair()[::-1] if turned else _pair()
    got = _permits(projects, [_found("165", "2012/02/06", "2012/10/22"), NEIGHBOUR_FOUND])
    assert got == {"165": None, "10-1": "110使字第0068號"}
    assert all("permit" not in p.links for p in projects if p.project_id == "165")


def test_a_unit_that_a_gazette_splits_keeps_its_permit_in_both_halves():
    """萬隆519 with 萬隆623, 2026-12-16 to 2026-12-27: one building, two projects, 22 and 20 parcels."""
    own = _permit("112使字第0056號", "2023-04-20", "107建字第0132號", range(1, 24))
    projects = [_project("519", "2017-08-01", range(1, 23)), _project("623", "2013-02-07", range(4, 24))]
    city = ("2018/07/16", "2019/01/07")
    got = _permits(projects, [_found("519", *city), _found("623", *city)], [own])
    assert got == {"519": "112使字第0056號", "623": "112使字第0056號"}


@pytest.mark.parametrize("dates, licence", [
    pytest.param(("2024/03/01", "2022/08/26"), "112建字第0059號", id="the-city-changed-the-licence-later"),
    pytest.param(("2022/08/26", "2024/03/01"), "112建字第0059號", id="the-start-is-the-later-date"),
    pytest.param(("", ""), "106建字第0107號", id="no-date-of-the-city"),
    pytest.param(("2012/02/06", "2012/10/22"), "建字第0107號", id="no-licence-year"),
    pytest.param(("2017/02/06", ""), "106建字第0107號", id="a-licence-of-the-same-year"),
])
def test_the_permit_stays_when_the_licence_is_not_of_a_later_year(dates, licence):
    permit = _permit("114使字第0001號", "2025-05-20", licence, range(1, 7))
    assert _permits(_pair(), [_found("165", *dates), NEIGHBOUR_FOUND], [permit])["165"] == "114使字第0001號"


@pytest.mark.parametrize("own, kept", [
    pytest.param(range(1, 7), True, id="the-same-number"),
    pytest.param(range(1, 6), False, id="one-parcel-fewer"),
])
def test_more_is_strictly_more(own, kept):
    got = _permits(_pair(own=own), [_found("165", "2012/02/06"), NEIGHBOUR_FOUND])
    assert got == {"165": "110使字第0068號" if kept else None, "10-1": "110使字第0068號"}


def test_a_neighbour_that_discovery_did_not_reach_still_holds_its_parcels():
    got = _permits(_pair(), [_found("165", "2012/02/06", "2012/10/22")])
    assert got == {"165": None, "10-1": None}


def test_the_city_dates_of_the_neighbour_take_no_part():
    """A refresh of one project must not change the permit of a project that nobody asked about."""
    late = _found("10-1", "2019/06/19", "2019/09/30")       # its own test refuses the licence of 2017
    got = _permits(_pair(), [_found("165", "2012/02/06", "2012/10/22"), late])
    assert got == {"165": None, "10-1": None}


def test_a_neighbour_approved_after_the_permit_does_not_hold_it():
    """A unit that was approved after the building was finished has its parcels, and not its permit."""
    projects = [_project("165", "2007-10-01", (5, 6, 7)), _project("new", "2024-01-10", range(1, 7))]
    got = _permits(projects, [_found("165", "2012/02/06", "2012/10/22"), _found("new")])
    assert got == {"165": "110使字第0068號", "new": None}


def test_the_neighbours_permit_does_not_hide_the_own_one():
    own = _permit("105使字第0010號", "2016-01-26", "101建字第0020號", (7,))
    got = _permits(_pair(), [_found("165", "2012/02/06", "2012/10/22"), NEIGHBOUR_FOUND], [NEIGHBOURS, own])
    assert got == {"165": "105使字第0010號", "10-1": "110使字第0068號"}


def test_a_flag_that_named_the_neighbours_permit_goes():
    stale = "使照兩源不一致(城市2016/01/26/國 105.01.28/執照110使字第0068號皆不符)"
    projects = _pair(flags=[stale, "別的旗標"])
    _permits(projects, [_found("165", "2012/02/06", "2012/10/22", "2016/01/26", "105.01.28"), NEIGHBOUR_FOUND])
    assert projects[0].members[0].review_flags.count(stale) == 0 and "別的旗標" in projects[0].members[0].review_flags
    assert [f for f in projects[0].members[0].review_flags if f.startswith("使照兩源不一致")] \
        == ["使照兩源不一致(城市2016/01/26/國 105.01.28/無執照佐證)"]
