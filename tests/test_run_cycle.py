# -*- coding: utf-8 -*-
"""A4 — the PDF-cycle coordinator's adapters and orchestration (`scripts/run_cycle.py`).

openspec change a4-pdf-cycle-coordinator, capability `pdf-cycle-coordinator`. The pure rules
are in `test_cycle.py`. Here the script runs with doubles for the subprocess runner, git, the
clock and the archive, and with the REAL `SingleWriterLock` and the real record store over
temp directories, because the lock behaviour is the point (the A8 lesson: a parent that holds
the lock makes the child exit 5).

Nothing here reaches the network, runs a real step, or touches the real `data/`.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import cycle  # noqa: E402
from urtpe.lock import LOCK_NAME, SingleWriterLock  # noqa: E402

SCRIPT = ROOT / "scripts" / "run_cycle.py"
NEW = cycle.Archived("2026-11-19", "b" * 64, "/archive/new.pdf")
TZ = timezone(timedelta(hours=8))


@pytest.fixture(scope="module")
def rc():
    spec = importlib.util.spec_from_file_location("run_cycle_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod            # dataclasses looks its own module up here
    spec.loader.exec_module(mod)
    return mod


UNCHANGED_PERMITS = {"status": "unchanged", "cause": "", "new": 0, "numbers": [], "newest": "2026-09-30"}


def _name_of(argv):
    joined = " ".join(str(a) for a in argv)
    if "poll_gazette.py" in joined:
        return "poll_gazette"
    if "poll_p168.py" in joined:
        return "poll_p168"
    if "refresh_awaiting_caches.py" in joined:
        return "refresh"
    if "find_new_cases.py" in joined:
        return "find_new_cases"
    if "renew_permit_files.py" in joined:
        return {"permits": "renew_permits", "licences": "renew_licences"}[argv[argv.index("--files") + 1]]
    if "post_ingest_check.py" in joined:
        return "post_ingest_check"
    if "publish_emission.py" in joined:
        return "publish_emission"
    if "publish_release_diff.py" in joined:
        return "publish_report"
    if "viewer_smoke.js" in joined:
        return "viewer_smoke"
    if "pytest" in joined:
        return "tests"
    if "urtpe.cli" in joined and "--from-js" in joined:
        return "rebuild"
    if "urtpe.cli" in joined:
        return "ingest"
    raise AssertionError("unknown command: %s" % joined)


class Harness:
    """The coordinator over temp directories, with every outward call replaced."""

    def __init__(self, tmp_path, rc):
        self.rc = rc
        self.data = tmp_path / "data"
        self.archive = tmp_path / "gazettes"
        self.data.mkdir()
        self.archive.mkdir()
        self.calls = []                    # (step name, argv)
        self.results = {}                  # step name -> RunResult | callable(argv) -> RunResult
        self.dirty = []
        self.git_calls = []
        self.archived = [NEW]
        self.dataset = "2026-11-12"
        self.verify = (True, "")
        self.city = (True, "")             # what the city host answers, or an exception
        self.city_calls = 0
        self.store = rc.CycleStore(self.archive)
        self.status_calls = 0
        self.status_error = None
        self.during = []                   # filled by a test's runner hook

    def runner(self, argv, timeout):
        name = _name_of(argv)
        self.calls.append((name, list(argv)))
        res = self.results.get(name)
        if callable(res):
            res = res(argv)
        if res is None:
            body = {"status": "unchanged"} if name.startswith("poll_") else UNCHANGED_PERMITS if name in cycle.RENEWALS else None
            res = self.rc.RunResult(0, stdout=json.dumps(body) if body else "")
        return res

    def git_dirty(self, paths):
        self.git_calls.append(tuple(paths))
        return list(self.dirty)

    def city_answers(self):
        self.city_calls += 1
        if isinstance(self.city, Exception):
            raise self.city
        return self.city

    def status_page(self):
        self.status_calls += 1
        if self.status_error:
            raise self.status_error

    def deps(self):
        return self.rc.Deps(
            runner=self.runner, git_dirty=self.git_dirty, store=self.store,
            clock=lambda: datetime(2026, 11, 23, 6, 0, tzinfo=TZ),
            list_archived=lambda: list(self.archived),
            verify=lambda a: self.verify,
            dataset_date=lambda: self.dataset,
            data_dir=self.data, archive_dir=self.archive,
            city_answers=self.city_answers,
            status_page=self.status_page)

    def run(self, **opts):
        return self.rc.run(self.rc.Options(python="py", **opts), self.deps())

    def names(self):
        return [n for n, _ in self.calls]

    def records(self):
        return self.store.read_records()

    def state(self):
        return self.store.load_state()


@pytest.fixture
def h(tmp_path, rc):
    return Harness(tmp_path, rc)


# --- 1.13 the order, and git ---------------------------------------------------------------

def test_a_new_gazette_runs_every_step_once_in_order(h):
    assert h.run() == 0
    assert h.names() == ["poll_gazette", "poll_p168", "ingest", "refresh", "find_new_cases",
                         "renew_permits", "renew_licences", "rebuild", "post_ingest_check", "tests", "viewer_smoke", "publish_emission",
                         "publish_report"]
    ingest_argv = dict(h.calls)["ingest"]
    assert NEW.path in ingest_argv                       # the archived dated file, never the live link


def test_a_finished_cycle_is_recorded_and_the_hash_is_finished(h):
    assert h.run() == 0
    (rec,) = h.records()
    assert rec["outcome"] == "ingested" and rec["exit_code"] == 0
    assert rec["last_stage"] == "publish_report" and rec["failed_stage"] == ""
    assert rec["sha256"] == NEW.sha256
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


def test_the_only_git_interaction_is_one_read_only_status_over_the_owned_paths(h):
    """Still true of the COORDINATOR after a5-cycle-emission-publication: the commits and the
    pushes belong to the two child publishers, run through the runner, never to this process."""
    assert h.run() == 0
    assert h.git_calls == [tuple(cycle.OWNED_PATHS)]
    committers = [n for n, _ in h.calls if n in ("publish_emission", "publish_report")]
    assert committers == ["publish_emission", "publish_report"]


def test_the_script_names_no_git_write_command():
    text = SCRIPT.read_text(encoding="utf-8")
    assert not re.search(r"""["'](push|commit|checkout|stash|reset|clean|restore)["']""", text)
    assert "git" in text                                   # it does read status


def test_an_unchanged_page_with_nothing_newer_runs_only_the_two_polls(h):
    h.dataset = NEW.gazette_id
    assert h.run() == 0
    assert h.names() == ["poll_gazette", "poll_p168"]
    (rec,) = h.records()
    assert rec["outcome"] == "nothing_new"
    assert list(h.data.iterdir()) == []                    # nothing written to the emitted tree


def test_a_dirty_owned_path_on_a_quiet_day_does_not_stop_the_run(h):
    h.dataset = NEW.gazette_id
    h.dirty = ["viewer/projects.data.js"]
    assert h.run() == 0
    assert h.records()[0]["outcome"] == "nothing_new"


def test_a_chosen_archive_root_reaches_both_polls(h):
    assert h.run(archive_root=str(h.archive)) == 0
    for name in ("poll_gazette", "poll_p168"):
        argv = dict(h.calls)[name]
        assert argv[argv.index("--archive-root") + 1] == str(h.archive)


# --- dirty tree (U6 proof 9) ---------------------------------------------------------------------

def test_a_dirty_owned_path_with_a_gazette_ready_stops_with_exit_6(h):
    h.dirty = ["viewer/projects.data.js", "docs/etl_process.html"]
    assert h.run() == 6
    assert h.names() == ["poll_gazette", "poll_p168"]      # nothing wrote
    (rec,) = h.records()
    assert rec["outcome"] == "dirty_tree"
    assert "viewer/projects.data.js" in rec["reason"] and "docs/etl_process.html" in rec["reason"]
    assert h.state()["hashes"] == {}                       # transient: the hash is untouched


def test_the_next_run_after_a_dirty_tree_tries_the_same_gazette_again(h):
    h.dirty = ["viewer/projects.data.js"]
    assert h.run() == 6
    h.dirty = []
    h.calls.clear()
    assert h.run() == 0
    assert "ingest" in h.names()


def test_resuming_past_the_ingest_skips_the_dirty_check_because_the_dirt_is_this_cycles(h):
    state = h.state()
    cycle.mark_in_progress(state, NEW.sha256, NEW.gazette_id, "refresh", "2026-11-23T05:00:00+08:00")
    h.store.save_state(state)
    h.dataset = NEW.gazette_id                              # the ingest already updated the dataset
    h.dirty = ["viewer/projects.data.js"]
    assert h.run() == 0
    assert h.names()[0] == "poll_gazette" and "ingest" not in h.names()
    assert "refresh" in h.names() and h.names()[-1] == "publish_report"


# --- the stop rule (U6 proofs 5, 6, 12) -------------------------------------------------------------

def test_an_ingest_refusal_stops_everything_after_it(h, rc):
    h.results["ingest"] = rc.RunResult(4)
    assert h.run() == 1
    assert h.names() == ["poll_gazette", "poll_p168", "ingest"]
    (rec,) = h.records()
    assert (rec["outcome"], rec["failed_stage"], rec["exit_code"]) == ("refused", "ingest", 4)
    entry = h.state()["hashes"][NEW.sha256]
    assert (entry["status"], entry["stage"], entry["exit_code"]) == ("stopped", "ingest", 4)


def test_a_failed_refresh_is_not_followed_by_a_rebuild(h, rc):
    h.results["refresh"] = rc.RunResult(1)
    assert h.run() == 1
    assert "rebuild" not in h.names()
    (rec,) = h.records()
    assert rec["failed_stage"] == "refresh" and rec["outcome"] == "stopped"
    assert h.state()["hashes"][NEW.sha256]["status"] == "stopped"


def test_a_step_that_times_out_is_a_failed_step(h, rc):
    h.results["tests"] = rc.RunResult(124, timed_out=True)
    assert h.run() == 1
    assert h.records()[0]["failed_stage"] == "tests"
    assert h.state()["hashes"][NEW.sha256]["status"] == "stopped"


def test_a_stopped_hash_waits_for_a_person_on_later_runs(h, rc):
    h.results["ingest"] = rc.RunResult(4)
    assert h.run() == 1
    h.results["ingest"] = None
    h.calls.clear()
    assert h.run() == 1
    assert h.names() == ["poll_gazette", "poll_p168"]       # no ingest, no later step
    assert h.records()[-1]["outcome"] == "awaiting_diagnosis"
    assert h.state()["hashes"][NEW.sha256]["status"] == "stopped"


def test_resume_restarts_at_the_failed_stage_and_skips_the_polls(h, rc):
    h.results["rebuild"] = rc.RunResult(1)
    assert h.run() == 1
    h.results["rebuild"] = None
    h.calls.clear()
    assert h.run(resume=NEW.sha256) == 0
    assert h.names() == ["rebuild", "post_ingest_check", "tests", "viewer_smoke",
                         "publish_emission", "publish_report"]
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


def test_resuming_a_hash_that_finished_is_a_usage_error(h):
    assert h.run() == 0
    assert h.run(resume=NEW.sha256) == cycle.EXIT_USAGE


def test_an_unverified_gazette_is_refused_at_detection(h):
    h.verify = (False, "content of new.pdf does not match any recorded digest")
    assert h.run() == 1
    assert h.names() == ["poll_gazette", "poll_p168"]
    (rec,) = h.records()
    assert rec["outcome"] == "refused" and rec["failed_stage"] == "detect"
    assert "does not match" in rec["reason"]


def test_a_completed_hash_is_not_ingested_again(h):
    assert h.run() == 0
    h.calls.clear()
    h.dataset = "2026-11-12"                                 # even if the files were reverted
    assert h.run() == 0
    assert h.names() == ["poll_gazette", "poll_p168"]
    assert h.records()[-1]["outcome"] == "already_done"


def test_a_gazette_archived_by_an_earlier_poll_is_still_ingested(h, rc):
    """The poll says `unchanged`: the status word was consumed by a hand-started poll."""
    h.results["poll_gazette"] = rc.RunResult(0, stdout=json.dumps({"status": "unchanged"}))
    assert h.run() == 0
    assert "ingest" in h.names()


# --- 1.14 locks (U6 proof 4) --------------------------------------------------------------------------

def test_a_lock_held_at_the_start_stops_before_any_write_step(h):
    with SingleWriterLock(h.data):
        assert h.run() == 5
    assert h.names() == ["poll_gazette", "poll_p168"]
    (rec,) = h.records()
    assert rec["outcome"] == "locked" and rec["exit_code"] == 5
    assert h.state()["hashes"] == {}


def test_a_child_that_exits_5_mid_cycle_stops_with_the_stage_recorded_and_resumes_there(h, rc):
    h.results["refresh"] = rc.RunResult(5)
    assert h.run() == 5
    (rec,) = h.records()
    assert rec["outcome"] == "locked" and rec["failed_stage"] == "refresh"
    entry = h.state()["hashes"][NEW.sha256]
    assert entry["status"] == "in_progress" and entry["next_stage"] == "refresh"
    # the ingest already updated the dataset, so only the progress entry can resume the cycle
    h.results["refresh"] = None
    h.calls.clear()
    h.dataset = NEW.gazette_id
    assert h.run() == 0
    assert "ingest" not in h.names() and "refresh" in h.names()
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


def test_the_coordinator_leaves_the_data_lock_free_between_steps(h, rc):
    seen = []

    def child(argv):
        # a real child takes the data lock itself; it must find it free
        with SingleWriterLock(h.data):
            seen.append((_name_of(argv), (h.archive / LOCK_NAME).exists()))
        return rc.RunResult(0)
    for name in ("ingest", "refresh", "find_new_cases", "renew_permits", "renew_licences", "rebuild"):
        h.results[name] = child
    assert h.run() == 0
    assert [n for n, _ in seen] == ["ingest", "refresh", "find_new_cases", "renew_permits", "renew_licences", "rebuild"]
    # while a child ran, the coordinator held its OWN lock, over the archive root
    assert all(cycle_lock_held for _, cycle_lock_held in seen)
    assert not (h.data / LOCK_NAME).exists()
    assert not (h.archive / LOCK_NAME).exists()              # and gave it back


def test_a_second_cycle_stops_and_records_that_one_was_running(h):
    with SingleWriterLock(h.archive):
        assert h.run() == 5
    assert h.names() == []                                    # not even a poll
    (rec,) = h.records()
    assert rec["outcome"] == "another_cycle"


def test_both_locks_are_free_after_a_run_that_raises(h, rc):
    def boom(argv):
        raise RuntimeError("the runner fell over")
    h.results["ingest"] = boom
    assert h.run() == 1
    (rec,) = h.records()
    assert rec["outcome"] == "stopped" and rec["failed_stage"] == "internal"
    SingleWriterLock(h.data).acquire().release()
    SingleWriterLock(h.archive).acquire().release()


# --- 1.15 a dry run writes nothing --------------------------------------------------------------------

def test_a_dry_run_runs_only_the_two_polls_with_dry_run(h, capsys):
    assert h.run(dry_run=True) == 0
    assert h.names() == ["poll_gazette", "poll_p168"]
    for _, argv in h.calls:
        assert "--dry-run" in argv
    out = capsys.readouterr().out
    assert "ingest" in out                                    # it says what it would do


def test_a_dry_run_writes_no_record_no_archive_file_and_nothing_under_data(h):
    before = sorted(p.name for p in h.archive.iterdir())
    assert h.run(dry_run=True) == 0
    assert sorted(p.name for p in h.archive.iterdir()) == before
    assert list(h.data.iterdir()) == []
    assert h.records() == []
    assert h.status_calls == 0


def test_a_dry_run_with_nothing_newer_says_so(h, capsys):
    h.dataset = NEW.gazette_id
    assert h.run(dry_run=True) == 0
    assert "nothing" in capsys.readouterr().out.lower()


# --- 1.16 the record store -----------------------------------------------------------------------------

def test_the_record_is_append_only(h):
    h.store.append({"n": 1})
    first = (h.archive / "cycle_log.jsonl").read_bytes()
    h.store.append({"n": 2})
    assert (h.archive / "cycle_log.jsonl").read_bytes().startswith(first)
    assert [r["n"] for r in h.store.read_records()] == [1, 2]


def test_the_state_round_trips_and_defaults_to_empty(h):
    assert h.store.load_state() == cycle.empty_state()
    state = cycle.empty_state()
    cycle.mark_finished(state, "a" * 64, "2026-11-12", "2026-11-23T06:00:00+08:00")
    h.store.save_state(state)
    assert h.store.load_state() == state


def test_a_failed_state_write_leaves_the_old_state(h, monkeypatch):
    old = cycle.empty_state()
    cycle.mark_finished(old, "a" * 64, "2026-11-12", "2026-11-23T06:00:00+08:00")
    h.store.save_state(old)
    new = cycle.empty_state()
    cycle.mark_finished(new, "b" * 64, "2026-11-19", "2026-11-23T06:00:00+08:00")

    def deny(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(os, "replace", deny)
    with pytest.raises(OSError):
        h.store.save_state(new)
    monkeypatch.undo()
    assert h.store.load_state() == old                         # the old state survived


def test_the_archive_root_honors_the_override(rc, tmp_path):
    from urtpe.archive import DEFAULT_ARCHIVE_ROOT
    assert rc.resolve_archive_root(str(tmp_path)) == tmp_path
    assert rc.resolve_archive_root(None) == Path(DEFAULT_ARCHIVE_ROOT)


def test_the_record_lives_in_the_archive_root_beside_the_poll_logs(h):
    h.run()
    assert (h.archive / "cycle_log.jsonl").is_file()
    assert (h.archive / "cycle_state.json").is_file()


# --- 1.17 a failed or malformed poll is a failed step, never "nothing new" -------------------------------

def test_a_failed_gazette_poll_stops_the_cycle(h, rc):
    h.results["poll_gazette"] = rc.RunResult(1, stdout=json.dumps({"status": "failed", "error": "down"}))
    assert h.run() == 1
    assert h.names() == ["poll_gazette"]
    (rec,) = h.records()
    assert rec["outcome"] == "stopped" and rec["failed_stage"] == "poll_gazette"
    assert rec["polls"]["gazette"] == "failed"
    assert h.state()["hashes"] == {}                          # no hash was involved


def test_a_malformed_poll_result_is_a_failed_step(h, rc):
    h.results["poll_gazette"] = rc.RunResult(0, stdout="this is not json")
    assert h.run() == 1
    (rec,) = h.records()
    assert rec["outcome"] == "stopped" and rec["failed_stage"] == "poll_gazette"
    assert rec["outcome"] != "nothing_new"


def test_a_gazette_poll_that_times_out_is_a_failed_step(h, rc):
    h.results["poll_gazette"] = rc.RunResult(124, timed_out=True)
    assert h.run() == 1
    assert h.names() == ["poll_gazette"]
    (rec,) = h.records()
    assert rec["failed_stage"] == "poll_gazette" and rec["outcome"] == "stopped"
    assert h.state()["hashes"] == {}


# --- a failed poll of the 168 list never stops a cycle (openspec poll-168-not-fatal) -----------------
#
# The gazette of 2026-11-25 was archived by the run of 2026-12-04 and ingested on 2026-12-07: the
# 168 list came back empty in three runs, and each of them stopped at `poll_p168`.

AFTER_THE_POLLS = ["ingest", "refresh", "find_new_cases", "renew_permits", "renew_licences", "rebuild", "post_ingest_check", "tests",
                   "viewer_smoke", "publish_emission", "publish_report"]


def _cannot_start(argv):
    raise OSError("the poller could not start")


def _bad_168(rc, kind):
    """(what the runner does, the word of the record, a part of the cause)."""
    return {
        "failed": (rc.RunResult(1, stdout=json.dumps({"status": "failed", "error": "came back empty",
                                                      "cause": "URLError: reset"})), "failed", "URLError: reset"),
        "timeout": (rc.RunResult(124, timed_out=True), "timeout", "300 s"),
        "unreadable": (rc.RunResult(1, stdout="", stderr="Traceback\nImportError: no links\n"),
                       "malformed", "ImportError: no links"),
        "cannot start": (_cannot_start, "failed", "OSError: the poller could not start"),
    }[kind]


BAD_168 = ["failed", "timeout", "unreadable", "cannot start"]


@pytest.mark.parametrize("kind", BAD_168)
def test_a_gazette_archived_in_the_run_of_a_failed_168_poll_is_ingested(h, rc, kind):
    """The night of 2026-12-04, with the end that it should have had."""
    def archives_it(argv):
        h.archived.append(NEW)
        return rc.RunResult(0, stdout=json.dumps({"status": "new_gazette"}))
    h.archived = []
    h.results["poll_gazette"] = archives_it
    h.results["poll_p168"], word, cause = _bad_168(rc, kind)
    assert h.run() == 0
    assert h.names() == ["poll_gazette", "poll_p168", *AFTER_THE_POLLS]
    assert NEW.path in dict(h.calls)["ingest"]
    (rec,) = h.records()
    assert (rec["outcome"], rec["exit_code"], rec["failed_stage"]) == ("ingested", 0, "")
    assert rec["polls"] == {"gazette": "new_gazette", "p168": word}
    assert list(rec["poll_causes"]) == ["p168"] and cause in rec["poll_causes"]["p168"]
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


@pytest.mark.parametrize("kind", BAD_168)
def test_a_quiet_day_with_a_failed_168_poll_is_a_quiet_day(h, rc, kind):
    h.dataset = NEW.gazette_id
    h.results["poll_p168"], word, cause = _bad_168(rc, kind)
    assert h.run() == 0
    (rec,) = h.records()
    assert (rec["outcome"], rec["failed_stage"], rec["reason"]) == ("nothing_new", "", "")
    assert rec["polls"]["p168"] == word and cause in rec["poll_causes"]["p168"]
    assert h.state()["hashes"] == {}


def test_a_good_168_poll_leaves_no_cause(h):
    assert h.run() == 0
    assert h.records()[0]["poll_causes"] == {}


@pytest.mark.parametrize("kind", ["failed", "timeout", "unreadable"])
def test_a_failed_gazette_poll_still_stops_the_cycle_and_the_168_list_is_not_asked(h, rc, kind):
    h.results["poll_gazette"], word, _ = _bad_168(rc, kind)
    assert h.run() == 1
    assert h.names() == ["poll_gazette"]
    (rec,) = h.records()
    assert (rec["outcome"], rec["failed_stage"]) == ("stopped", "poll_gazette")
    assert rec["polls"] == {"gazette": word}
    assert h.state()["hashes"] == {}


# --- the renewals never stop a cycle (openspec permit-files-renewed, building-licence-numbers) -----------------

NEW_PERMITS = {"status": "renewed", "cause": "", "new": 36, "numbers": ["115使字第0206號"], "newest": "2026-11-25"}
LATER_STEPS = ["rebuild", "post_ingest_check", "tests", "viewer_smoke", "publish_emission", "publish_report"]


def _renewal(rc, kind):
    """(what the runner does, the word of the record, a part of the cause)."""
    return {
        "renewed": (rc.RunResult(0, stdout=json.dumps(NEW_PERMITS)), "renewed", ""),
        "unchanged": (rc.RunResult(0, stdout=json.dumps(UNCHANGED_PERMITS)), "unchanged", ""),
        "refused": (rc.RunResult(1, stdout=json.dumps({**UNCHANGED_PERMITS, "status": "refused", "cause": "184 held permits"})),
                    "refused", "184 held permits"),
        "failed": (rc.RunResult(1, stdout=json.dumps({**UNCHANGED_PERMITS, "status": "failed", "cause": "URLError: reset"})),
                   "failed", "URLError: reset"),
        "lock held": (rc.RunResult(5, stdout=json.dumps({**UNCHANGED_PERMITS, "status": "failed", "cause": "another run holds"})),
                      "failed", "another run holds"),
        "timeout": (rc.RunResult(124, timed_out=True), "timeout", "600 s"),
        "unreadable": (rc.RunResult(1, stderr="Traceback\nImportError: no permits\n"), "malformed", "ImportError: no permits"),
        "cannot start": (_cannot_start, "failed", "OSError: the poller could not start"),
    }[kind]


@pytest.fixture(params=["renew_permits", "renew_licences"])
def pair(request):
    """(the step, its field in the record, the field of the other pair)."""
    other = next(f for s, f in cycle.RENEWALS.items() if s != request.param)
    return request.param, cycle.RENEWALS[request.param], other


@pytest.mark.parametrize("kind", ["renewed", "unchanged", "refused", "failed", "lock held", "timeout", "unreadable", "cannot start"])
def test_a_gazette_is_published_whatever_the_renewal_says(h, rc, kind, pair):
    step, field, other = pair
    h.results[step], word, cause = _renewal(rc, kind)
    assert h.run() == 0
    assert h.names() == ["poll_gazette", "poll_p168", *AFTER_THE_POLLS]
    (rec,) = h.records()
    assert (rec["outcome"], rec["exit_code"], rec["failed_stage"], rec["reason"]) == ("ingested", 0, "", "")
    assert rec[field]["status"] == word and cause in rec[field]["cause"]
    assert bool(rec[field]["cause"]) == bool(cause)
    assert rec[other] == UNCHANGED_PERMITS, "one pair does not touch the other"
    if kind == "renewed":
        assert rec[field] == NEW_PERMITS
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


@pytest.mark.parametrize("name", ["nothing_new", "already_done", "refused", "stopped", "locked_at_start", "locked_mid_cycle",
                                  "dirty_tree", "city_unavailable", "awaiting_diagnosis"])
def test_the_renewal_does_not_start_before_the_ingest_has_written(h, rc, name):
    """`refused` is a refused ingest: with new files beside the old payload the next sweep would be refused."""
    _scenario(h, rc, name)
    assert not set(cycle.RENEWALS) & set(h.names())
    assert h.records()[-1]["permit_files"] == h.records()[-1]["licence_files"] == {}


def test_a_dry_run_asks_for_no_file(h, capsys):
    assert h.run(dry_run=True) == 0
    assert not set(cycle.RENEWALS) & set(h.names()) and "renew_permits, renew_licences, rebuild" in capsys.readouterr().out


@pytest.mark.parametrize("step", LATER_STEPS)
def test_a_later_stop_keeps_the_result_and_its_resume_does_not_ask_again(h, rc, step, pair):
    renewal, field, _ = pair
    h.results[renewal] = _renewal(rc, "renewed")[0]
    h.results[step] = rc.RunResult(1)
    assert h.run() == 1
    rec = h.records()[-1]
    assert rec["failed_stage"] == step and rec[field] == NEW_PERMITS
    if step in cycle.PUBLICATION_STEPS:
        return
    h.results[step] = None
    h.calls.clear()
    assert h.run(resume=NEW.sha256) == 0
    assert h.names()[0] == step and renewal not in h.names()
    assert h.records()[-1][field] == {}


@pytest.mark.parametrize("step,then", [("renew_permits", ["renew_permits", "renew_licences"]), ("renew_licences", ["renew_licences"])])
def test_a_run_that_ended_during_a_renewal_starts_again_there(h, step, then):
    state = h.store.load_state()
    h.store.save_state(cycle.mark_in_progress(state, NEW.sha256, NEW.gazette_id, step, "2026-11-23T00:40:00+08:00"))
    assert h.run() == 0
    assert h.names() == ["poll_gazette", "poll_p168", *then, *LATER_STEPS]


# --- the status page is best effort ----------------------------------------------------------------------

def test_the_status_page_is_generated_at_the_end_of_every_real_run(h):
    h.run()
    assert h.status_calls == 1


def test_a_failing_status_page_never_changes_the_exit_code(h):
    h.status_error = RuntimeError("cannot write the page")
    assert h.run() == 0
    h.status_error = OSError("disk full")
    h.dataset = NEW.gazette_id
    assert h.run() == 0


# --- the command line --------------------------------------------------------------------------------------

def test_the_command_line_flags(rc):
    assert rc.parse_args([]).dry_run is False
    assert rc.parse_args(["--dry-run"]).dry_run is True
    assert rc.parse_args(["--resume", "abc"]).resume == "abc"
    assert rc.parse_args(["--archive-root", "X"]).archive_root == "X"


def test_dry_run_and_resume_together_is_a_usage_error(rc):
    with pytest.raises(SystemExit) as exc:
        rc.parse_args(["--dry-run", "--resume", "abc"])
    assert exc.value.code == cycle.EXIT_USAGE


# --- 6.4 to 6.8 the report publication (design D13) ------------------------------------------------

def _scenario(h, rc, name):
    """Run a scenario that must NOT end in a published report; return what the last run returned."""
    if name == "nothing_new":
        h.dataset = NEW.gazette_id
        return h.run()
    if name == "already_done":
        h.run()
        h.calls.clear()
        return h.run()
    if name == "refused":
        h.results["ingest"] = rc.RunResult(4)
        return h.run()
    if name == "stopped":
        h.results["refresh"] = rc.RunResult(1)
        return h.run()
    if name == "locked_at_start":
        with SingleWriterLock(h.data):
            return h.run()
    if name == "locked_mid_cycle":
        h.results["refresh"] = rc.RunResult(5)
        return h.run()
    if name == "dirty_tree":
        h.dirty = ["viewer/projects.data.js"]
        return h.run()
    if name == "city_unavailable":
        h.city = (False, "the city host did not answer")
        return h.run()
    if name == "awaiting_diagnosis":
        h.results["ingest"] = rc.RunResult(4)
        h.run()
        h.calls.clear()
        h.results["ingest"] = None
        return h.run()
    if name == "resume_stopped_again":
        h.results["rebuild"] = rc.RunResult(1)
        h.run()
        h.calls.clear()
        return h.run(resume=NEW.sha256)
    raise AssertionError(name)


@pytest.mark.parametrize("name", ["nothing_new", "already_done", "refused", "stopped",
                                  "locked_at_start", "locked_mid_cycle", "dirty_tree",
                                  "city_unavailable", "awaiting_diagnosis", "resume_stopped_again"])
def test_the_report_is_never_published_unless_an_ingest_finished(h, rc, name):
    _scenario(h, rc, name)
    assert "publish_report" not in h.names()


@pytest.mark.parametrize("name", ["nothing_new", "already_done", "refused", "stopped",
                                  "locked_at_start", "locked_mid_cycle", "dirty_tree",
                                  "city_unavailable", "awaiting_diagnosis", "resume_stopped_again"])
def test_the_emission_is_never_published_unless_an_ingest_finished(h, rc, name):
    _scenario(h, rc, name)
    assert "publish_emission" not in h.names()


def test_the_publications_run_last_after_the_smoke_step_emission_first(h):
    assert h.run() == 0
    assert h.names()[-3:] == ["viewer_smoke", "publish_emission", "publish_report"]


@pytest.mark.parametrize("step", ["publish_emission", "publish_report"])
def test_the_hash_is_finished_before_a_publication_starts(h, rc, step):
    seen = []

    def publisher(argv):
        seen.append(h.state()["hashes"][NEW.sha256]["status"])
        return rc.RunResult(0)
    h.results[step] = publisher
    assert h.run() == 0
    assert seen == ["finished"]


@pytest.mark.parametrize("code", [1, 2])
def test_a_failed_emission_publication_is_recorded_and_never_undoes_the_ingest(h, rc, code):
    """The hash is finished, so this is `publish_failed`, never `stopped`: a stopped hash would
    wait for diagnosis and a later run would skip it. The report publisher does not run after
    it, because the pages describe an emission that did not land."""
    h.results["publish_emission"] = rc.RunResult(code)
    assert h.run() == 1
    (rec,) = h.records()
    assert rec["outcome"] == "publish_failed" and rec["exit_code"] == code
    assert rec["failed_stage"] == "publish_emission" and rec["last_stage"] == "viewer_smoke"
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"
    assert "publish_report" not in h.names()
    # the next run neither ingests nor publishes again; a person retries by hand
    h.calls.clear()
    h.results["publish_emission"] = None
    assert h.run() == 0
    assert h.names() == ["poll_gazette", "poll_p168"]
    assert h.records()[-1]["outcome"] == "already_done"


def test_an_emission_publication_that_times_out_is_a_failed_publication(h, rc):
    h.results["publish_emission"] = rc.RunResult(124, timed_out=True)
    assert h.run() == 1
    (rec,) = h.records()
    assert rec["outcome"] == "publish_failed" and rec["failed_stage"] == "publish_emission"
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


def test_an_emission_publisher_exit_5_is_a_failed_publication_not_a_locked_stop(h, rc):
    h.results["publish_emission"] = rc.RunResult(5)
    assert h.run() == 1
    (rec,) = h.records()
    assert rec["outcome"] == "publish_failed" and rec["outcome"] != "locked"
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


@pytest.mark.parametrize("code", [1, 2])
def test_a_failed_publication_is_recorded_and_never_undoes_the_ingest(h, rc, code):
    h.results["publish_report"] = rc.RunResult(code)
    assert h.run() == 1
    (rec,) = h.records()
    assert rec["outcome"] == "publish_failed" and rec["exit_code"] == code
    assert rec["failed_stage"] == "publish_report" and rec["last_stage"] == "publish_emission"
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"
    # the next run neither ingests nor publishes again; a person retries by hand
    h.calls.clear()
    h.results["publish_report"] = None
    assert h.run() == 0
    assert h.names() == ["poll_gazette", "poll_p168"]
    assert h.records()[-1]["outcome"] == "already_done"


def test_a_publication_that_times_out_is_a_failed_publication(h, rc):
    h.results["publish_report"] = rc.RunResult(124, timed_out=True)
    assert h.run() == 1
    (rec,) = h.records()
    assert rec["outcome"] == "publish_failed" and rec["exit_code"] == 124
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


def test_a_resume_that_finishes_publishes_the_report_last(h, rc):
    h.results["rebuild"] = rc.RunResult(1)
    assert h.run() == 1
    h.results["rebuild"] = None
    h.calls.clear()
    assert h.run(resume=NEW.sha256) == 0
    assert h.names()[-2:] == ["publish_emission", "publish_report"]


def test_the_dry_run_plan_ends_with_the_two_publications_emission_first(h, capsys):
    assert h.run(dry_run=True) == 0
    assert h.names() == ["poll_gazette", "poll_p168"]          # it still runs only the two polls
    out = capsys.readouterr().out
    plan = [line for line in out.splitlines() if "steps:" in line][0]
    steps = plan.split("steps:")[1].split(";")[0].strip()
    assert steps.endswith("publish_emission, publish_report")
    # a5-cycle-emission-publication: the emission no longer waits for a person's review
    assert "uncommitted" not in out and "review" not in out.lower().split("steps:")[1]


def test_a_chosen_archive_root_makes_both_publications_a_dry_run(h):
    assert h.run(archive_root=str(h.archive)) == 0
    assert "--dry-run" in dict(h.calls)["publish_report"]
    assert "--dry-run" in dict(h.calls)["publish_emission"]


def test_the_default_run_publishes_for_real(h):
    assert h.run() == 0
    assert "--dry-run" not in dict(h.calls)["publish_report"]
    assert "--dry-run" not in dict(h.calls)["publish_emission"]


# --- the dirty check also watches the code, and ignores untracked files -------------------------
# openspec a4-pdf-cycle-coordinator, task 6.24 (operator's word 2026-11-24).

def _real_dirty(tmp_path, monkeypatch):
    import subprocess

    path = ROOT / "scripts" / "run_cycle.py"
    spec = importlib.util.spec_from_file_location("run_cycle_real_dirty", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)

    def git(*a):
        return subprocess.run(["git", *a], cwd=str(tmp_path), capture_output=True, text=True)

    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    for rel in ("urtpe/a.py", "scripts/b.py", "docs/page.html"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("x = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "base")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    return mod, tmp_path


_WATCHED = ("urtpe/", "scripts/", "docs/page.html")


def test_an_edited_code_file_is_dirty(tmp_path, monkeypatch):
    mod, repo = _real_dirty(tmp_path, monkeypatch)
    (repo / "urtpe" / "a.py").write_text("x = 2\n", encoding="utf-8")
    assert mod._real_git_dirty(_WATCHED) == ["urtpe/a.py"]


def test_an_untracked_file_is_not_dirty(tmp_path, monkeypatch):
    """A new probe script is not something the cycle runs. Only a tracked file that changed
    counts, so the cycle is not stopped by every scratch file another session leaves."""
    mod, repo = _real_dirty(tmp_path, monkeypatch)
    (repo / "scripts" / "probe_new.py").write_text("print(1)\n", encoding="utf-8")
    (repo / "urtpe" / "scratch.py").write_text("y = 1\n", encoding="utf-8")
    assert mod._real_git_dirty(_WATCHED) == []


def test_a_clean_tree_is_not_dirty(tmp_path, monkeypatch):
    mod, repo = _real_dirty(tmp_path, monkeypatch)
    assert mod._real_git_dirty(_WATCHED) == []


# --- the cause of a failed 168 poll in every other outcome (openspec poll-168-not-fatal) --------------

@pytest.mark.parametrize("name,outcome", [
    ("nothing_new", "nothing_new"), ("already_done", "already_done"), ("refused", "refused"),
    ("stopped", "stopped"), ("locked_at_start", "locked"), ("locked_mid_cycle", "locked"),
    ("dirty_tree", "dirty_tree"), ("awaiting_diagnosis", "awaiting_diagnosis"),
    ("city_unavailable", "city_unavailable"), ("unverified", "refused"), ("publish_failed", "publish_failed"), ("internal", "stopped"),
    ("internal_after_the_ingest", "publish_failed")])
def test_the_cause_of_the_168_poll_survives_every_outcome(h, rc, name, outcome):
    """The outcome, the failed stage and the reason stay those of the event that ended the run."""
    def boom(argv):
        raise RuntimeError("the runner fell over")
    h.results["poll_p168"] = rc.RunResult(1, stdout=json.dumps({"status": "failed", "cause": "URLError: reset"}))
    if name == "unverified":
        h.verify = (False, "digest")
        h.run()
    elif name == "publish_failed":
        h.results["publish_emission"] = rc.RunResult(1)
        h.run()
    elif name.startswith("internal"):
        h.results["publish_report" if name.endswith("ingest") else "ingest"] = boom
        h.run()
    else:
        _scenario(h, rc, name)
    rec = h.records()[-1]
    assert rec["outcome"] == outcome
    assert rec["polls"]["p168"] == "failed" and rec["poll_causes"] == {"p168": "URLError: reset"}
    assert "poll_p168" not in rec["reason"] and rec["failed_stage"] != "poll_p168"
    assert all(e.get("stage") != "poll_p168" for e in h.state()["hashes"].values())


def test_a_cause_that_the_console_cannot_print_does_not_stop_the_cycle(h, rc, monkeypatch):
    """Under the Windows task stdout has the code page of the machine, and `print` raises on a
    character that it does not hold. That exception must not become the stop we are removing."""
    import io
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(io.BytesIO(), encoding="cp950", errors="strict"))
    h.results["poll_p168"] = rc.RunResult(1, stdout=json.dumps({"status": "failed", "cause": "\ufffd reset \U0001f600"}))
    assert h.run() == 0
    (rec,) = h.records()
    assert rec["outcome"] == "ingested" and "\ufffd" in rec["poll_causes"]["p168"]


@pytest.mark.parametrize("kind", BAD_168)
def test_a_dry_run_with_a_failed_168_poll_names_it_and_still_plans(h, rc, capsys, kind):
    h.results["poll_p168"], word, cause = _bad_168(rc, kind)
    assert h.run(dry_run=True) == 0
    out, err = capsys.readouterr()
    assert "poll_p168 -> %s" % word in out and "would ingest gazette" in out
    assert cause in out + err
    assert h.records() == [] and h.state()["hashes"] == {}


def test_a_dry_run_with_a_failed_gazette_poll_still_exits_1(h, rc):
    h.results["poll_gazette"] = rc.RunResult(1, stdout=json.dumps({"status": "failed"}))
    assert h.run(dry_run=True) == 1


# --- acceptance: the real poller, a list that is down, and the page a person reads --------------------

def test_the_night_of_2026_12_04_ends_with_an_ingest_and_a_page_that_names_the_failure(h, rc, monkeypatch):
    """The coordinator, `poll_p168.py`, the reader of `post_ingest_check.py` and the status page,
    over one temporary archive. Only the city and the steps that write `data/` are doubles."""
    import contextlib
    import io

    def load(name):
        spec = importlib.util.spec_from_file_location(name + "_acceptance", ROOT / "scripts" / (name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    poller, page = load("poll_p168"), load("cycle_status")
    from scripts.post_ingest_check import latest_p168_snapshot
    city = {"rows": [{"case_id": "10101011", "T_name": "a"}]}
    monkeypatch.setattr(poller, "fetch_taipei_168_list_api", lambda *a, **k: city["rows"])
    monkeypatch.setattr(poller.links, "LAST_TAIPEI_API_ERROR", "")

    def real_poll(argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = poller.main(["--json", "--archive-root", str(h.archive)])
        return rc.RunResult(code, stdout=out.getvalue())
    seen = {}

    def check(argv):
        seen["rows"] = latest_p168_snapshot(h.archive)["rows"]
        return rc.RunResult(0)
    h.results["poll_p168"] = real_poll
    h.results["post_ingest_check"] = check
    h.archived = []
    assert h.run() == 0                                          # a quiet night, and a good poll
    good = json.loads((h.archive / "p168_state.json").read_text(encoding="utf-8"))["checked_at"]

    city["rows"] = []                                            # the city answers with nothing
    h.archived = [NEW]
    deps = h.deps()
    deps.clock = lambda: datetime.now(TZ) + timedelta(hours=1)
    assert rc.run(rc.Options(python="py"), deps) == 0
    rec = h.records()[-1]
    assert rec["outcome"] == "ingested" and rec["polls"]["p168"] == "failed"
    assert "empty list" in rec["poll_causes"]["p168"]
    assert seen["rows"] == [{"case_id": "10101011", "T_name": "a"}]
    html = page.write_page(h.archive).read_text(encoding="utf-8")
    since = datetime.fromisoformat(good).astimezone().isoformat(timespec="seconds")
    assert re.search(r'id="p168-stale" class="warn show">[^<]*%s' % re.escape(since), html)
    row = re.search(r'<tr class="run finished" data-outcome="ingested">.*?</tr>', html, re.S).group(0)
    assert "empty list" in row


# --- the question to the city host before the ingest (poll-168-not-fatal, D9 to D12) --------------------
# The refresh after the ingest searches 103 parcels on gis.uro.taipei, and one failed search stops the
# hash for a person. A night on which that host is down must wait before the ingest instead.

DOWN = (False, "parcel search of case 08907101: URLError: refused")


@pytest.mark.parametrize("answer", [DOWN, OSError("no route to the city")], ids=["no answer", "the check raises"])
def test_a_gazette_waits_when_the_city_host_does_not_answer(h, rc, answer):
    h.city = answer
    h.results["poll_p168"], word, cause = _bad_168(rc, "failed")
    before = sorted(p.name for p in h.data.rglob("*"))
    assert h.run() == 7 == cycle.EXIT_CITY
    assert h.names() == ["poll_gazette", "poll_p168"]
    (rec,) = h.records()
    assert (rec["outcome"], rec["exit_code"], rec["failed_stage"], rec["last_stage"]) == (
        "city_unavailable", 7, "", "detect")
    assert rec["sha256"] == NEW.sha256 and rec["gazette_id"] == NEW.gazette_id
    assert ("refused" if answer is DOWN else "OSError: no route to the city") in rec["reason"]
    assert rec["polls"]["p168"] == word and cause in rec["poll_causes"]["p168"]
    assert h.state()["hashes"] == {}, "only the moment was refused, not the gazette"
    assert sorted(p.name for p in h.data.rglob("*")) == before


def test_the_next_run_ingests_the_gazette_that_waited_for_the_city(h):
    h.city = DOWN
    assert h.run() == 7 and h.run() == 7
    h.city = (True, "")
    h.calls.clear()
    assert h.run() == 0
    assert h.names() == ["poll_gazette", "poll_p168", *AFTER_THE_POLLS]
    assert [r["outcome"] for r in h.records()] == ["city_unavailable", "city_unavailable", "ingested"]
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


def test_the_city_is_asked_once_and_before_the_ingest(h, rc):
    seen = []
    h.results["ingest"] = lambda argv: seen.append(h.city_calls) or rc.RunResult(0)
    assert h.run() == 0
    assert seen == [1] and h.city_calls == 1


@pytest.mark.parametrize("name", ["nothing_new", "already_done", "awaiting_diagnosis", "unverified",
                                  "dirty_tree", "locked_at_start", "failed_gazette_poll"])
def test_the_city_is_not_asked_when_no_ingest_would_start(h, rc, name):
    if name == "already_done":
        h.run()
    elif name == "awaiting_diagnosis":
        h.results["ingest"] = rc.RunResult(4)
        h.run()
    h.city_calls = 0
    if name == "unverified":
        h.verify = (False, "digest")
        h.run()
    elif name == "failed_gazette_poll":
        h.results["poll_gazette"] = rc.RunResult(1)
        h.run()
    elif name in ("already_done", "awaiting_diagnosis"):
        h.run()
    else:
        _scenario(h, rc, name)
    assert h.city_calls == 0


def test_a_resume_after_the_ingest_does_not_ask(h, rc):
    h.results["rebuild"] = rc.RunResult(1)
    h.run()
    h.results["rebuild"], h.city, h.city_calls = None, DOWN, 0
    assert h.run(resume=NEW.sha256) == 0
    assert h.city_calls == 0


def test_a_resume_at_the_ingest_waits_too_and_the_next_run_needs_no_person(h, rc):
    h.results["ingest"] = rc.RunResult(4)
    h.run()
    h.results["ingest"], h.city = None, DOWN
    assert h.run(resume=NEW.sha256) == 7
    entry = h.state()["hashes"][NEW.sha256]
    assert (entry["status"], entry["next_stage"]) == ("in_progress", "ingest")
    assert h.run() == 7, "the next run asks again"
    h.city = (True, "")
    assert h.run() == 0
    assert h.state()["hashes"][NEW.sha256]["status"] == "finished"


def test_a_reason_that_the_console_cannot_print_does_not_stop_the_hash(h, rc, monkeypatch):
    """The reason can hold text of an error page. `print` raised on it AFTER the record was written, and
    the handler for unexpected failures then marked the hash as stopped."""
    import io
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(io.BytesIO(), encoding="cp950", errors="strict"))
    h.city = (False, "not an answer of the case server: '\ufffd \U0001f600'")
    assert h.run() == 7
    assert [r["outcome"] for r in h.records()] == ["city_unavailable"]
    assert h.state()["hashes"] == {}
    assert h.run(dry_run=True) == 0


@pytest.mark.parametrize("answer", [DOWN, OSError("no route to the city")], ids=["no answer", "the check raises"])
def test_a_dry_run_says_that_the_gazette_would_wait_for_the_city(h, capsys, answer):
    h.city = answer
    assert h.run(dry_run=True) == 0
    out = capsys.readouterr().out
    assert "would WAIT" in out and ("refused" if answer is DOWN else "no route to the city") in out
    assert h.records() == [] and h.state()["hashes"] == {}


@pytest.mark.parametrize("name", ["quiet", "dirty"])
def test_a_dry_run_asks_the_city_only_when_an_ingest_would_start(h, name):
    if name == "quiet":
        h.dataset = NEW.gazette_id
    else:
        h.dirty = ["viewer/projects.data.js"]
    assert h.run(dry_run=True) == 0
    assert h.city_calls == 0


def test_the_command_line_uses_the_real_question(rc, tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(rc, "run", lambda opts, deps: seen.append(deps) or 0)
    assert rc.main(["--dry-run", "--archive-root", str(tmp_path)]) == 0
    assert seen[0].city_answers is rc._city_answers


# --- what the question asks -----------------------------------------------------------------------------

def test_the_real_answers_of_the_city_count_as_an_answer(rc):
    """Over the recorded answers of 2026-12-24, so a changed field name is seen here."""
    assert rc._city_answers() == (True, "")


@pytest.fixture
def city(rc, monkeypatch):
    """The three questions over a stub. `city[name] = f(params) -> body`; `city["asked"]` is the log."""
    from urtpe import links
    names = {links.TAIPEI_SEARCH_API: "search", links.TAIPEI_TOP_API: "header", links.TAIPEI_STAGE_API: "dates"}
    by_parcel = {parcel: cid for cid, _section, parcel in rc.KNOWN_CASES}
    c = {"asked": [],
         "search": lambda p: json.dumps([{"case_name": "a", "details":
                                          "r_progress_detail.aspx?case_id=" + by_parcel[p["monobuf"]]}]),
         "header": lambda p: json.dumps([{"CASE_ID": p["case_id"], "CASE_NAME": "a", "NAME": "b"}]),
         "dates": lambda p: json.dumps([{"Plan_Open_Date": "2001/01/18"}])}

    def post(url, params, max_retries=3):
        assert url != links.TAIPEI_168_LIST_API, "the 168 list decides nothing about a gazette"
        c["asked"].append(names[url])
        return c[names[url]](params)
    monkeypatch.setattr(links, "_post_taipei_api", post)
    return c


QUESTIONS = ["search", "header", "dates"]


def test_one_good_case_is_enough(rc, city):
    assert rc._city_answers() == (True, "")
    assert city["asked"] == QUESTIONS


@pytest.mark.parametrize("question", QUESTIONS)
@pytest.mark.parametrize("kind", ["no connection", "error page"])
def test_a_failed_request_ends_the_question_at_once(rc, city, question, kind):
    def bad(params):
        if kind == "no connection":
            raise OSError("reset\nby the host")
        return "<html>Service Unavailable</html>"            # with status 200
    city[question] = bad
    ok, why = rc._city_answers()
    assert ok is False and city["asked"] == QUESTIONS[:QUESTIONS.index(question) + 1]
    assert ("reset by the host" if kind == "no connection" else "Service Unavailable") in why
    assert rc.KNOWN_CASES[0][0] in why and "\n" not in why


@pytest.mark.parametrize("question", QUESTIONS)
@pytest.mark.parametrize("body", ["", "[]", '[{"error": "busy"}]'])
def test_an_empty_answer_about_every_known_case_is_no_answer(rc, city, question, body):
    """The refresh would read this state as "the case is gone", mark it with 無 and exit 0."""
    city[question] = lambda params: body
    ok, why = rc._city_answers()
    assert ok is False
    # the header endpoint answers `[]` for a number that it does not know, so an empty body from it is
    # a failed read, which ends the question at the first case
    at_once = question == "header" and body == ""
    assert [cid in why for cid, _s, _p in rc.KNOWN_CASES] == [True, not at_once, not at_once]


@pytest.mark.parametrize("question", QUESTIONS)
def test_one_case_that_the_city_moved_does_not_hold_a_gazette(rc, city, question):
    """The city gives a case a new number and empties the old one (11501041 -> 11510008)."""
    cid, _section, parcel = rc.KNOWN_CASES[0]
    good = city[question]
    city[question] = lambda p: "[]" if (p.get("case_id") == cid or p.get("monobuf") == parcel) else good(p)
    assert rc._city_answers() == (True, "")


def test_the_known_cases_are_several_and_of_different_units(rc):
    assert len(rc.KNOWN_CASES) >= 2
    assert len({section for _c, section, _p in rc.KNOWN_CASES}) == len(rc.KNOWN_CASES)
