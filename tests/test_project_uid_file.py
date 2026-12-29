# -*- coding: utf-8 -*-
"""The daily file names the `project_uid` of each project (openspec change project-uid-on-the-page, board item O18).

Every ledger is a temporary file or a list made here, every repository is a temporary one, and no count of live data is
pinned: the gazette cycle runs this suite on whatever the ledger holds on that night."""
from __future__ import annotations

import copy
import json

import pytest

from scripts import cycle_status
from scripts import publish_applications as PUB
from tests.test_joined_applications import NEXT, OTHER, PID, PROJECTS, UNIT, approvals, project, records
from tests.test_pending_daily import MOVED, day  # noqa: F401 - `day` is a fixture
from tests.test_publish_applications import STAMP, base, box, child, lane, published  # noqa: F401 - fixtures
from tests.test_pending_dataset import PROJECTS as TOWN
from urtpe import application_records as R
from urtpe import identity as I
from urtpe import identity_store
from urtpe.identity_store import IdentityLedger, dump_entries, load_entries

U, V, W = "u-aaaaaaaaaa", "u-bbbbbbbbbb", "u-cccccccccc"


def unit(uid, p):
    """An entry that gives every approval of a project to one uid."""
    return approvals(uid, p)


def merge(old, new):
    return I.Entry("merge", new, from_uid=old, evidence="manual", why="one unit", by="a person")


def uid_list(entries, projects=PROJECTS):
    return R.uid_list(projects, I.replay(entries))


# ── which project has a uid in the list ──────────────────────────────────────

def test_a_project_has_the_uid_of_its_approvals():
    assert uid_list([unit(U, UNIT), unit(V, NEXT)]) == ({PID: U, OTHER: V}, {}, {})


def test_a_new_approval_without_an_entry_keeps_the_uid_under_the_new_name():
    """This is the case that the uid is for: the id moves with the newest approval, and nobody has appended it yet."""
    renamed = project("166-9", 40, ("2017-01-05", ["166-2", "168-3", "168-4", "200"], 34, 35, "甲建設股份有限公司"),
                      ("2020-05-01", ["166-2", "168-3", "168-4"], 34, None, "乙建設股份有限公司"), ("2026-12-01", ["166-9"], 40, 34, "乙建設股份有限公司"))
    uids, _, doubtful = uid_list([unit(U, UNIT)], [renamed, NEXT])
    assert renamed["project_id"] != PID and uids == {renamed["project_id"]: U} and doubtful == {}


def test_a_project_without_a_uid_is_absent_and_not_in_doubt():
    assert uid_list([unit(U, UNIT)]) == ({PID: U}, {}, {})
    assert uid_list([]) == ({}, {}, {})


def test_two_uids_in_one_project():
    """Nothing here chooses between two uids; the operator does, with an entry."""
    older, newer = (I.Entry("assign", u, (I.approval(n),), new_unit=True, evidence="manual", why="w", by="b")
                    for u, n in zip((U, W), UNIT["nodes"]))
    assert uid_list([older, newer, unit(V, NEXT)]) == ({OTHER: V}, {}, {PID: [U, W]})


def parted():
    """A gazette that parts UNIT: each half holds one of its two approvals."""
    halves = [copy.deepcopy(UNIT), copy.deepcopy(UNIT)]
    for i, half in enumerate(halves):
        half["project_id"] += "甲乙"[i]
        half["nodes"] = [half["nodes"][i]]
        half["anchor_recno"] = half["nodes"][0]["recno"]
    return halves


def test_one_uid_on_two_projects():
    halves = parted()
    uids, retired, doubtful = uid_list([unit(U, UNIT), unit(V, NEXT)], [*halves, NEXT])
    assert (uids, retired) == ({OTHER: V}, {}) and doubtful == {h["project_id"]: [U] for h in halves}


def test_a_project_that_shares_one_of_two_uids_has_none_either():
    first, second = parted()
    both = copy.deepcopy(second)
    both["nodes"] += copy.deepcopy(NEXT["nodes"])
    uids, _, doubtful = uid_list([unit(U, UNIT), unit(V, NEXT)], [first, both])
    assert uids == {} and doubtful == {first["project_id"]: [U], both["project_id"]: [U, V]}


def test_a_retired_uid_leads_to_the_one_that_holds_the_unit_now():
    third = project("999", 3, ("2021-01-01", ["999"], 3, None, "丙建設股份有限公司"))
    entries = [unit(U, UNIT), unit(V, NEXT), unit(W, third), merge(U, V), merge(V, W)]
    uids, retired, doubtful = uid_list(entries, [third])
    assert (uids, retired, doubtful) == ({third["project_id"]: W}, {U: W, V: W}, {})
    # the approvals of a retired unit speak for the uid that took it over
    assert uid_list([unit(U, UNIT), unit(V, NEXT), merge(U, V)], [UNIT])[0] == {PID: V}


def test_the_order_does_not_follow_the_payload():
    entries = [unit(U, UNIT), unit(V, NEXT)]
    one, two = uid_list(entries, [UNIT, NEXT])[0], uid_list(entries, [NEXT, UNIT])[0]
    assert list(one) == list(two) == sorted(one)


def test_the_note_names_three_projects_and_the_number_of_all():
    assert R.uid_note({}) == ""
    assert R.uid_note({PID: [U, W]}).count(PID) == 1 and U in R.uid_note({PID: [U, W]}) and W in R.uid_note({PID: [U, W]})
    many = R.uid_note({f"北投區-某段-{i}地號等2筆": [U] for i in range(1, 6)})
    assert [f"-{i}地號" in many for i in range(1, 6)] == [True, True, True, False, False] and many.startswith("5 projects")
    assert "\n" not in many


# ── the file ─────────────────────────────────────────────────────────────────

ENTRIES = [unit(U, UNIT), unit(V, NEXT)]


def files(entries=ENTRIES):
    """The text without and with the list, and the document with it."""
    data, recs, _ = records(entries)
    uids, retired, _ = uid_list(entries)
    doc = R.document(data, PROJECTS, recs, uids, retired)
    return R.data_file(R.document(data, PROJECTS, recs)), R.data_file(doc), doc


def test_the_file_has_one_project_on_each_line():
    _, text, _ = files()
    lines = text.splitlines()
    at = lines.index('"project_uids":{')
    assert [x.rstrip(",") for x in lines[at + 1:at + 3]] == sorted([f'"{PID}":"{U}"', f'"{OTHER}":"{V}"']) and lines[at + 3].startswith("}")
    assert at < lines.index('"units":[') < lines.index('"applications":[')


def test_the_page_and_the_next_run_read_the_file_as_it_was_made():
    third = [*ENTRIES, merge(U, V)]
    _, text, doc = files(third)
    assert R.parse(text) == doc and doc["retired_uids"] == {U: V}
    assert R.parse(text)["schema_version"] == 1


def test_a_project_without_an_application_is_in_the_list():
    data, recs, _ = records(ENTRIES)
    alone = [r for r in recs if r.get("project_id") != OTHER]
    doc = R.document({**data, "applications": []}, PROJECTS, alone, *uid_list(ENTRIES)[:2])
    assert not any(r.get("project_id") == OTHER for r in doc["applications"]) and doc["project_uids"][OTHER] == V


def test_without_a_uid_the_file_is_the_one_of_before():
    data, recs, _ = records(ENTRIES)
    before = R.document(data, PROJECTS, recs)
    assert R.data_file(R.document(data, PROJECTS, recs, {}, {})) == R.data_file(before)
    assert set(before) == {"schema_version", "observed_at", "payload", "counts", "steps", "units", "applications"}


def test_the_list_changes_nothing_else_in_the_file():
    plain, text, doc = files()
    added = [x for x in text.splitlines() if x not in plain.splitlines()]
    assert len(added) == 4 and all("u-" in x or x in ('"project_uids":{', "},") for x in added)
    data, recs, _ = records(ENTRIES)
    assert R.problems(data, PROJECTS, recs, doc) == []


# ── the reader of the ledger ─────────────────────────────────────────────────

def test_the_ledger_is_read_from_a_text_as_from_its_file(tmp_path):
    text = dump_entries(ENTRIES) + "\n"
    path = tmp_path / "i.jsonl"
    path.write_text(text, encoding="utf-8")
    assert identity_store.parse_entries(text, path) == load_entries(path) == ENTRIES
    broken = text + "{cut\n"
    path.write_text(broken, encoding="utf-8")
    said = []
    for read in (lambda: identity_store.parse_entries(broken, path), lambda: load_entries(path)):
        with pytest.raises(I.IdentityError) as e:
            read()
        said.append(str(e.value))
    assert said[0] == said[1] and "line 4" in said[0] and str(path) in said[0]


# ── the publisher ────────────────────────────────────────────────────────────

def ledger(box):  # noqa: F811
    return IdentityLedger(box.repo / "pending/ledger.jsonl")


def first_two():
    """Two projects of the test town, whose approvals are different ones."""
    a = TOWN[0]
    keys = set(map(I.approval, a["nodes"]))
    return a, next(p for p in TOWN[1:] if not keys & set(map(I.approval, p["nodes"])))


def appended(box, *entries):  # noqa: F811
    ledger(box).append(entries)
    assert lane(box.repo) == 0


def test_an_appended_uid_is_in_the_next_file(box):  # noqa: F811
    a, _ = first_two()
    assert box.publish() == 0, box.said.err
    before = published(box)[0]
    assert "project_uids" not in before and "retired_uids" not in before
    appended(box, unit(U, a))
    assert box.publish() == 0, box.said.err
    doc = published(box)[0]
    assert doc["project_uids"] == {a["project_id"]: U} and "[WARN]" not in box.said.err
    assert (doc["applications"], doc["units"]) == (before["applications"], before["units"]) and box.remote() == box.head()

    assert box.publish("--confirmed-at", "2026-12-27T03:00:30+08:00") == 0 and box.files() == {STAMP}      # a day without a change


def test_a_doubtful_uid_is_left_out_and_named(box):  # noqa: F811
    a, b = first_two()
    c = next(p for p in TOWN if p not in (a, b) and not set(map(I.approval, p["nodes"])) & set(map(I.approval, [*a["nodes"], *b["nodes"]])))
    appended(box, I.replace(unit(U, a), members=tuple(dict.fromkeys(map(I.approval, [*a["nodes"], *b["nodes"]])))), unit(V, c))
    assert box.publish("--dry-run") == 0 and "[WARN] " in box.said.err
    assert box.publish() == 0
    (note,) = [x for x in box.said.err.splitlines() if x.startswith("[WARN] ")]
    assert a["project_id"] in note and b["project_id"] in note and U in note and c["project_id"] not in note
    doc = published(box)[0]
    data = json.loads((box.repo / "pending/projects.pending.json").read_text(encoding="utf-8"))
    assert doc["project_uids"] == {c["project_id"]: V} and len(doc["applications"]) == data["counts"]["applications"]


def test_the_list_and_the_digest_come_from_one_read(box, monkeypatch):  # noqa: F811
    """The operator appends while the publisher works. The file of today must be the one of the checked ledger."""
    a, b = first_two()
    appended(box, unit(U, a))
    real = PUB.pending_daily.build_reasons

    def during(*args):
        found = real(*args)
        ledger(box).append([unit(V, b)])
        return found
    monkeypatch.setattr(PUB.pending_daily, "build_reasons", during)
    assert box.publish() == 0, box.said.err
    assert published(box)[0]["project_uids"] == {a["project_id"]: U}


# ── the daily command and the status page ────────────────────────────────────

NOTE = f"2 projects stand without a uid: {PID} ({U}); {OTHER} ({U})"


def test_a_good_publication_keeps_its_note(day, child):  # noqa: F811
    child(0, f"something else\n[WARN] {NOTE}\n")
    assert day(MOVED, "--publish") == 0
    r = day.runs()[-1]
    assert (r["publish"], r["publish_reason"], r["exit_code"], r["result"]) == ("published", NOTE, 0, "updated")
    assert "told" in day.said.out and NOTE in day.said.out + day.said.err


def test_a_good_publication_without_a_note_says_nothing(day, child):  # noqa: F811
    child(0, "something else\n")
    assert day(MOVED, "--publish") == 0 and day.runs()[-1]["publish_reason"] == ""


@pytest.mark.parametrize("note", [NOTE, "x" * 900], ids=["short", "long"])
def test_after_a_failure_the_error_stands_first(day, child, note):  # noqa: F811
    child(1, f"[WARN] {note}\n[ERROR] git push failed: no credential\n")
    assert day(MOVED, "--publish") == 1
    r = day.runs()[-1]
    assert r["publish"] == "failed" and r["publish_reason"].startswith("git push failed: no credential\n" + note[:200]) and len(r["publish_reason"]) <= 600


def test_an_error_alone_reads_as_before(day, child):  # noqa: F811
    child(1, "[ERROR] git push failed: one\ntwo\n\nthree\n")
    assert day(MOVED, "--publish") == 1 and day.runs()[-1]["publish_reason"].splitlines() == ["git push failed: one", "two", "", "three"]


def test_from_the_ledger_to_the_status_page(box, day, child):  # noqa: F811
    """Acceptance: what the publisher says about a doubtful uid is what the operator reads in the row of the run."""
    a, b = first_two()
    appended(box, I.replace(unit(U, a), members=tuple(dict.fromkeys(map(I.approval, [*a["nodes"], *b["nodes"]])))))
    assert box.publish() == 0
    child(0, box.said.err)
    assert day(MOVED, "--publish") == 0
    page = cycle_status._render_pending(day.runs(), day.clock["now"].isoformat(timespec="seconds"))
    row = page[page.index('<tr class="pending '):page.index("</tr>", page.index('<tr class="pending '))]
    assert a["project_id"] in row and b["project_id"] in row and U in row and "已發布" in row
