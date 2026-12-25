# -*- coding: utf-8 -*-
"""A draft for named units, with their applications (openspec change draft-named-units, board item O7).

Real rows and trimmed projects of 2026-12-24. Every ledger here is a temporary file."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from urtpe import applications as A
from urtpe import identity as I
from urtpe import pending as P
from urtpe import pending_dataset as D
from urtpe.identity_store import IdentityLedger, load_entries

ROOT = Path(__file__).resolve().parents[1]
FROZEN = json.loads((ROOT / "tests/fixtures/application_units.json").read_text(encoding="utf-8"))
PROJECTS = FROZEN["projects"]
ROWS = [A.DistrictRow(*r) for r in FROZEN["rows"]]
APPS = A.applications(ROWS, PROJECTS)
NINE = ("北投區-大業段三小段-184-1地號等10筆", "南港區-玉成段二小段-253-1地號等16筆", "內湖區-文德段二小段-232地號等4筆",
        "內湖區-東湖段一小段-14-2地號等1筆", "大同區-雙連段三小段-98地號等25筆", "松山區-寶清段二小段-353-2地號等21筆",
        "松山區-敦化段二小段-449-12地號等28筆", "大安區-仁愛段一小段-92地號等11筆", "大安區-仁愛段五小段-480地號等2筆")
WENDE, BAOQING, DUNHUA, RENAI1, RENAI5 = NINE[2], NINE[5], NINE[6], NINE[7], NINE[8]
WANLONG = "文山區-萬隆段二小段-623地號等1筆"
FOR_A_PERSON = {("11509011", DUNHUA), ("11509014", BAOQING), ("11509015", BAOQING), ("11510016", RENAI5), ("11505026", RENAI1)}


def nodes(pid):
    return next(p["nodes"] for p in PROJECTS if p["project_id"] == pid)


def approvals(pid):
    return {I.approval(n) for n in nodes(pid)}


def empty():
    return I.replay([])


def signed(entries, why=""):
    return [I.replace(I.with_author(e, "a person"), why=e.why or why) for e in entries]


def draft(only=NINE, state=None, apps=APPS):
    state = state or empty()
    made = I.draft(PROJECTS, state, "2026-12-17", only=only)
    return made, P.draft_applications(apps, PROJECTS, state, made, only=only, gazette_date="2026-12-17")


# ── the filter ───────────────────────────────────────────────────────────────

def test_only_the_named_units_are_drafted():
    made, _ = draft((WENDE,))
    (e,) = made.entries
    assert set(e.members) == approvals(WENDE) and made.review == []


def test_a_named_unit_is_still_compared_with_every_project():
    made, _ = draft((WANLONG,))
    assert {r.project_id for r in made.review} == {WANLONG}
    assert {r.recno for r in made.review if "萬隆段二小段-519" in r.reason} == {983, 423}


def test_a_mistyped_project_is_refused():
    with pytest.raises(I.IdentityError, match="no project"):
        draft((WENDE, "內湖區-文德段二小段-233地號等4筆"))


# ── the applications ─────────────────────────────────────────────────────────

def test_the_nine_units_leave_five_applications_to_a_person():
    made, apps = draft()
    assert made.review == [] and len(made.entries) == len(NINE)
    assert {m for e in made.entries for m in e.members} == set().union(*map(approvals, NINE))
    assert {(r.case_id, r.project_id) for r in apps.review} == FOR_A_PERSON
    drafted = {m[1] for e in apps.entries for m in e.members}
    assert {"10405044", "11508005", "11509024", "11511007", "11511010"} <= drafted
    assert not drafted & {c for c, _ in FOR_A_PERSON}
    assert all(e.evidence == "land_core" and e.why and not e.new_unit and not e.by for e in apps.entries)
    # an ended application is a part of the history too
    assert "09711181" in drafted


def test_a_unit_gets_one_entry_for_its_approvals_and_one_for_its_applications():
    made, apps = draft((WENDE,))
    (unit,), (more,) = made.entries, apps.entries
    assert unit.new_unit and more.project_uid == unit.project_uid
    assert {m[0] for m in unit.members} == {"approval"} and {m[0] for m in more.members} == {"application"}
    assert I.replay(signed([unit, more])).uid_of(more.members[0]) == unit.project_uid


def test_the_evidence_for_a_person_names_the_applicant_and_the_other_number():
    _, apps = draft()
    by = {r.case_id: r for r in apps.review}
    assert by["11509011"].applicant == by["11509011"].implementer == "金朋建設股份有限公司"
    assert "two cases" in by["11509011"].reason and by["11509011"].known_as == ("11510011",)
    assert "11510009" in by["11505026"].reason and by["11505026"].applicant == "德運建設股份有限公司 嗎"
    assert by["11505026"].applicant_agrees == "different" and by["11510016"].applicant_agrees == "same"


def test_a_second_draft_after_the_append_is_empty_but_for_a_person():
    made, apps = draft()
    state = I.replay(signed([*made.entries, *apps.entries]))
    again, more = draft(state=state)
    assert again.entries == [] and more.entries == []
    assert {(r.case_id, r.project_id) for r in more.review} == FOR_A_PERSON


def test_a_new_application_joins_the_known_uid():
    made, apps = draft((WENDE,))
    state = I.replay(signed([*made.entries, *apps.entries]))
    new = APPS[0].rows[0]._replace(district="內湖區", case_id="11512001", case_name="變更(第三次)臺北市內湖區文德段二小段232地號等4筆土地都市更新事業計畫案")
    _, more = draft((WENDE,), state, A.applications([*ROWS, new], PROJECTS))
    (e,) = more.entries
    assert e.project_uid == made.entries[0].project_uid and [m[1] for m in e.members] == ["11512001"]


def test_an_application_of_a_unit_without_a_uid_goes_to_a_person():
    apps = P.draft_applications(APPS, PROJECTS, empty(), I.Draft(), only=(WENDE,), gazette_date="2026-12-17")
    assert apps.entries == [] and apps.review and all(r.project_id == WENDE for r in apps.review)


def test_a_fit_by_a_parcel_only_goes_to_a_person():
    unit = {"project_id": "中正區-甲段-1地號等2筆", "links": {}, "anchor_recno": 1, "member_recnos": [1], "nodes": [
        {"recno": 1, "date": "2020-01-01", "section": "甲段", "first_parcel": "1", "case_name": "擬訂臺北市中正區甲段1地號等2筆土地都市更新事業計畫案", "land": "",
         "parcels": ["1", "5"], "land_count": 2, "orig_count": None, "implementer": "甲"}]}
    apps = A.applications([A.DistrictRow("中正區", "11001011", "變更臺北市中正區甲段5地號等2筆土地都市更新事業計畫案", "", "甲", "無")])
    made = I.draft([unit], empty())
    got = P.draft_applications(apps, [unit], empty(), made)
    assert got.entries == [] and "parcel" in got.review[0].reason


def test_no_pending_application_is_drafted():
    _, apps = draft()
    members = {m[1] for e in apps.entries for m in e.members} | {r.case_id for r in apps.review}
    assert not members & {"11510012", "11509013", "11412065", "11505010"}


# ── one application by hand ──────────────────────────────────────────────────

def test_a_person_drafts_one_application_without_a_reason():
    made, _ = draft((DUNHUA,))
    state = I.replay(signed(made.entries))
    e = P.draft_application_by_hand(APPS, PROJECTS, state, DUNHUA, "11509011")
    assert (e.project_uid, e.new_unit, e.evidence, e.why) == (made.entries[0].project_uid, False, "manual", "")
    assert len(e.members) == 1 and e.members[0][2] == "松山區" and "敦化段" in e.members[0][3]
    with pytest.raises(I.IdentityError, match="no why"):
        I.replay([*signed(made.entries), I.with_author(e, "a person")])


@pytest.mark.parametrize("pid, case_id, why", [
    (DUNHUA, "11509011", "no uid"), (WENDE, "11509011", "no application 11509011"), (WENDE, "99999999", "no application")])
def test_a_by_hand_draft_that_is_not_one_is_refused(pid, case_id, why):
    made, _ = draft((WENDE,))
    with pytest.raises(I.IdentityError, match=why):
        P.draft_application_by_hand(APPS, PROJECTS, I.replay(signed(made.entries)), pid, case_id)


def test_an_application_with_a_uid_is_not_drafted_again():
    made, _ = draft((DUNHUA,))
    entries = signed(made.entries)
    e = P.draft_application_by_hand(APPS, PROJECTS, I.replay(entries), DUNHUA, "11509011")
    with pytest.raises(I.IdentityError, match="has"):
        P.draft_application_by_hand(APPS, PROJECTS, I.replay([*entries, *signed([e], "read it")]), DUNHUA, "11509011")


# ── acceptance: the command, a temporary ledger and the dataset ──────────────

def test_the_nine_units_from_the_draft_to_the_dataset(tmp_path, monkeypatch):
    from urtpe import new_cases
    monkeypatch.setattr(new_cases, "MIN_COVERAGE", 0)       # the fixture has a part of each page
    pages = {d: [list(r) for r in ROWS if r.district == d] or [[d, "08000001", "擬訂某案", "", "", "無"]] for d in new_cases.DISTRICTS}
    reading, payload = tmp_path / "reading.json", tmp_path / "p.json"
    reading.write_text(json.dumps(D.make_reading(pages, "2026-12-24T07:33:00+08:00"), ensure_ascii=False), encoding="utf-8")
    payload.write_text(json.dumps({"published_date": "2026-12-17", "projects": PROJECTS}, ensure_ascii=False), encoding="utf-8")
    ledger, out = tmp_path / "l" / "i.jsonl", tmp_path / "draft.jsonl"

    def run(*args):
        code = ("import sys; from urtpe import new_cases; new_cases.MIN_COVERAGE = 0; sys.path.insert(0, 'scripts'); "
                "import identity_ledger; sys.exit(identity_ledger.main(sys.argv[1:]))")
        return subprocess.run([sys.executable, "-c", code, "--payload", str(payload), "--ledger", str(ledger), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8", cwd=ROOT)

    only = [x for pid in NINE for x in ("--only", pid)]
    r = run("draft", *only, "--reading", reading, "--out", out)
    assert r.returncode == 0, r.stderr
    assert not ledger.exists() and all(c in r.stderr for c, _ in FOR_A_PERSON) and "金朋建設股份有限公司" in r.stderr
    assert run("append", out, "--by", "a person").returncode == 0
    assert "projects with one uid: 9\n" in run("status").stdout
    before = ledger.read_bytes()
    hand = tmp_path / "hand.jsonl"
    r = run("draft", "--project", DUNHUA, "--reading", reading, "--application", "11509011", "--out", hand)
    assert r.returncode == 0, r.stderr
    assert run("append", hand, "--by", "a person").returncode == 1 and ledger.read_bytes() == before
    assert len(load_entries(hand)) == 1
    data = D.build(D.rows_of(json.loads(reading.read_text(encoding="utf-8")), PROJECTS), PROJECTS, IdentityLedger(ledger).state(),
                   observed_at="2026-12-24T07:33:00+08:00", source={})
    by = {(e["case_id"], e["district"]): e for e in data["applications"]}
    assert by["11511010", "內湖區"]["placement"]["reason"] == "identity ledger" and by["11511010", "內湖區"]["project_uid"]
    assert by["11509011", "松山區"]["placement"]["action"] == "person"
    assert data["not_printed_any_more"] == [] and not any(e["placement"].get("rule_disagrees") for e in data["applications"])


@pytest.mark.parametrize("args", [
    ("draft", "--application", "11509011"), ("draft", "--project", DUNHUA, "--application", "11509011"),
    ("draft", "--project", DUNHUA, "--only", DUNHUA)])
def test_options_that_do_not_go_together_are_refused(tmp_path, args):
    payload = tmp_path / "p.json"
    payload.write_text(json.dumps({"projects": PROJECTS}, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "scripts/identity_ledger.py"), "--payload", str(payload), "--ledger",
                        str(tmp_path / "i.jsonl"), *args], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode != 0 and r.stdout == ""
