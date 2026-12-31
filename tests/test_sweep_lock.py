# -*- coding: utf-8 -*-
"""A8 — the nightly national-portal sweep is an unattended writer.

Optimization board, Part I, U9 (2026-11-22). Four measured gaps:

1. The crawl writes ``data/.link_cache/`` for hours and holds no lock. Only its child
   ``urtpe.cli`` takes ``SingleWriterLock`` over ``data`` (``urtpe/cli.py:567``).
2. A parent that kept the lock through the rebuild would make the child exit 5
   (``LockHeld``), so the sweep must release the lock before the rebuild.
3. A run that updated no project still rebuilt the payload.
4. The rebuild result never reached the exit code, so a failed rebuild showed as
   ``Last Result 0``.

The sweep calls the real network and the real cache in production. Every test here
redirects the cwd and the lock root into ``tmp_path`` and replaces the network, the
cache writer and the rebuild with doubles. Nothing touches ``data/``.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import threading
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe.lock import LOCK_NAME, PORTAL_JOB_LOCK, SingleWriterLock  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "sweep_lock_under_test", ROOT / "scripts" / "fetch_remaining_national_portal.py")
sweep = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sweep)
REAL_FIND = sweep.find_matching_view_with_outcome      # `env` replaces it


def _cand(pid="大安區-測試段一小段-1地號等3筆"):
    return {"project_id": pid, "section": "測試段一小段", "parcel": "1",
            "count": "3", "current_date": "2026-11-01"}


@pytest.fixture
def env(tmp_path, monkeypatch):
    """A sandbox: cwd, lock root, argv and every outward call are replaced."""
    monkeypatch.chdir(tmp_path)
    lock_root = tmp_path / "data"
    lock_root.mkdir()
    monkeypatch.setattr(sweep, "LOCK_ROOT", lock_root)
    monkeypatch.setattr(sweep, "CYCLE_LOCK_ROOT", tmp_path / "gazettes")
    monkeypatch.setattr(sweep, "SETTLE_S", 0.01)
    monkeypatch.setattr(sweep, "POLL_S", 0.01)
    monkeypatch.setattr(sys, "argv", ["sweep", "--deadline", "23:59"])
    state = {"rebuilds": 0, "lock_seen_during_rebuild": None,
             "crawled": 0, "rebuild_result": True}

    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: [_cand()])

    def fake_find(section, parcel, count, max_probe=8):
        state["crawled"] += 1
        return ("v1", {"使照核發日期": "2026-01-01"}, [], "<html>", ["v1"],
                sweep.OUTCOME_MATCH)
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome", fake_find)
    monkeypatch.setattr(sweep, "update_project_cache", lambda *a, **k: True)

    def fake_regen():
        state["rebuilds"] += 1
        state["lock_seen_during_rebuild"] = (lock_root / LOCK_NAME).exists()
        return state["rebuild_result"]
    monkeypatch.setattr(sweep, "regenerate_viewer", fake_regen)
    state["lock_root"] = lock_root
    state["tmp"] = tmp_path
    return state


def _miss(monkeypatch, state):
    def fake_find(section, parcel, count, max_probe=8):
        state["crawled"] += 1
        return ("", {}, [], "", ["v1"], sweep.OUTCOME_MISS)
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome", fake_find)


def _run_lines(state):
    log = state["tmp"] / "data" / ".link_cache" / "sweep_runs.jsonl"
    if not log.exists():
        return []
    return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x]


# --- 1. the crawl takes the lock ---------------------------------------------

def test_a_held_lock_stops_the_run_before_any_read_or_write(env, monkeypatch):
    holder = SingleWriterLock(env["lock_root"]).acquire()
    try:
        called = []
        monkeypatch.setattr(sweep, "load_candidates",
                            lambda *a, **k: called.append("load") or [_cand()])
        rc = sweep.main()
    finally:
        holder.release()
    assert rc == 5                       # the CLI's LockHeld code
    assert called == []                  # no candidate read
    assert env["crawled"] == 0           # no portal request
    assert env["rebuilds"] == 0
    assert not (env["tmp"] / "data" / ".link_cache" / "no_match_ledger.json").exists()


def test_the_crawl_runs_while_the_lock_is_held(env, monkeypatch):
    seen = []

    def fake_find(section, parcel, count, max_probe=8):
        seen.append((env["lock_root"] / LOCK_NAME).exists())
        return ("", {}, [], "", ["v1"], sweep.OUTCOME_MISS)
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome", fake_find)
    assert sweep.main() == 0
    assert seen == [True]


# --- 2. the lock is released before the rebuild ------------------------------

def test_the_lock_is_released_before_the_rebuild(env):
    assert sweep.main() == 0
    assert env["rebuilds"] == 1
    assert env["lock_seen_during_rebuild"] is False


def test_the_lock_is_free_after_a_normal_run(env):
    assert sweep.main() == 0
    SingleWriterLock(env["lock_root"]).acquire().release()   # would raise LockHeld


def test_the_lock_is_released_when_the_crawl_raises(env, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("portal exploded")
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome", boom)
    with pytest.raises(RuntimeError):
        sweep.main()
    SingleWriterLock(env["lock_root"]).acquire().release()
    assert env["rebuilds"] == 0


# --- 3. no update, no rebuild --------------------------------------------------

def test_no_candidate_means_no_rebuild(env, monkeypatch):
    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: [])
    assert sweep.main() == 0
    assert env["rebuilds"] == 0 and env["crawled"] == 0


def test_a_run_that_only_records_misses_does_not_rebuild(env, monkeypatch):
    _miss(monkeypatch, env)
    assert sweep.main() == 0
    assert env["crawled"] == 1
    assert env["rebuilds"] == 0
    # the miss still lands in the ledger: the 14-day exclusion depends on it
    ledger = json.loads((env["tmp"] / "data" / ".link_cache"
                         / "no_match_ledger.json").read_text(encoding="utf-8"))
    assert list(ledger) == [_cand()["project_id"]]


def test_a_failed_cache_write_does_not_rebuild(env, monkeypatch):
    monkeypatch.setattr(sweep, "update_project_cache", lambda *a, **k: False)
    assert sweep.main() == 0
    assert env["rebuilds"] == 0


def test_an_updated_project_rebuilds_exactly_once(env):
    assert sweep.main() == 0
    assert env["rebuilds"] == 1


# --- 4. a failed rebuild is a failed run -------------------------------------

def test_a_failed_rebuild_returns_a_nonzero_exit(env):
    env["rebuild_result"] = False
    assert sweep.main() != 0


def test_a_successful_rebuild_returns_zero(env):
    assert sweep.main() == 0


# --- 5. every run leaves one line of evidence ---------------------------------

def test_a_normal_run_logs_one_line(env):
    sweep.main()
    lines = _run_lines(env)
    assert len(lines) == 1
    assert lines[0]["status"] == "ok"
    assert lines[0]["updated"] == 1
    assert lines[0]["rebuild"] == "ok"
    assert "started_at" in lines[0]


def test_a_failed_rebuild_is_logged_as_failed(env):
    env["rebuild_result"] = False
    sweep.main()
    assert _run_lines(env)[-1]["rebuild"] == "failed"
    assert _run_lines(env)[-1]["status"] == "rebuild_failed"


def test_a_skipped_rebuild_is_logged_as_skipped(env, monkeypatch):
    _miss(monkeypatch, env)
    sweep.main()
    assert _run_lines(env)[-1]["rebuild"] == "skipped"
    assert _run_lines(env)[-1]["updated"] == 0


def test_a_held_lock_is_logged(env):
    holder = SingleWriterLock(env["lock_root"]).acquire()
    try:
        sweep.main()
    finally:
        holder.release()
    lines = _run_lines(env)
    assert len(lines) == 1 and lines[0]["status"] == "lock_held"


def test_a_no_candidate_run_is_logged(env, monkeypatch):
    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: [])
    sweep.main()
    assert _run_lines(env)[-1]["status"] == "no_candidates"


def test_a_log_write_failure_never_changes_the_exit_code(env, monkeypatch):
    def deny(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(sweep, "_append_run_log", deny, raising=False)
    # whatever the helper does, a failing log write must not mask the real result
    assert sweep.main() == 0


# --- 6. the sweep waits for its turn (openspec sweep-waits-for-its-turn) -------------------------

def _argv(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["sweep", *args])


def _release_later(lock, seconds=0.25):
    timer = threading.Timer(seconds, lock.release)
    timer.start()
    return timer


def _five(monkeypatch, outcome):
    """Five projects, each with the same outcome, and no pause between them."""
    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: [_cand("p%d" % i) for i in range(5)])
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome",
                        lambda *a, **k: ("", {}, [], "", ["v1"], outcome))
    monkeypatch.setattr(sweep.random, "uniform", lambda a, b: 0)


@pytest.mark.parametrize("who", ["cycle", "writer"])
def test_without_the_option_a_held_lock_or_a_running_cycle_ends_the_run_at_once(env, monkeypatch, capsys, who):
    root = env["tmp"] / "gazettes" if who == "cycle" else env["lock_root"]
    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: pytest.fail("it read the candidates"))
    with SingleWriterLock(root) as held:
        before = held.path.read_bytes()
        assert sweep.main() == 5
        assert held.path.read_bytes() == before
    line = _run_lines(env)[-1]
    assert (line["status"], line["blocked_by"], line["waited_s"]) == ("lock_held", who, 0)
    assert env["crawled"] == 0
    said = capsys.readouterr().err
    assert "pid %d" % os.getpid() in said and str(root) in said     # a person checks it before deleting a lock


@pytest.mark.parametrize("who", ["cycle", "writer"])
def test_with_the_option_the_sweep_crawls_when_the_way_is_free(env, monkeypatch, who):
    _argv(monkeypatch, "--deadline", "23:59", "--wait-minutes", "0.5")
    held = SingleWriterLock(env["tmp"] / "gazettes" if who == "cycle" else env["lock_root"]).acquire()
    timer = _release_later(held)
    try:
        assert sweep.main() == 0
    finally:
        timer.join()
    line = _run_lines(env)[-1]
    assert line["status"] == "ok" and line["updated"] == 1 and line["waited_s"] > 0
    assert "blocked_by" not in line
    assert not (env["tmp"] / "gazettes" / LOCK_NAME).exists()


def test_when_the_waiting_time_is_over_only_the_record_is_written(env, monkeypatch):
    _argv(monkeypatch, "--wait-minutes", "0.003")
    with SingleWriterLock(env["lock_root"]):
        assert sweep.main() == 5
    line = _run_lines(env)[-1]
    assert line["status"] == "lock_held" and line["blocked_by"] == "writer" and line["waited_s"] > 0
    files = {p.name for p in (env["tmp"] / "data" / ".link_cache").iterdir()}
    assert files == {sweep.RUN_LOG_NAME} and env["crawled"] == 0


def test_the_stop_time_ends_the_waiting(env, monkeypatch):
    _argv(monkeypatch, "--wait-minutes", "5", "--deadline", "00:15")
    monkeypatch.setattr(sweep, "resolve_deadline", lambda *a: datetime.now() + timedelta(seconds=0.2))
    with SingleWriterLock(env["lock_root"]):
        assert sweep.main() == 5
    assert _run_lines(env)[-1]["status"] == "lock_held"


def test_a_portal_outage_gives_as_many_errors_as_projects(env, monkeypatch):
    _five(monkeypatch, sweep.OUTCOME_ERROR)
    assert sweep.main() == 0
    line = _run_lines(env)[-1]
    assert (line["processed"], line["errors"], line["failed"]) == (5, 5, 0)


@pytest.mark.parametrize("dead", ["/rebuild/0?", "/rebuild/view/"])
def test_a_portal_that_answers_no_request_gives_only_errors(env, monkeypatch, dead):
    """At the level of the request: the list page fails, or the list answers and each view page fails."""
    _five(monkeypatch, None)
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome", REAL_FIND)
    asked = []

    def fetch(url, *a, **k):
        asked.append(url)
        if dead in url:
            raise OSError("no route to host")
        return '<a href="/zh/urban/rebuild/view/11">x</a>'
    monkeypatch.setattr(sweep, "fetch_url", fetch)
    assert sweep.main() == 0
    line = _run_lines(env)[-1]
    assert asked and (line["processed"], line["errors"], line["updated"]) == (5, 5, 0)


def test_a_quiet_run_has_no_errors(env, monkeypatch):
    _five(monkeypatch, sweep.OUTCOME_MISS)
    assert sweep.main() == 0
    line = _run_lines(env)[-1]
    assert (line["processed"], line["errors"]) == (5, 0)


# --- 7. the limits of the crawl -----------------------------------------------------------------

START, LOCKED = datetime(2026, 12, 17, 9, 38), datetime(2026, 12, 17, 10, 5)


@pytest.mark.parametrize("started,locked,deadline,minutes,stop", [
    (START, LOCKED, None, 120, datetime(2026, 12, 17, 12, 5)),               # from the lock, not the start
    (datetime(2026, 12, 17, 23, 0), datetime(2026, 12, 17, 23, 30), "00:15", 120, datetime(2026, 12, 18, 0, 15)),
    (START, LOCKED, "00:15", 120, datetime(2026, 12, 17, 12, 5)),
    (datetime(2026, 12, 17, 5, 50), datetime(2026, 12, 17, 5, 50), None, 120, datetime(2026, 12, 17, 7, 50)),
    (START, LOCKED, None, None, datetime(2026, 12, 18, 6, 30)),              # neither: the default
    (START, LOCKED, "05:30", None, datetime(2026, 12, 18, 5, 30)),
], ids=["duration", "clock is first", "duration is first", "duration switches 06:30 off", "default", "clock"])
def test_the_earlier_limit_stops_the_crawl(started, locked, deadline, minutes, stop):
    assert sweep.crawl_stop(started, locked, deadline, minutes) == stop


def test_the_record_holds_the_stop_time_of_the_duration(env, monkeypatch):
    _argv(monkeypatch, "--max-minutes", "120")
    before = datetime.now()
    assert sweep.main() == 0
    stop = datetime.fromisoformat(_run_lines(env)[-1]["stop_at"])
    assert timedelta(minutes=119) < stop - before < timedelta(minutes=121)
    assert abs(sweep._DEADLINE[0] - stop) < timedelta(seconds=1), "the crawl must use the same time"


@pytest.mark.parametrize("args", [
    ("--max-minutes", "0"), ("--max-minutes", "-5"), ("--max-minutes", "two"), ("--max-minutes", "nan"),
    ("--max-minutes", "inf"), ("--wait-minutes", "-1"), ("--wait-minutes", "x"), ("--wait-minutes", "nan"),
    ("--wait-minutes", "inf")], ids=" ".join)
def test_a_bad_number_ends_the_run_before_any_read(env, monkeypatch, args):
    _argv(monkeypatch, *args)
    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: pytest.fail("it read the candidates"))
    with pytest.raises(SystemExit) as stop:
        sweep.main()
    assert stop.value.code == 2 and _run_lines(env) == []


def test_the_launcher_passes_its_stop_time_to_the_sweep(monkeypatch):
    """`run_sweep_until.py` set two names that the sweep had stopped to read."""
    from scripts import run_sweep_until as launcher
    seen = []
    monkeypatch.setattr(launcher.mod, "main", lambda: seen.append(list(sys.argv)) or 0)
    _argv(monkeypatch, "22", "30")
    assert launcher.main() == 0
    args = launcher.mod._parser().parse_args(seen[0][1:])
    assert args.deadline == "22:30"


# --- 7. the sweep and the nightly city refresh exclude each other (openspec nightly-city-refresh, D8) ------------

def _job(env):
    return SingleWriterLock(env["lock_root"], name=PORTAL_JOB_LOCK)


def test_the_sweep_holds_the_lock_of_the_portal_jobs_until_it_has_published(env, monkeypatch):
    _argv(monkeypatch, "--deadline", "23:59", "--publish")
    seen = []

    def look(what, answer):
        def call(*a, **k):
            seen.append((what, _job(env).path.exists(), (env["lock_root"] / LOCK_NAME).exists()))
            return answer
        return call
    monkeypatch.setattr(sweep, "regenerate_viewer", look("rebuild", True))
    monkeypatch.setattr(sweep, "publish_payload", look("publish", 0))
    assert sweep.main() == 0
    assert seen == [("rebuild", True, False), ("publish", True, False)]
    assert not _job(env).path.exists()


def test_a_running_refresh_stops_a_sweep_that_does_not_wait(env, monkeypatch, capsys):
    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: pytest.fail("it read the candidates"))
    with _job(env):
        assert sweep.main() == 5
    line = _run_lines(env)[-1]
    assert (line["status"], line["blocked_by"]) == ("lock_held", "job")
    assert PORTAL_JOB_LOCK in capsys.readouterr().err


def test_the_sweep_waits_for_a_refresh_that_holds_only_its_own_lock(env, monkeypatch):
    _argv(monkeypatch, "--deadline", "23:59", "--wait-minutes", "0.5")
    timer = _release_later(_job(env).acquire())
    try:
        assert sweep.main() == 0
    finally:
        timer.join()
    assert _run_lines(env)[-1]["waited_s"] > 0


def test_both_locks_are_free_after_a_crawl_that_raises(env, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("portal exploded")
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome", boom)
    with pytest.raises(RuntimeError):
        sweep.main()
    assert not _job(env).path.exists() and not (env["lock_root"] / LOCK_NAME).exists()
