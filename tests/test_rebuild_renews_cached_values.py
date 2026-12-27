# -*- coding: utf-8 -*-
"""rebuild-renews-cached-values: a rebuild takes from the cache what an ingest takes from it.

``--from-js`` loads the payload, and the link step then kept every figure that the payload had. So a rebuild after a
refresh wrote the old figures of an approval, and only a PDF ingest wrote the new ones. The ingest of 2026-12-27
changed the figures of 62 approvals and the merge-candidate flag of three, and no figure in the cache was new that day.
"""
import copy
import json
from pathlib import Path

import pytest

from urtpe import cli
from urtpe import graph as G
from urtpe import links as L

ROOT = Path(__file__).resolve().parents[1]
FIX = json.loads((ROOT / "tests" / "fixtures" / "foreign_cases.json").read_text(encoding="utf-8"))
PID = FIX["names"]["玉成253"]
OTHER = next(p["project_id"] for p in FIX["projects"] if p["project_id"] != PID)
A, B = "10405041", "10405043"
STALE = {"Old_Doors": "1.0", "Exe_Way": "舊", "case_id": A}
PREFIX = "片段家族合併候選"


def _payload(*pids):
    return {"schema_version": 2, "projects": [copy.deepcopy(p) for p in FIX["projects"] if p["project_id"] in pids]}


def _load(tmp_path, doc):
    js = tmp_path / "in.js"
    js.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    return cli._load_projects_from_js(str(js))[0]


def _disc(pid=PID, **fields):
    return L.DiscoveryResult(**(copy.deepcopy(FIX["caches"][pid]) | fields))


def _bound(tmp_path):
    """The approval that binds a case of its own, as the fixture places it."""
    (p,) = _load(tmp_path, _payload(PID))
    L.attach_links_to_projects([p], {PID: _disc()})
    return next((m.recno, m.links["taipei"][0]) for m in p.members if m.links["taipei"])


def _rebuild(tmp_path, disc, node=None, **project):
    """Load a payload whose bound approval holds ``node`` and rebuild it from ``disc``."""
    recno, _ = _bound(tmp_path)
    doc = _payload(PID)
    doc["projects"][0] |= project
    for n in doc["projects"][0]["nodes"]:
        for key in ("implementation", "implementation_by_case"):
            n.pop(key, None)
        if n["recno"] == recno:
            n |= copy.deepcopy(node or {})
    (p,) = _load(tmp_path, doc)
    L.attach_links_to_projects([p], {PID: disc} if disc else {})
    return p, next(m for m in p.members if m.recno == recno)


# ── the figures of an approval ───────────────────────────────────────────────

def test_a_rebuild_takes_the_new_figures_of_the_case(tmp_path):
    _, cid = _bound(tmp_path)
    _, m = _rebuild(tmp_path, _disc(implementation={cid: {"Old_Doors": "23.0"}}), {"implementation": STALE})
    assert m.implementation == {"Old_Doors": "23.0", "case_id": cid}


def test_an_approval_whose_case_has_no_record_any_more_holds_none(tmp_path):
    _, m = _rebuild(tmp_path, _disc(implementation={}), {"implementation": STALE, "implementation_by_case": {A: STALE, B: STALE}})
    assert not m.implementation and not m.implementation_by_case


def test_a_project_without_a_cache_keeps_what_it_has(tmp_path):
    p, m = _rebuild(tmp_path, None, {"implementation": STALE}, implementation=STALE, rewards={"F": "1", "case_id": A})
    assert m.implementation == STALE and p.implementation == STALE and p.rewards == {"F": "1", "case_id": A}


def test_a_search_that_failed_takes_nothing_away(tmp_path):
    """A missing cache folder starts a live search. When the city does not answer, its result is empty and names the error."""
    failed = L.DiscoveryResult(project_id=PID, land_core="", status="unresolved", error="Taipei search failed: <urlopen error timed out>")
    p, m = _rebuild(tmp_path, failed, {"implementation": STALE, "implementation_by_case": {A: STALE, B: STALE}},
                    implementation=STALE, rewards={"F": "1", "case_id": A})
    assert m.implementation == STALE and list(m.implementation_by_case) == [A, B]
    assert p.implementation == STALE and p.rewards == {"F": "1", "case_id": A}


@pytest.fixture
def joined(monkeypatch):
    """Each approval binds both cases, in the order B, A."""
    monkeypatch.setattr(L, "_match_case_by_date", lambda *a, **k: None)
    monkeypatch.setattr(L, "resolve_node_cases", lambda *a, **k: [B, A])


def _joined_node(tmp_path, implementation, node):
    doc = _payload(PID)
    doc["projects"][0]["nodes"][0] |= copy.deepcopy(node)
    (p,) = _load(tmp_path, doc)
    L.attach_links_to_projects([p], {PID: _disc(implementation=implementation)})
    return next(m for m in p.members if m.recno == doc["projects"][0]["nodes"][0]["recno"])


def test_the_first_case_with_a_record_stays_the_one_of_the_approval(tmp_path, joined):
    m = _joined_node(tmp_path, {A: {"Old_Doors": "1"}, B: {"Old_Doors": "2"}}, {"implementation": STALE})
    assert m.implementation == {"Old_Doors": "2", "case_id": B}
    assert list(m.implementation_by_case) == [B, A]


def test_the_record_of_each_case_goes_when_only_one_case_has_one(tmp_path, joined):
    m = _joined_node(tmp_path, {A: {"Old_Doors": "1"}}, {"implementation": STALE, "implementation_by_case": {A: STALE, B: STALE}})
    assert m.implementation == {"Old_Doors": "1", "case_id": A} and not m.implementation_by_case


# ── the card of the project ──────────────────────────────────────────────────

def test_the_card_goes_when_no_case_has_a_record(tmp_path):
    p, _ = _rebuild(tmp_path, _disc(implementation={}, rewards={}), implementation=STALE, rewards={"F": "1", "case_id": A})
    assert not p.implementation and not p.rewards


# ── the merge-candidate flag ─────────────────────────────────────────────────

def _flagged(tmp_path, flags, discs):
    """The merge-candidate flags after a rebuild of a payload whose current approval holds ``flags``."""
    doc = _payload(PID, OTHER)
    pg = next(p for p in doc["projects"] if p["project_id"] == PID)
    for n in pg["nodes"]:
        n["review_flags"] = ["別的提醒", *flags] if n["recno"] == pg["anchor_recno"] else []
    projects = _load(tmp_path, doc)
    L.attach_links_to_projects(projects, discs)
    anchor = next(m for p in projects if p.project_id == PID for m in p.members if m.recno == p.anchor_recno)
    assert "別的提醒" in anchor.review_flags
    return [f for f in anchor.review_flags if f.startswith(PREFIX)]


def _flag(n, pid):
    return f"{PREFIX}: 全部 {n} 筆案例錨定於 {pid}（合併候選，需人工確認）"


def _pair(shared):
    """PID holds A and B; the other project's search returned ``shared`` of them."""
    return {PID: _disc(city_case_ids=[A, B], search_rejected={}),
            OTHER: _disc(OTHER, city_case_ids=["09000001"], search_rejected={c: "x" for c in shared})}


def test_a_flag_without_its_evidence_goes(tmp_path):
    assert _flagged(tmp_path, [_flag(2, OTHER)], _pair([])) == []
    assert _flagged(tmp_path, [_flag(2, "甲區-某段-1地號等1筆")], _pair([A, B])) == [_flag(2, OTHER)]


def test_a_flag_gets_the_number_of_today(tmp_path):
    assert _flagged(tmp_path, [_flag(1, OTHER)], _pair([A, B])) == [_flag(2, OTHER)]


def test_a_flag_stays_when_a_project_has_no_cache(tmp_path):
    """The evidence is the search result of all projects, so a missing one proves nothing."""
    assert _flagged(tmp_path, [_flag(2, OTHER)], {PID: _pair([])[PID]}) == [_flag(2, OTHER)]
    failed = L.DiscoveryResult(project_id=OTHER, land_core="", error="Taipei search failed: timed out")
    assert _flagged(tmp_path, [_flag(2, OTHER)], {PID: _pair([])[PID], OTHER: failed}) == [_flag(2, OTHER)]


# ── acceptance: a rebuild is what an ingest is ───────────────────────────────

def test_a_rebuild_and_an_ingest_write_the_same_project(tmp_path):
    _, cid = _bound(tmp_path)
    disc = _disc(implementation={cid: {"Old_Doors": "23.0", "Exe_Way": "權利變換"}}, rewards={cid: {"F": "2"}})
    old = {"implementation": STALE, "implementation_by_case": {A: STALE, B: STALE}}
    p, _ = _rebuild(tmp_path, copy.deepcopy(disc), old, implementation=STALE, rewards={"F": "1", "case_id": A})
    fresh, _ = _rebuild(tmp_path, copy.deepcopy(disc), implementation={}, rewards={})
    assert G.build_graph_document([p], {}) == G.build_graph_document([fresh], {})
