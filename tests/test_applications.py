# -*- coding: utf-8 -*-
"""One application of the district pages (openspec change application-identity, board item O2; the key since application-key, O14)."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from urtpe import applications as A
from urtpe import identity as I
from urtpe.identity_store import IdentityLedger

FROZEN = json.loads((Path(__file__).parent / "fixtures/district_rows.json").read_text(encoding="utf-8"))
ROWS = [A.DistrictRow(*r) for r in FROZEN["rows"]]
PROJECTS = [{"project_id": pid, "nodes": [], "links": {"candidate_names": names}}
            for pid, names in FROZEN["candidate_names"].items()]
CONFLICTS = {"11509011", "11509014", "11509015", "11510016"}
U, V = "u-aaaaaaaaaa", "u-bbbbbbbbbb"


def of(case_id, part, rows=ROWS, projects=PROJECTS):
    (found,) = [a for a in A.applications(rows, projects) if a.case_id == case_id and part in a.case_name]
    return found


def assign(uid, *apps, new_unit=True):
    return I.Entry("assign", uid, tuple(a.member for a in apps), new_unit=new_unit, evidence="manual",
                   why="read the rows", by="a person")


# ── the key ──────────────────────────────────────────────────────────────────

def test_every_row_is_an_application_of_its_own():
    apps = A.applications(ROWS)
    assert len(apps) == len({a.application_id for a in apps}) == len(ROWS)


def test_one_id_with_two_cases_is_two_applications():
    a, b = of("11509011", "大同段"), of("11509011", "敦化段")
    assert a.application_id != b.application_id and a.case_id == b.case_id


def test_one_case_filed_twice_is_two_applications():
    a, b = of("11409051", "411"), of("11501031", "411")
    assert a.case_name == b.case_name and a.application_id != b.application_id


def test_the_two_parts_of_one_unit_are_two_applications():
    a, b = of("11509014", "A基地"), of("11509015", "B基地")
    assert a.district == b.district and a.application_id != b.application_id


def test_white_space_width_and_status_make_no_new_application():
    row = of("11509015", "臨沂").rows[0]
    assert " " in row.case_name
    later = row._replace(case_name=row.case_name.replace(" ", "").replace("357", "３５７"), status="業經幹事會審查", place="")
    (one,) = A.applications([row, later])
    assert one.rows == (row, later) and one.case_name == row.case_name
    assert not one.conflict


def test_a_short_id_is_filled():
    row = ROWS[0]._replace(case_id="9210152")
    assert A.applications([row])[0].case_id == "09210152"


# ── the flag ─────────────────────────────────────────────────────────────────

def test_both_sides_of_the_four_conflicts_are_flagged_and_nothing_else():
    flagged = [a for a in A.applications(ROWS) if a.conflict]
    assert Counter(a.case_id for a in flagged) == {i: 2 for i in CONFLICTS}
    a, b = of("11510016", "信義段"), of("11510016", "仁愛段")
    assert a.conflict == (b.case_name,) and b.conflict == (a.case_name,)


def test_the_id_that_a_project_holds_under_the_exact_name_is_evidence_only():
    got = {(a.case_id, a.rows[0].district): a.held_as for a in A.applications(ROWS, PROJECTS) if a.held_as}
    # 寶清353-2 (A基地) is held as 11510014 with a longer suffix: a person's pairing, not the code's
    assert got == {("11509011", "松山區"): ("11510011",), ("11509015", "松山區"): ("11510015",)}


def test_a_second_id_is_no_evidence_without_a_conflict():
    held = [{"project_id": "p", "nodes": [], "links": {"candidate_names": {"11501031": of("11409051", "411").case_name}}}]
    assert of("11409051", "411", projects=held).held_as == ()


def test_the_flag_goes_when_the_city_corrects_its_id():
    fixed = [r._replace(case_id="11510011") if r.case_id == "11509011" and r.district == "松山區" else r for r in ROWS]
    assert {a.case_id for a in A.applications(fixed) if a.conflict} == CONFLICTS - {"11509011"}


# ── the ledger ───────────────────────────────────────────────────────────────

def test_applications_share_a_unit_with_its_approvals(tmp_path):
    a, b = of("11509014", "A基地"), of("11509015", "B基地")
    approval = ("approval", "松山區寶清段二小段353-2地號等21筆", "2020-01-01")
    first = I.Entry("assign", U, (approval,), new_unit=True, evidence="manual", why="w", by="b")
    ledger = IdentityLedger(tmp_path / "i.jsonl")
    ledger.append([first, assign(U, a, b, new_unit=False)])
    state = ledger.state()
    assert {state.uid_of(m) for m in (approval, a.member, b.member)} == {U}


def test_the_other_side_of_a_conflict_has_no_uid():
    state = I.replay([assign(U, of("11509011", "敦化段"))])
    assert state.uid_of(of("11509011", "大同段").member) is None
    assert I.replay([assign(U, of("11509011", "敦化段")), assign(V, of("11509011", "大同段"))])


@pytest.mark.parametrize("member", [("application", "9210152", "大安區", "擬訂甲案"), ("application", "11509011", "大安區", "擬訂 甲案"),
                                    ("application", "11509011", "大安區", "")])
def test_a_member_that_is_not_in_its_normal_form_is_refused(member):
    with pytest.raises(I.IdentityError):
        I.replay([I.Entry("assign", U, (member,), new_unit=True, evidence="manual", why="w", by="b")])


def test_a_changed_name_keeps_the_uid():
    app = of("11409051", "411")
    state = I.replay([assign(U, app)])
    changed = [r._replace(case_name=r.case_name.replace("事業計畫案", "事業計畫及權利變換計畫案"))
               if r.case_id == "11409051" else r for r in ROWS]
    assert A.lost(A.applications(ROWS), state) == A.lost(A.applications(changed), state) == []
    assert state.uid_of(of("11409051", "411", changed).member) == U


def test_an_application_that_is_gone_is_lost():
    app = of("11409051", "411")
    ((member, uid, names, now_under),) = A.lost(A.applications([r for r in ROWS if r.case_id != "11409051"]), I.replay([assign(U, app)]))
    # the same case was filed a second time, and that filing is still printed
    assert (member, uid, names, now_under) == (app.member, U, (), (("11501031", "北投區", ""),))


def test_the_approval_report_ignores_applications():
    assert I.compare([], I.replay([assign(U, of("11409051", "411"))])).lost == []


# ── meeting labels (openspec change meeting-label-rows, board item O3) ───────

LABELS = {"11011301": "516次審議會", "11011021": "511次審議會", "11010261": "第522次審議會"}


def test_the_three_labels_are_marked_and_kept():
    marked = {a.case_id: a.case_name for a in A.applications(ROWS) if a.meeting_label}
    assert marked == LABELS


@pytest.mark.parametrize("name, label", [
    ("第 ５２２ 次審議會", True), ("次審議會", False), ("", False),
    ("擬訂臺北市萬華區崇仁新村土地都市更新事業計畫及權利變換計畫案", False),
    ("公館地區都市更新案", False),
    ("擬訂臺北市大安區懷生段二小段16地號等6筆土地都市更新事業計畫案(第522次審議會)", False)])
def test_only_a_whole_name_is_a_label(name, label):
    assert I.is_meeting_label(name) is label


def test_every_application_is_in_exactly_one_group():
    apps = A.applications(ROWS)
    parts = A.part(apps)
    groups = [parts.with_land, parts.for_a_person, parts.meeting_labels]
    assert sorted(a.application_id for g in groups for a in g) == sorted(a.application_id for a in apps)
    assert {a.case_id for a in parts.meeting_labels} == set(LABELS)
    assert all("地號" not in a.case_name or "(原" in a.case_name for a in parts.for_a_person)
    # both sides of a conflict are applications
    assert Counter(a.case_id for a in parts.with_land if a.conflict) == {i: 2 for i in CONFLICTS}


def test_the_summary_says_what_it_leaves_out():
    assert A.part(A.applications(ROWS)).summary() == (
        "18 applications, 8 of them name no land core and wait for a person; 3 meeting labels are left out")


def test_the_ledger_refuses_a_meeting_label():
    app = of("11010261", "審議會")
    with pytest.raises(I.IdentityError, match="meeting"):
        I.replay([assign(U, app)])
