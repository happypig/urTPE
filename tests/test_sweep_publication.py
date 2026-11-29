# -*- coding: utf-8 -*-
"""A9 — a productive nightly sweep publishes its payload through the one emission publisher.

openspec change a9-sweep-payload-publication, capability `sweep-payload-publication`
(requirements 3 and 4). Measured 2026-11-29: the nights of 11-28 and 11-29 updated 13 and 10
projects and rebuilt `viewer/projects.data.js` and `data/projects.json`; nothing committed them,
so the next gazette would have stopped the cycle with `dirty_tree` (exit 6).

The sweep gains `--publish` (default OFF). With it, after a rebuild that follows an update, the
sweep runs `scripts/publish_emission.py --sweep-triggered` as one child command. The sweep
commits and pushes nothing itself, and a failed publication never undoes the night's work.

Same harness as `tests/test_sweep_lock.py`: the cwd and the lock root are redirected into
`tmp_path`, and the crawl, the cache writer, the rebuild and the publisher are doubles. No
network, no git, nothing under the real `data/`.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe.lock import LOCK_NAME, SingleWriterLock  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "sweep_publication_under_test", ROOT / "scripts" / "fetch_remaining_national_portal.py")
sweep = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sweep)

PID = "大安區-測試段一小段-1地號等3筆"


def _cand(pid=PID):
    return {"project_id": pid, "section": "測試段一小段", "parcel": "1",
            "count": "3", "current_date": "2026-11-01"}


@pytest.fixture
def env(tmp_path, monkeypatch):
    """A sandbox: cwd, lock root, argv and every outward call are replaced. `publish_rc` is
    the exit code the fake publisher returns; `order` records the rebuild and the publisher in
    the order they ran."""
    monkeypatch.chdir(tmp_path)
    lock_root = tmp_path / "data"
    lock_root.mkdir()
    monkeypatch.setattr(sweep, "LOCK_ROOT", lock_root)
    monkeypatch.setattr(sys, "argv", ["sweep", "--deadline", "23:59"])
    state = {"rebuilds": 0, "rebuild_result": True, "publish_calls": 0, "publish_rc": 0,
             "order": [], "lock_seen_during_publish": None, "crawled": 0,
             "lock_root": lock_root, "tmp": tmp_path}

    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: [_cand()])

    def fake_find(section, parcel, count, max_probe=8):
        state["crawled"] += 1
        return ("v1", {"使照核發日期": "2026-01-01"}, [], "<html>", ["v1"], sweep.OUTCOME_MATCH)
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome", fake_find)

    def fake_update(project_id, *a, **k):
        cache = tmp_path / "data" / ".link_cache" / project_id
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "result.json").write_text('{"twur": "https://example.invalid/view/1"}',
                                           encoding="utf-8")
        return True
    monkeypatch.setattr(sweep, "update_project_cache", fake_update)

    def fake_regen():
        state["rebuilds"] += 1
        state["order"].append("rebuild")
        payload = tmp_path / "viewer" / "projects.data.js"
        payload.parent.mkdir(parents=True, exist_ok=True)
        payload.write_text("window.PROJECTS = {};  // rebuilt", encoding="utf-8")
        return state["rebuild_result"]
    monkeypatch.setattr(sweep, "regenerate_viewer", fake_regen)

    def fake_publish():
        state["publish_calls"] += 1
        state["order"].append("publish")
        state["lock_seen_during_publish"] = (lock_root / LOCK_NAME).exists()
        return state["publish_rc"]
    monkeypatch.setattr(sweep, "publish_payload", fake_publish, raising=False)
    return state


def _argv(monkeypatch, *extra):
    monkeypatch.setattr(sys, "argv", ["sweep", "--deadline", "23:59", *extra])


def _miss(monkeypatch):
    def fake_find(section, parcel, count, max_probe=8):
        return ("", {}, [], "", ["v1"], sweep.OUTCOME_MISS)
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome", fake_find)


def _records(state):
    log = state["tmp"] / "data" / ".link_cache" / "sweep_runs.jsonl"
    if not log.exists():
        return []
    return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x]


# --- 2.1 off by default -------------------------------------------------------

def test_the_option_is_off_unless_given():
    assert sweep._parser().parse_args([]).publish is False
    assert sweep._parser().parse_args(["--publish"]).publish is True


def test_without_the_option_a_productive_run_does_not_call_the_publisher(env):
    assert sweep.main() == 0
    assert env["rebuilds"] == 1
    assert env["publish_calls"] == 0
    assert _records(env)[-1]["publish"] == "skipped"


# --- 2.2 / 2.9 a productive run with the option publishes once, after the rebuild ----------

def test_a_productive_run_with_the_option_publishes_once_after_the_rebuild(env, monkeypatch):
    _argv(monkeypatch, "--publish")
    assert sweep.main() == 0
    assert env["publish_calls"] == 1
    assert env["order"] == ["rebuild", "publish"]
    record = _records(env)[-1]
    assert record["publish"] == "published"
    assert record["status"] == "ok" and record["rebuild"] == "ok"
    assert "publish_exit" not in record


def test_the_lock_is_free_when_the_publisher_runs(env, monkeypatch):
    """The publisher takes no lock, but the sweep must not hold one across a child command."""
    _argv(monkeypatch, "--publish")
    assert sweep.main() == 0
    assert env["lock_seen_during_publish"] is False


# --- 2.3 / 2.4 / 2.5 the cases that must not publish ---------------------------------------

def test_a_run_that_updated_nothing_does_not_publish(env, monkeypatch):
    _argv(monkeypatch, "--publish")
    _miss(monkeypatch)
    assert sweep.main() == 0
    assert env["rebuilds"] == 0 and env["publish_calls"] == 0
    assert _records(env)[-1]["publish"] == "skipped"


def test_a_failed_rebuild_does_not_publish_and_keeps_its_status_and_exit(env, monkeypatch):
    _argv(monkeypatch, "--publish")
    env["rebuild_result"] = False
    assert sweep.main() == 1
    assert env["publish_calls"] == 0
    record = _records(env)[-1]
    assert record["status"] == "rebuild_failed" and record["rebuild"] == "failed"
    assert record["publish"] == "skipped"


def test_a_held_lock_does_not_publish(env, monkeypatch):
    _argv(monkeypatch, "--publish")
    holder = SingleWriterLock(env["lock_root"]).acquire()
    try:
        assert sweep.main() == 5
    finally:
        holder.release()
    assert env["publish_calls"] == 0 and env["crawled"] == 0
    assert _records(env)[-1]["publish"] == "skipped"


# --- 2.6 / 2.7 / 2.8 a failed publication is recorded and undoes nothing ---------------------

@pytest.mark.parametrize("rc", [1, 2])
def test_a_failed_publication_is_recorded_with_the_publishers_exit_code(env, monkeypatch, rc):
    _argv(monkeypatch, "--publish")
    env["publish_rc"] = rc
    assert sweep.main() == 1, "Task Scheduler must show a failed publication as a failed run"
    record = _records(env)[-1]
    assert record["publish"] == "failed"
    assert record["publish_exit"] == rc
    # the status keeps the crawl's meaning: a grep for rebuild_failed is not polluted
    assert record["status"] == "ok" and record["rebuild"] == "ok"


def test_a_failed_publication_leaves_the_cache_updates_and_the_payload_as_they_were(env, monkeypatch):
    _argv(monkeypatch, "--publish")
    env["publish_rc"] = 2
    assert sweep.main() == 1
    result = env["tmp"] / "data" / ".link_cache" / PID / "result.json"
    payload = env["tmp"] / "viewer" / "projects.data.js"
    assert result.read_text(encoding="utf-8") == '{"twur": "https://example.invalid/view/1"}'
    assert payload.read_text(encoding="utf-8") == "window.PROJECTS = {};  // rebuilt"
    assert _records(env)[-1]["updated"] == 1


# --- 2.10 every run record states the publication outcome ------------------------------------

def _case_lock_held(env, monkeypatch):
    holder = SingleWriterLock(env["lock_root"]).acquire()
    try:
        sweep.main()
    finally:
        holder.release()


def _case_no_candidates(env, monkeypatch):
    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: [])
    sweep.main()


def _case_misses_only(env, monkeypatch):
    _miss(monkeypatch)
    sweep.main()


def _case_rebuild_failed(env, monkeypatch):
    env["rebuild_result"] = False
    sweep.main()


def _case_published(env, monkeypatch):
    sweep.main()


def _case_publish_failed(env, monkeypatch):
    env["publish_rc"] = 2
    sweep.main()


@pytest.mark.parametrize("case", [_case_lock_held, _case_no_candidates, _case_misses_only,
                                  _case_rebuild_failed, _case_published, _case_publish_failed])
@pytest.mark.parametrize("flag", [[], ["--publish"]])
def test_every_run_record_has_a_publication_field(env, monkeypatch, case, flag):
    _argv(monkeypatch, *flag)
    case(env, monkeypatch)
    records = _records(env)
    assert records, "no run record was written"
    assert records[-1]["publish"] in {"published", "skipped", "failed"}


# --- the sweep's call itself: the real command, and a child that cannot finish ---------------

def test_the_call_runs_the_publisher_once_in_the_sweep_mode_with_this_interpreter(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    seen = []

    def fake_run(cmd, *a, **kw):
        seen.append((list(cmd), kw))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert sweep.publish_payload() == 0
    assert len(seen) == 1
    cmd, kw = seen[0]
    assert cmd == [sys.executable, str(ROOT / "scripts" / "publish_emission.py"), "--sweep-triggered"]
    assert Path(kw["cwd"]) == ROOT
    assert kw.get("timeout"), "an unattended child command needs a time limit"


def test_the_call_returns_the_publishers_own_exit_code(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(subprocess, "run", lambda cmd, *a, **kw: subprocess.CompletedProcess(cmd, 2))
    assert sweep.publish_payload() == 2


@pytest.mark.parametrize("raised", [subprocess.TimeoutExpired(["x"], 1), OSError("no interpreter")])
def test_a_child_that_cannot_finish_is_a_failure_not_a_crash(monkeypatch, tmp_path, raised):
    monkeypatch.chdir(tmp_path)

    def boom(*a, **kw):
        raise raised
    monkeypatch.setattr(subprocess, "run", boom)
    assert sweep.publish_payload() != 0
