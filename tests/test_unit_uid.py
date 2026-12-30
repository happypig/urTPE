# -*- coding: utf-8 -*-
"""A permanent uid for a unit that no gazette has approved yet (openspec change uid-for-pending-units, board item O13).

A trial of 2026-12-28 in memory: an entry alone took the applications out of their pending unit, the page showed one row for
each of them, no check said so, and a later approval of the same land got a second uid. Every ledger here is a temporary
file or a list, and no count of live data is pinned."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_joined_applications import name, project
from urtpe import application_records as R
from urtpe import applications as A
from urtpe import identity as I
from urtpe import pending as P
from urtpe import pending_dataset as D
from urtpe import platform_answers
from urtpe.identity_store import IdentityLedger, dump_entries, load_entries

ROOT = Path(__file__).resolve().parents[1]
SEEN = "2026-12-24T07:33:00+08:00"
T, U, V, W = "u-1111111111", "u-aaaaaaaaaa", "u-bbbbbbbbbb", "u-cccccccccc"
OUT, OPEN = "事業概要階段─申請人自行撤回", "事業計畫階段─業已提出申請審查"
LAND = "北投區文林段三小段"
WHO = "戊建設股份有限公司"

#: An approved project of another section, with the uid T.
TOWN = project("166-2", 34, ("2017-01-05", ["166-2", "168-3"], 34, 35, "甲建設股份有限公司"), held={"10211301": name("166-2", 34, plan="事業計畫")})
#: The gazette approves the land 300, whose parcels are 300 and 301.
NEW = project("300", 5, ("2026-12-01", ["300", "301"], 5, None, WHO), section="文林段三小段")


def row(cid, parcel, count=5, status=OPEN, who=WHO, land=LAND, plan="事業計畫"):
    return A.DistrictRow(land[:3], cid, name(parcel, count, land, plan), "某街廓", who, status)


OLD_CASE, OPEN_CASE = row("10501011", "300", 6, OUT, plan="事業概要"), row("11301011", "300")
MORE, CLOSED = row("11401012", "300", plan="權利變換"), row("10601011", "400", 7, OUT)
ROWS = [OLD_CASE, OPEN_CASE, CLOSED]


def entry(uid, *rows, new=True, **kw):
    kw = {"evidence": "land_core", "why": "w", "by": "b", **kw}
    return I.Entry("assign", uid, tuple(I.application(r.case_id, r.district, r.case_name) for r in rows), new_unit=new, **kw)


def approved(uid, p):
    return I.Entry("assign", uid, tuple(I.approval(n) for n in p["nodes"]), new_unit=True, evidence="land_core", why="w", by="b")


BASE = [approved(T, TOWN)]
KNOWN = [*BASE, entry(U, OLD_CASE, OPEN_CASE)]


def build(entries, rows=ROWS, projects=(TOWN,)):
    return D.build(list(rows), list(projects), I.replay(entries), observed_at=SEEN, source={"payload_commit": "abc"})


def file(entries, rows=ROWS, projects=(TOWN,)):
    """(the dataset, the document, its faults), as the publisher makes them."""
    data, state = build(entries, rows, projects), I.replay(entries)
    recs = R.records(data, list(projects), {}, platform_answers.Store(()))
    uids, retired, _ = R.uid_list(list(projects), state, data)
    doc = R.parse(R.data_file(R.document(data, list(projects), recs, uids, retired)))
    return data, doc, R.problems(data, list(projects), recs, doc)


def of(data, cid):
    (a,) = [a for a in data["applications"] if a["case_id"] == cid]
    return a


def numbers(data):
    """The pending units by their case numbers, each with its uid."""
    cid = {a["application_id"]: a["case_id"] for a in data["applications"]}
    return {tuple(cid[i] for i in u["members"]): u.get("project_uid", "") for u in data["pending_units"]}


def apps(rows=ROWS, projects=(TOWN,)):
    return A.applications(list(rows), list(projects))


def units(entries, rows=ROWS, projects=(TOWN,)):
    return P.draft_units(apps(rows, projects), list(projects), I.replay(entries), "2026-12-17")


def by_hand(entries, cid, uid="", rows=ROWS, projects=(TOWN,)):
    return P.draft_unit_by_hand(apps(rows, projects), list(projects), I.replay(entries), cid, "2026-12-17", uid)


def held(e):
    return [m[1] for m in e.members]


def appended(entries, *more):
    """The state after a person signed and appended these drafts."""
    done = [I.replace(I.with_author(e, "a person"), why=e.why or "a person decided") for e in more]
    return I.replay([*entries, *done]), [*entries, *done]


# ── the dataset ──────────────────────────────────────────────────────────────

def test_a_uid_without_an_approval_keeps_the_pending_unit():
    """The first fault of the trial: the action was `unit`, and the project was empty."""
    data, plain = build(KNOWN), build(BASE)
    assert numbers(data) == {("10501011", "11301011"): U, ("10601011",): ""}
    assert [of(data, c)["placement"]["action"] for c in ("10501011", "11301011")] == ["pending", "pending"]
    assert of(data, "11301011")["project_uid"] == U and data["counts"] == plain["counts"]


def test_without_such_a_uid_nothing_changes():
    data = build(BASE)
    assert "waiting_uid" not in json.dumps(data) and all("project_uid" not in u for u in data["pending_units"])


def test_after_the_gazette_the_land_rule_places_the_applications():
    """The operator appends days after the gazette. Until then the page must look as it does without the uid."""
    data, plain = build(KNOWN, projects=(TOWN, NEW)), build(BASE, projects=(TOWN, NEW))
    for cid in ("10501011", "11301011"):
        a, b = of(data, cid), of(plain, cid)
        assert (a["placement"]["action"], a["placement"]["project_id"]) == (b["placement"]["action"], b["placement"]["project_id"]) == ("unit", NEW["project_id"])
        assert a["placement"]["waiting_uid"] == a["project_uid"] == U
    assert data["counts"] == plain["counts"]


def test_the_project_has_another_uid():
    data = build([*KNOWN, approved(V, NEW)], projects=(TOWN, NEW))
    a = of(data, "11301011")
    assert (a["project_uid"], a["placement"]["project_id"], a["placement"]["waiting_uid"]) == (V, NEW["project_id"], U)


def test_after_the_append_the_ledger_places_every_application_of_the_uid():
    """The case of other land came to the unit by a person. Its approval must not leave it behind."""
    other = row("10601012", "777", 3, OUT)
    entries = [*KNOWN, entry(U, other, new=False), I.replace(approved(U, NEW), new_unit=False)]
    data = build(entries, [*ROWS, other], (TOWN, NEW))
    assert {of(data, c)["placement"]["project_id"] for c in ("10501011", "11301011", "10601012")} == {NEW["project_id"]}


def test_a_project_that_the_gazette_dropped():
    """Its uid stands on no project either. Today each of its applications is a row of its own."""
    entries = [*BASE, approved(U, NEW), entry(U, OLD_CASE, OPEN_CASE, new=False)]
    assert numbers(build(entries))["10501011", "11301011"] == U


def halves():
    """A gazette parts NEW into two projects of one uid: 300, and 301 with a count of its own."""
    one, two = project("300", 5, ("2026-12-01", ["300"], 5, None, WHO), section="文林段三小段"), project("301", 2, ("2026-12-02", ["301"], 2, None, WHO), section="文林段三小段")
    both = I.Entry("assign", U, tuple(I.approval(p["nodes"][0]) for p in (one, two)), new_unit=True, evidence="land_core", why="w", by="b")
    return one, two, both


def test_one_uid_on_two_projects():
    one, two, both = halves()
    other = row("10601012", "777", 3, OUT)
    data = build([*BASE, both, entry(U, OPEN_CASE, other, new=False)], [OPEN_CASE, other], (TOWN, one, two))
    a, b = of(data, "11301011")["placement"], of(data, "10601012")["placement"]
    assert (a["action"], a["project_id"]) == ("unit", one["project_id"])
    assert (b["action"], b["project_id"], b["fits"]) == ("person", "", [one["project_id"], two["project_id"]])
    assert R.why(b["reason"]) != R.WHY_OTHER, "the page has words for this reason"


def test_no_application_is_placed_in_a_unit_without_a_project():
    one, two, both = halves()
    for entries, projects in ((KNOWN, (TOWN,)), (KNOWN, (TOWN, NEW)), ([*KNOWN, approved(V, NEW)], (TOWN,)), ([*BASE, both, entry(U, OPEN_CASE, new=False)], (one, two))):
        assert all(a["placement"]["project_id"] for a in build(entries, projects=projects)["applications"] if a["placement"]["action"] == "unit")


def test_a_new_case_joins_the_unit_by_its_land():
    data = build(KNOWN, [*ROWS, MORE])
    assert numbers(data)["10501011", "11301011", "11401012"] == U and of(data, "11401012")["project_uid"] == U


def test_a_corrected_number_stays_in_its_unit():
    """The page prints 11301019 and not 11301011 any more. Only the name in the ledger still says which land the uid has."""
    data = build([*BASE, entry(U, OPEN_CASE)], [OPEN_CASE._replace(case_id="11301019")])
    assert numbers(data) == {("11301019",): U}


def test_applications_of_one_uid_stay_together_with_different_land():
    other = row("11201011", "500", 9)
    data = build([*BASE, entry(U, OPEN_CASE, other)], [OPEN_CASE, other])
    assert numbers(data) == {("11201011", "11301011"): U}


def test_land_that_fits_two_uids_is_for_a_person():
    entries = [*KNOWN, I.Entry("split", V, (I.application(OPEN_CASE.case_id, OPEN_CASE.district, OPEN_CASE.case_name),),
                               from_uid=U, evidence="manual", why="w", by="b")]
    data = build(entries, [*ROWS, MORE])
    assert numbers(data) == {("10501011",): U, ("11301011",): V, ("11401012",): "", ("10601011",): ""}
    alone = next(u for u in data["pending_units"] if len(u["members"]) == 1 and u["members"][0] == of(data, "11401012")["application_id"])
    assert U in alone["for_a_person"] and V in alone["for_a_person"]


def test_the_order_of_the_units_does_not_depend_on_the_uids():
    first = row("10401011", "200", 3)
    assert list(numbers(build([*BASE, entry(U, OPEN_CASE, OLD_CASE)], [first, *ROWS]))) == list(numbers(build(BASE, [first, *ROWS])))


# ── the draft of the units ───────────────────────────────────────────────────

def test_a_unit_under_review_gets_a_uid_with_its_closed_cases():
    d = units(BASE)
    (e,) = d.entries
    assert (e.action, e.new_unit, held(e), e.evidence, e.gazette_date) == ("assign", True, ["10501011", "11301011"], "land_core", "2026-12-17")
    assert e.why and I.UID.fullmatch(e.project_uid) and e.project_uid != T and d.review == []
    assert numbers(build([*BASE, I.with_author(e, "a person")]))["10501011", "11301011"] == e.project_uid


def test_a_unit_with_a_uid_gets_its_new_case_only():
    assert units(KNOWN).entries == []
    (e,) = units(KNOWN, [*ROWS, MORE]).entries
    assert (e.project_uid, e.new_unit, held(e)) == (U, False, ["11401012"])
    appended(KNOWN, e)


def test_a_closed_unit_with_a_uid_gets_its_new_case_too():
    ended = [OLD_CASE, OPEN_CASE._replace(status=OUT), row("11401012", "300", status=OUT)]
    (e,) = units(KNOWN, ended).entries
    assert held(e) == ["11401012"]


def test_a_corrected_number_gets_no_second_uid():
    (e,) = units([*BASE, entry(U, OPEN_CASE)], [OPEN_CASE._replace(case_id="11301019")]).entries
    assert (e.project_uid, e.new_unit, held(e)) == (U, False, ["11301019"])


@pytest.mark.parametrize("cid", ["11401012", "11301019"])
def test_land_that_the_ledger_holds_for_a_project_is_for_a_person(cid):
    """A person joined 168-3 with 42 parcels to TOWN (step 25). Another number of the same land fits no project by the rule."""
    joined = row("10202232", "168-3", 42, OUT, land="北投區振興段四小段")
    entries = [*BASE, entry(T, joined, new=False, evidence="parcels_most")]
    rows = [joined, joined._replace(case_id=cid, status=OPEN)][cid == "11301019":]        # the old number is printed, or it is gone
    d = units(entries, rows)
    assert d.entries == [] and [(r.case_ids, T in r.reason) for r in d.review] == [((cid,), True)]


#: The newest approval gave TOWN another name, and its parcels do not hold 166-2 any more.
RENAMED = project("166-9", 40, ("2017-01-05", ["166-2", "168-3"], 34, 35, "甲建設股份有限公司"), ("2026-12-01", ["166-9"], 40, 34, "甲建設股份有限公司"))


@pytest.mark.parametrize("entries, rows, projects, uid", [
    ([approved(T, RENAMED)], [row("11401012", "166-2", 50, land="北投區振興段四小段")], (RENAMED,), T),     # an older approval states the land
    ([*BASE, approved(U, NEW)], [OLD_CASE, OPEN_CASE], (TOWN,), U),                                          # the gazette dropped the project
])
def test_land_that_an_approval_of_the_ledger_states_is_for_a_person(entries, rows, projects, uid):
    """The rule places neither case, and no application of the ledger has the land. A new uid would be the second one."""
    assert all(e["placement"]["action"] == "pending" for e in build(entries, rows, projects)["applications"])
    d = units(entries, rows, projects)
    assert d.entries == [] and [uid in r.reason for r in d.review] == [True]
    cid = rows[-1].case_id
    with pytest.raises(I.IdentityError, match=f"{uid}.*--uid"):
        by_hand(entries, cid, rows=rows, projects=projects)
    assert by_hand(entries, cid, "new", rows=rows, projects=projects).new_unit


def test_the_unit_of_a_dropped_project_by_hand():
    entries = [*BASE, approved(U, NEW)]
    e = by_hand(entries, "11301011", U, rows=[OLD_CASE, OPEN_CASE])
    assert (e.project_uid, e.new_unit, held(e)) == (U, False, ["10501011", "11301011"])


def test_a_number_of_two_cases_and_two_applicants_are_for_a_person():
    twin = row("11301011", "9", land="士林區百齡段三小段")
    rival = row("11401012", "300", who="己建設股份有限公司")
    d = units(BASE, [OPEN_CASE, twin])
    assert d.entries == [] and [(r.case_ids, r.name[:3]) for r in d.review] == [(("11301011",), "北投區"), (("11301011",), "士林區")]
    assert all("two cases" in r.reason for r in d.review)
    (r,) = units(BASE, [OPEN_CASE, rival]).review
    assert "two applicants" in r.reason and r.case_ids == ("11301011", "11401012")


def test_a_case_that_the_city_prints_for_other_land_is_not_drafted():
    d = units([*BASE, entry(U, OPEN_CASE)], [row("11301011", "888", 4)])
    assert d.entries == [] and [(r.case_ids, U in r.reason) for r in d.review] == [(("11301011",), True)]


def test_the_projects_are_not_in_this_draft():
    placed = row("11201019", "168-3", 34, land="北投區振興段四小段")
    d = units(BASE, [placed])
    assert d.entries == [] and d.review == []


# ── one unit by hand ─────────────────────────────────────────────────────────

def test_a_doubtful_unit_by_hand():
    rival = row("11401012", "300", who="己建設股份有限公司")
    e = by_hand(BASE, "11401012", rows=[OPEN_CASE, rival])
    assert (e.new_unit, held(e), e.evidence, e.why) == (True, ["11301011", "11401012"], "manual", "")
    with pytest.raises(I.IdentityError, match="no why"):
        I.replay([*BASE, I.with_author(e, "a person")])


def test_a_unit_by_hand_takes_the_stated_uid():
    other = row("11401012", "777", 3)
    e = by_hand(KNOWN, "11401012", U, rows=[*ROWS, other])
    assert (e.action, e.project_uid, e.new_unit, held(e)) == ("assign", U, False, ["11401012"])
    _, entries = appended(KNOWN, e)
    assert numbers(build(entries, [*ROWS, other]))["10501011", "11301011", "11401012"] == U


def test_two_units_by_hand_become_one():
    other = row("11401012", "777", 3)
    entries = [*KNOWN, entry(V, other)]
    e = by_hand(entries, "11401012", U, rows=[*ROWS, other])
    assert (e.action, e.project_uid, e.from_uid, e.members, e.why) == ("merge", U, V, (), "")
    state, entries = appended(entries, e)
    assert state.surviving(V) == U and numbers(build(entries, [*ROWS, other]))["10501011", "11301011", "11401012"] == U


def test_the_new_name_of_a_known_case_by_hand():
    moved = row("11301011", "888", 4)
    e = by_hand([*BASE, entry(U, OPEN_CASE)], "11301011", rows=[moved])
    assert (e.project_uid, e.new_unit, held(e), e.members[0][3]) == (U, False, ["11301011"], I.normal_name(moved.case_name))
    _, entries = appended([*BASE, entry(U, OPEN_CASE)], e)
    assert numbers(build(entries, [moved])) == {("11301011",): U}


@pytest.mark.parametrize("cid, uid, why", [
    ("99999999", "", "no pending unit holds 99999999"), ("10211301", "", "no pending unit holds 10211301"),
    ("11301011", "", "has the uid " + U), ("10601011", W, "no entry made " + W), ("10601011", T, "stands on " + TOWN["project_id"])])
def test_what_a_unit_by_hand_refuses(cid, uid, why):
    rows = [*ROWS, row("10211301", "166-2", 34, land="北投區振興段四小段")]
    with pytest.raises(I.IdentityError, match=why):
        by_hand(KNOWN, cid, uid, rows=rows)


# ── the gazette approves the unit ────────────────────────────────────────────

def test_the_approvals_take_the_uid_of_the_unit():
    """The third fault of the trial: another uid, and nothing went to a person."""
    d = I.draft([TOWN, NEW], I.replay(KNOWN), "2026-12-17")
    (e,) = d.entries
    assert (e.project_uid, e.new_unit, [m[0] for m in e.members], d.review) == (U, False, ["approval"], [])
    state, entries = appended(KNOWN, e)
    assert I.compare([TOWN, NEW], state).settled == {TOWN["project_id"]: T, NEW["project_id"]: U}
    assert "waiting_uid" not in of(build(entries, projects=(TOWN, NEW)), "11301011")["placement"]


def test_the_applications_of_the_same_draft_take_it_too():
    state = I.replay(KNOWN)
    made = I.draft([TOWN, NEW], state, "2026-12-17")
    d = P.draft_applications(apps([*ROWS, MORE], (TOWN, NEW)), [TOWN, NEW], state, made)
    assert [(e.project_uid, held(e)) for e in d.entries] == [(U, ["11401012"])] and d.review == []


def test_a_project_without_a_known_unit_gets_a_new_uid():
    (e,) = I.draft([TOWN, NEW], I.replay(BASE), "").entries
    assert e.new_unit and e.project_uid not in (T, U)


SAME = row("11201011", "301", 5)               # 301 is a parcel of NEW with the count of NEW, and no land core of it


@pytest.mark.parametrize("entries, said", [
    ([*KNOWN, entry(V, SAME)], (U, V)),                             # 振興: 166-2 and 168-3 are two pending units of one project
    ([*BASE, entry(V, SAME)], (V, "one of its parcels")),
    ([*BASE, approved(U, project("300", 5, ("2020-01-01", ["300"], 5, None, WHO), section="文林段三小段")), entry(U, OPEN_CASE, new=False)], (U,)),
])
def test_what_the_draft_of_the_approvals_leaves_to_a_person(entries, said):
    d = I.draft([TOWN, NEW], I.replay(entries), "")
    assert d.entries == [] and [r.project_id for r in d.review] == [NEW["project_id"]]
    assert all(s in d.review[0].reason for s in said)


def test_a_unit_that_fits_two_projects_is_for_a_person():
    twin = copy.deepcopy(NEW)
    twin["project_id"], twin["nodes"][0]["date"] = "北投區-文林段三小段-300地號等6筆", "2026-12-02"
    d = I.draft([TOWN, NEW, twin], I.replay(KNOWN), "")
    assert d.entries == [] and {r.project_id for r in d.review} == {NEW["project_id"], twin["project_id"]}


def test_by_hand_the_person_states_the_uid():
    state = I.replay([*KNOWN, entry(V, SAME)])
    with pytest.raises(I.IdentityError, match=f"{U}.*{V}.*--uid"):
        I.draft_by_hand([TOWN, NEW], state, NEW["project_id"])
    e = I.draft_by_hand([TOWN, NEW], state, NEW["project_id"], uid=V)
    assert (e.action, e.project_uid, e.new_unit, e.why) == ("assign", V, False, "")
    e = I.draft_by_hand([TOWN, NEW], state, NEW["project_id"], uid="new")
    assert e.new_unit and e.project_uid not in (T, U, V)


def test_by_hand_without_a_known_unit_as_before():
    e = I.draft_by_hand([TOWN, NEW], I.replay(BASE), NEW["project_id"])
    assert e.new_unit and [m[0] for m in e.members] == ["approval"]


# ── a merge ──────────────────────────────────────────────────────────────────

BOTH = [*KNOWN, approved(V, NEW)]


def test_the_merge_of_a_unit_into_a_project():
    e = I.draft_by_hand([TOWN, NEW], I.replay(BOTH), NEW["project_id"], uid=U)
    assert (e.action, e.project_uid, e.from_uid, e.members, e.why, e.new_unit) == ("merge", V, U, (), "", False)
    state, entries = appended(BOTH, e)
    data = build(entries, projects=(TOWN, NEW))
    assert of(data, "11301011")["project_uid"] == V and "waiting_uid" not in of(data, "11301011")["placement"]
    assert R.uid_list([TOWN, NEW], state, data)[:2] == ({TOWN["project_id"]: T, NEW["project_id"]: V}, {U: V})


@pytest.mark.parametrize("uid, why", [(W, "no entry made " + W), (T, "stands on " + TOWN["project_id"]), (V, "has the uid " + V + " already"), ("new", "has the uid " + V)])
def test_what_a_merge_refuses(uid, why):
    with pytest.raises(I.IdentityError, match=why):
        I.draft_by_hand([TOWN, NEW], I.replay(BOTH), NEW["project_id"], uid=uid)


def test_a_uid_that_was_merged_away_is_refused():
    gone = I.Entry("merge", T, from_uid=W, why="w", by="b")
    with pytest.raises(I.IdentityError, match=f"{W} was merged into {T}"):
        I.draft_by_hand([TOWN, NEW], I.replay([*BOTH, entry(W, CLOSED), gone]), NEW["project_id"], uid=W)


def test_the_draft_of_the_applications_names_the_merge():
    state = I.replay(BOTH)
    d = P.draft_applications(apps(projects=(TOWN, NEW)), [TOWN, NEW], state, I.draft([TOWN, NEW], state))
    assert d.entries == [] and {(r.project_id, r.case_id) for r in d.review} == {(NEW["project_id"], c) for c in ("10501011", "11301011")}
    assert all(U in r.reason and V in r.reason and "merge" in r.reason for r in d.review)


def test_the_merge_is_named_when_the_uid_of_the_project_stands_on_two():
    """萬隆519 and 萬隆623 had one uid on 2026-12-09, and a pending outline of 519 had another. The build named the merge, and the draft
    did not."""
    one, two, both = halves()
    entries = [*BASE, I.replace(both, project_uid=V), entry(U, OPEN_CASE)]
    state, projects = I.replay(entries), [TOWN, one, two]
    assert R.merges_due(build(entries, projects=projects)) == {one["project_id"]: (V, [U])}
    d = P.draft_applications(apps(projects=projects), projects, state, I.draft(projects, state))
    assert [(r.project_id, U in r.reason and V in r.reason) for r in d.review if r.case_id == "11301011"] == [(one["project_id"], True)]
    e = I.draft_by_hand(projects, state, one["project_id"], uid=U)
    assert (e.action, e.project_uid, e.from_uid) == ("merge", V, U)


def test_joining_a_case_that_has_a_waiting_uid_names_the_merge():
    """Step 25 joins a case of another parcel count. When its unit has a uid, the unit is merged and not one case."""
    outline = row("10202232", "168-3", 42, OUT, land="北投區振興段四小段")
    state = I.replay([*BASE, entry(U, outline)])
    with pytest.raises(I.IdentityError, match=f"{U}.*--uid {U}"):
        P.draft_application_by_hand(apps([outline]), [TOWN], state, TOWN["project_id"], "10202232", "", "parcels_most")


# ── the daily file ───────────────────────────────────────────────────────────

def test_the_file_names_the_uid_of_a_unit():
    """The second fault of the trial: three units of one member, and no report."""
    data, doc, faults = file(KNOWN)
    assert faults == [] and [(u["name"], len(u["members"]), u.get("uid")) for u in doc["units"]] == [
        ("北投區文林段三小段300地號等5筆", 2, U), ("北投區文林段三小段400地號等7筆", 1, None)]
    assert doc["project_uids"] == {TOWN["project_id"]: T}


def test_the_uid_changes_nothing_else_in_the_file():
    _, doc, _ = file(KNOWN)
    _, plain, _ = file(BASE)
    for u in doc["units"]:
        u.pop("uid", None)
    assert doc == plain


def test_between_the_gazette_and_the_append_the_project_has_the_uid():
    """`#uid=` must open right after the approval: this is the question of O13."""
    data, doc, faults = file(KNOWN, projects=(TOWN, NEW))
    assert faults == [] and doc["project_uids"] == {TOWN["project_id"]: T, NEW["project_id"]: U}
    assert all("uid" not in u for u in doc["units"])


def test_a_uid_stands_on_the_project_and_not_on_the_rest_of_its_unit():
    """One case of the unit has other land, so it stays pending. The project goes first."""
    other = row("10601012", "777", 3, OUT)
    _, doc, faults = file([*KNOWN, entry(U, other, new=False)], [*ROWS, other], (TOWN, NEW))
    assert faults == [] and doc["project_uids"][NEW["project_id"]] == U and all("uid" not in u for u in doc["units"])


def test_two_waiting_uids_in_one_project_are_in_doubt():
    entries = [*KNOWN, entry(V, SAME)]
    data = build(entries, [*ROWS, SAME], (TOWN, NEW))
    uids, _, doubtful = R.uid_list([TOWN, NEW], I.replay(entries), data)
    assert uids == {TOWN["project_id"]: T} and doubtful == {NEW["project_id"]: [U, V]}


def test_one_waiting_uid_on_two_new_projects_is_in_doubt():
    second = project("500", 9, ("2026-12-02", ["500"], 9, None, WHO), section="文林段三小段")
    other = row("11201011", "500", 9)
    entries = [*KNOWN, entry(U, other, new=False)]
    uids, _, doubtful = R.uid_list([TOWN, NEW, second], I.replay(entries), build(entries, [*ROWS, other], (TOWN, NEW, second)))
    assert uids == {TOWN["project_id"]: T} and doubtful == {NEW["project_id"]: [U], second["project_id"]: [U]}


def test_the_note_names_a_merge_that_is_due():
    data = build(BOTH, projects=(TOWN, NEW))
    due = R.merges_due(data)
    assert due == {NEW["project_id"]: (V, [U])}
    said = R.uid_note({}, due)
    assert all(s in said for s in (NEW["project_id"], U, V, "merge")) and "\n" not in said
    assert R.merges_due(build(KNOWN, projects=(TOWN, NEW))) == {} and R.uid_note({}, {}) == ""


def test_a_case_with_other_land_keeps_the_link_of_its_uid():
    """The only case of the uid is for a person now. The kept link must still open its row."""
    _, doc, faults = file([*BASE, entry(U, OPEN_CASE)], [row("11301011", "888", 4)])
    assert faults == [] and [(len(u["members"]), u.get("uid")) for u in doc["units"]] == [(1, U)]
    _, doc, faults = file(KNOWN, [OLD_CASE, row("11301011", "888", 4)])
    assert faults == [] and {u["name"][-8:]: u.get("uid", "") for u in doc["units"]} == {"300地號等6筆": U, "888地號等4筆": ""}


def test_the_check_finds_a_uid_that_stands_twice_and_a_placement_without_a_project():
    data, doc, _ = file(KNOWN)
    recs = R.records(data, [TOWN], {}, platform_answers.Store(()))
    twice = copy.deepcopy(doc)
    twice["units"][1]["uid"] = U
    assert any(U in p and "twice" in p for p in R.problems(data, [TOWN], recs, twice))
    twice = copy.deepcopy(doc)
    twice["project_uids"][TOWN["project_id"]] = U
    assert any(U in p for p in R.problems(data, [TOWN], recs, twice))
    broken = copy.deepcopy(data)
    of(broken, "11301011")["placement"].update(action="unit", project_id="")
    assert any("11301011" in p and "no project" in p for p in R.problems(broken, [TOWN], recs, doc))


# ── the command ──────────────────────────────────────────────────────────────

@pytest.fixture
def town(tmp_path):
    """A payload, a reading and a ledger, and the command over them."""
    from urtpe import new_cases
    pages = {d: [list(r) for r in ROWS if r.district == d] or [[d, "08000001", "擬訂某案", "", "", "無"]] for d in new_cases.DISTRICTS}
    (tmp_path / "reading.json").write_text(json.dumps(D.make_reading(pages, SEEN), ensure_ascii=False), encoding="utf-8")
    ledger = tmp_path / "l" / "i.jsonl"
    IdentityLedger(ledger).append(BASE)

    def run(*args, projects=(TOWN,)):
        (tmp_path / "p.json").write_text(json.dumps({"published_date": "2026-12-17", "projects": list(projects)}, ensure_ascii=False), encoding="utf-8")
        code = ("import sys; from urtpe import new_cases; new_cases.MIN_COVERAGE = 0; sys.path.insert(0, 'scripts'); "
                "import identity_ledger; sys.exit(identity_ledger.main(sys.argv[1:]))")
        return subprocess.run([sys.executable, "-c", code, "--payload", str(tmp_path / "p.json"), "--ledger", str(ledger), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8", cwd=ROOT)

    run.reading, run.out, run.ledger = tmp_path / "reading.json", tmp_path / "draft.jsonl", ledger
    return run


def test_from_the_draft_of_a_unit_to_its_approval(town):
    before = town.ledger.read_bytes()
    r = town("draft", "--units", "--reading", town.reading, "--out", town.out)
    assert r.returncode == 0 and "1 entries" in r.stderr, r.stderr
    assert town.ledger.read_bytes() == before
    (e,) = load_entries(town.out)
    assert held(e) == ["10501011", "11301011"]
    assert town("append", town.out, "--by", "a person").returncode == 0
    r = town("status")
    assert "uids that stand on no project: 1" in r.stdout
    r = town("draft", "--units", "--reading", town.reading, "--out", town.out)
    assert r.returncode == 0 and load_entries(town.out) == []
    r = town("draft", "--out", town.out, projects=(TOWN, NEW))                      # the gazette approves the land
    (approval,) = load_entries(town.out)
    assert (approval.project_uid, approval.new_unit) == (e.project_uid, False)
    assert town("append", town.out, "--by", "a person", projects=(TOWN, NEW)).returncode == 0
    assert "uids that stand on no project: 0" in town("status", projects=(TOWN, NEW)).stdout


def test_a_merge_by_the_command(town):
    IdentityLedger(town.ledger).append([entry(U, OLD_CASE, OPEN_CASE), approved(V, NEW)])
    r = town("draft", "--project", NEW["project_id"], "--uid", U, "--out", town.out, projects=(TOWN, NEW))
    assert r.returncode == 0, r.stderr
    (e,) = load_entries(town.out)
    assert (e.action, e.project_uid, e.from_uid) == ("merge", V, U)
    assert town("append", town.out, "--by", "a person").returncode == 1, "an entry without a reason"
    town.out.write_text(dump_entries([I.replace(e, why="the gazette widened the project")]), encoding="utf-8")
    assert town("append", town.out, "--by", "a person").returncode == 0


@pytest.mark.parametrize("args, why", [
    (("--units",), "--units needs --reading"), (("--units", "--reading", "R", "--project", "x"), "--units"), (("--units", "--reading", "R", "--only", "x"), "--units"),
    (("--uid", U), "--uid needs"), (("--units", "--reading", "R", "--uid", U), "--uid needs"),
    (("--units", "--reading", "R", "--application", "11301011", "--strength", "parcel_named"), "--strength")])
def test_options_that_do_not_go_together(town, args, why):
    r = town("draft", *(town.reading if a == "R" else a for a in args))
    assert r.returncode == 1 and why in r.stderr and "Traceback" not in r.stderr


def test_a_unit_by_hand_by_the_command(town):
    r = town("draft", "--units", "--reading", town.reading, "--application", "10601011", "--out", town.out)
    assert r.returncode == 0, r.stderr
    (e,) = load_entries(town.out)
    assert (held(e), e.why, e.new_unit) == (["10601011"], "", True)
