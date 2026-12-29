# -*- coding: utf-8 -*-
"""Acceptance: the cycle, the sweep and the nightly city refresh start in the same moment.

openspec nightly-city-refresh, D8. After a late start of the computer Windows starts every missed task together. Here the three
are real processes with their real locks, the real publisher and a real Git remote. The steps of the cycle, the portals and the
rebuild are stubs. The sweep and the refresh both change the payload, and the guard of each refuses the change of the other: when
one of them entered the turn of the other, a publication would be refused or would carry both changes.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time

import pytest

from tests.test_publish_emission import _head, _remote_head, pub, sandbox  # noqa: F401
from tests.test_refresh_nightly import JS, PIDS, ROOT, case, night  # noqa: F401
from tests.test_sweep_turn_acceptance import _COMMON, _CYCLE, _lines

_BOTH = _COMMON + """
import json, os
from tests.test_refresh_nightly import case, rebuilt
from scripts import publish_emission as pub
pub.ROOT = TREE
os.chdir(TREE)

def rebuild(source=TREE / "viewer/projects.data.js", out=TREE / "data", viewer=TREE / "viewer"):
    time.sleep(0.2)                                      # the gap: the tree is free here
    with SingleWriterLock(out):
        text = Path(source).read_text(encoding="utf-8")
        doc = json.loads(text[text.index("{"):].rstrip().rstrip(";"))
        new = json.dumps(rebuilt(doc, Path(out) / ".link_cache"), ensure_ascii=False)
        Path(viewer).mkdir(parents=True, exist_ok=True)
        (Path(viewer) / "projects.data.js").write_text("window.PROJECTS = %s;\\n" % new, encoding="utf-8")
        (Path(out) / "projects.json").write_text(new, encoding="utf-8")
    time.sleep(0.2)
    return True, ""

def edit(folder, mutate):
    path = folder / "result.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    mutate(result)
    path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
"""

_SWEEP = _BOTH + """
from scripts import fetch_remaining_national_portal as sweep
from urtpe import links
sweep.LOCK_ROOT, sweep.CYCLE_LOCK_ROOT = TREE / "data", TREE / "gazettes"
sweep.SETTLE_S, sweep.POLL_S = 1.5, 0.05
PID = sys.argv[3]
sweep.load_candidates = lambda *a, **k: [{"project_id": PID, "section": "s", "parcel": "1", "count": "3", "current_date": "2026-11-01"}]
sweep.find_matching_view_with_outcome = lambda *a, **k: note("sweep begins") or ("v", {}, [], "<html>", ["v"], sweep.OUTCOME_MATCH)
def link(*a, **k):
    edit(links._project_cache_dir(TREE / "data/.link_cache", PID), lambda r: r.update(twur_url="https://x/view/new"))
    return True
sweep.update_project_cache = link
sweep.regenerate_viewer = lambda: rebuild()[0]
sweep.publish_payload = lambda: pub.main(["--sweep-triggered"])
sys.argv = ["sweep", "--wait-minutes", "1", "--max-minutes", "2", "--deadline", "00:15", "--publish"]
ready("sweep", 0)
code = sweep.main()
note("sweep ends")
sys.exit(code)
"""

_JOB = _BOTH + """
import contextlib
from datetime import datetime
from scripts import refresh_nightly as job
from urtpe import answers, links, nightly
job.SETTLE_S, job.POLL_S = 1.5, 0.05
FIRST = sys.argv[3]

@contextlib.contextmanager
def asking():
    note("job begins")
    def ask(cache, pid):
        folder = links._project_cache_dir(cache, pid)
        if pid == FIRST:
            edit(folder, lambda r: r["case_schedules"].update({case(100): "new word"}))
        answers.note(folder, nightly.CITY_SOURCES, answers.now_iso())
        return {"error": "", "not_answered": []}
    yield ask

deps = job.Deps(asking=asking, city_answers=lambda: (True, ""), rebuild=rebuild, viewer_check=lambda: (True, ""),
                publish=lambda asked: (pub.main(["--asked", str(asked)]), ""), clock=lambda: datetime.now().astimezone(), sleep=time.sleep)
ready("job", 0)
code = job.run(job.Options(wait_minutes=1, max_minutes=2, publish=True), deps, job.Place(TREE, TREE / "gazettes"))
note("job ends")
sys.exit(code)
"""


@pytest.mark.parametrize("first", ["job", "sweep"])
def test_three_jobs_that_start_together_do_their_work_one_after_the_other(night, first):
    tree = night.repo
    (tree / "gazettes").mkdir()
    night.write(".gitignore", "data/*\npending/\ngazettes/\n*.ready\ngo\nevents.txt\n")
    night.commit("ignore the files of the test")
    procs = {}
    for name, code, pid in (("cycle", _CYCLE, ""), ("sweep", _SWEEP, PIDS[5]), ("job", _JOB, PIDS[0])):
        if name == first:
            code = code.replace("1.5, 0.05", "1.0, 0.05")                # it looks first, so it comes first
        script = tree.parent / (name + "_driver.py")
        script.write_text(code, encoding="utf-8")
        procs[name] = subprocess.Popen([sys.executable, str(script), str(ROOT), str(tree), pid], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        limit = time.time() + 60
        while not all((tree / (n + ".ready")).exists() for n in procs):
            assert time.time() < limit and all(p.poll() is None for p in procs.values()), "a driver did not start"
            time.sleep(0.02)
        (tree / "go").touch()
        out = {n: p.communicate(timeout=90)[0].decode("utf-8", "replace") for n, p in procs.items()}
    finally:
        for p in procs.values():
            if p.poll() is None:
                p.kill()
    for name, p in procs.items():
        assert p.returncode == 0, name + ": " + out[name][-1200:]

    events = [line.split(" ", 1) for line in (tree / "events.txt").read_text(encoding="utf-8").splitlines()]
    at = {what: float(t) for t, what in events if what != "cycle step"}
    assert max(float(t) for t, what in events if what == "cycle step") < min(at["job begins"], at["sweep begins"])
    assert at["job ends"] <= at["sweep begins"] or at["sweep ends"] <= at["job begins"], events

    subjects = night.git("log", "--format=%s", "-3", "origin/main").stdout.splitlines()
    assert sorted(s.split(" (")[0] for s in subjects[:2]) == ["chore: nightly city refresh", "chore: nightly sweep rebuild"], subjects
    assert subjects[2] == "ignore the files of the test" and _remote_head(night) == _head(night)
    assert night.dirty() == "" and night.leftovers() == []
    projects = night.published()["projects"]
    assert projects[0]["links"]["case_schedules"][case(100)] == "new word" and projects[5]["links"]["twur"] == "https://x/view/new"
    assert [r["result"] for r in night.records()] == ["published"]
    assert [r["publish"] for r in _lines(tree / "data" / ".link_cache" / "sweep_runs.jsonl")] == ["published"]
