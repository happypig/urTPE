# -*- coding: utf-8 -*-
"""Which unit does an application belong to? (openspec change application-to-unit, board item O5)

The fixture holds real rows and trimmed projects of 2026-12-24. No count of live data is pinned."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from urtpe import applications as A
from urtpe import identity as I
from urtpe import links as L
from urtpe import pending as P

FROZEN = json.loads((Path(__file__).parent / "fixtures/application_units.json").read_text(encoding="utf-8"))
ROWS = [A.DistrictRow(*r) for r in FROZEN["rows"]]
PROJECTS = FROZEN["projects"]
APPS = A.applications(ROWS, PROJECTS)
UNITS = {p["project_id"]: I.unit_of(p) for p in PROJECTS}


def of(case_id, district="", apps=APPS):
    (found,) = [a for a in apps if a.case_id == case_id and district in a.rows[0].district]
    return found


def place(case_id, district="", projects=PROJECTS):
    return P.Places(projects).place(of(case_id, district))


def row(case_id, land, applicant="甲建設股份有限公司", status="事業計畫階段─業已提出申請審查", place="某街廓"):
    return A.DistrictRow("中正區", case_id, f"擬訂臺北市中正區{land}土地都市更新事業計畫案", place, applicant, status)


def units(*rows):
    return P.pending_units(A.applications(rows))


OUT, NO, UNKNOWN = "事業計畫階段─實施者自行撤回", "事業計畫階段─業經本府駁回", "無"


# ── the policy ───────────────────────────────────────────────────────────────

W232, W231 = "內湖區-文德段二小段-232地號等4筆", "內湖區-文德段二小段-231-3地號等4筆"
B57, B572, B5713 = ("松山區-寶清段一小段-%s地號等1筆" % p for p in ("57", "57-2", "57-13"))
N531, N5314 = "南港區-南港段一小段-531地號等2筆", "南港區-南港段一小段-531-4地號等2筆"


@pytest.mark.parametrize("case_id, pid, gate, reason", [
    ("11511010", W232, True, "land_core"), ("11511010", W231, True, "short_parcel"),
    ("09606051", N531, True, "land_core"), ("09606051", N5314, True, "short_parcel"),
    ("09406101", N5314, True, "land_core"), ("09406101", N531, False, "refused"),
    ("10406071", B57, True, "land_core"), ("10406071", B572, True, "short_parcel"),
    ("10406071", B5713, True, "short_parcel"), ("10108251", B57, False, "refused"),
    ("10212172", "中正區-福和段一小段-165地號等34筆", True, "full_parcel"),
])
def test_the_policy_reads_full_parcel_numbers(case_id, pid, gate, reason):
    name, unit = of(case_id).case_name, UNITS[pid]
    v = L.membership_verdict(name, unit, "application")
    assert (v.accept, v.reason) == (reason in ("land_core", "full_parcel"), reason)
    assert L.membership_verdict(name, unit, "gate").accept is gate


def test_a_parcel_of_another_section_is_no_parcel_of_the_unit():
    unit = L.Unit("信義區信義段二小段1地號等12筆", ("1", "4"), (12,))
    name = "擬訂臺北市信義區信義段二小段133地號等12筆及信義段三小段4地號1筆土地都市更新事業計畫案"
    assert L.membership_verdict(name, unit, "application").reason != "full_parcel"
    own = name.replace("133地號", "133、4地號")
    assert L.membership_verdict(own, unit, "application").reason == "full_parcel"


def test_a_full_parcel_needs_a_count_of_the_unit():
    unit = L.Unit("中正區甲段1地號等2筆", ("1", "5"), (2,))
    name = "擬訂臺北市中正區甲段5地號等%d筆土地都市更新事業計畫案"
    assert L.membership_verdict(name % 2, unit, "application").reason == "full_parcel"
    assert L.membership_verdict(name % 9, unit, "application").reason == "refused"


def test_the_policy_accepts_nothing_that_the_gate_refuses():
    golden = json.loads((Path(__file__).parent / "fixtures/membership_golden.json").read_text(encoding="utf-8"))
    kept = 0
    for ui, _cid, name, *_bits in golden["pairs"]:
        _pid, core, own, counts, anchor = golden["units"][ui]
        unit = L.Unit(core, tuple(own), tuple(counts), anchor)
        if L.membership_verdict(name, unit, "application").accept:
            kept += 1
            assert L.membership_verdict(name, unit, "gate").accept, (core, name)
    assert kept > 1000


# ── against the projects: the golden table ───────────────────────────────────

@pytest.mark.parametrize("case_id, pid", [
    ("11509024", "北投區-大業段三小段-184-1地號等10筆"), ("10405044", "南港區-玉成段二小段-253-1地號等16筆"),
    ("11511010", W232), ("11508005", "內湖區-東湖段一小段-14-2地號等1筆"),
    ("11511007", "大同區-雙連段三小段-98地號等25筆"), ("11505026", "大安區-仁愛段一小段-92地號等11筆"),
    ("09606051", N531), ("09406101", N5314), ("10406071", B57), ("10707081", B57), ("10108251", B572), ("10212211", B5713),
])
def test_one_unit(case_id, pid):
    p = place(case_id)
    assert (p.action, p.project_id, p.reason) == ("unit", pid, "land_core")


@pytest.mark.parametrize("case_id, pids", [
    ("10212172", {"中正區-福和段一小段-10-1地號等26筆", "中正區-福和段一小段-165地號等34筆"}),
    ("09908111", {"中正區-福和段一小段-10-1地號等26筆", "中正區-福和段一小段-165地號等34筆"}),
    ("10303242", {"文山區-萬隆段二小段-519地號等56筆", "文山區-萬隆段二小段-623地號等1筆"}),
])
def test_two_units_go_to_a_person(case_id, pids):
    p = place(case_id)
    assert (p.action, p.project_id, set(p.fits)) == ("person", "", pids)


@pytest.mark.parametrize("case_id, district, pid", [
    ("11509011", "松山區", "松山區-敦化段二小段-449-12地號等28筆"),
    ("11509014", "松山區", "松山區-寶清段二小段-353-2地號等21筆"),
    ("11509015", "松山區", "松山區-寶清段二小段-353-2地號等21筆"),
    ("11510016", "大安區", "大安區-仁愛段五小段-480地號等2筆"),
])
def test_a_number_of_two_cases_goes_to_a_person_with_the_unit_it_fits(case_id, district, pid):
    p = place(case_id, district)
    assert (p.action, p.project_id, p.fits) == ("person", "", (pid,)) and "two cases" in p.reason


@pytest.mark.parametrize("case_id, district", [("11510012", ""), ("11412065", ""), ("10002011", ""), ("09703171", ""),
                                               ("11510016", "信義區"), ("11505010", ""), ("11509013", "")])
def test_no_unit_is_pending(case_id, district):
    p = place(case_id, district)
    assert (p.action, p.project_id, p.fits) == ("pending", "", ())


def test_only_the_number_before_the_hyphen_goes_to_a_person():
    without = [p for p in PROJECTS if p["project_id"] != B57]
    p = place("10406071", projects=without)
    assert p.action == "person" and set(p.fits) == {B572, B5713} and "hyphen" in p.reason


def test_a_held_case_whose_name_does_not_fit_goes_to_a_person():
    p = place("11501007")
    assert (p.action, p.fits) == ("person", ("北投區-文林段四小段-176地號等13筆",)) and "holds" in p.reason


def test_a_name_without_a_land_core_goes_to_a_person_and_a_label_is_refused():
    base = ROWS[0]
    (nameless, label) = A.applications([base._replace(case_name="擬訂臺北市萬華區崇仁新村土地都市更新事業計畫案"),
                                        base._replace(case_name="516次審議會", case_id="11011301")])
    places = P.Places(PROJECTS)
    assert places.place(nameless).action == "person"
    with pytest.raises(ValueError):
        places.place(label)


def test_the_applicant_and_a_second_number_are_shown_and_decide_nothing():
    renamed = place("11505026")
    assert renamed.action == "unit" and renamed.known_as == ("11510009",) and renamed.applicant == "different"
    assert place("11508005").applicant == "unknown"
    assert place("11509024").applicant == "same"
    assert place("11509015", "松山區").known_as == ("11510015",)
    assert place("11510016", "大安區").known_as == ()


# ── between the applications without a project ───────────────────────────────

def test_a_new_applicant_stays_in_the_pending_unit():
    (u,) = [u for u in P.pending_units(APPS) if any(a.case_id == "11509013" for a in u.members)]
    assert [a.case_id for a in u.members] == ["10105030", "10105031", "11509013"]
    assert u.name == "大同區雙連段一小段3地號等44筆" and not u.two_applicants
    assert u.applicant_changes == (("大陸建設股份有限公司", "皇翔建設股份有限公司"),)


def test_the_unit_is_named_after_its_latest_application():
    (u,) = units(row("11001011", "甲段5地號等9筆"), row("10801011", "甲段5地號等3筆", status=OUT))
    assert u.name.endswith("甲段5地號等9筆") and [a.case_id for a in u.members] == ["10801011", "11001011"]


@pytest.mark.parametrize("second, status, two", [
    ("乙建設股份有限公司", "事業計畫階段─業申請聽證", True), ("乙建設股份有限公司", OUT, False),
    ("", "事業計畫階段─業申請聽證", False), ("甲建設 股份有限公司", "事業計畫階段─業申請聽證", False)])
def test_two_applicants_under_review_at_once(second, status, two):
    (u,) = units(row("10801011", "甲段5地號等3筆"), row("11001011", "甲段5地號等3筆", second, status))
    assert u.two_applicants is two


def pairs(*rows):
    return [(e.name.split("區")[1], l.name.split("區")[1]) for e, l in P.possible_same(units(*rows))]


EARLY = row("10801011", "甲段5地號等3筆", status=NO)


def test_a_later_filing_of_the_same_applicant_is_possibly_the_same_unit():
    assert pairs(EARLY, row("11001011", "甲段5-1地號等3筆")) == [("甲段5地號等3筆", "甲段5-1地號等3筆")]


@pytest.mark.parametrize("rows", [
    (row("10801011", "甲段5地號等3筆"), row("11001011", "甲段6地號等3筆")),                    # both under review
    (EARLY, row("11001011", "甲段6地號等3筆", status=OUT)),                                    # the later one ended
    (EARLY, row("10701011", "甲段6地號等3筆")),                                                # it is the earlier one
    (EARLY, row("11001011", "乙段6地號等3筆")),                                                # another section
    (EARLY, row("11001011", "甲段6地號等3筆", "乙建設股份有限公司")),
    (EARLY, row("10901011", "甲段5地號等3筆", status=UNKNOWN), row("11001011", "甲段6地號等3筆")),
    (row("10801011", "甲段5地號等3筆", "", NO), row("11001011", "甲段6地號等3筆", "")),
    (row("10801011", "甲段5地號等3筆", "未載明預定實施者", NO), row("11001011", "甲段6地號等3筆", "未載明預定實施者")),
])
def test_what_is_not_reported_as_possibly_the_same(rows):
    assert pairs(*rows) == []


def test_the_other_spelling_of_the_city_is_the_same_land():
    """仁愛段四小段114: three cases of 1997 print 台北市 (2026-12-24)."""
    rows = [row("08610011", "x")._replace(case_name=n, case_id=c) for c, n in (
        ("08610011", "台北市大安區仁愛段四小段114地號等6筆土地都市更新事業計畫"),
        ("08610012", "變更台北市大安區仁愛段四小段114地號等6筆土地都市更新事業計畫案"),
        ("08610013", "變更(第二次)臺北市大安區仁愛段四小段114地號等2筆土地都市更新事業計畫案"))]
    (u,) = units(*rows)
    assert u.name == "大安區仁愛段四小段114地號等2筆" and u.members[0].case_name.startswith("台北市")
    other = of("11511010").rows[0]
    (a,) = A.applications([other._replace(case_name=other.case_name.replace("臺北市", "台北市"))])
    assert P.Places(PROJECTS).place(a).project_id == W232


def test_the_real_pairs_and_the_three_units_of_one_applicant():
    places = P.Places(PROJECTS)
    found = P.pending_units([a for a in APPS if places.place(a).action == "pending"])
    got = {(e.members[-1].case_id, l.members[-1].case_id) for e, l in P.possible_same(found)}
    assert got == {("10301111", "10308161"), ("11305091", "11408023")}
    three = [u for u in found if any(a.case_id in ("11505010", "11504014", "11412037") for a in u.members)]
    assert len(three) == 3 and all(len(u.members) == 1 for u in three)


@pytest.mark.parametrize("a, b, same", [
    ("臺灣肥料股份有限公司", "台灣肥料 股份有限公司", "same"), ("甲建設有限公司", "甲建設股份有限公司", "same"),
    ("德運建設股份有限公司 嗎", "德運建設股份有限公司", "different"), ("", "甲", "unknown"),
    ("未載明預定實施者", "未載明預定實施者", "unknown"), ("1", "1", "unknown")])
def test_applicants_are_compared_after_normalising(a, b, same):
    assert P.compare_applicants(a, b) == same


def test_the_printed_applicant_is_kept():
    assert of("11505026").rows[0].implementer == "德運建設股份有限公司 嗎"


# ── status words ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("status, review, ended", [
    ("事業計畫階段─申請報府核定中", True, False), ("事業計畫階段─業經本府核定", False, False), (OUT, False, True), (NO, False, True),
    ("事業概要階段─事業概要業已失效", False, True), ("事業概要階段─業經本府撤銷核准", False, True), ("無", False, False), ("", False, False),
    ("執行階段_更新案已完工", False, False)])
def test_under_review_and_ended(status, review, ended):
    (a,) = A.applications([row("11001011", "甲段5地號等3筆", status=status)])
    assert (a.under_review, a.ended) == (review, ended)


# ── the draft of the identity ledger ─────────────────────────────────────────

def test_the_draft_takes_wende_232_and_still_asks_about_two_real_owners():
    d = I.draft(PROJECTS, I.replay([]))
    asked = {}
    for r in d.review:
        asked.setdefault(r.project_id, set()).add(r.recno)
    assert not {W232, W231, N531, N5314} & set(asked)
    assert "中正區-福和段一小段-10-1地號等26筆" in asked and "文山區-萬隆段二小段-623地號等1筆" in asked
    held = {m for e in d.entries for m in e.members}
    (project,) = [p for p in PROJECTS if p["project_id"] == W232]
    assert {I.approval(n) for n in project["nodes"]} <= held
