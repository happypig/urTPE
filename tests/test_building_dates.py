# -*- coding: utf-8 -*-
"""building-dates-on-the-graph (board steps 39 and 40): `links.buildings` holds one record per building —
the licence with its day and zone, the start of construction, and the use permit that closed it. The zone
pairs by the site area of the licence against the Base_Area of the city cases; nothing is guessed."""
from __future__ import annotations

from urtpe import links as L
from urtpe.building_licences import NEW_BUILDING, LicenceRecord, build_licence_index
from urtpe.permit_sources import PermitRecord, build_permit_index
from tests.test_permit_of_another_project import SECTION, _project
from tests.test_several_use_permits import _parcels


def _licence(no, parcels, date="2022-01-20", site=None):
    return LicenceRecord(no, date, NEW_BUILDING, _parcels(*parcels), site=site)


def _permit(no, licence, parcels=(923,), date="2026-11-20", start="2022-04-27"):
    return PermitRecord(no, date, licence, _parcels(*parcels), True, start)


def _emit(projects, found, permits, licences):
    L.attach_links_to_projects(projects, {d.project_id: d for d in found},
                               permit_index_getter=lambda: build_permit_index(permits),
                               licence_index=build_licence_index(licences))
    return projects


def _found(pid, areas=None, names=None, starts=None, city="", national=""):
    """The discovery of one project: the cases' Base_Area (the pairing), their names (the zone word),
    their 開工 dates (the start fallback), and the merged milestones."""
    dates = {k: v for k, v in (("建照核發日期", ""), ("開工日期", min(starts.values()) if starts else ""),
                               ("使照核發日期", city)) if v}
    return L.DiscoveryResult(
        project_id=pid, status="resolved", land_core=pid, city_case_ids=list(names or ()),
        taipei_milestones=dates, case_milestones={cid: ({"開工日期": s} if s else {})
                                                  for cid, s in (starts or {}).items()},
        national_milestones={"使用核發日期": national} if national else {},
        implementation={cid: {"Base_Area": f"{v}"} for cid, v in (areas or {}).items()},
        candidate_names=dict(names or {}))


def _unit(permits, licences, areas=None, names=None, starts=None, city="", national=""):
    project = _project("265", "2021-11-23", (705, 706, 707))
    _emit([project], [_found("265", areas, names, starts, city, national)], permits, licences)
    return project


A_NAME = "擬訂臺北市中正區福和段一小段705地號等3筆土地都市更新事業計畫及權利變換計畫案-A區"
B_NAME = "擬訂臺北市中正區福和段一小段705地號等3筆土地都市更新事業計畫及權利變換計畫案-B區"


def test_two_zones_one_record_per_licence():
    """大龍265: the site area pairs each licence with its case; the permit and its start ride the record."""
    a = _permit("115使字第0213號", "110建字第0388號", parcels=(705,), date="2026-11-20", start="2022-04-27")
    b = _permit("115使字第0063號", "111建字第0008號", parcels=(706,), date="2026-04-24", start="2022-06-14")
    licences = [_licence("110建字第0388號", (705,), site=5710), _licence("111建字第0008號", (706,), site=3689)]
    project = _unit([a, b], licences, areas={"10908271": 5710, "10908272": 3689},
                    names={"10908271": A_NAME, "10908272": B_NAME}, city="2026/11/20")
    assert project.links["buildings"] == [
        {"no": "110建字第0388號", "date": "2022-01-20", "zone": "A區", "cases": ["10908271"],
         "start": "2022-04-27",
         "permit_no": "115使字第0213號", "permit_date": "2026-11-20"},
        {"no": "111建字第0008號", "date": "2022-01-20", "zone": "B區", "cases": ["10908272"],
         "start": "2022-06-14",
         "permit_no": "115使字第0063號", "permit_date": "2026-04-24"}]


def test_a_base_case_without_an_area_name_still_pairs():
    """463 of the 569 buildings (measured 2027-01-02): the case states the figure under a name with no
    area token — no zone word, but the pairing holds and `cases` names the case."""
    name = "擬訂臺北市中正區福和段一小段705地號等3筆土地都市更新事業計畫案"
    project = _unit([_permit("115使字第0213號", "110建字第0388號", parcels=(705,), date="2026-11-20", start="2022-04-27")],
                    [_licence("110建字第0388號", (705,), site=5710)],
                    areas={"10908271": 5710}, names={"10908271": name})
    record = project.links["buildings"][0]
    assert record.get("zone") in (None, "")
    assert record["cases"] == ["10908271"]


def test_a_licence_without_a_use_permit_has_no_permit_and_no_start_from_the_files():
    """木柵623: the third building is open; its zone still pairs by the site area."""
    a = _permit("115使字第7797號", "111建字第0057號", parcels=(705,), date="2026-09-02", start="2022-08-26")
    b = _permit("115使字第7798號", "111建字第0059號", parcels=(706,), date="2026-09-02", start="2022-08-26")
    licences = [_licence("111建字第0057號", (705,), site=2425), _licence("111建字第0059號", (706,), site=4749.86),
                _licence("113建字第0225號", (707,), date="2024-11-08", site=1000)]
    project = _unit([a, b], licences,
                    areas={"09907222": 2425, "09907221": 4749.86, "09907223": 1000},
                    names={"09907221": A_NAME, "09907222": B_NAME, "09907223": "擬訂臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫案(A2基地)"})
    records = project.links["buildings"]
    assert [r.get("permit_no") for r in records] == ["115使字第7797號", "115使字第7798號", None]
    assert [r.get("zone") for r in records] == ["B區", "A區", "A2基地"]
    assert not records[2].get("start") and not records[2].get("permit_date")


def test_several_permits_of_one_licence():
    """南港566: one licence, two use permits — the later day and the earlier start."""
    a = _permit("113使字第0093號", "105建字第0103號", parcels=(705,), date="2024-05-31", start="2022-08-26")
    b = _permit("114使字第0136號", "105建字第0103號", parcels=(706,), date="2025-08-29", start="2022-08-26")
    project = _unit([a, b], [_licence("105建字第0103號", (705, 706), site=4000)],
                    areas={"11305101": 4000}, names={"11305101": A_NAME})
    record = project.links["buildings"][0]
    assert record["permit_no"] == "114使字第0136號" and record["permit_date"] == "2025-08-29"
    assert record["start"] == "2022-08-26"


def test_a_licence_whose_site_area_no_case_states_carries_no_zone():
    """玉成166: 13,079 m² and no case states it — no zone, no nearest match, and no `cases`."""
    a = _permit("114使字第0001號", "110建字第0360號", parcels=(705,), date="2026-01-01", start="2022-04-27")
    project = _unit([a], [_licence("110建字第0360號", (705,), site=13079)],
                    areas={"11412012": 6002, "11412011": 15980},
                    names={"11412011": A_NAME, "11412012": B_NAME})
    assert project.links["buildings"][0].get("zone") in (None, "")
    assert "cases" not in project.links["buildings"][0]


def test_a_licence_whose_site_area_two_cases_state_carries_no_zone():
    """The one-area gate of the zone is untouched; `cases` is the evidence and names both cases."""
    a = _permit("114使字第0001號", "110建字第0360號", parcels=(705,), date="2026-01-01", start="2022-04-27")
    project = _unit([a], [_licence("110建字第0360號", (705,), site=4000)],
                    areas={"11305101": 4000, "11305102": 4000},
                    names={"11305101": A_NAME, "11305102": B_NAME})
    record = project.links["buildings"][0]
    assert record.get("zone") in (None, "")
    assert record["cases"] == ["11305101", "11305102"]


def test_several_rounds_of_one_area_pair():
    """木柵623: two approval rounds of B基地 state the same figure — the licence takes the area."""
    a = _permit("115使字第7797號", "111建字第0057號", parcels=(705,), date="2026-09-02", start="2022-08-26")
    b_name = "擬訂臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫案-B區(B基地)"
    b26_name = "變更臺北市文山區木柵段三小段623地號等39筆土地都市更新權利變換計畫案(甲區段)B基地"
    project = _unit([a], [_licence("111建字第0057號", (705,), site=2425)],
                    areas={"09907222": 2425, "11509004": 2425},
                    names={"09907222": b_name, "11509004": b26_name})
    assert project.links["buildings"][0]["zone"] == "B基地"
    assert project.links["buildings"][0]["cases"] == ["09907222", "11509004"]


def test_the_start_falls_back_to_the_city_case():
    """A building without a permit start takes the 開工日期 of the case that its zone pairs with."""
    a = _permit("115使字第0213號", "110建字第0388號", parcels=(705,), date="2026-11-20", start="")
    project = _unit([a], [_licence("110建字第0388號", (705,), site=5710)],
                    areas={"10908271": 5710}, names={"10908271": A_NAME},
                    starts={"10908271": "2022/04/27"})
    assert project.links["buildings"][0]["start"] == "2022-04-27"


def test_a_project_without_licences_holds_no_building_list():
    project = _unit([], [])
    assert "buildings" not in project.links


def test_the_list_renews_itself_on_every_run():
    a = _permit("115使字第0213號", "110建字第0388號", parcels=(705,), date="2026-11-20", start="2022-04-27")
    b = _permit("115使字第0063號", "111建字第0008號", parcels=(706,), date="2026-04-24", start="2022-06-14")
    licences = [_licence("110建字第0388號", (705,), site=5710), _licence("111建字第0008號", (706,), site=3689)]
    project = _unit([a, b], licences, areas={"10908271": 5710, "10908272": 3689},
                    names={"10908271": A_NAME, "10908272": B_NAME})
    assert len(project.links["buildings"]) == 2
    _emit([project], [_found("265", {"10908271": 5710}, {"10908271": A_NAME})], [a], licences[:1])
    assert [r["no"] for r in project.links["buildings"]] == ["110建字第0388號"]


def test_the_milestones_do_not_change():
    a = _permit("115使字第0213號", "110建字第0388號", parcels=(705,), date="2026-11-20", start="2022-04-27")
    project = _unit([a], [_licence("110建字第0388號", (705,), site=5710)],
                    areas={"10908271": 5710}, names={"10908271": A_NAME},
                    city="2022/01/04", starts={"10908271": "2022/04/27"})
    assert project.links["milestones_taipei"]["使照核發日期"] == "2022/01/04"
    assert project.links["licences"] == [{"no": "110建字第0388號", "date": "2022-01-20", "by": "parcels"}]
