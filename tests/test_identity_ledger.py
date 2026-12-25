# -*- coding: utf-8 -*-
"""The identity of a renewal unit (openspec change identity-ledger, board item O1)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from urtpe import identity as I
from urtpe.identity_store import IdentityLedger

ROOT = Path(__file__).resolve().parents[1]
FROZEN = json.loads((ROOT / "tests/fixtures/identity_payloads.json").read_text(encoding="utf-8"))
A, B, C = "u-aaaaaaaaaa", "u-bbbbbbbbbb", "u-cccccccccc"


def m(core, day="2020-01-01"):
    return ("approval", core, day)


X, Y, Z = m("中正區甲段1地號等2筆"), m("中正區甲段1地號等2筆", "2021-01-01"), m("中正區乙段9地號等3筆")


def entry(action="assign", uid=A, members=(), **kw):
    kw.setdefault("why", "a reason")
    kw.setdefault("by", "a person")
    kw.setdefault("evidence", "manual" if action != "withdraw" else "")
    return I.Entry(action=action, project_uid=uid, members=tuple(members), **kw)


def new(uid=A, members=(X,), **kw):
    return entry(uid=uid, members=members, new_unit=True, **kw)


def node(recno, name, day, land="", parcels=(), count=None):
    return {"recno": recno, "case_name": name, "date": day, "land": land,
            "parcels": list(parcels), "land_count": count, "orig_count": None}


def project(pid, *nodes):
    latest = max(nodes, key=lambda n: n["date"])["recno"] if nodes else None
    return {"project_id": pid, "nodes": list(nodes), "anchor_recno": latest}


def name(core):
    return "擬訂臺北市%s土地都市更新事業計畫案" % core


# ── entries and replay ───────────────────────────────────────────────────────

def test_a_unit_is_made_and_joined():
    state = I.replay([new(), entry(members=[Y])])
    assert state.uid_of(X) == state.uid_of(Y) == A
    assert state.uid_of(Z) is None


def test_an_unknown_uid_must_say_that_the_unit_is_new():
    with pytest.raises(I.IdentityError, match="no entry made"):
        I.replay([entry(members=[X])])


def test_a_known_uid_is_not_new_again():
    with pytest.raises(I.IdentityError, match="already made"):
        I.replay([new(), new(members=[Z])])


def test_an_approval_has_one_uid():
    with pytest.raises(I.IdentityError, match=A):
        I.replay([new(), new(B, [X])])


def test_merge_moves_every_approval_and_retires_the_uid():
    entries = [new(), new(B, [Z]), entry("merge", B, from_uid=A)]
    state = I.replay(entries)
    assert state.uid_of(X) == state.uid_of(Z) == B
    with pytest.raises(I.IdentityError, match="merged into"):
        I.replay(entries + [entry(members=[Y])])


@pytest.mark.parametrize("survivor, gone", [(A, B), (B, B)])
def test_a_circle_of_merges_is_refused(survivor, gone):
    with pytest.raises(I.IdentityError):
        I.replay([new(), new(B, [Z]), entry("merge", B, from_uid=A),
                  entry("merge", survivor, from_uid=gone)])


def test_a_withdrawn_merge_gives_the_uid_back():
    merge = entry("merge", B, from_uid=A)
    state = I.replay([new(), new(B, [Z]), merge, entry("withdraw", "", supersedes=merge.entry_id)])
    assert (state.uid_of(X), state.uid_of(Z)) == (A, B)


def test_split_moves_only_the_named_approvals():
    state = I.replay([new(members=[X, Y, Z]), entry("split", B, [Z], from_uid=A)])
    assert [state.uid_of(k) for k in (X, Y, Z)] == [A, A, B]


@pytest.mark.parametrize("members, why", [([Z], "does not hold"), ([X, Y], "every approval"), ([], "names no")])
def test_a_split_that_is_not_one_is_refused(members, why):
    with pytest.raises(I.IdentityError, match=why):
        I.replay([new(members=[X, Y]), entry("split", B, members, from_uid=A)])


def test_a_superseding_entry_takes_the_place_of_the_wrong_one():
    first = new(members=[X, Z])
    later = entry(members=[Y])
    state = I.replay([first, later, new(members=[X], supersedes=first.entry_id)])
    assert (state.uid_of(X), state.uid_of(Y), state.uid_of(Z)) == (A, A, None)


def test_only_a_standing_entry_can_be_superseded():
    first = new()
    gone = entry("withdraw", "", supersedes=first.entry_id)
    with pytest.raises(I.IdentityError, match="no entry"):
        I.replay([first, entry("withdraw", "", supersedes="e-nothing")])
    with pytest.raises(I.IdentityError, match="already superseded"):
        I.replay([first, gone, entry("withdraw", "", supersedes=first.entry_id)])


def test_a_withdrawn_uid_is_never_used_for_another_unit():
    first = new()
    gone = entry("withdraw", "", supersedes=first.entry_id)
    assert I.replay([first, gone]).uid_of(X) is None
    with pytest.raises(I.IdentityError, match="already made"):
        I.replay([first, gone, new(members=[Z])])


@pytest.mark.parametrize("field", ["why", "by"])
def test_an_entry_names_its_author_and_reason(field):
    with pytest.raises(I.IdentityError, match=field):
        I.replay([new(**{field: "  "})])
    with pytest.raises(I.IdentityError, match=field):
        I.replay([new(**{field: None})])  # "why": null in a draft that a person edited


@pytest.mark.parametrize("bad", [dict(action="guess"), dict(uid="中正區-甲段-1地號等2筆"),
                                 dict(members=[("approval", "", "2020-01-01")]),
                                 dict(members=[("approval", "中正區甲段1地號等2筆", "2020/1/1")]),
                                 dict(members=[("recno", "12", "2020-01-01")])])
def test_an_entry_that_is_no_entry_is_refused(bad):
    kw = {"action": "assign", "uid": A, "members": [X], "new_unit": True, **bad}
    with pytest.raises(I.IdentityError):
        I.replay([entry(**kw)])


def test_uids_are_opaque_and_different():
    made = {I.new_uid() for _ in range(200)}
    assert len(made) == 200 and all(I.UID.fullmatch(u) for u in made)


# ── the file ─────────────────────────────────────────────────────────────────

def test_a_read_makes_no_file_and_no_folder(tmp_path):
    ledger = IdentityLedger(tmp_path / "not" / "there.jsonl")
    assert ledger.read() == []
    assert not (tmp_path / "not").exists()


def test_entries_come_back_as_written(tmp_path):
    ledger = IdentityLedger(tmp_path / "i.jsonl")
    entries = [new(members=[X, Y]), new(B, [Z])]
    ledger.append(entries)
    before = ledger.path.read_bytes()
    ledger.append([entry("merge", B, from_uid=A)])
    assert ledger.read()[:2] == entries
    assert ledger.path.read_bytes().startswith(before)


def test_a_set_is_written_whole_or_not_at_all(tmp_path):
    ledger = IdentityLedger(tmp_path / "i.jsonl")
    ledger.append([new()])
    before = ledger.path.read_bytes()
    with pytest.raises(I.IdentityError):
        ledger.append([new(B, [Z]), new(C, [X])])
    assert ledger.path.read_bytes() == before


@pytest.mark.parametrize("line", ["{cut", "[]", '{"action": "assign"}', '{"action": "assign", "surprise": 1}'])
def test_a_line_that_cannot_be_read_stops_the_reader(tmp_path, line):
    ledger = IdentityLedger(tmp_path / "i.jsonl")
    ledger.append([new()])
    with ledger.path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    with pytest.raises(I.IdentityError, match="line 2"):
        ledger.read()


# ── the key ──────────────────────────────────────────────────────────────────

def test_the_key_survives_a_cell_that_was_cut():
    core = "中正區永昌段四小段46-4地號等117筆"
    cut = node(9, name(core), "2024-12-30", land="臺北市中正區永昌段四小段46-4、46-6、114-1、114-")
    full = node(14, name(core), "2024-12-30", land="臺北市中正區永昌段四小段46-4、46-6、114-1、114-2地號等117筆土地")
    assert I.approval(cut) == I.approval(full) == ("approval", core, "2024-12-30")


def test_a_name_without_a_land_core_is_named_by_its_cell():
    a = node(1, "變更臺北市信義區吳興街二期整宅地區都市更新事業計畫案", "2015-01-01", land="臺北市信義區吳興段 二小段163-2、247地號")
    b = dict(a, recno=6, land="臺北市信義區吳興段二小段163-2,247地號")
    assert I.approval(a) == I.approval(b)
    assert I.approval(a)[1].startswith("cell:")


# ── the report ───────────────────────────────────────────────────────────────

P1, P2 = "中正區-甲段-1地號等2筆", "中正區-乙段-9地號等3筆"
N1 = node(3, name("中正區甲段1地號等2筆"), "2020-01-01", parcels=["1", "2"], count=2)
N2 = node(2, name("中正區甲段1地號等2筆"), "2021-01-01", parcels=["1", "2"], count=2)
N3 = node(1, name("中正區乙段9地號等3筆"), "2020-01-01", parcels=["9", "10", "11"], count=3)


def test_the_report_names_each_state():
    projects = [project(P1, N1, N2), project(P2, N3)]
    r = I.compare(projects, I.replay([new(members=[X])]))
    assert r.partial == {P1: (A, [2])} and r.without == [P2]
    r = I.compare(projects, I.replay([new(members=[X, Y])]))
    assert r.settled == {P1: A} and not r.partial


def test_two_uids_in_one_project_are_a_finding_and_draft_nothing():
    projects = [project(P1, N1, N2)]
    state = I.replay([new(), new(B, [Y])])
    assert I.compare(projects, state).conflicts == {P1: [A, B]}
    assert I.draft(projects, state).entries == []


def test_one_uid_on_two_projects_is_a_finding():
    projects = [project(P1, N1, N2), project(P2, N3)]
    state = I.replay([new(members=[X, Z])])
    assert I.compare(projects, state).spread == {A: [P1, P2]}
    assert all(A != e.project_uid for e in I.draft(projects, state).entries)


def test_a_lost_approval_is_named_with_its_uid():
    r = I.compare([project(P2, N3)], I.replay([new()]))
    assert r.lost == [(X, A)]


# ── the draft ────────────────────────────────────────────────────────────────

def test_a_project_without_a_uid_gets_one_new_unit():
    d = I.draft([project(P1, N1, N2)], I.replay([]))
    (e,) = d.entries
    assert e.new_unit and set(e.members) == {X, Y} and e.evidence == "land_core" and e.why and not e.by
    assert d.review == []


def test_a_new_approval_joins_the_known_uid():
    (e,) = I.draft([project(P1, N1, N2)], I.replay([new()])).entries
    assert (e.project_uid, e.new_unit, e.members) == (A, False, (Y,))


def test_an_approval_that_fits_two_projects_goes_to_a_person():
    other = project("中正區-甲段-5地號等2筆", node(7, name("中正區甲段5地號等2筆"), "2019-01-01", parcels=["5", "1"], count=2))
    d = I.draft([project(P1, N1), other], I.replay([]))
    assert X not in [k for e in d.entries for k in e.members]
    (r,) = [r for r in d.review if r.recno == 3]
    assert r.project_id == P1 and "中正區-甲段-5地號等2筆" in r.reason


def test_an_own_parcel_alone_goes_to_a_person():
    drifted = node(4, name("中正區甲段2地號等2筆"), "2018-01-01", parcels=["1", "2"], count=2)
    d = I.draft([project(P1, N1, drifted)], I.replay([]))
    assert [e.members for e in d.entries] == [(X,)]
    assert [r.recno for r in d.review] == [4]


def test_a_lost_key_near_a_project_without_a_uid_withholds_the_new_uid():
    for lost in (m("中正區甲段1地號等5筆"), m("中正區甲段1地號等2筆", "2017-01-01")):
        d = I.draft([project(P1, N1)], I.replay([new(members=[lost])]))
        assert d.entries == [] and A in d.review[0].reason


def test_a_key_on_two_projects_is_never_drafted():
    d = I.draft([project(P1, N1), project(P2, N3, dict(N1, recno=8))], I.replay([]))
    assert X not in [k for e in d.entries for k in e.members]


def test_a_person_can_take_the_review_records_of_one_project():
    drifted = node(4, name("中正區甲段2地號等2筆"), "2018-01-01", parcels=["1", "2"], count=2)
    projects = [project(P1, N1, drifted)]
    e = I.draft_by_hand(projects, I.replay([new()]), P1)
    assert (e.project_uid, e.new_unit, e.evidence, e.why) == (A, False, "manual", "")
    assert e.members == (I.approval(drifted),)
    with pytest.raises(I.IdentityError):
        I.draft_by_hand(projects, I.replay([new(members=[X]), new(B, [I.approval(drifted)])]), P1)


# ── acceptance: two real gazettes ────────────────────────────────────────────

def test_the_uid_survives_a_moved_project_id():
    older, newer = FROZEN["older"]["projects"], FROZEN["newer"]["projects"]
    gone = {p["project_id"] for p in older} - {p["project_id"] for p in newer}
    assert len(gone) == 7
    # The rule takes 大龍265. The older merge had parted 河堤399 in two, so its approvals fit two
    # projects and a person takes them.
    dalong, hedi = "大同區-大龍段一小段-265地號等27筆", "中正區-河堤段五小段-399地號等3筆"
    assert {dalong, hedi} <= gone
    made = I.draft(older, I.replay([]))
    assert {r.reason for r in made.review if r.project_id == hedi} == {"it also fits 中正區-河堤五小段-399地號等3筆"}
    by_hand = I.replace(I.draft_by_hand(older, I.replay([]), hedi), why="read the four approvals")
    entries = [I.with_author(e, "a person") for e in [*made.entries, by_hand]]
    state = I.replay(entries)

    def uid_then(pid):
        return state.uid_of(I.approval(next(p for p in older if p["project_id"] == pid)["nodes"][0]))

    r = I.compare(newer, state)
    now = {pid: uid for pid, uid in r.settled.items()} | {pid: uid for pid, (uid, _) in r.partial.items()}
    assert now["大同區-大龍段一小段-265地號等30筆"] == uid_then(dalong)
    assert now["中正區-河堤五小段-399地號等3筆"] == uid_then(hedi)
    assert not r.lost


# ── the command ──────────────────────────────────────────────────────────────

def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "scripts/identity_ledger.py"), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")


def test_the_command_drafts_apart_from_the_ledger_and_a_person_appends(tmp_path):
    payload, ledger, out = tmp_path / "p.json", tmp_path / "l" / "i.jsonl", tmp_path / "draft.jsonl"
    payload.write_text(json.dumps({"published_date": "2026-12-17", "projects": [project(P1, N1, N2)]}), encoding="utf-8")
    common = ("--payload", payload, "--ledger", ledger)
    assert run(*common, "status").returncode == 0
    r = run(*common, "draft", "--out", out)
    assert r.returncode == 0, r.stderr
    assert not ledger.parent.exists()
    r = run(*common, "append", out)
    assert r.returncode != 0 and not ledger.exists()
    r = run(*common, "append", out, "--by", "a person")
    assert r.returncode == 0, r.stderr
    assert len(IdentityLedger(ledger).read()) == 1
    assert "without a uid: 0" in run(*common, "status").stdout


def test_a_draft_cannot_be_written_over_the_ledger(tmp_path):
    payload, ledger = tmp_path / "p.json", tmp_path / "i.jsonl"
    payload.write_text(json.dumps({"projects": [project(P1, N1)]}), encoding="utf-8")
    assert run("--payload", payload, "--ledger", ledger, "draft", "--out", ledger).returncode != 0
    assert not ledger.exists()
