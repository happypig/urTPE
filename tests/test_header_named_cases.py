# -*- coding: utf-8 -*-
"""name-nameless-orphans: a case that no parcel search returned takes its name from the header.

The emission knew a case by the name a parcel search gave it. Seven cases of the corpus came in
another way (a national page, a same-day id) and have their name only in ``case_case_names``, the
store that the refresh fills from the city's own case header. Without a name 玉成166's B區 approval
was drawn beside no gazette row, and two cases of 玉成166 set dates on its neighbour 253-1 with no
word to a reviewer (optimization board, M3; measured 2026-12-23). The fixture is frozen; no test
pins a count of the live payload (board U-D12).
"""
import copy
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from urtpe import cli
from urtpe import links as L

ROOT = Path(__file__).resolve().parents[1]
FIX = json.loads((ROOT / "tests" / "fixtures" / "header_named_cases.json").read_text(encoding="utf-8"))
PIDS = {p["project_id"].split("段")[0].split("-")[1] + p["project_id"].split("-", 2)[2].split("地號")[0]:
        p["project_id"] for p in FIX["projects"]}
YC166, WL463, YC253, HS928 = (PIDS[k] for k in ("玉成166", "萬隆463", "玉成253-1", "懷生928"))


def _disc(pid, **change):
    data = copy.deepcopy(FIX["caches"][pid])
    data.update(change)
    return L.DiscoveryResult(**data)


@pytest.fixture
def emit(tmp_path):
    """The projects as --from-js loads them, with the links attached from discovery results."""
    def run(discovered, payload_projects=None):
        js = tmp_path / "in.js"
        doc = {"schema_version": 2, "projects": payload_projects or FIX["projects"]}
        js.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
        projects, _ = cli._load_projects_from_js(str(js))
        L.attach_links_to_projects(projects, discovered)
        return {p.project_id: p for p in projects}
    return run


@pytest.fixture
def emitted(emit):
    return emit({pid: _disc(pid) for pid in FIX["caches"]})


def _node(project, recno):
    return next(m for m in project.members if m.recno == recno)


def _orphans(project):
    return {o["case_id"] for o in project.links.get("orphan_nodes") or []}


# ── the lookup ───────────────────────────────────────────────────────────────

def _names(**stores):
    return L.emission_case_names(L.DiscoveryResult(project_id="x", land_core="x", city_case_ids=["1"], **stores))


def test_the_header_name_fills_a_gap():
    assert _names(case_case_names={"1": " 擬訂甲案 "}) == {"1": "擬訂甲案"}


def test_the_parcel_searchs_name_comes_first():
    assert _names(candidate_names={"1": "乙"}, case_case_names={"1": "甲"}) == {"1": "乙"}
    # a refused name is read from search_rejected by the orphan branch, so it is no gap
    assert _names(search_rejected={"1": "丙"}, case_case_names={"1": "甲"}) == {}


def test_a_blank_name_is_no_name():
    assert _names(candidate_names={"1": "  "}, case_case_names={"1": "甲"}) == {"1": "甲"}
    assert _names(candidate_names={"1": ""}, search_rejected={"1": " "}, case_case_names={"1": "甲"}) == {"1": "甲"}
    assert _names(candidate_names={"1": ""}, case_case_names={"1": " "}) == {}


def test_a_case_outside_the_list_gets_no_name():
    assert _names(case_case_names={"1": "甲", "2": "別案"}) == {"1": "甲"}


def test_a_name_of_a_case_outside_the_list_stays_as_the_search_left_it():
    assert _names(candidate_names={"1": "甲", "9": "搜尋到"}) == {"1": "甲", "9": "搜尋到"}


# ── the node of the approval ─────────────────────────────────────────────────

def test_a_zone_case_joins_its_sibling_on_the_node_of_its_approval(emitted):
    p = emitted[YC166]
    assert set(_node(p, 90).links["taipei"]) == {"11412011", "11412012"}
    assert "11412011" not in _orphans(p)


def test_a_plan_case_named_by_its_header_supplies_the_construction_date(emitted):
    p = emitted[WL463]
    assert "09210151" in _node(p, 1435).links["taipei"] and "09210151" not in _orphans(p)
    assert p.links["milestones_taipei"]["開工日期"] == "2007/01/31"
    assert p.links["milestones_source"]["開工日期"] == "09210151"


def test_a_named_plan_case_needs_no_fallback_note(emitted):
    p = emitted[HS928]
    assert p.links["milestones_taipei"]["開工日期"] and p.links["milestones_taipei"]["使照核發日期"]
    assert not [f for f in p.implementation.get("review_flags", []) if "not on any 擬訂 plan case" in f]


# ── the orphan branch ────────────────────────────────────────────────────────

def test_a_neighbours_case_gets_a_flag_and_no_ghost(emitted):
    p = emitted[YC253]
    flags = _node(p, 522).review_flags
    for cid in ("10203261", "10203262"):
        assert cid not in _orphans(p)
        assert cid in p.links["taipei"], "the removal of a foreign case is another change (F8-C)"
        mine = [f for f in flags if f.startswith("孤兒案件未達相似度門檻") and cid in f]
        assert len(mine) == 1 and "166地號" in mine[0]


def test_the_merged_dates_do_not_depend_on_a_name(emit):
    """The name decides a node, never a project date: only 開工 follows the plan case."""
    nameless = {pid: _disc(pid, case_case_names={}) for pid in FIX["caches"]}
    with_name, without = emit({pid: _disc(pid) for pid in FIX["caches"]}), emit(nameless)
    for pid in (YC166, YC253, HS928):
        assert with_name[pid].links["milestones_taipei"] == without[pid].links["milestones_taipei"]
        assert with_name[pid].links["milestones_source"] == without[pid].links["milestones_source"]
    more = with_name[WL463].links["milestones_taipei"]
    assert {k: v for k, v in more.items() if k != "開工日期"} == without[WL463].links["milestones_taipei"]


def test_a_case_that_no_store_names_still_uses_its_credited_dates(emit):
    p = emit({YC253: _disc(YC253, case_case_names={})})[YC253]
    assert "10203261" in _orphans(p), "the credited-dates rule is the substitute for a name"


# ── the boundary ─────────────────────────────────────────────────────────────

def test_the_cache_and_the_callers_object_keep_their_names(emit, tmp_path):
    d = tmp_path / "cache" / YC166
    d.mkdir(parents=True)
    f = d / "result.json"
    f.write_text(json.dumps(FIX["caches"][YC166], ensure_ascii=False), encoding="utf-8")
    os.utime(f, (1_700_000_000, 1_700_000_000))
    before, disc = f.read_bytes(), L.load_project_cache(tmp_path / "cache", YC166)
    held = dict(disc.candidate_names)
    p = emit({YC166: disc})[YC166]
    assert "11412011" in p.links["candidate_names"]
    assert disc.candidate_names == held and "11412011" not in held
    assert f.read_bytes() == before and f.stat().st_mtime == 1_700_000_000


def test_a_second_emission_from_the_first_ones_output_is_equal(emit):
    from urtpe.graph import build_project_graph

    def as_payload(projects):
        return json.loads(json.dumps(
            [build_project_graph(p, implementer="", name="") for p in projects.values()], ensure_ascii=False))
    first = as_payload(emit({pid: _disc(pid) for pid in FIX["caches"]}))
    again = as_payload(emit({p["project_id"]: p["links"] | {"implementation": {}, "rewards": {}} for p in first}, first))
    for a, b in zip(first, again):
        assert a["links"]["candidate_names"] == b["links"]["candidate_names"]
        assert [(n["recno"], n["review_flags"], n["links"]["taipei"]) for n in a["nodes"]] == \
               [(n["recno"], n["review_flags"], n["links"]["taipei"]) for n in b["nodes"]]


# ── what the reader sees ─────────────────────────────────────────────────────

def test_the_viewer_labels_the_case_with_its_own_name(emitted):
    if not shutil.which("node"):
        pytest.skip("node not available")
    js = (ROOT / "viewer" / "app.js").read_text(encoding="utf-8")
    fn = re.search(r"^function buildRelatedLinkLabels\(p\) \{.*?^\}", js, re.S | re.M).group(0)
    p = emitted[YC166]
    arg = {"links": p.links, "nodes": [{"recno": m.recno, "case_name": m.name, "links": m.links} for m in p.members]}
    out = subprocess.run(["node", "-e", fn + "\nlet s='';process.stdin.on('data',d=>s+=d).on('end',()=>"
                          "console.log(JSON.stringify(buildRelatedLinkLabels(JSON.parse(s)).byCase)))"],
                         input=json.dumps(arg, ensure_ascii=False), capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    label = json.loads(out.stdout)["11412011"]
    assert "166地號等12筆" in label and label.endswith("-B區")
