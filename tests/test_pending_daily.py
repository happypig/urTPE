# -*- coding: utf-8 -*-
"""One day of the pending lane (openspec change pending-daily-run, board item O9 part 1).

The pages are the frozen ones of `test_pending_dataset`: real rows of 2026-12-24, filled up to 12 pages. Nothing here
reads the live `pending/`: the gazette cycle runs this suite, and the pending lane must not be able to stop it (O-D4)."""
from __future__ import annotations

import copy
import http.client
import json
from datetime import datetime, timedelta

import pytest

from scripts import pending_applications as CLI
from tests.test_pending_dataset import DUNHUA, PAGES, PROJECTS, WRONG, City, member, unit_with, with_wrong
from urtpe import applications as A
from urtpe import pending_daily as P
from urtpe.identity_store import IdentityLedger

LOST = "大安區"
#: cases that no project holds: the check against the held cases does not see that they are gone
EXTRA = [[LOST, f"1090{i:04d}", f"擬訂臺北市大安區乙段{i}地號等2筆土地都市更新事業計畫案", "某街廓", "乙建設", "業已提出申請審查"]
         for i in range(1, 31)]
BASE = copy.deepcopy(PAGES)
BASE[LOST] += EXTRA


def rows(pages):
    return [A.DistrictRow(*r) for found in pages.values() for r in found]


def edited(edit, pages=BASE):
    new = copy.deepcopy(pages)
    edit(new)
    return new


def row(pages, district, case_id):
    (r,) = [r for r in pages[district] if r[1] == case_id]
    return r


def put(district, case_id, column, value):
    return lambda pages: row(pages, district, case_id).__setitem__(column, value)


def changes(edit):
    return P.compare(rows(BASE), rows(edited(edit)))


def aid(district, case_id, pages=BASE):
    r = row(pages, district, case_id)
    return A.application_id(A.identity.application(r[1], district, r[2]))


# ── the comparison ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("column,field", [(3, "place"), (4, "applicant"), (5, "status")])
def test_a_changed_field_names_the_old_and_the_new_value(column, field):
    old = row(BASE, "內湖區", "11511010")[column]
    (c,) = changes(put("內湖區", "11511010", column, "新的"))
    assert (c["kind"], c["application_id"], c["case_id"]) == ("changed", aid("內湖區", "11511010"), "11511010")
    assert c["fields"] == {field: {"from": old, "to": "新的"}} and "other_land" not in c


def test_new_and_gone():
    (c,) = changes(lambda p: p[LOST].append([LOST, "11512099", "擬訂臺北市大安區丙段1地號等2筆土地都市更新事業計畫案", "", "", "無"]))
    assert (c["kind"], c["case_id"], c["status"], c["district"]) == ("new", "11512099", "無", LOST)
    (c,) = changes(lambda p: p[LOST].remove(EXTRA[0]))
    assert (c["kind"], c["application_id"], c["status"]) == ("gone", aid(LOST, "10900001"), "業已提出申請審查")


def test_a_renamed_case_is_one_change():
    name = "變更臺北市大安區乙段1地號等3筆土地都市更新事業計畫案"            # the same land: other stage, other count

    def edit(p):
        row(p, LOST, "10900001")[2] = name
        row(p, LOST, "10900001")[5] = "業經本府核定"
    (c,) = changes(edit)
    assert c["kind"] == "changed" and c["fields"]["case_name"] == {"from": EXTRA[0][2], "to": name}
    assert c["fields"]["status"]["to"] == "業經本府核定"
    assert c["application_id"] == aid(LOST, "10900001") and "other_land" not in c


def test_a_name_that_differs_in_spaces_keeps_its_id():
    (c,) = changes(put(LOST, "10900001", 2, EXTRA[0][2].replace("大安區", "大安區 ")))
    assert c["kind"] == "changed" and list(c["fields"]) == ["case_name"] and c["application_id"] == aid(LOST, "10900001")


@pytest.mark.parametrize("district,other", [("信義區", "大安區"), ("大安區", "信義區")])
def test_a_conflicting_number_changes_for_the_right_case(district, other):
    (c,) = changes(put(district, "11510016", 5, "新的"))
    assert (c["kind"], c["district"], c["application_id"]) == ("changed", district, aid(district, "11510016"))
    (c,) = changes(put(district, "11510016", 2, "擬訂臺北市某案"))
    assert (c["kind"], c["district"], c["application_id"], c["other_land"]) == ("changed", district, aid(district, "11510016"), True)
    (c,) = changes(lambda p: p[district].remove(row(p, district, "11510016")))
    assert (c["kind"], c["application_id"]) == ("gone", aid(district, "11510016")) and c["application_id"] != aid(other, "11510016")


def test_a_corrected_number_is_gone_and_new_with_the_other_number():
    found = {c["kind"]: c for c in changes(put("松山區", "11509011", 1, "11510011"))}
    assert set(found) == {"gone", "new"}
    assert (found["gone"]["case_id"], found["gone"]["same_name_under"]) == ("11509011", ["11510011"])
    assert (found["new"]["case_id"], found["new"]["same_name_under"]) == ("11510011", ["11509011"])


def test_a_number_that_is_used_again_is_marked_and_names_the_new_number():
    """The city gives 10900001 to another case, and its old case gets a new number."""
    def edit(p):
        row(p, LOST, "10900001")[2] = "擬訂臺北市大安區丁段9地號等2筆土地都市更新事業計畫案"
        p[LOST].append([LOST, "11512001", *EXTRA[0][2:]])
    found = {c["case_id"]: c for c in changes(edit)}
    assert {i: c["kind"] for i, c in found.items()} == {"10900001": "changed", "11512001": "new"}
    assert found["10900001"]["other_land"] is True and found["10900001"]["same_name_under"] == ["11512001"]
    assert found["11512001"]["same_name_under"] == ["10900001"]


def test_two_names_that_change_under_one_number_are_one_marked_change():
    def two(p):
        p[LOST].append([LOST, "10900001", "擬訂臺北市大安區戊段1地號等2筆土地都市更新事業計畫案", "", "", "無"])
    before = edited(two)

    def edit(p):
        for i, r in enumerate(r for r in p[LOST] if r[1] == "10900001"):
            r[2] = f"擬訂臺北市大安區己段{i + 1}地號等2筆土地都市更新事業計畫案"
    (c,) = P.compare(rows(before), rows(edited(edit, before)))
    assert (c["kind"], c["application_id"], c["other_land"]) == ("changed", aid(LOST, "10900001"), True)
    assert "己段1地號" in c["fields"]["case_name"]["to"] and "己段2地號" in c["fields"]["case_name"]["to"]


def test_a_case_that_changes_its_district_is_gone_and_new_and_names_the_other():
    def edit(p):
        p[LOST].remove(EXTRA[0])
        p["信義區"].append(["信義區", "10900001", "擬訂臺北市信義區乙段1地號等2筆土地都市更新事業計畫案", *EXTRA[0][3:]])
    found = {c["kind"]: c for c in changes(edit)}
    assert set(found) == {"gone", "new"} and found["gone"]["case_id"] == found["new"]["case_id"] == "10900001"
    assert (found["gone"]["district"], found["gone"]["same_number_in"]) == (LOST, ["信義區"])
    assert (found["new"]["district"], found["new"]["same_number_in"]) == ("信義區", [LOST])


def _reversed(p):
    for found in p.values():
        found.reverse()


def _short_number(p):
    for found in p.values():
        for r in found:
            r[1] = r[1].removeprefix("0")


@pytest.mark.parametrize("edit", [lambda p: None, _reversed, _short_number, lambda p: p[LOST].append(EXTRA[0])])
def test_what_is_no_difference(edit):
    assert changes(edit) == []


def test_a_meeting_label_is_marked():
    (c,) = changes(put(LOST, "11011301", 5, "新的"))
    assert c["meeting_label"] is True


# ── the limit ────────────────────────────────────────────────────────────────

def lose(n):
    return lambda p: p.__setitem__(LOST, [r for r in p[LOST] if r not in EXTRA[:n]])


def test_the_limit():
    assert P.drop_problem(changes(lose(P.MAX_GONE)), {}) == ""
    problem = P.drop_problem(changes(lose(P.MAX_GONE + 1)), {})
    assert LOST in problem and f"--accept-drop {LOST}:{P.MAX_GONE + 1}" in problem and "10900001" in problem


def test_new_rows_do_not_hide_a_loss():
    def edit(p):
        lose(8)(p)
        p[LOST] += [[LOST, f"1151299{i}", f"擬訂臺北市大安區庚段{i}地號等2筆土地都市更新事業計畫案", "", "", "無"] for i in range(8)]
    assert LOST in P.drop_problem(changes(edit), {})


def test_renamed_cases_are_not_gone():
    def edit(p):
        for i in range(1, 11):
            r = row(p, LOST, f"1090{i:04d}")
            r[2] = r[2].replace("擬訂", "變更")
    assert P.drop_problem(changes(edit), {}) == ""


def test_a_person_accepts_one_district_up_to_a_number():
    found = changes(lose(8))
    assert P.drop_problem(found, {LOST: 8}) == "" and P.accepted(found, {LOST: 8}) == {LOST: 8}
    assert P.drop_problem(found, {LOST: 7}) and P.drop_problem(found, {"信義區": 8})
    assert P.accepted(changes(lose(2)), {LOST: 8}) == {}


# ── the reasons to build, and the age ────────────────────────────────────────

def test_the_reasons_to_build():
    dataset = {"source": {"reading_sha256": "r", "payload_sha256": "p", "identity_sha256": "i"}}
    assert P.build_reasons(dataset, "r", "p", "i") == []
    assert P.build_reasons(dataset, "R", "P", "I") == ["reading", "payload", "identity ledger"]
    assert P.build_reasons(None, "r", "p", "i") == ["no dataset"]
    del dataset["source"]["identity_sha256"]
    assert P.build_reasons(dataset, "r", "p", "") == ["identity ledger"]


# ── the command ──────────────────────────────────────────────────────────────

def _silent_platform(_what, _case_id, _seconds):
    """The case platform is down. `test_pending_platform.py` tests what the lane asks it."""
    raise OSError("no platform in this test")


@pytest.fixture
def day(tmp_path, monkeypatch, capsys):
    """`day(pages)` is one run; the clock moves a day before each."""
    monkeypatch.setattr(CLI, "PAUSE", 0)
    monkeypatch.setattr(CLI, "ASK_PAUSE", 0)
    payload = tmp_path / "data" / "projects.json"
    payload.parent.mkdir()
    ledger = tmp_path / "ledger" / "identities.jsonl"
    clock = {"now": datetime.fromisoformat("2026-12-24T06:30:00+08:00")}
    monkeypatch.setattr(CLI, "_now", lambda: clock["now"].isoformat(timespec="seconds"))

    def emit(date):
        payload.write_text(json.dumps({"published_date": date, "projects": PROJECTS}, ensure_ascii=False), encoding="utf-8")

    def go(pages=BASE, *args, command="daily", fetch=None, ask=_silent_platform):
        clock["now"] += timedelta(days=1)
        code = CLI.main(["--payload", str(payload), "--ledger", str(ledger), "--out", str(tmp_path / "pending"), command, *args],
                        fetch=fetch or City(pages), ask=ask)
        go.said = capsys.readouterr()
        return code

    def tree(*but):
        return {p.relative_to(go.out).as_posix(): p.read_bytes() for p in go.out.rglob("*")
                if p.is_file() and p.name not in but}

    emit("2026-12-17")
    go.out, go.root, go.ledger, go.emit, go.clock = tmp_path / "pending", tmp_path, ledger, emit, clock
    go.tree = tree
    go.runs = lambda: [json.loads(x) for x in (go.out / CLI.RUNS).read_text(encoding="utf-8").splitlines()]
    go.log = lambda: ([json.loads(x) for x in (go.out / CLI.CHANGES).read_text(encoding="utf-8").splitlines()]
                      if (go.out / CLI.CHANGES).exists() else [])
    go.data = lambda: json.loads((go.out / CLI.DATASET).read_text(encoding="utf-8"))
    go.kept = lambda: sorted(p.name for p in (go.out / "readings").glob("*.json"))
    return go


def test_a_read_that_passes_its_limit_is_a_failed_run_with_a_record(day, monkeypatch):
    """Windows ends the task after ten minutes, with no record. The read must end itself before that."""
    day()
    before, clock, asked = day.tree(CLI.RUNS), {"s": 0.0}, []
    city = City(BASE)

    def slow(url):
        asked.append(url)
        clock["s"] += 125                                                   # one page at its worst
        return city(url)
    monkeypatch.setattr(CLI.time, "monotonic", lambda: clock["s"])
    assert day(fetch=slow) == 1
    r = day.runs()[-1]
    assert r["result"] == "failed" and "7 minutes" in r["reason"] and len(asked) == 4 and clock["s"] <= 540
    assert day.tree(CLI.RUNS) == before


MOVED = edited(put(LOST, "10900001", 5, "業經本府核定"))


def test_the_first_reading_is_the_start_and_not_a_change(day):
    assert day() == 0, day.said.err
    (r,) = day.runs()
    assert (r["result"], r["exit_code"], r["reading"], r["dataset"], r["build_reasons"]) == ("updated", 0, "kept", "built", ["no dataset"])
    assert r["changes"] == {"new": 0, "gone": 0, "changed": 0} and day.log() == [] and len(day.kept()) == 1


def test_a_day_without_a_change_writes_only_its_record(day):
    day()
    before = day.tree(CLI.RUNS)
    for _ in range(3):
        assert day() == 0
    assert day.tree(CLI.RUNS) == before
    r = day.runs()[-1]
    assert (r["result"], r["reading"], r["dataset"]) == ("unchanged", "unchanged", "unchanged")
    assert r["data_observed_at"].startswith("2026-12-25") and r["data_confirmed_at"].startswith("2026-12-28") and r["data_age_hours"] == 0


def test_a_changed_day_is_kept_logged_and_built(day):
    day()
    assert day(MOVED) == 0
    r, (batch,) = day.runs()[-1], day.log()
    assert (r["result"], r["build_reasons"], r["changes"]) == ("updated", ["reading"], {"new": 0, "gone": 0, "changed": 1})
    assert [batch["from"], batch["to"]] == day.kept() == [batch["from"], r["reading_file"]]
    assert batch["changes"][0]["fields"]["status"]["to"] == "業經本府核定"
    (e,) = [e for e in day.data()["applications"] if e["case_id"] == "10900001"]
    assert e["status"] == "業經本府核定"


def test_a_changed_payload_or_ledger_builds_from_the_same_reading(day):
    day()
    day.emit("2026-12-31")
    assert day() == 0 and day.data()["source"]["gazette"] == "2026-12-31"
    assert (day.runs()[-1]["result"], day.runs()[-1]["build_reasons"]) == ("rebuilt", ["payload"])
    IdentityLedger(day.ledger).append([unit_with(DUNHUA, member("11509011", "松山區"))])
    assert day() == 0 and day.runs()[-1]["build_reasons"] == ["identity ledger"]
    assert day.data()["source"]["identity_entries"] == 1 and len(day.kept()) == 1 and day.log() == []


def test_a_damaged_dataset_is_built_again(day):
    day()
    (day.out / CLI.DATASET).write_text('{"cut', encoding="utf-8")
    assert day() == 0 and day.runs()[-1]["build_reasons"] == ["no dataset"] and day.data()["counts"]


def _raise(exc):
    def fetch(_url):
        raise exc
    return fetch


@pytest.mark.parametrize("fetch,result,cause", [
    (City(BASE, broken="文山區"), "refused", "文山區"), (City(edited(lose(8))), "refused", "--accept-drop"),
    (_raise(TimeoutError("timed out")), "failed", "timed out"), (_raise(http.client.IncompleteRead(b"")), "failed", "IncompleteRead"),
    (_raise(RuntimeError("no such thing")), "failed", "no such thing")])
def test_a_bad_day_is_recorded_and_keeps_the_old_files(day, fetch, result, cause):
    day()
    before = day.tree(CLI.RUNS)
    assert day(fetch=fetch) == 1
    assert day(fetch=fetch) == 1
    assert day.tree(CLI.RUNS) == before
    r = day.runs()[-1]
    assert (r["result"], r["exit_code"]) == (result, 1) and cause in r["reason"] and cause in day.said.err
    assert r["data_age_hours"] == 48 and r["data_confirmed_at"].startswith("2026-12-25")
    # a run that compared nothing states no numbers: zeros would read as a quiet day
    assert r["changes"] == ({"new": 0, "gone": 8, "changed": 0} if cause == "--accept-drop" else None)


NAMED = [{"district": "北投區", "case_id": "517-1", "case_name": WRONG[2], "status": WRONG[5]}]


def test_a_day_with_a_wrong_number_is_good_and_names_the_row(day):
    """The page of 2026-12-29: one cell of 3,676 rows was wrong, and the day was lost."""
    day()
    assert day(with_wrong(WRONG, pages=MOVED)) == 0, day.said.err
    r = day.runs()[-1]
    assert (r["result"], r["changes"], r["set_aside"]) == ("updated", {"new": 0, "gone": 0, "changed": 1}, NAMED)
    assert "517-1" in day.said.out and "set_aside" not in day.runs()[0]
    assert "517-1" not in {e["case_id"] for e in day.data()["applications"]}
    assert day(with_wrong(WRONG, pages=MOVED)) == 0                          # the row still stands on the page
    r = day.runs()[-1]
    assert (r["result"], r["reading"], r["set_aside"], len(day.kept())) == ("unchanged", "unchanged", NAMED, 2)
    assert day(MOVED) == 0 and "set_aside" not in day.runs()[-1]             # the city corrected it


def test_a_wrong_number_alone_is_no_change(day):
    day()
    assert day(with_wrong(WRONG, pages=BASE)) == 0
    assert (day.runs()[-1]["reading"], day.runs()[-1]["set_aside"], len(day.kept()), day.log()) == ("unchanged", NAMED, 1, [])


def test_a_refused_day_names_the_row_too(day):
    day()
    assert day(with_wrong(WRONG, pages=edited(lose(8)))) == 1
    r = day.runs()[-1]
    assert (r["result"], r["set_aside"]) == ("refused", NAMED) and "--accept-drop" in r["reason"]


def test_a_damaged_number_of_a_known_case_is_gone(day):
    day()
    assert day(edited(put(LOST, "10900001", 1, "乙1"))) == 0
    r = day.runs()[-1]
    assert r["changes"] == {"new": 0, "gone": 1, "changed": 0} and [x["case_id"] for x in r["set_aside"]] == ["乙1"]


def test_an_accepted_drop_is_kept_and_recorded_once(day):
    day()
    assert day(edited(lose(20)), "--accept-drop", f"{LOST}:8") == 1
    assert day(edited(lose(8)), "--accept-drop", f"{LOST}:8") == 0
    assert day.runs()[-1]["accepted_drop"] == day.log()[-1]["accepted_drop"] == {LOST: 8}
    assert day.runs()[-1]["changes"]["gone"] == 8
    assert day(edited(lose(16))) == 1


@pytest.mark.parametrize("bad", ["大安:8", "大安區", "大安區:x", "大安區:-1"])
def test_an_acceptance_that_names_nothing_is_bad_usage(day, bad):
    with pytest.raises(SystemExit) as e:
        day(BASE, "--accept-drop", bad)
    assert e.value.code == 2


def test_a_held_lock_is_recorded_and_writes_nothing_else(day):
    day()
    before = day.tree(CLI.RUNS)
    with CLI.SingleWriterLock(day.out):
        assert day(MOVED) == CLI.EXIT_LOCK_HELD
    assert day.tree(CLI.RUNS) == before
    assert (day.runs()[-1]["result"], day.runs()[-1]["exit_code"]) == ("locked", 5)


def test_a_run_that_stopped_before_the_log_loses_no_change(day, monkeypatch):
    day()
    with monkeypatch.context() as m:
        def stop(path, record, real=CLI._append):
            if path.name == CLI.CHANGES:
                raise OSError("disk full")
            real(path, record)
        m.setattr(CLI, "_append", stop)
        assert day(MOVED) == 1
    assert len(day.kept()) == 2 and day.log() == [] and day.runs()[-1]["reading"] == "kept"
    assert day(MOVED) == 0
    (batch,) = day.log()
    assert batch["recovered"] is True and [batch["from"], batch["to"]] == day.kept()
    assert day.runs()[-1]["build_reasons"] == ["reading"]
    assert day(MOVED) == 0 and len(day.log()) == 1


def test_a_cut_line_of_the_log_is_derived_again(day):
    day()
    day(MOVED)
    path = day.out / CLI.CHANGES
    path.write_bytes(path.read_bytes()[:40])
    assert day(MOVED) == 0
    whole = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()[1:]]
    assert len(whole) == 1 and whole[0]["to"] == day.kept()[-1]


def test_a_failed_build_is_tried_again_on_a_quiet_day(day):
    day()
    old = (day.out / CLI.DATASET).read_bytes()
    day.ledger.parent.mkdir()
    day.ledger.write_text("{cut\n", encoding="utf-8")
    assert day(MOVED) == 1
    r = day.runs()[-1]
    assert (r["result"], r["reading"], r["dataset"]) == ("refused", "kept", "") and (day.out / CLI.DATASET).read_bytes() == old
    assert r["data_confirmed_at"].startswith("2026-12-25") and r["data_age_hours"] == 24      # the old rows are what a reader has
    day.ledger.write_text("", encoding="utf-8")
    assert day(MOVED) == 0 and day.runs()[-1]["result"] == "rebuilt" and "reading" in day.runs()[-1]["build_reasons"]
    assert day.runs()[-1]["data_age_hours"] == 0


def test_a_damaged_last_reading_is_refused(day):
    day()
    (day.out / "readings" / day.kept()[0]).write_text('{"cut', encoding="utf-8")
    assert day() == 1 and day.kept()[0] in day.runs()[-1]["reason"] and len(day.kept()) == 1


def test_read_by_hand_has_the_same_rules(day):
    assert day(command="read") == 0
    assert day(command="read") == 0 and len(day.kept()) == 1
    assert day(edited(lose(8)), command="read") == 1 and len(day.kept()) == 1
    assert day(MOVED, command="read") == 0 and len(day.kept()) == 2 and len(day.log()) == 1
    assert not (day.out / CLI.RUNS).exists()


def test_the_lane_writes_only_in_its_own_tree(day):
    day()
    day(MOVED)
    outside = {p.relative_to(day.root).parts[0] for p in day.root.rglob("*") if p.is_file()}
    assert outside == {"data", "pending"}
    assert [p.name for p in (day.root / "data").iterdir()] == ["projects.json"]
    assert set(day.tree()) == {CLI.DATASET, CLI.RUNS, CLI.CHANGES, *("readings/" + n for n in day.kept())}


def test_git_takes_no_optional_lock(monkeypatch, tmp_path):
    asked = []
    monkeypatch.setattr(CLI.subprocess, "run", lambda argv, **kw: asked.append(argv) or type("R", (), {"returncode": 0, "stdout": ""}))
    CLI.payload_commit(tmp_path / "projects.json")
    assert asked and all(a[:2] == ["git", "--no-optional-locks"] for a in asked)
