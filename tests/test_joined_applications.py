# -*- coding: utf-8 -*-
"""An application that a person joined to a unit although it declares another parcel count (openspec change
joined-application-notice, board item O15).

振興166-2 is the pattern: `10202232` names 168-3, a parcel of every approval, and declares 42 parcels where the unit declared 34
and 35. The rows and projects are made here. Every ledger is a temporary file, and no count of live data is pinned."""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_viewer_applications import (APPLICATIONS, FROM_FILE, PICK, SHOW_ALL, Page, _circles, _own, _payload, _table, _text, _titles)
from urtpe import application_records as R
from urtpe import applications as A
from urtpe import identity as I
from urtpe import pending as P
from urtpe import pending_dataset as D
from urtpe import platform_answers
from urtpe.identity_store import IdentityLedger, load_entries

ROOT = Path(__file__).resolve().parents[1]
SEEN, U, V = "2026-12-24T07:33:00+08:00", "u-aaaaaaaaaa", "u-bbbbbbbbbb"
NAME = "擬訂臺北市{}{}地號等{}筆土地都市更新{}案"
WITHDRAWN, APPROVED = "事業概要階段─申請人自行撤回", "事業概要階段─業經本府核准"


def name(parcel, count, land="北投區振興段四小段", plan="事業概要"):
    return NAME.format(land, parcel, count, plan)


def project(first, count, *approvals, district="北投區", section="振興段四小段", held=None):
    """`approvals` are (date, parcels, land_count, orig_count, implementer), the newest one last."""
    nodes = [{"recno": len(approvals) - i, "date": day, "section": section, "first_parcel": parcels[0], "parcels": list(parcels),
              "case_name": name(parcels[0], n, district + section, "事業計畫"), "land": f"臺北市{district}{section}{parcels[0]}地號等{n}筆土地",
              "land_count": n, "orig_count": orig, "implementer": who, "links": {"taipei": []}}
             for i, (day, parcels, n, orig, who) in enumerate(approvals)]
    return {"project_id": f"{district}-{section}-{first}地號等{count}筆", "district": district, "section": section, "anchor_recno": 1,
            "member_recnos": [n["recno"] for n in nodes], "nodes": nodes, "links": {"candidate_names": dict(held or {}), "orphan_nodes": []}}


#: 200 stands in the first approval only, and 甲建設 is the implementer of the first one only.
UNIT = project("166-2", 34, ("2017-01-05", ["166-2", "168-3", "168-4", "200"], 34, 35, "甲建設股份有限公司"),
               ("2020-05-01", ["166-2", "168-3", "168-4"], 34, None, "乙建設股份有限公司"), held={"10211301": name("166-2", 34, plan="事業計畫")})
#: A neighbour of the same section, which also holds 200 today, and 232-4.
NEXT = project("201", 9, ("2019-01-01", ["201", "200", "232-4"], 9, None, "丙建設股份有限公司"))
PROJECTS = [UNIT, NEXT]
PID, OTHER = UNIT["project_id"], NEXT["project_id"]

ROWS = [
    ("北投區", "10202232", name("168-3", 42), "某街廓", "", APPROVED),                                  # no applicant is printed
    ("北投區", "09511191", name("168-4", 42), "某街廓", "丁建設股份有限公司", WITHDRAWN),
    ("北投區", "10105161", name("200", 21), "某街廓", "甲建設股份有限公司", WITHDRAWN),                    # a parcel of an earlier approval
    ("北投區", "11001011", name("999", 42), "某街廓", "", WITHDRAWN),                                    # no parcel of the unit
    ("北投區", "11001012", name("232", 5), "某街廓", "", WITHDRAWN),                                     # the neighbour holds 232-4
    ("北投區", "11001013", name("168-3", 42, "北投區文林段四小段"), "某街廓", "", WITHDRAWN),               # another section
    ("北投區", "11001014", name("168-3", 35), "某街廓", "", WITHDRAWN),                                  # the rule places it
    ("北投區", "11001015", name("200", 9), "某街廓", "", WITHDRAWN),                                     # the rule places it next door
    ("北投區", "11401011", name("168-3", 50), "某街廓", "", WITHDRAWN),                                  # one number, two districts
    ("士林區", "11401011", name("5", 50, "士林區百齡段三小段"), "某街廓", "", WITHDRAWN),
    ("北投區", "11401012", name("168-3", 51), "某街廓", "", WITHDRAWN),                                  # one number, two names
    ("北投區", "11401012", name("300", 51), "某街廓", "", WITHDRAWN),
]


def rows(changed=None):
    return [A.DistrictRow(*{**dict(zip(A.DistrictRow._fields, r)), **((changed or {}).get(r[1]) or {})}.values()) for r in ROWS]


def approvals(uid=U, p=UNIT, **kw):
    return I.Entry("assign", uid, tuple(I.approval(n) for n in p["nodes"]), new_unit=True, evidence="land_core", why="w", by="b", **kw)


def app(cid, district="北投區", changed=None):
    return next(a for a in A.applications(rows(changed), PROJECTS) if (a.case_id, a.district) == (cid, district))


def hand(cid, strength="", pid=PID, entries=None, changed=None):
    entries = [approvals(), approvals(V, NEXT)] if entries is None else entries
    return P.draft_application_by_hand(A.applications(rows(changed), PROJECTS), PROJECTS, I.replay(entries), pid, cid, "2026-12-17", strength)


def signed(entry, why="a person decided"):
    return I.replace(I.with_author(entry, "a person"), why=why)


def joined(cid, strength="parcels_most", *more):
    entries = [approvals(), approvals(V, NEXT), *more]
    return [*entries, signed(hand(cid, strength, entries=entries))]


def dataset(entries, changed=None, projects=PROJECTS):
    return D.build(rows(changed), projects, I.replay(entries), observed_at=SEEN, source={"payload_commit": "abc"})


def records(entries, changed=None, projects=PROJECTS):
    data = dataset(entries, changed, projects)
    recs = R.records(data, projects, {}, platform_answers.Store(()))
    return data, recs, {(r["case_id"], r["district"]): r for r in recs}


def entry_of(data, cid, district="北投區"):
    return next(a for a in data["applications"] if (a["case_id"], a["district"]) == (cid, district))


# ── the ledger ───────────────────────────────────────────────────────────────

def test_the_state_gives_the_evidence_of_each_member():
    state = I.replay(joined("10202232"))
    assert state.evidence[I.key(app("10202232").member)] == "parcels_most"
    assert state.evidence[I.key(I.approval(UNIT["nodes"][0]))] == "land_core"


def test_the_latest_entry_of_a_member_gives_its_evidence():
    entries = joined("10202232")
    corrected = I.replace(entries[-1], entry_id="e-2", evidence="parcels_part", supersedes=entries[-1].entry_id)
    key = I.key(app("10202232").member)
    assert I.replay([*entries, corrected]).evidence[key] == "parcels_part"
    gone = I.Entry("withdraw", supersedes=entries[-1].entry_id, why="wrong", by="b")
    assert key not in I.replay([*entries, gone]).evidence
    split = I.Entry("split", "u-cccccccccc", (app("10202232").member,), from_uid=U, evidence="manual", why="w", by="b")
    assert I.replay([*entries, split]).evidence[key] == "manual"
    merge = I.Entry("merge", V, from_uid=U, evidence="manual", why="w", by="b")
    assert I.replay([*entries, merge]).evidence[key] == "parcels_most"


def test_an_old_reader_reads_the_entry_and_a_new_one_reads_any_word():
    entry = joined("10202232")[-1]
    assert set(entry.to_json()) == set(approvals().to_json()), "no new key: the reader before this change refuses one"
    assert I.replay([approvals(), I.replace(entry, evidence="something else")]).uid_of(app("10202232").member) == U


# ── the draft ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("cid, strength", [("10202232", "parcels_most"), ("09511191", "parcels_part"), ("10105161", "parcel_named")])
def test_a_person_joins_a_case_of_another_count(cid, strength):
    e = hand(cid, strength)
    assert (e.action, e.project_uid, e.new_unit, e.evidence, e.why, e.gazette_date) == ("assign", U, False, strength, "", "2026-12-17")
    assert e.members == (app(cid).member,)
    with pytest.raises(I.IdentityError, match="no why"):
        I.replay([approvals(), I.with_author(e, "a person")])


def test_without_a_strength_the_case_is_refused_and_the_option_is_named():
    with pytest.raises(I.IdentityError, match="no application 10202232 fits .*--strength"):
        hand("10202232")


@pytest.mark.parametrize("cid, pid, why", [
    ("11001011", PID, "names no parcel"), ("11001012", OTHER, "names no parcel"), ("11001013", PID, "names no parcel"),
    ("10202232", OTHER, "names no parcel"), ("99999999", PID, "no application 99999999"),
    ("11001014", PID, "the land rule takes 11001014 for " + re.escape(PID)), ("11001015", PID, "the land rule takes 11001015 for " + re.escape(OTHER)),
    ("11401012", PID, "two case names")])
def test_what_a_strength_does_not_open(cid, pid, why):
    with pytest.raises(I.IdentityError, match=why):
        hand(cid, "parcel_named", pid)


@pytest.mark.parametrize("printed, count", [("34筆", 34), ("36筆(原35筆)", 35)])
def test_a_case_that_declares_a_count_of_the_unit_takes_no_strength(printed, count):
    """永昌142-1: the city prints `142-1(原157-1)地號等38筆`. The reader finds no land core in it, so the land rule leaves it to a
    person, and its count is the one of the unit: a notice about another count would be false."""
    changed = {"10202232": {"case_name": f"擬訂臺北市北投區振興段四小段168-3(原166-2)地號等{printed}土地都市更新事業概要案"}}
    with pytest.raises(I.IdentityError, match=f"10202232 declares {count} parcels, as an approval of {re.escape(PID)} does"):
        hand("10202232", "parcel_named", changed=changed)
    assert hand("10202232", entries=joined("10202232"), changed=changed).evidence == "manual"
    with pytest.raises(I.IdentityError, match="no application 10202232 fits") as e:             # the two refusals do not name each other
        hand("10202232", changed=changed)
    assert "--strength" not in str(e.value)


def test_a_strength_that_nobody_knows_is_refused():
    with pytest.raises(I.IdentityError, match="parcels_mots"):
        hand("10202232", "parcels_mots")


def test_the_entry_holds_the_application_of_the_district():
    assert hand("11401011", "parcel_named").members[0][2] == "北投區"


def test_a_unit_without_a_uid_and_a_case_with_one_are_refused():
    with pytest.raises(I.IdentityError, match="no uid"):
        hand("10202232", "parcels_most", entries=[])
    with pytest.raises(I.IdentityError, match=f"has the uid {U}"):
        hand("10202232", "parcels_part", entries=joined("10202232"))


#: The city prints 11 for 10202232 after the join: another parcel, so a person looks at it.
RENAMED = {"10202232": {"case_name": name("11", 42)}}


@pytest.mark.parametrize("stated, kept", [("", "parcels_most"), ("parcel_named", "parcel_named")])
def test_a_renamed_case_keeps_its_strength(stated, kept):
    entries = joined("10202232")
    e = hand("10202232", stated, entries=entries, changed=RENAMED)
    assert (e.evidence, e.members[0][3]) == (kept, I.normal_name(name("11", 42)))
    assert entry_of(dataset([*entries, signed(e)], RENAMED), "10202232")["placement"]["joined"] == kept


def test_a_renamed_case_without_a_strength_stays_manual():
    entries = [*joined("10202232")[:-1], signed(I.replace(hand("10202232", "parcels_most"), evidence="manual"))]
    assert hand("10202232", entries=entries, changed=RENAMED).evidence == "manual"


def test_a_corrected_name_that_fits_by_itself_needs_no_strength():
    """The old one would say 筆數不同 about a name that states a count of the unit."""
    fits = {"10202232": {"case_name": name("166-2", 34)}}
    entries = joined("10202232")
    assert hand("10202232", entries=entries, changed=fits).evidence == "manual"
    with pytest.raises(I.IdentityError, match="the land rule takes"):
        hand("10202232", "parcels_most", entries=entries, changed=fits)


def test_the_land_rule_did_not_change():
    places = P.Places(PROJECTS)
    assert places.place(app("10202232")).action == "pending" and places.place(app("11001014")).project_id == PID


def test_the_projects_that_hold_the_named_parcel():
    assert P.sharing_parcel(app("10105161"), PROJECTS) == (PID, OTHER)
    assert P.sharing_parcel(app("10202232"), PROJECTS) == (PID,)


# ── the dataset ──────────────────────────────────────────────────────────────

def test_the_dataset_holds_the_strength():
    placement = entry_of(dataset(joined("10202232")), "10202232")["placement"]
    assert (placement["action"], placement["reason"], placement["project_id"], placement["joined"]) == ("unit", "identity ledger", PID, "parcels_most")


@pytest.mark.parametrize("evidence", ["land_core", "manual", "", "parcels_mots"])
def test_other_evidence_adds_nothing(evidence):
    entries = joined("10202232")
    data = dataset([*entries[:-1], I.replace(entries[-1], evidence=evidence)])
    assert entry_of(data, "10202232")["placement"]["project_id"] == PID and "joined" not in json.dumps(data)


def test_a_case_for_a_person_has_no_strength():
    data = dataset(joined("10202232"), RENAMED)
    assert entry_of(data, "10202232")["placement"]["action"] == "person" and "joined" not in json.dumps(data)
    second = copy.deepcopy(ROWS[0])
    data = D.build([*rows(), A.DistrictRow(*second)._replace(case_name=name("300", 42))], PROJECTS, I.replay(joined("10202232")),
                   observed_at=SEEN, source={})
    assert entry_of(data, "10202232")["placement"]["action"] == "person" and "joined" not in json.dumps(data)


def test_the_version_of_the_readings_stays():
    assert D.SCHEMA_VERSION == 1 and R.SCHEMA_VERSION == 1


# ── the published record ─────────────────────────────────────────────────────

def test_the_record_says_how_the_case_was_joined():
    _, _, by = records(joined("10202232"))
    r = by["10202232", "北投區"]
    assert r["project_id"] == PID and "why" not in r and "fits" not in r
    assert r["joined"] == {"strength": "parcels_most", "applicant": "unknown", "declared": 42, "counts": [34, 35]}


@pytest.mark.parametrize("cid, applicant", [("10202232", "unknown"), ("09511191", "different"), ("10105161", "same")])
def test_the_applicant_is_compared_with_every_approval(cid, applicant):
    """甲建設 had the first approval and not the latest one, so the latest alone would say "different"."""
    _, _, by = records(joined(cid, "parcel_named"))
    j = by[cid, "北投區"]["joined"]
    assert j["applicant"] == applicant and "建設" not in json.dumps(j, ensure_ascii=False)


def test_a_name_without_a_count_states_none():
    changed = {"10202232": {"case_name": "擬訂臺北市北投區振興段四小段168-3地號土地都市更新事業概要案"}}
    entries = [approvals(), approvals(V, NEXT)]
    entries.append(signed(hand("10202232", "parcel_named", entries=entries, changed=changed)))
    _, _, by = records(entries, changed)
    assert "declared" not in by["10202232", "北投區"]["joined"]


def test_a_later_number_than_the_first_one_of_the_project():
    """The project holds 10211301. A joined case is no first number of the project, and a number of another form is none."""
    unit = copy.deepcopy(UNIT)
    unit["links"]["candidate_names"]["20050101"] = "x"
    more = [approvals(), approvals(V, NEXT)]
    for cid in ("10202232", "11401011"):
        more.append(signed(hand(cid, "parcel_named", entries=more)))
    _, _, by = records(more, projects=[unit, NEXT])
    assert "later" not in by["10202232", "北投區"]["joined"] and by["11401011", "北投區"]["joined"]["later"] is True


@pytest.mark.parametrize("first, later", [("10202230", False), ("10202229", True)])
def test_the_last_digit_of_a_number_says_nothing_about_the_order(first, later):
    """09608222 is the outline of 2007 and 09608220 the plan of 2008: the cases of one unit share the first seven digits."""
    unit = copy.deepcopy(UNIT)
    unit["links"]["candidate_names"] = {first: "x"}
    _, _, by = records(joined("10202232"), projects=[unit, NEXT])
    assert by["10202232", "北投區"]["joined"].get("later", False) is later


def test_without_a_strength_the_file_does_not_change():
    entries = [approvals(), approvals(V, NEXT)]
    data, recs, _ = records(entries)
    assert "joined" not in R.data_file(R.document(data, PROJECTS, recs))


def test_a_uid_without_one_project_gives_no_notice():
    _, _, by = records(joined("10202232"), projects=[NEXT])
    r = by["10202232", "北投區"]
    assert "project_id" not in r and "joined" not in r


def test_a_joined_case_leaves_its_unit_and_stands_once():
    before, after = records([approvals(), approvals(V, NEXT)]), records(joined("10202232"))
    cid = by_id = app("10202232").application_id
    assert any(cid in u["members"] for u in before[0]["pending_units"]) and not any(by_id in u["members"] for u in after[0]["pending_units"])
    doc = R.document(after[0], PROJECTS, after[1])
    assert R.problems(after[0], PROJECTS, after[1], doc) == []
    assert [a["project_id"] for a in doc["applications"] if a["id"] == cid] == [PID]


# ── the page ─────────────────────────────────────────────────────────────────

node = pytest.mark.skipif(not shutil.which("node"), reason="node not available")
WORDS = {"parcels_most": "抽查的地號多數相同，筆數相近", "parcels_part": "抽查的地號有相同者，但筆數不同，可能是範圍調整",
         "parcel_named": "只確認案名的地號在本單元內，其他範圍未確認"}


@pytest.fixture
def page(tmp_path) -> Page:
    return Page(tmp_path)


def own(status="事業計畫階段─實施者自行撤回", **said):
    """The application file with one closed and joined application in 百齡212-1."""
    data = _own()
    a = next(a for a in data["applications"] if a.get("project_id") == FROM_FILE)
    a.update(status=status, group="withdrawn", step="", joined={"strength": "parcels_part", "applicant": "different", "declared": 42, "counts": [34, 35], **said})
    a["joined"] = {k: v for k, v in a["joined"].items() if v is not None}
    return data, a["case_id"]


@node
@pytest.mark.parametrize("strength", WORDS)
def test_a_closed_case_shows_its_notice_in_three_places(page, strength):
    data, cid = own(strength=strength)
    detail = page.detail(FROM_FILE, applications=data)
    circle = next(c for c in _circles(detail) if cid in c["sub"])
    assert circle["dashed"] and "人工併入" in circle["sub"] and WORDS[strength] in circle["body"]
    row = next(r for r in _table(detail) if r["案件編號"].startswith(cid))
    assert "人工併入" in row["案件編號"]
    (note,) = [_text(p) for p in re.findall(r'<p class="flag flag-app">(.*?)</p>', detail, re.S) if "人工併入" in p]
    assert note.startswith(f"⚠ {cid} 由人工併入本單元") and WORDS[strength] in note and "42 筆" in note and "34、35 筆" in note
    assert "待人工確認" not in _text(detail)


@node
def test_only_the_joined_case_has_the_notice(page):
    data, cid = own()
    detail = page.detail(FROM_FILE, applications=data)
    assert [c["sub"] for c in _circles(detail) if "人工併入" in c["sub"]] == [c["sub"] for c in _circles(detail) if cid in c["sub"]]
    assert sum("人工併入" in r["案件編號"] for r in _table(detail)) == 1


@node
@pytest.mark.parametrize("applicant, words", [("same", "申請人是本單元核定案的實施者"), ("different", "申請人與本單元實施者的名稱不同"), ("unknown", "沒有可比對的申請人")])
def test_the_applicant_is_a_statement_of_its_own(page, applicant, words):
    assert words in _text(page.detail(FROM_FILE, applications=own(applicant=applicant)[0]))


@node
def test_a_later_number_is_said_and_an_earlier_one_is_not(page):
    assert "編號晚於本單元最早的案件" in _text(page.detail(FROM_FILE, applications=own(later=True)[0]))
    assert "編號晚於" not in _text(page.detail(FROM_FILE, applications=own()[0]))


@node
@pytest.mark.parametrize("missing", [{"declared": None}, {"counts": None}, {"counts": []}, {"applicant": None}, {"strength": "a_new_code"}])
def test_what_the_record_does_not_state_is_left_out(page, missing):
    data, cid = own(**missing)
    detail = page.detail(FROM_FILE, applications=data)
    text = _text(detail)
    assert f"{cid} 由人工併入本單元" in text and "undefined" not in detail and "NaN" not in detail and not re.search(r"(?<!\d)0 ?筆|記載 筆", text)


@node
def test_the_row_of_the_project_has_the_mark_and_the_filter_finds_it(page):
    data, _ = own()
    row = next(r for r in page.rows(applications=data) if r["text"].startswith(FROM_FILE))
    assert "含人工併入的申請" in row["text"] and "待人工確認" not in row["text"]
    assert _titles(page.rows(PICK + 'pick("標記", "人工併入的申請");', applications=data)) == [FROM_FILE]


@node
def test_a_project_that_is_gone_gets_no_notice(page):
    """There is no 本單元 any more, and the page must not compare the case with one."""
    data, cid = own()
    doc = _payload()
    doc["projects"] = [p for p in doc["projects"] if p["project_id"] != FROM_FILE]
    row = next(r for r in page.rows(SHOW_ALL, projects=doc, applications=data) if "百齡" in r["text"] and "撤回" in r["text"])
    assert "人工併入" not in row["text"]
    detail = page(SHOW_ALL + "const i = page.items().find(i => /百齡/.test(i.innerHTML) && /撤回/.test(i.innerHTML)); i.onclick({}); return page.byId.detail.innerHTML;",
                  projects=doc, applications=data)
    assert cid in detail and "人工併入" not in detail


@node
def test_a_page_without_a_joined_case_says_nothing_of_it(page):
    seen = page(SHOW_ALL + "return page.items().map(i => { i.onclick({}); return i.innerHTML + page.byId.detail.innerHTML; });", applications=APPLICATIONS)
    assert not any("人工併入" in s for s in seen)


@node
def test_a_joined_case_under_review_shows_the_notice_too(page):
    """None of the 60 is open, but nothing forbids it."""
    data, cid = own()
    a = next(a for a in data["applications"] if a["case_id"] == cid and a.get("project_id") == FROM_FILE)
    a.update(status="事業計畫階段─業已提出申請審查", group="review", step="業已提出申請審查")
    assert f"{cid} 由人工併入本單元" in _text(page.detail(FROM_FILE, applications=data))


# ── acceptance: the command, the ledger, the dataset, the records and the page ──

@node
def test_from_the_command_to_the_page(tmp_path, page, monkeypatch):
    from urtpe import new_cases
    monkeypatch.setattr(new_cases, "MIN_COVERAGE", 0)
    pages = {d: [list(r) for r in ROWS if r[0] == d] or [[d, "08000001", "擬訂某案", "", "", "無"]] for d in new_cases.DISTRICTS}
    reading, payload = tmp_path / "reading.json", tmp_path / "p.json"
    reading.write_text(json.dumps(D.make_reading(pages, SEEN), ensure_ascii=False), encoding="utf-8")
    payload.write_text(json.dumps({"published_date": "2026-12-17", "projects": PROJECTS}, ensure_ascii=False), encoding="utf-8")
    ledger, out = tmp_path / "l" / "i.jsonl", tmp_path / "draft.jsonl"
    IdentityLedger(ledger).append([approvals(), approvals(V, NEXT)])

    def run(*args):
        code = ("import sys; from urtpe import new_cases; new_cases.MIN_COVERAGE = 0; sys.path.insert(0, 'scripts'); "
                "import identity_ledger; sys.exit(identity_ledger.main(sys.argv[1:]))")
        return subprocess.run([sys.executable, "-c", code, "--payload", str(payload), "--ledger", str(ledger), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8", cwd=ROOT)

    one = ("draft", "--project", PID, "--reading", reading, "--application", "10105161")
    before = ledger.read_bytes()
    r = run(*one)
    assert r.returncode == 1 and "--strength" in r.stderr
    r = run(*one, "--strength", "parcel_named", "--out", out)
    assert r.returncode == 0, r.stderr
    assert OTHER in r.stderr, "the neighbour holds the parcel 200 too"
    assert ledger.read_bytes() == before
    assert run("append", out, "--by", "a person").returncode == 1, "an entry without a reason"
    entry = load_entries(out)[0]
    out.write_text(json.dumps(I.replace(entry, why="read the rows").to_json(), ensure_ascii=False), encoding="utf-8")
    assert run("append", out, "--by", "a person").returncode == 0

    data = D.build(D.rows_of(json.loads(reading.read_text(encoding="utf-8")), PROJECTS), PROJECTS, IdentityLedger(ledger).state(), observed_at=SEEN, source={})
    recs = R.records(data, PROJECTS, {}, platform_answers.Store(()))
    doc = R.document(data, PROJECTS, recs)
    assert R.problems(data, PROJECTS, recs, doc) == [] and sum("joined" in a for a in doc["applications"]) == 1
    said = next(a["joined"] for a in doc["applications"] if "joined" in a)
    shown = _text(page.detail(FROM_FILE, applications=own(**said)[0]))
    assert WORDS["parcel_named"] in shown and "21 筆" in shown and "申請人是本單元核定案的實施者" in shown


@pytest.mark.parametrize("args", [("draft", "--strength", "parcel_named"), ("draft", "--project", PID, "--strength", "parcel_named")])
def test_a_strength_needs_an_application(tmp_path, args):
    payload = tmp_path / "p.json"
    payload.write_text(json.dumps({"projects": PROJECTS}, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "scripts/identity_ledger.py"), "--payload", str(payload), "--ledger", str(tmp_path / "none.jsonl"), *args],
                       capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    assert r.returncode == 1 and "--strength needs --application" in r.stderr
