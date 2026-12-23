"""A use permit of a building that stood there before the renewal is not the project's (openspec
change permit-after-approval, optimization board step 5n).

The match compared parcels only, so the building that was demolished won while the new one had no
permit yet: 47 of 382 projects showed a permit older than their first approval, and the dashboard
counted 康寧430-48 (permit of 2005, approved in 2018, under construction) as completed. The dates
are those of the projects named; the overlaps are shortened.
"""

from __future__ import annotations

import pytest

from urtpe import links as L
from urtpe.models import CleanRecord, Project
from urtpe.permit_sources import PermitRecord, build_permit_index, match_project_permits

A, B, C = (("大安區", "辛亥段三小段", n) for n in ("518", "519", "520"))


def _permit(no, date, licence="", start="", parcels=(A,)):
    return PermitRecord(no, date, licence, list(parcels), True, start)


def _match(permits, first="", since="", parcels=(A, B, C)):
    found = match_project_permits(build_permit_index(permits), list(parcels),
                                  first_approval=first, building_since=since)
    return [p.permit_no for p in found]


@pytest.mark.parametrize("permit, first, since, own", [
    pytest.param(("094使字第0205號", "2005-07-15", "092建字第0100號"), "2018-11-06", "2022-01-26", False,
                 id="康寧430-48-the-demolished-building"),
    pytest.param(("114使字第0069號", "2025-05-16", "108建字第0200號"), "2024-12-30", "", False,
                 id="永昌46-4-finished-after-the-approval-but-licensed-before"),
    pytest.param(("114使字第0138號", "2025-09-01", "109建字第0100號"), "2015-01-15", "2022-09-08", False,
                 id="辛亥524-a-licence-older-than-the-project's-own"),
    pytest.param(("115使字第7798號", "2026-09-02", "111建字第0059號"), "2019-01-31", "2022-08-26", True,
                 id="木柵623-the-licence-that-the-city-changed-later"),
    pytest.param(("108使字第0085號", "2019-05-08", "105建字第0056號", "2012-05-11"), "2015-12-08", "2016-03-21", True,
                 id="華興286-an-old-construction-date-in-the-record"),
    pytest.param(("100使字第0247號", "2011-08-24", "98建字第0010號"), "2008-12-31", "2009-02-16", True,
                 id="a-licence-year-of-two-digits"),
    pytest.param(("100使字第0247號", "2011-08-24", "建字第0010號"), "2008-12-31", "2009-02-16", True,
                 id="no-licence-year-the-date-decides"),
])
def test_the_permit_is_of_a_building_licensed_after_the_approval(permit, first, since, own):
    assert _match([_permit(*permit)], first, since) == ([permit[0]] if own else [])


def test_an_old_building_does_not_hide_the_own_permit():
    """辛亥518: the building of 2006 lies on more of the parcels than the project's own of 2017."""
    old = _permit("095使字第0109號", "2006-04-18", "093建字第0001號", parcels=(A, B))
    new = _permit("106使字第0160號", "2017-09-26", "103建字第0100號")
    assert _match([old, new], "2013-12-27", "2014-06-06") == ["106使字第0160號"]


def test_without_limits_the_overlap_alone_decides():
    old = _permit("095使字第0109號", "2006-04-18", "093建字第0001號", parcels=(A, B))
    assert _match([old, _permit("106使字第0160號", "2017-09-26", "103建字第0100號")]) == ["095使字第0109號"]


# --- the emission step ------------------------------------------------------

def _attach(permits, milestones, stored_flags=(), national=None):
    rows = [CleanRecord(recno=r, date=d, iso_date=d, ymd=tuple(int(x) for x in d.split("-")), district="大安區",
                        district_land="大安區", name="擬訂臺北市大安區辛亥段三小段518地號等3筆土地都市更新事業計畫案",
                        name_raw="", land="", section="辛亥段三小段", section_land="", first_parcel="518",
                        parcels=["518", "519", "520"], aliases={}, land_count=3, orig_count=None, named_anchor="",
                        area_section="", stage="擬訂", stage_index=0, track="事業計畫", implementer="", planner="",
                        auto_fixes=[], review_flags=list(stored_flags)) for r, d in ((1, "2017-09-21"), (2, "2013-12-27"))]
    p = Project(project_id="辛亥518", anchor_recno=1, members=rows)
    disc = L.DiscoveryResult(project_id=p.project_id, status="resolved", land_core="大安區辛亥段三小段518地號等3筆",
                             city_case_ids=["10000001"], taipei_milestones=milestones,
                             case_milestones={"10000001": milestones}, national_milestones=national or {})
    L.attach_links_to_projects([p], {p.project_id: disc}, permit_index_getter=lambda: build_permit_index(permits))
    return p


OLD = _permit("095使字第0109號", "2006-04-18", "093建字第0001號", parcels=(A, B))


def test_the_emission_uses_the_earliest_approval_and_the_earlier_city_date():
    own = _permit("106使字第0160號", "2017-09-01", "103建字第0100號")
    p = _attach([OLD, own], {"建照核發日期": "2016/06/06", "開工日期": "2014/11/21"})
    assert p.links["permit"]["permit_no"] == "106使字第0160號"


def test_a_project_whose_only_match_is_old_carries_no_permit():
    p = _attach([OLD], {"建照核發日期": "2014/06/06", "開工日期": "2014/11/21"})
    assert "permit" not in p.links


def test_a_disagreement_flag_that_named_the_old_permit_goes():
    """The flag rides the payload through --from-js, so a new text would stand beside the old one."""
    stale = "使照兩源不一致(城市2017/09/26/國 106.09.20/執照095使字第0109號皆不符)"
    p = _attach([OLD], {"開工日期": "2014/11/21", "使照核發日期": "2017/09/26"}, [stale, "別的旗標"],
                {"使用核發日期": "106.09.20"})
    flags = p.members[0].review_flags
    assert stale not in flags and "別的旗標" in flags
    assert [f for f in flags if f.startswith("使照兩源不一致")] == ["使照兩源不一致(城市2017/09/26/國 106.09.20/無執照佐證)"]
