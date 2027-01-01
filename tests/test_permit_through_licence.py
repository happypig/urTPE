"""use-permit-through-the-licence (board step 8z): after 權利變換 the plots of a unit get one new parcel number. The use
permit states the new number, the gazette and the building licence the old ones, so the parcel match finds nothing. The permit
names its licence (原核發執照), and the unit holds that licence already (16 units, measured 2026-12-31; 吉林705: parcel 923)."""
from __future__ import annotations

from unittest.mock import ANY

import pytest

from urtpe import links as L
from urtpe.building_licences import NEW_BUILDING, LicenceRecord, build_licence_index
from urtpe.permit_sources import PermitRecord, build_permit_index
from tests.test_permit_of_another_project import SECTION, _found, _project

FLAG = "使照兩源不一致"


def _parcels(*numbers):
    return [("中正區", SECTION, str(n)) for n in numbers]


def _licence(no, parcels, date="2012-02-06"):
    return LicenceRecord(no, date, NEW_BUILDING, _parcels(*parcels))


def _permit(no, licence, parcels=(923,), date="2016-03-22", jianzi=True):
    return PermitRecord(no, date, licence, _parcels(*parcels), jianzi, "")


def _emit(projects, found, permits, licences):
    L.attach_links_to_projects(projects, {d.project_id: d for d in found},
                               permit_index_getter=lambda: build_permit_index(permits),
                               licence_index=build_licence_index(licences))
    return projects


def _unit(permits, licences=None, national="", city="2016/03/22", flags=()):
    project = _project("705", "2007-12-31", (705, 706, 707), flags=flags)
    licences = [_licence("101建字第0053號", (705, 706, 707))] if licences is None else licences
    _emit([project], [_found("705", used=city, national=national)], permits, licences)
    return project


def test_the_permit_of_the_joined_parcel_is_found_through_the_licence():
    project = _unit([_permit("105使字第0056號", "101建字第0053號")])
    assert project.links["permit"] == {"permit_no": "105使字第0056號", "date": "2016-03-22",
                                      "permits": [{"no": "105使字第0056號", "date": "2016-03-22", "by": "licence", "licence": ANY}]}


def test_the_licences_do_not_change():
    project = _unit([_permit("105使字第0056號", "101建字第0053號")])
    assert project.links["licences"] == [{"no": "101建字第0053號", "date": "2012-02-06", "by": "parcels"}]


def test_two_permits_through_the_licences_show_each():
    """Several buildings: the second part of step 8z shows each permit (tests/test_several_use_permits.py
    holds the rule); here the two share the city's day, so no rule names one the lead."""
    project = _unit([_permit("105使字第0056號", "101建字第0053號"), _permit("105使字第0057號", "101建字第0053號")])
    link = project.links["permit"]
    assert "permit_no" not in link and "ambiguous" not in link
    assert [r["no"] for r in link["permits"]] == ["105使字第0056號", "105使字第0057號"]


@pytest.mark.parametrize("city", ["", "2001/01/01"])
def test_the_city_date_of_the_use_permit_takes_no_part(city):
    project = _unit([_permit("105使字第0056號", "101建字第0053號")], city=city)
    assert project.links["permit"]["permit_no"] == "105使字第0056號"


def test_a_permit_that_is_not_of_a_building_licence_is_ignored():
    project = _unit([_permit("105使字第0056號", "101建字第0053號", jianzi=False)])
    assert "permit" not in project.links


def test_a_permit_that_the_parcels_found_stays():
    """D2 of part 1, under the list of part 2: the parcel one stays a record, and the city's day
    names the licence one the lead (the flag reads both, so nothing is hidden)."""
    project = _unit([_permit("099使字第0001號", "097建字第0001號", parcels=(705,), date="2010-01-01"),
                     _permit("105使字第0056號", "101建字第0053號")])
    assert project.links["permit"]["permits"] == [
        {"no": "099使字第0001號", "date": "2010-01-01", "by": "parcels", "licence": ANY},
        {"no": "105使字第0056號", "date": "2016-03-22", "by": "licence", "licence": ANY}]
    assert project.links["permit"]["permit_no"] == "105使字第0056號"


def test_an_ambiguous_tie_and_the_licence_permit_all_show():
    tie = [_permit(f"10{n}使字第0001號", f"09{n + 6}建字第0001號", parcels=(705,), date=f"201{n}-01-01") for n in (1, 2)]
    project = _unit(tie + [_permit("105使字第0056號", "101建字第0053號")])
    assert "ambiguous" not in project.links["permit"]
    assert [r["no"] for r in project.links["permit"]["permits"]] == \
        ["101使字第0001號", "102使字第0001號", "105使字第0056號"]
    assert project.links["permit"]["permit_no"] == "105使字第0056號"


def test_the_licence_of_a_neighbour_brings_no_permit():
    """福和165 holds a third of the neighbour's licence: that licence is not its own, and neither is the permit."""
    licences = [_licence("101建字第0025號", (705, 706, 707)), _licence("106建字第0107號", (705, 1, 2))]
    project = _unit([_permit("105使字第0024號", "101建字第0025號"), _permit("110使字第0068號", "106建字第0107號")],
                    licences=licences)
    assert [r["no"] for r in project.links["permit"]["permits"]] == ["105使字第0024號"]


def test_the_flag_names_the_permit_that_the_licence_gave():
    old = f"{FLAG}(城市2016/03/22/國 105.04.01/無執照佐證)"
    project = _unit([_permit("105使字第0056號", "101建字第0053號")], national="105.04.01", flags=[old, "別的旗標"])
    flags = project.members[0].review_flags
    assert [f for f in flags if f.startswith(FLAG)] == [f"{FLAG}(城市2016/03/22/國 105.04.01/執照105使字第0056號證實城市值)"]
    assert "別的旗標" in flags


def test_a_second_emission_gives_the_same():
    permits, licences = [_permit("105使字第0056號", "101建字第0053號")], [_licence("101建字第0053號", (705, 706, 707))]
    project = _unit(permits, licences, national="105.04.01")
    first = (dict(project.links["permit"]), list(project.members[0].review_flags))
    _emit([project], [_found("705", used="2016/03/22", national="105.04.01")], permits, licences)
    assert (project.links["permit"], project.members[0].review_flags) == first
