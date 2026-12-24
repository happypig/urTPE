# -*- coding: utf-8 -*-
"""The key of an application is its number and its 行政區 (openspec change application-key, board item O14).

Real rows and trimmed projects of 2026-12-24. Every ledger here is a temporary file, and no count of live data is pinned."""
from __future__ import annotations

import copy
import json

import pytest

from scripts import pending_applications as CLI
from tests.test_pending_dataset import DUNHUA, PAGES, PROJECTS, RENAI5, SEEN, City, reading
from urtpe import applications as A
from urtpe import identity as I
from urtpe import pending as P
from urtpe import pending_daily as Y
from urtpe import pending_dataset as D
from urtpe.identity_store import IdentityLedger, load_entries

U, V = "u-aaaaaaaaaa", "u-bbbbbbbbbb"
WENDE = "內湖區-文德段二小段-232地號等4筆"
NAME = "擬訂臺北市%s土地都市更新事業計畫案"
W232, ELSEWHERE = NAME % "內湖區文德段二小段232地號等4筆", NAME % "內湖區丁段9地號等2筆"


def rows(pages=PAGES):
    return [A.DistrictRow(*r) for found in pages.values() for r in found]


def printed(case_id, district, pages=PAGES):
    (r,) = [r for r in pages[district] if r[1] == case_id]
    return r


def pages_with(case_id, district, **new):
    """The pages with another name for one row, or with a second row for its number."""
    pages = copy.deepcopy(PAGES)
    r = printed(case_id, district, pages)
    if "name" in new:
        r[2] = new["name"]
    if "second" in new:
        pages[district].append([district, case_id, new["second"], "別的街廓", "乙建設", "業已提出申請審查"])
    return pages


def app(case_id, district, pages=PAGES):
    (a,) = [a for a in A.applications(rows(pages), PROJECTS) if (a.case_id, a.district) == (case_id, district)]
    return a


def row(case_id, district, name, status="無"):
    return A.DistrictRow(district, case_id, name, "", "甲", status)


def nodes(pid):
    return next(p["nodes"] for p in PROJECTS if p["project_id"] == pid)


def unit(pid, *members, uid=U, **kw):
    kw = {"new_unit": True, "evidence": "manual", "why": "read the rows", "by": "a person", **kw}
    return I.Entry("assign", uid, (*dict.fromkeys(I.approval(n) for n in nodes(pid)), *members), **kw)


def old_line(entry):
    """The line of an entry as it was written before this change."""
    data = entry.to_json()
    for m in data["members"]:
        m.pop("district", None)
    return json.dumps(data, ensure_ascii=False) + "\n"


def dataset(entries=(), pages=PAGES):
    return D.build(D.rows_of(reading(pages), PROJECTS), PROJECTS, I.replay(list(entries)), observed_at=SEEN, source={})


def entry(data, case_id, district):
    (e,) = [e for e in data["applications"] if (e["case_id"], e["district"]) == (case_id, district)]
    return e


# ── the key ──────────────────────────────────────────────────────────────────

def test_a_corrected_name_keeps_the_id():
    old, new = app("11511010", "內湖區"), app("11511010", "內湖區", pages_with("11511010", "內湖區", name=ELSEWHERE))
    assert old.case_name != new.case_name and old.application_id == new.application_id
    assert I.replay([unit(WENDE, old.member)]).uid_of(new.member) == U


def test_the_district_is_the_one_of_the_page():
    a, b = A.applications([row("08911041", "中正區", "公館地區都市更新案"), row("08911041", "大安區", "公館地區都市更新案")])
    assert (a.district, b.district) == ("中正區", "大安區") and a.application_id != b.application_id
    assert a.conflict == b.conflict == ("公館地區都市更新案",)


def test_a_call_in_the_old_form_fails():
    with pytest.raises(TypeError):
        I.application("11511010", W232)


# ── the ledger ───────────────────────────────────────────────────────────────

def test_a_written_entry_holds_the_district_and_the_name(tmp_path):
    ledger = IdentityLedger(tmp_path / "i.jsonl")
    ledger.append([unit(DUNHUA, app("11509011", "松山區").member)])
    (m,) = [m for m in json.loads(ledger.path.read_text(encoding="utf-8"))["members"] if m["kind"] == "application"]
    assert m == {"kind": "application", "case_id": "11509011", "district": "松山區", "case_name": app("11509011", "松山區").case_name}
    assert ledger.read()[0].members[-1] == app("11509011", "松山區").member


def test_an_old_entry_still_gives_its_unit(tmp_path):
    ledger = IdentityLedger(tmp_path / "i.jsonl")
    ledger.path.write_text(old_line(unit(DUNHUA, app("11509011", "松山區").member)), encoding="utf-8", newline="\n")
    before = ledger.path.read_bytes()
    assert b'"district"' not in before
    state = ledger.state()
    assert state.uid_of(app("11509011", "松山區").member) == U and state.uid_of(app("11509011", "大同區").member) is None
    assert ledger.path.read_bytes() == before
    ledger.append([I.Entry("assign", U, (app("11511010", "內湖區").member,), evidence="manual", why="w", by="b")])
    first, second = ledger.path.read_bytes().splitlines(keepends=True)
    assert first == before and '"district": "內湖區"' in second.decode("utf-8")
    assert {ledger.state().uid_of(a.member) for a in (app("11509011", "松山區"), app("11511010", "內湖區"))} == {U}


@pytest.mark.parametrize("name", ["公館地區都市更新案", "擬訂臺北市大安區與中正區某段1地號等2筆案", "", None])
def test_an_old_entry_without_a_clear_district_stops_the_reader(tmp_path, name):
    ledger = IdentityLedger(tmp_path / "i.jsonl")
    ledger.append([unit(WENDE)])
    data = unit(WENDE).to_json()
    data["members"] = [{"kind": "application", "case_id": "08911041", "case_name": name}]
    with ledger.path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(data, ensure_ascii=False) + "\n")
    with pytest.raises(I.IdentityError, match="line 2"):
        ledger.read()


def test_an_old_draft_is_appended_in_the_new_form(tmp_path):
    draft, ledger = tmp_path / "draft.jsonl", IdentityLedger(tmp_path / "i.jsonl")
    draft.write_text(old_line(unit(DUNHUA, app("11509011", "松山區").member)), encoding="utf-8")
    ledger.append(load_entries(draft))
    assert '"district": "松山區"' in ledger.path.read_text(encoding="utf-8")


@pytest.mark.parametrize("member", [
    ("application", "11509011", "松山區"), ("application", "11509011", "松山區", ""), ("application", "11509011", "松山區", None),
    ("application", "11509011", "", "擬訂甲案"), ("application", "11509011", "松山", "擬訂甲案"),
    ("application", "11509011", "擬訂甲案", "松山區"), ("application", "9210152", "松山區", "擬訂甲案"),
    ("application", "11509011", "松山區", "擬訂 甲案"), ("application", "11010261", "大安區", "第522次審議會")])
def test_an_entry_that_does_not_name_an_application_is_refused(member):
    with pytest.raises(I.IdentityError):
        I.replay([I.Entry("assign", U, (member,), new_unit=True, evidence="manual", why="w", by="b")])


def test_one_application_has_one_uid_under_any_name():
    one = app("11511010", "內湖區").member
    with pytest.raises(I.IdentityError, match=U):
        I.replay([unit(WENDE, one), unit(RENAI5, I.application("11511010", "內湖區", ELSEWHERE), uid=V)])


def test_a_split_takes_an_application_by_its_key():
    a, b = app("11511010", "內湖區").member, app("11509011", "松山區").member
    whole = I.Entry("assign", U, (a, b), new_unit=True, evidence="manual", why="w", by="b")
    renamed = I.application("11511010", "內湖區", W232)
    split = I.Entry("split", V, (renamed,), from_uid=U, evidence="manual", why="w", by="b")
    state = I.replay([whole, split])
    assert (state.uid_of(a), state.uid_of(b)) == (V, U)
    with pytest.raises(I.IdentityError, match="every approval"):
        I.replay([whole, I.replace(split, members=(renamed, b))])


# ── two names under one number and one district ───────────────────────────────

TWO = pages_with("11511010", "內湖區", second=ELSEWHERE)


def test_two_names_are_one_flagged_application():
    a = app("11511010", "內湖區", TWO)
    assert len(a.rows) == 2 and a.names == (printed("11511010", "內湖區")[2], ELSEWHERE)
    assert len(A.applications(rows(TWO))) == len(A.applications(rows()))
    placed = P.Places(PROJECTS).place(a)
    assert (placed.action, placed.project_id) == ("person", "") and WENDE in placed.fits and "two" in placed.reason


@pytest.mark.parametrize("first", [True, False])
def test_two_names_are_for_a_person_also_when_the_ledger_holds_the_number(first):
    pages = copy.deepcopy(TWO)
    if not first:
        pages["內湖區"].reverse()
    for entries, uid in (((), None), ((unit(WENDE, app("11511010", "內湖區").member),), U)):
        data = dataset(entries, pages)
        e = entry(data, "11511010", "內湖區")
        assert (e["placement"]["action"], e["placement"]["project_id"], e["project_uid"], e["application_date"]) == ("person", "", "", "")
        assert "two_case_names" in e["flags"] and {r["case_name"] for r in e["printed"]} == {printed("11511010", "內湖區")[2], ELSEWHERE}
        assert (e["placement"].get("ledger") or {}).get("project_uid") == uid
        assert not [u for u in data["pending_units"] if e["application_id"] in u["members"]]
        same = {(x["case_id"], x["district"]): x["placement"] for x in dataset(entries)["applications"]}
        assert all(x["placement"] == same[x["case_id"], x["district"]] for x in data["applications"] if x is not e)


def test_two_names_are_never_drafted():
    apps = A.applications(rows(TWO), PROJECTS)
    state = I.replay([unit(WENDE)])
    got = P.draft_applications(apps, PROJECTS, state, I.Draft(), only=(WENDE,))
    assert "11511010" not in [m[1] for e in got.entries for m in e.members]
    assert "11511010" in [r.case_id for r in got.review if r.project_id == WENDE]
    with pytest.raises(I.IdentityError, match="two"):
        P.draft_application_by_hand(apps, PROJECTS, state, WENDE, "11511010")


@pytest.mark.parametrize("statuses", [("業已提出申請審查", "無"), ("無", "業已提出申請審查"), ("業已提出申請審查", "實施者自行撤回")])
def test_a_second_row_does_not_hide_a_case_under_review(statuses):
    (a,) = A.applications([row("10900001", "大安區", NAME % f"大安區乙段{i}地號等2筆", s) for i, s in enumerate(statuses, 1)])
    assert a.under_review and not a.ended


def test_a_space_makes_no_second_name():
    a = app("11511010", "內湖區", pages_with("11511010", "內湖區", second=printed("11511010", "內湖區")[2].replace("內湖區", "內湖區 ")))
    assert len(a.rows) == 2 and len(a.names) == 1


def test_a_label_beside_a_case_is_not_left_out():
    (a,) = A.applications([row("11011301", "大安區", "516次審議會"), row("11011301", "大安區", NAME % "大安區乙段1地號等2筆")])
    assert not a.meeting_label and len(a.names) == 2 and A.part([a]).meeting_labels == ()


# ── the land of the name ─────────────────────────────────────────────────────

SAME = [(W232, "變更(第二次)臺北市內湖區文德段二小段232地號等5筆(原4筆)土地都市更新權利變換計畫案"), (W232, W232.replace("臺北市", "台北市")),
        ("公館地區都市更新案", "公館 地區都市更新案")]
OTHER = [(W232, ELSEWHERE), (W232, W232.replace("232", "232-4")), (W232, W232.replace("二小段", "三小段")),
         ("公館地區都市更新案", "公館地區都市更新事業計畫案"), (W232, "內湖區都市更新案"), ("內湖區都市更新案", W232)]


@pytest.mark.parametrize("a,b,same", [(*p, True) for p in SAME] + [(*p, False) for p in OTHER])
def test_what_is_the_same_land(a, b, same):
    assert A.same_land(a, b) is same


def test_a_new_stage_of_the_same_land_keeps_the_uid():
    e = entry(dataset([unit(WENDE, app("11511010", "內湖區").member)], pages_with("11511010", "內湖區", name=SAME[0][1])), "11511010", "內湖區")
    assert (e["project_uid"], e["placement"]["reason"], e["placement"]["project_id"]) == (U, "identity ledger", WENDE)
    assert "ledger" not in e["placement"] and e["case_name"] == SAME[0][1]


REUSED = pages_with("11511010", "內湖區", name=ELSEWHERE)


def test_a_number_that_names_other_land_does_not_take_the_uid():
    held = app("11511010", "內湖區")
    e = entry(dataset([unit(WENDE, held.member)], REUSED), "11511010", "內湖區")
    assert (e["placement"]["action"], e["placement"]["project_id"], e["project_uid"]) == ("person", "", "")
    assert e["placement"]["ledger"] == {"project_uid": U, "case_name": I.normal_name(held.case_name)} and WENDE in e["placement"]["fits"]


def test_other_land_is_listed_for_a_person_and_confirmed_by_hand():
    apps, first = A.applications(rows(REUSED), PROJECTS), unit(WENDE, app("11511010", "內湖區").member)
    state = I.replay([first])
    got = P.draft_applications(apps, PROJECTS, state, I.Draft(), only=(WENDE,))
    assert "11511010" not in [m[1] for e in got.entries for m in e.members]
    (r,) = [r for r in got.review if r.case_id == "11511010"]
    assert r.project_id == WENDE and I.normal_name(printed("11511010", "內湖區")[2]) in r.reason
    drafted = P.draft_application_by_hand(apps, PROJECTS, state, WENDE, "11511010")
    assert (drafted.project_uid, drafted.new_unit, drafted.why) == (U, False, "")
    entries = [first, I.replace(I.with_author(drafted, "a person"), why="the city corrected the parcel")]
    e = entry(dataset(entries, REUSED), "11511010", "內湖區")
    assert (e["project_uid"], e["placement"]["reason"]) == (U, "identity ledger")
    # the latest name counts, so the old one is a question again
    assert entry(dataset(entries), "11511010", "內湖區")["project_uid"] == ""


def test_other_land_is_listed_also_when_its_unit_is_on_no_project():
    """A unit of applications only is on no project, and the new land can fit none: the draft must still say it."""
    apps = A.applications(rows(REUSED), PROJECTS)
    state = I.replay([I.Entry("assign", U, (app("11511010", "內湖區").member,), new_unit=True, evidence="manual", why="w", by="b")])
    (r,) = [r for r in P.draft_applications(apps, PROJECTS, state, I.Draft()).review if r.case_id == "11511010"]
    assert (r.project_id, r.implementer, r.applicant_agrees) == ("", "", "unknown") and U in r.reason
    # a draft of named projects is about these only
    assert "11511010" not in [r.case_id for r in P.draft_applications(apps, PROJECTS, state, I.Draft(), only=(WENDE,)).review]


def test_other_land_of_another_unit_is_not_confirmed_by_hand():
    apps = A.applications(rows(REUSED), PROJECTS)
    state = I.replay([unit(WENDE, app("11511010", "內湖區").member), unit(DUNHUA, uid=V)])
    with pytest.raises(I.IdentityError):
        P.draft_application_by_hand(apps, PROJECTS, state, DUNHUA, "11511010")


# ── an application that is not printed any more ──────────────────────────────

def test_a_renamed_application_is_not_lost():
    state = I.replay([unit(WENDE, app("11511010", "內湖區").member)])
    assert A.lost(A.applications(rows(pages_with("11511010", "內湖區", name=SAME[0][1]))), state) == []


def test_a_case_that_moved_to_another_district_is_named_there():
    old = app("11511010", "內湖區")
    pages = copy.deepcopy(PAGES)
    pages["內湖區"].remove(printed("11511010", "內湖區", pages))
    pages["南港區"].append(["南港區", *old.rows[0][1:]])
    (x,) = A.lost(A.applications(rows(pages)), I.replay([unit(WENDE, old.member)]))
    assert (x.member, x.uid, x.now_under) == (old.member, U, (("11511010", "南港區", ""),))


# ── two readings ─────────────────────────────────────────────────────────────

def test_other_land_under_one_number_is_marked():
    (c,) = Y.compare(rows(), rows(REUSED))
    assert (c["kind"], c["other_land"]) == ("changed", True) and c["fields"]["case_name"]["to"] == ELSEWHERE
    (c,) = Y.compare(rows(), rows(pages_with("11511010", "內湖區", name=SAME[0][1])))
    assert c["kind"] == "changed" and "other_land" not in c


def test_a_second_name_under_one_number_is_marked():
    (c,) = Y.compare(rows(), rows(TWO))
    assert (c["kind"], c["other_land"]) == ("changed", True) and ELSEWHERE in c["fields"]["case_name"]["to"]


# ── the command ──────────────────────────────────────────────────────────────

def test_the_build_names_a_number_that_has_other_land(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(CLI, "PAUSE", 0)
    payload, ledger = tmp_path / "data" / "projects.json", IdentityLedger(tmp_path / "l" / "i.jsonl")
    payload.parent.mkdir()
    payload.write_text(json.dumps({"published_date": "2026-12-17", "projects": PROJECTS}, ensure_ascii=False), encoding="utf-8")
    ledger.append([unit(WENDE, app("11511010", "內湖區").member)])
    before = ledger.path.read_bytes()
    common = ["--payload", str(payload), "--ledger", str(ledger.path), "--out", str(tmp_path / "pending")]
    assert CLI.main([*common, "read"], fetch=City(REUSED)) == 0 and CLI.main([*common, "build"]) == 0
    out = capsys.readouterr().out
    (line,) = [x for x in out.splitlines() if "11511010" in x and U in x]
    assert ELSEWHERE in line and "文德段二小段232" in line and ledger.path.read_bytes() == before
