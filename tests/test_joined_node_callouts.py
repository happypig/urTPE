"""The joined node: implementation per case, one 北 badge per case, no-wrap
callouts (joined-node-section-callouts).

The user's rules (2026-11-12, items 4/4a-4d/5): the cases are already joined
on the recno — the badge covers both, the callout shows both per section,
the [A區]/[B區] label rides the badge and the callout sections, and a
callout row never wraps.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = ROOT / "data" / "projects.json"


# --- the per-case emission (task 1.1, 1.3) -----------------------------------

def test_a_joined_node_emits_both_sections():
    """敦化363-1 anchors -A and -B whose payloads differ on Ulic_Date.

    編號 is a coordinate: the 2026-11-12 publication moved this record from
    537 to 541. Locate the two case ids, never a position in the gazette.
    """
    doc = json.loads(PAYLOAD.read_text(encoding="utf-8"))
    p = next(x for x in doc["projects"]
             if x["project_id"] == "松山區-敦化段四小段-363-1地號等5筆")
    node = next(n for n in p["nodes"]
                if {"10906101", "10906102"} <= set((n.get("links") or {}).get("taipei") or []))
    by_case = node.get("implementation_by_case")
    if by_case is None:
        pytest.fail(f"node {node['recno']} carries no implementation_by_case (pre-re-emit)")
    assert set(by_case) >= {"10906101", "10906102"}, sorted(by_case)
    assert by_case["10906101"]["Ulic_Date"] == "2025/04/29"
    assert by_case["10906102"]["Ulic_Date"] == "2025/05/06"


def test_the_refreshed_rights_case_joins_its_area_sibling():
    """木柵623's B case was absent from the cached parcel search.

    The awaiting-approval refresh searches every parcel, so 10804122 joins
    10804121 on the 2021-04-15 rights-plan record. Both keep their own
    implementation snapshot; neither is inferred from its sibling.
    """
    doc = json.loads(PAYLOAD.read_text(encoding="utf-8"))
    p = next(x for x in doc["projects"]
             if x["project_id"] == "文山區-木柵段三小段-623地號等39筆")
    # Locate by the case ids, never by recno: 編號 is a coordinate, and the
    # 2026-11-19 publication moved this record from 592 to 594.
    node = next(n for n in p["nodes"]
                if {"10804121", "10804122"} <= set((n.get("links") or {}).get("taipei") or []))
    assert (node.get("links") or {}).get("taipei") == ["10804121", "10804122"]
    by_case = node.get("implementation_by_case") or {}
    assert set(by_case) >= {"10804121", "10804122"}
    assert by_case["10804121"]["Base_Area"] == "4749.86"
    assert by_case["10804122"]["Base_Area"] == "7174.86"
    assert by_case["10804121"]["case_id"] == "10804121"
    assert by_case["10804122"]["case_id"] == "10804122"


def test_a_single_case_node_stays_as_it_is():
    """One anchored case with a payload → the single snapshot, no by_case."""
    doc = json.loads(PAYLOAD.read_text(encoding="utf-8"))
    single = 0
    for p in doc["projects"]:
        for n in p.get("nodes", []):
            cases = (n.get("links") or {}).get("taipei") or []
            if len(cases) == 1 and n.get("implementation"):
                single += 1
                assert "implementation_by_case" not in n, (
                    f"{p['project_id']} node {n['recno']}: a single-case node "
                    f"carries implementation_by_case")
    assert single > 0, "the corpus holds no single-case snapshot to pin"


def test_the_joined_node_counters_on_the_live_payload():
    """30 nodes carry 2+ case ids, 28 of them area pairs; after the re-emit
    every node anchoring 2+ cases WITH payloads carries by_case. The figures
    move when the payload moves; the assertion names the drift."""
    doc = json.loads(PAYLOAD.read_text(encoding="utf-8"))
    AREA = re.compile(r"-(A|B|C|北|南|東|西)區$")
    joined = area_pairs = with_by_case = 0
    for p in doc["projects"]:
        cn = (p.get("links") or {}).get("candidate_names") or {}
        for n in p.get("nodes", []):
            cases = (n.get("links") or {}).get("taipei") or []
            if len(cases) < 2:
                continue
            joined += 1
            if any(AREA.search(cn.get(c, "") or "") for c in cases):
                area_pairs += 1
            if n.get("implementation_by_case"):
                with_by_case += 1
    # 2026-11-15 (section8-gate-anchor-parcel-drift): 華中247's two A區/B區
    # nodes joined (09305081+09305082, 09407301+09407302): 30 -> 32, 28 -> 30.
    # Neither has implementation payloads, so with_by_case stays 30 and no new
    # section callout renders.
    # 2026-11-15 (unit-sibling-id-walk): the walk added 7 same-unit ids; five
    # nodes now carry two or three cases (懷生16 nodes 1381/1124/314 with
    # 09503201/2/7 beside 09503203/4/8, 萬隆463 node 1386 with 09205141/2 beside
    # 09205143, 雙園505 node 1113 with 09610232 beside 09610234): 32 -> 37,
    # 30 -> 35. None has implementation payloads (with_by_case stays 30).
    # 2026-11-18 (--from-js rebuild): measured over all 1,448 records:
    # 38 joined nodes, 36 area pairs, 31 by_case nodes.
    # 2026-11-19 (refresh-awaiting-approval-caches): the city parcel search
    # returned 木柵623's missing B case, 10804122. It joins 10804121 on the
    # 2021-04-15 record and carries its own implementation payload.
    # Floors, not pins (openspec a11-live-payload-validation, board U12, decided U-D12 2026-11-29).
    # The first documented values of this population were 30 joined nodes, 28 area pairs and 30
    # by-case nodes (2026-11-13). The exact values then moved with every city-cache refresh and
    # gazette (39 / 36 / 32 on 2026-11-19), and a person re-pinned each time or the cycle stopped
    # at `tests`. A floor at the first documented value never needs raising and still catches a
    # collapse of the population. The rule itself keeps its exact tests on small synthetic data.
    assert joined >= 30, f"joined nodes fell below their first documented value: {joined} (30 on 2026-11-13; 39 on 2026-11-19)"
    assert area_pairs >= 28, f"area pairs fell below their first documented value: {area_pairs} (28 on 2026-11-13; 36 on 2026-11-19)"
    assert with_by_case >= 30, f"by_case nodes fell below their first documented value: {with_by_case} (30 on 2026-11-13; 32 on 2026-11-19)"


# --- the round trip (task 1.2) -------------------------------------------------

def test_the_field_survives_a_rebuild():
    """implementation_by_case rides the --from-js reload (the D6 contract)."""
    doc = json.loads(PAYLOAD.read_text(encoding="utf-8"))
    proj = next((p for p in doc["projects"]
                 if any(n.get("implementation_by_case") for n in p.get("nodes", []))), None)
    if proj is None:
        pytest.skip("no node carries the field yet (pre-re-emit)")
    node = next(n for n in proj["nodes"] if n.get("implementation_by_case"))
    assert isinstance(node["implementation_by_case"], dict)
    assert node["implementation_by_case"], "the by-case dict is empty"


# --- the badge render (task 1.4) ------------------------------------------------

def test_a_joined_node_renders_one_badge_per_case():
    """The badge template loops the anchored cases, one 北 per case, each
    linking its own page, with the area label beside it."""
    from pathlib import Path as _P
    js = (_P(ROOT / "viewer" / "app.js").read_text(encoding="utf-8")
          .replace("\r\n", "\n"))
    m = re.search(r"function getNodeMilestoneBadges[\s\S]*?\n\}", js)
    assert m, "getNodeMilestoneBadges not found"
    body = m.group(0)
    assert "areaTokenFromName" in body or "area" in body, (
        "the badge render does not derive the area label")
    assert body.count("r_progress_detail.aspx?case_id=") >= 1
    # the loop: the badge is built per case, not only cases[0]
    assert ".map(" in body or "for (" in body, (
        "the badge render does not loop the anchored cases")


# --- the no-wrap sizing (task 1.5) ------------------------------------------------

def test_the_callout_cap_is_retired():
    """E9: the gutter grows to the widest box; the 160 px clamp and the
    wrap-height model retire."""
    js = (ROOT / "viewer" / "app.js").read_text(encoding="utf-8")
    assert "CALLOUT_GUTTER_CAP" not in js, (
        "the 160 px gutter cap is still in app.js")
    assert "implValueLines" not in js, (
        "the wrap-height model (implValueLines) is still in app.js")
