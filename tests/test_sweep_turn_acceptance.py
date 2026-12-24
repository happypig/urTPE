# -*- coding: utf-8 -*-
"""Acceptance: a cycle and a sweep that start together do not meet.

openspec sweep-waits-for-its-turn. On 2026-12-17 the computer was off at the start times, and
Windows started the cycle at 09:38:34 and the sweep at 09:38:36. Here both run as real
processes, with the real coordinator, the real sweep and the real locks, in a temporary tree.
The steps of the cycle, the portal and the rebuild are stubs. The sweep starts FIRST, which is
the harder order: the tree is free at that moment.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

_COMMON = """
import json, sys, time
from pathlib import Path
ROOT, TREE = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(ROOT))
from urtpe.lock import LockHeld, SingleWriterLock

def note(what):
    with open(TREE / "events.txt", "a", encoding="utf-8") as fh:
        fh.write("%.3f %s\\n" % (time.time(), what))

def ready(name, delay):
    (TREE / (name + ".ready")).touch()
    while not (TREE / "go").exists():
        time.sleep(0.01)
    time.sleep(delay)
"""

_CYCLE = _COMMON + """
from datetime import datetime
from scripts import run_cycle as rc
from urtpe import cycle

def step(argv, timeout):
    joined = " ".join(map(str, argv))
    if "poll_" in joined:
        return rc.RunResult(0, stdout='{"status": "unchanged"}')
    time.sleep(0.1)                                      # the gap: the tree is free here
    try:
        with SingleWriterLock(TREE / "data"):
            time.sleep(0.1)
    except LockHeld as exc:
        note("cycle step met a lock")
        return rc.RunResult(5, stderr=str(exc))
    note("cycle step")
    return rc.RunResult(0)

deps = rc.Deps(runner=step, git_dirty=lambda paths: [], store=rc.CycleStore(TREE / "gazettes"),
               clock=lambda: datetime.now().astimezone(),
               list_archived=lambda: [cycle.Archived("2026-11-19", "b" * 64, "new.pdf")],
               verify=lambda a: (True, ""), dataset_date=lambda: "2026-11-12",
               data_dir=TREE / "data", archive_dir=TREE / "gazettes", city_answers=lambda: (True, ""))
ready("cycle", 0.5)
sys.exit(rc.run(rc.Options(python="py"), deps))
"""

_SWEEP = _COMMON + """
import os
os.chdir(TREE)
from scripts import fetch_remaining_national_portal as sweep
sweep.LOCK_ROOT, sweep.CYCLE_LOCK_ROOT = TREE / "data", TREE / "gazettes"
sweep.SETTLE_S, sweep.POLL_S = 2.5, 0.05                  # one minute and 30 s in the real run
sweep.load_candidates = lambda *a, **k: [{"project_id": "p", "section": "s", "parcel": "1", "count": "3",
                                          "current_date": "2026-11-01"}]
def ask(*a, **k):
    note("sweep asks")
    return "", {}, [], "", ["v1"], sweep.OUTCOME_MISS
sweep.find_matching_view_with_outcome = ask
sys.argv = ["sweep", "--wait-minutes", "1", "--max-minutes", "2", "--deadline", "00:15"]
ready("sweep", 0)
sys.exit(sweep.main())
"""


def _lines(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def test_a_cycle_and_a_sweep_that_start_together_both_do_their_work(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "gazettes").mkdir()
    procs = {}
    for name, code in (("sweep", _SWEEP), ("cycle", _CYCLE)):
        script = tmp_path / (name + "_driver.py")
        script.write_text(code, encoding="utf-8")
        procs[name] = subprocess.Popen([sys.executable, str(script), str(ROOT), str(tmp_path)],
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        limit = time.time() + 60
        while not all((tmp_path / (n + ".ready")).exists() for n in procs):
            assert time.time() < limit and all(p.poll() is None for p in procs.values()), "a driver did not start"
            time.sleep(0.02)
        (tmp_path / "go").touch()
        out = {n: p.communicate(timeout=60)[0].decode("utf-8", "replace") for n, p in procs.items()}
    finally:
        for p in procs.values():
            if p.poll() is None:
                p.kill()
    assert procs["cycle"].returncode == 0, out["cycle"][-800:]
    assert procs["sweep"].returncode == 0, out["sweep"][-800:]

    events = [line.split(" ", 1) for line in (tmp_path / "events.txt").read_text(encoding="utf-8").splitlines()]
    steps = [float(t) for t, what in events if what == "cycle step"]
    asks = [float(t) for t, what in events if what == "sweep asks"]
    assert len(steps) >= 5 and len(asks) == 1
    assert max(steps) < min(asks), "the sweep crawled while the cycle ran"

    assert [r["outcome"] for r in _lines(tmp_path / "gazettes" / "cycle_log.jsonl")][-1] == "ingested"
    record, = _lines(tmp_path / "data" / ".link_cache" / "sweep_runs.jsonl")
    assert record["status"] == "ok" and record["waited_s"] >= 2
