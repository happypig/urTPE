# -*- coding: utf-8 -*-
"""several-use-permits (board step 8z, part 2): a project whose building licences have several use
permits shows each of them, not one or none. 懷生931 showed 104使字第8588號 of 2015-05-22 beside a city
使照核發日期 of 2016/05/17: that permit is of another building of the site, and the permit with the
city's day (105使字第0086號) showed nowhere. 奇岩13, 南港566 and 萬隆463 showed no number at all.

The lead rules (design D4): the city's 使照 day, then its 開工 day, then the parcel witness; else no
lead and the records alone show. The flag reads every own permit (D5), so a lead named by the city's
own day can never hide a disagreement."""
from __future__ import annotations

from unittest.mock import ANY

from urtpe import links as L
from urtpe.building_licences import NEW_BUILDING, LicenceRecord, build_licence_index
from urtpe.permit_sources import PermitRecord, build_permit_index
from tests.test_permit_of_another_project import SECTION, _found, _project
from tests.test_permit_through_licence import _parcels

FLAG = "使照兩源不一致"


def _licence(no, parcels, date="2012-02-06"):
    return LicenceRecord(no, date, NEW_BUILDING, _parcels(*parcels))


def _permit(no, licence, parcels=(923,), date="2016-03-22", start=""):
    return PermitRecord(no, date, licence, _parcels(*parcels), True, start)


def _emit(projects, found, permits, licences):
    L.attach_links_to_projects(projects, {d.project_id: d for d in found},
                               permit_index_getter=lambda: build_permit_index(permits),
                               licence_index=build_licence_index(licences))
    return projects


def _unit(permits, licences, national="", city="2016/03/22", start="", flags=()):
    project = _project("705", "2007-12-31", (705, 706, 707), flags=flags)
    _emit([project], [_found("705", used=city, national=national, start=start)], permits, licences)
    return project


def _records(project):
    return project.links["permit"]["permits"]


def _flags(project):
    return [f for f in project.members[0].review_flags if f.startswith(FLAG)]


def _two_buildings():
    """敦化363-1: two licences, two permits, the city's day is the first one's."""
    return [_permit("114使字第0058號", "111建字第0042號", parcels=(705,), date="2025-04-29"),
            _permit("114使字第0062號", "111建字第0055號", parcels=(706,), date="2025-05-06")], \
        [_licence("111建字第0042號", (705,)), _licence("111建字第0055號", (706,))]


def test_two_own_permits_show_each_and_the_city_day_leads():
    permits, licences = _two_buildings()
    project = _unit(permits, licences, city="2025/04/29")
    assert project.links["permit"] == {
        "permit_no": "114使字第0058號", "date": "2025-04-29",
        "permits": [{"no": "114使字第0058號", "date": "2025-04-29", "by": "licence", "licence": ANY},
                    {"no": "114使字第0062號", "date": "2025-05-06", "by": "licence", "licence": ANY}]}


def test_the_permit_of_another_building_no_longer_stands_alone():
    """懷生931: the parcel match found 104使字第8588號 alone, the licences name three, and the city's
    day is 105使字第0086號's."""
    other = _permit("104使字第8588號", "099建字第0288號", parcels=(707,), date="2015-05-22")
    same = _permit("105使字第0011號", "099建字第0288號", parcels=(923,), date="2016-01-11")
    own = _permit("105使字第0086號", "099建字第0310號", parcels=(925,), date="2016-05-17")
    licences = [_licence("099建字第0288號", (707, 923), date="2010-08-30"),
               _licence("099建字第0310號", (705,), date="2010-09-27")]
    project = _unit([other, same, own], licences, city="2016/05/17", national="105.01.11")
    assert project.links["permit"]["permit_no"] == "105使字第0086號"
    assert [r["no"] for r in _records(project)] == \
        ["104使字第8588號", "105使字第0011號", "105使字第0086號"]


def test_without_a_city_day_the_kaigong_day_names_the_lead():
    """大龍265: the only own permit that starts on the city's 開工 day leads."""
    a = _permit("115使字第0213號", "110建字第0388號", parcels=(705,), date="2026-11-20", start="2022-04-27")
    b = _permit("115使字第0063號", "111建字第0008號", parcels=(707,), date="2026-04-24", start="2022-06-14")
    project = _unit([a, b], [_licence("110建字第0388號", (705,)), _licence("111建字第0008號", (707,))],
                    city="", start="2022/04/27")
    assert project.links["permit"]["permit_no"] == "115使字第0213號"


def test_without_a_deciding_day_the_parcel_witness_stays():
    """木柵623: two permits of one day, one 開工 day for both — the parcel witness keeps its place."""
    a = _permit("115使字第7798號", "111建字第0059號", parcels=(705, 706), date="2026-09-02", start="2022-08-26")
    b = _permit("115使字第7797號", "111建字第0057號", parcels=(707,), date="2026-09-02", start="2022-08-26")
    project = _unit([a, b], [_licence("111建字第0059號", (705, 706)), _licence("111建字第0057號", (707,))],
                    city="", start="2022/08/26")
    assert project.links["permit"]["permit_no"] == "115使字第7798號"


def test_when_no_rule_chooses_no_lead_and_every_record_shows():
    """萬隆463: three permits, two share the city's day, no 開工 day, no parcel witness. The list
    replaces the word 無法確定."""
    a = _permit("099使字第0375號", "095建字第0021號", parcels=(705,), date="2010-11-04")
    b = _permit("099使字第0376號", "095建字第0022號", parcels=(706,), date="2010-11-04")
    c = _permit("099使字第0378號", "095建字第0020號", parcels=(923,), date="2010-11-05")
    licences = [_licence("095建字第0021號", (705,)), _licence("095建字第0022號", (706,)),
                _licence("095建字第0020號", (705, 923))]
    project = _unit([a, b, c], licences, city="2010/11/04")
    link = project.links["permit"]
    assert "permit_no" not in link and "ambiguous" not in link
    assert [r["no"] for r in _records(project)] == ["099使字第0375號", "099使字第0376號", "099使字第0378號"]
    assert all(r["by"] == "licence" for r in _records(project))


def test_each_portal_value_confirmed_by_a_different_permit_names_both():
    """懷生931: 105使字第0011號 confirms the national value, 105使字第0086號 the city's."""
    other = _permit("104使字第8588號", "099建字第0288號", parcels=(707,), date="2015-05-22")
    same = _permit("105使字第0011號", "099建字第0288號", parcels=(923,), date="2016-01-11")
    own = _permit("105使字第0086號", "099建字第0310號", parcels=(925,), date="2016-05-17")
    licences = [_licence("099建字第0288號", (707, 923), date="2010-08-30"),
               _licence("099建字第0310號", (705,), date="2010-09-27")]
    project = _unit([other, same, own], licences, city="2016/05/17", national="105.01.11")
    assert _flags(project) == [
        f"{FLAG}(城市2016/05/17/國 105.01.11/執照105使字第0011號證實國源值)",
        f"{FLAG}(城市2016/05/17/國 105.01.11/執照105使字第0086號證實城市值)"]


def test_the_neighbours_permit_neither_leads_nor_lists():
    """福和165: the licence of 福和10-1 is not in its list, so the neighbour's permit stays out
    (the guard of step 8m, measured 2027-01-01)."""
    own = _permit("105使字第0024號", "101建字第0025號", parcels=(705,), date="2016-01-26")
    neighbour = _permit("110使字第0068號", "106建字第0107號", parcels=(1, 2), date="2021-05-20")
    licences = [_licence("101建字第0025號", (705, 706, 707)), _licence("106建字第0107號", (705, 1, 2))]
    project = _unit([own, neighbour], licences, city="2016/01/26")
    assert project.links["permit"]["permit_no"] == "105使字第0024號"
    assert [r["no"] for r in _records(project)] == ["105使字第0024號"]


def test_the_list_renews_itself_on_every_run():
    permits, licences = _two_buildings()
    project = _unit(permits, licences, city="2025/04/29")
    assert len(_records(project)) == 2
    _emit([project], [_found("705", used="2025/04/29")], permits[:1], licences)
    assert [r["no"] for r in _records(project)] == ["114使字第0058號"]


def test_a_permit_the_parcels_found_without_a_licence_is_marked_parcels():
    """The files of the licences can lack a licence that the permit names; the parcel witness keeps
    its place, and the dashboard's agreed-portals guard keeps its hold on it."""
    own = _permit("105使字第0024號", "101建字第0025號", parcels=(705,), date="2016-01-26")
    project = _unit([own], [], city="2016/01/26")
    assert project.links["permit"] == {
        "permit_no": "105使字第0024號", "date": "2016-01-26",
        "permits": [{"no": "105使字第0024號", "date": "2016-01-26", "by": "parcels", "licence": ANY}]}


def test_the_citys_day_names_the_lead_among_parcel_candidates():
    """奇岩13's shape with no licence in the files: the lead follows the city's day, and the flag
    still reads every candidate, so the agreement of the lead never hides the other value."""
    a = _permit("101使字第0158號", "101建字第0112號", parcels=(705,), date="2012-06-08")
    b = _permit("103使字第0151號", "101建字第0112號", parcels=(706,), date="2014-06-19")
    project = _unit([a, b], [_licence("101建字第0053號", (705, 706, 707))],
                    city="2014/06/19", national="101.06.08")
    assert project.links["permit"]["permit_no"] == "103使字第0151號"
    assert "ambiguous" not in project.links["permit"]
    assert _flags(project) == [
        f"{FLAG}(城市2014/06/19/國 101.06.08/執照101使字第0158號證實國源值)",
        f"{FLAG}(城市2014/06/19/國 101.06.08/執照103使字第0151號證實城市值)"]


def test_a_permitless_project_still_flags_the_disagreement():
    elsewhere = _permit("105使字第0009號", "101建字第0054號", parcels=(999,))   # keeps the index non-empty
    project = _unit([elsewhere], [_licence("101建字第0053號", (705, 706, 707))],
                    city="2016/03/22", national="105.04.01")
    assert "permit" not in project.links
    assert _flags(project) == [f"{FLAG}(城市2016/03/22/國 105.04.01/無執照佐證)"]


def test_a_project_without_a_licence_list_keeps_its_witness():
    """A licence list that names no permit leaves the parcel witness as the one record (the
    fallback of the proposal: the page never loses the number it shows today)."""
    own = _permit("105使字第0024號", "101建字第0025號", parcels=(705,), date="2016-01-26")
    project = _unit([own], [_licence("101建字第0025號", (705, 706, 707))], city="2016/01/26")
    assert project.links["permit"] == {
        "permit_no": "105使字第0024號", "date": "2016-01-26",
        "permits": [{"no": "105使字第0024號", "date": "2016-01-26", "by": "licence", "licence": ANY}]}


def test_a_licence_that_only_its_own_permit_names_is_no_independent_support():
    """`_attach_licences` puts the licence of each parcel-matched permit into the list, so "a licence of the list
    names it" is circular (356 of 356 live records, 2027-01-01). `licence` means that the licence is the project's
    by its own parcels; else the record stays under the dashboard's agreed-portals guard."""
    weak = _permit("110使字第0068號", "106建字第0107號", parcels=(705,), date="2021-05-20")
    project = _unit([weak], [_licence("106建字第0107號", (705, 1, 2))], city="2016/01/26")
    assert [x["no"] for x in project.links["licences"]] == ["106建字第0107號"]
    assert [(r["no"], r["by"]) for r in _records(project)] == [("110使字第0068號", "parcels")]


def test_each_record_names_the_licence_that_the_permit_closes():
    permits, licences = _two_buildings()
    project = _unit(permits, licences, city="2025/04/29")
    assert [r["licence"] for r in _records(project)] == ["111建字第0042號", "111建字第0055號"]
