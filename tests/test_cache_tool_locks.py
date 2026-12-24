# -*- coding: utf-8 -*-
"""The seven hand-run tools that write the link cache take the lock of the tree they write.

openspec sweep-waits-for-its-turn, capability `single-writer-turns` (board U13 e). They wrote
`data/.link_cache/` with no lock, which is the shape of the incident of 2026-08-24.

Each tool runs as a process of its own in a temporary tree. That is on purpose:
`repair_wiped_caches.py` started its repair on IMPORT, on the cache of the current directory. A
request of a child process fails the test through the offline guard (`tests/conftest.py`).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe.lock import LOCK_NAME, SingleWriterLock  # noqa: E402

PID = "大安區-測試段一小段-1地號等3筆"
#: tool -> its arguments. `resolve_fallback_nodes.py` reads the REAL cache without --cache.
TOOLS = {
    "harvest_case_names": [],
    "curated_resolve": [],
    "repair_wiped_caches": [],
    "resolve_fallback_nodes": ["--cache", "data/.link_cache", "--payload", "viewer/projects.data.js"],
    "rebuild_cache_union": ["--out", "data/new_cache", "--root-gen", "old", "old"],
    "run_links_from_js": [],
}
#: `validate_poc.py` always asks the portal, so no test lets it run to its end. It writes through
#: `LinksDiscovery`, as `run_links_from_js.py` does: a search for write calls did not find the two.
ALL_TOOLS = {**TOOLS, "validate_poc": []}


@pytest.fixture
def tree(tmp_path):
    """One project whose cache each tool would work on: unresolved, and wiped of its national dates."""
    result = {"project_id": PID, "status": "unresolved", "city_case_ids": [], "twur_view_id": "123",
              "national_milestones": {}, "case_milestones": {}, "milestones_source": {},
              "implementation": {}, "rewards": {}, "search_rejected": []}
    for d in (tmp_path / "data" / ".link_cache" / PID, tmp_path / "old" / PID):
        d.mkdir(parents=True)
        (d / "result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "data" / ".link_cache" / "portal_index.json").write_text(       # so no crawl of the list
        '[{"core": "x", "view_id": "1", "title": "x", "implementer": "", "approval_date": ""}]', encoding="utf-8")
    (tmp_path / "viewer").mkdir()
    (tmp_path / "viewer" / "projects.data.js").write_text(
        'window.PROJECTS = {"projects": []};', encoding="utf-8")
    return tmp_path


def _run(tree, tool, *args):
    return subprocess.run([sys.executable, str(ROOT / "scripts" / (tool + ".py")), *args], cwd=tree,
                          capture_output=True, encoding="utf-8", errors="replace", timeout=60)


def _files(tree):
    return {p.relative_to(tree).as_posix(): p.read_bytes() for p in tree.rglob("*")
            if p.is_file() and p.name != LOCK_NAME}


@pytest.mark.parametrize("tool", ALL_TOOLS)
def test_a_held_lock_ends_the_tool_with_exit_5_and_no_change(tree, tool):
    before = _files(tree)
    with SingleWriterLock(tree / "data"):
        res = _run(tree, tool, *ALL_TOOLS[tool])
        assert (tree / "data" / LOCK_NAME).exists(), "it removed the lock of another run"
    assert res.returncode == 5, res.stderr[-600:]
    assert "another run holds" in res.stderr
    assert _files(tree) == before


@pytest.mark.parametrize("tool", TOOLS)
def test_a_free_lock_is_taken_and_given_back(tree, tool):
    """The control: the exit 5 above comes from the lock and not from the arguments."""
    if tool == "repair_wiped_caches":           # nothing to repair, so no request
        rf = tree / "data" / ".link_cache" / PID / "result.json"
        rf.write_text(rf.read_text(encoding="utf-8").replace('"123"', '""'), encoding="utf-8")
    res = _run(tree, tool, *TOOLS[tool])
    assert res.returncode == 0, res.stderr[-600:]
    assert not (tree / "data" / LOCK_NAME).exists()


@pytest.mark.parametrize("tool,broken", [
    ("harvest_case_names", "viewer/projects.data.js"),
    ("curated_resolve", "viewer/projects.data.js"),
    ("run_links_from_js", "viewer/projects.data.js"),
    ("resolve_fallback_nodes", "viewer/projects.data.js"),
    ("repair_wiped_caches", "data/.link_cache/%s/result.json" % PID),
    ("rebuild_cache_union", None)])
def test_a_tool_that_fails_gives_the_lock_back(tree, tool, broken):
    args = TOOLS[tool]
    if broken is None:
        args = [*args, "no_such_generation"]
    elif tool == "repair_wiped_caches":
        (tree / broken).write_text("[]", encoding="utf-8")          # readable JSON, wrong shape
    else:
        (tree / broken).unlink()
    res = _run(tree, tool, *args)
    assert res.returncode not in (0, 5)
    assert not (tree / "data" / LOCK_NAME).exists()


def test_a_dry_run_takes_no_lock(tree):
    with SingleWriterLock(tree / "data"):
        res = _run(tree, "resolve_fallback_nodes", *TOOLS["resolve_fallback_nodes"], "--dry-run")
    assert res.returncode == 0, res.stderr[-600:]


@pytest.mark.parametrize("tool,args", [
    ("resolve_fallback_nodes", ["--cache", "other/.link_cache", "--payload", "viewer/projects.data.js"]),
    ("rebuild_cache_union", ["--out", "other/.link_cache", "--root-gen", "old", "old"])])
def test_another_cache_directory_has_a_lock_of_its_own(tree, tool, args):
    with SingleWriterLock(tree / "data"):
        assert _run(tree, tool, *args).returncode == 0
    with SingleWriterLock(tree / "other"):
        assert _run(tree, tool, *args).returncode == 5


@pytest.mark.parametrize("tool", ALL_TOOLS)
def test_an_import_does_nothing(tree, tool):
    before = _files(tree)
    code = "import sys; sys.path.insert(0, sys.argv[1]); import importlib; importlib.import_module('scripts.%s')" % tool
    res = subprocess.run([sys.executable, "-c", code, str(ROOT)], cwd=tree, capture_output=True,
                         encoding="utf-8", errors="replace", timeout=60)
    assert res.returncode == 0, res.stderr[-600:]
    assert res.stdout == "" and _files(tree) == before
