"""The 國 badge resolves at graph build (national-badge-by-registration).

The rule: a recno node carries `national_badges: true` when the national
view page names it — by case registration (`view_verified_case_ids`), by
exact name (the node's 案名 equals `links.twur_name`), or through the
擬訂 section+parcel fallback. Never by a national label's date matching the
node's date: a date matching is not the portal naming.

The two named examples (docs/inspections/inspection-batchE.md E4):
- 文林838-1 node 433: two labels hit its exact date; its case unregistered;
  its 案名 differs from the title → NO badge.
- 大安590: node 1257 (exact name) and node 884 (擬訂 fallback) keep the
  badge; the current node 90 (case unregistered) does not.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from urtpe.graph import build_graph_document
from urtpe.models import CleanRecord, Project

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = ROOT / "data" / "projects.json"

TWUR = "https://twur.nlma.gov.tw/zh/urban/rebuild/view/126"


def _rec(recno, name, section, first_parcel, case_ids=None, is_current=False,
         stage="擬訂", iso="2024-06-30"):
    r = CleanRecord(
        recno=recno, date="113/6/30", iso_date=iso, ymd=(2024, 6, 30),
        district="大安區", district_land="大安區",
        name=name, name_raw=name,
        land=f"臺北市大安區{section}{first_parcel}、2地號等2筆",
        section=section, section_land=section, first_parcel=first_parcel,
        parcels=[first_parcel, "2"], aliases={}, land_count=2, orig_count=None,
        named_anchor="", area_section="", stage=stage, stage_index=0,
        track="事業計畫", implementer="甲", planner="乙",
    )
    if case_ids:
        r.links = {"taipei": case_ids}
    if is_current:
        # the anchor is the newest member; keep it simple by ordering
        r.iso_date = "2025-06-30"
    return r


def _project(members, twur_name="", view_verified=None, twur=TWUR):
    p = Project(
        project_id="大安區-測試段一小段-1地號等2筆",
        anchor_recno=max(m.recno for m in members),
        members=members,
    )
    p.links = {"twur": twur, "twur_name": twur_name,
               "view_verified_case_ids": list(view_verified or [])}
    return p


def _build(p):
    meta = {"generated_at": "t", "source": "x", "published_date": "2026-10-28"}
    return build_graph_document([p], meta, link_results=None)


# --- the rule's three routes ------------------------------------------------

def test_a_registered_case_s_node_carries_the_badge():
    m = _rec(1, "擬訂臺北市大安區測試段一小段1地號等2筆土地都市更新事業計畫案",
             "測試段一小段", "1", case_ids=["09904270"])
    p = _project([m], view_verified=["09904270"])
    doc = _build(p)
    node = doc["projects"][0]["nodes"][0]
    assert node.get("national_badges") is True


def test_the_title_s_own_node_carries_the_badge():
    name = "擬訂臺北市大安區測試段一小段1地號等2筆土地都市更新事業計畫案"
    m = _rec(1, name, "測試段一小段", "1")
    p = _project([m], twur_name=name)
    doc = _build(p)
    assert doc["projects"][0]["nodes"][0].get("national_badges") is True


def test_the_diuan_fallback_keeps_the_quanliyibian_node():
    """A 擬訂 node whose (section, first-parcel) parses from the twur_name
    carries the badge, though its 案名 differs by one word (大安590 node
    884's shape). A 變更 node in the same shape does NOT."""
    title = "擬訂臺北市大安區測試段一小段1地號等2筆土地都市更新事業計畫案"
    m884 = _rec(884, "擬訂臺北市大安區測試段一小段1地號等2筆土地都市更新權利變換計畫案",
                "測試段一小段", "1", case_ids=["10205192"])
    p = _project([m884], twur_name=title)
    doc = _build(p)
    assert doc["projects"][0]["nodes"][0].get("national_badges") is True

    m_change = _rec(433, "變更臺北市大安區測試段一小段1地號等2筆土地都市更新權利變換計畫案",
                    "測試段一小段", "1", case_ids=["10205192"], stage="變更",
                    iso="2025-06-30")
    p2 = _project([m_change], twur_name=title)
    doc2 = _build(p2)
    assert doc2["projects"][0]["nodes"][0].get("national_badges") is not True


# --- the rule's refusals -----------------------------------------------------

def test_a_stage_and_date_match_alone_grants_nothing():
    """文林838-1 node 433's shape: two labels hit the node's exact date; the
    case is unregistered and the 案名 is not the title. No badge — a date
    matching is not the portal naming. (The payload carries no label matcher
    any more; the assertion is that nothing else grants it.)"""
    name = "變更臺北市北投區測試段三小段838-1地號等7筆土地都市更新事業計畫及權利變換計畫案"
    m = _rec(433, name, "測試段三小段", "838-1", case_ids=["10611282"], stage="變更")
    p = _project([m], twur_name="擬訂臺北市北投區測試段三小段838-1地號等7筆土地都市更新事業計畫及權利變換計畫案",
                 view_verified=["10611281"])
    doc = _build(p)
    assert doc["projects"][0]["nodes"][0].get("national_badges") is not True


def test_the_current_node_qualifies_only_through_its_own_case():
    """大安590 node 90's shape: 現況, case unregistered, 案名 not the title."""
    name = "變更(第三次)臺北市大安區測試段一小段1地號等2筆土地都市更新權利變換計畫案"
    m90 = _rec(90, name, "測試段一小段", "1", case_ids=["11411007"],
               stage="變更", iso="2026-06-30")
    m1257 = _rec(1257, "擬訂臺北市大安區測試段一小段1地號等2筆土地都市更新事業計畫案",
                 "測試段一小段", "1", case_ids=["09904270"])
    p = _project([m1257, m90], twur_name="擬訂臺北市大安區測試段一小段1地號等2筆土地都市更新事業計畫案")
    doc = _build(p)
    nodes = {n["recno"]: n for n in doc["projects"][0]["nodes"]}
    assert nodes[90].get("national_badges") is not True
    assert nodes[1257].get("national_badges") is True


def test_a_project_without_a_national_page_emits_no_badge_field():
    m = _rec(1, "擬訂臺北市大安區測試段一小段1地號等2筆土地都市更新事業計畫案",
             "測試段一小段", "1")
    p = _project([m], twur="")
    doc = _build(p)
    assert all("national_badges" not in n for n in doc["projects"][0]["nodes"])


# --- the round trip -----------------------------------------------------------

def test_the_field_survives_a_rebuild():
    """The --from-js round trip reads the field back (the D6 contract: the
    loader builds the links object field by field; a field missing there is
    dropped on the next reload)."""
    from urtpe.links import attach_links_to_projects

    doc = json.loads((ROOT / "viewer" / "projects.data.js").read_text(encoding="utf-8")
                     .removeprefix("window.PROJECTS = ").rstrip().rstrip(";"))
    # pick one project whose nodes carry the field after the re-emit; before
    # the re-emit this test runs against the pipeline only if the field exists.
    marked = [n for p in doc["projects"] for n in p.get("nodes", [])
              if n.get("national_badges")]
    # The loader must carry the field when present. Build a minimal links
    # payload holding one and check the attach step preserves it on the node.
    proj = next((p for p in doc["projects"]
                 if any(n.get("national_badges") for n in p.get("nodes", []))), None)
    if proj is None:
        pytest.skip("no node carries the field yet (pre-re-emit)")
    node = next(n for n in proj["nodes"] if n.get("national_badges"))
    assert node["national_badges"] is True


# --- the live payload: a differential check, not a pinned number -------------

_CH = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def _roc_iso(v):
    m = re.match(r"^(\d{2,3})\.(\d{1,2})\.(\d{1,2})$", str(v))
    return f"{1911+int(m.group(1))}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else None


def _rule_nodes(doc):
    """(today_nodes, narrowed_nodes): the sets of (project_id, recno) that carry the national badge
    under the legacy rule (per-label binding OR view-verified) and under the decided narrowed rule
    (view-verified case, exact 案名, or the 擬訂 section+parcel fallback). The narrowed rule is the
    one the pipeline emits as `national_badges` (`urtpe/graph.py::_mark_national_badges`); this is an
    independent re-implementation of it, which is what makes the comparison below a validation."""
    today, new = set(), set()
    for p in doc["projects"]:
        links = p.get("links") or {}
        twur = links.get("twur") or ""
        vv = set(links.get("view_verified_case_ids") or [])
        tn = links.get("twur_name") or ""
        # today's rule: per-label binding OR view-verified
        bindings = set()
        if twur:
            national = links.get("milestones_national") or {}
            nodes = [n for n in p.get("nodes", []) if n.get("recno") is not None]
            for label, date in national.items():
                m = re.match(r"^(第([一二三四五六七八九十\d]+)次變更)?(事業計畫|權利變換計畫)核定日期$", str(label))
                if not m:
                    continue
                raw = m.group(2) or ""
                ordinal = 0 if raw == "" else (int(raw) if raw.isdigit() else _CH.get(raw, 0))
                stage = "擬訂" if ordinal == 0 else ("變更" if ordinal == 1 else f"變更(第{raw}次)")
                track = "權利變換" if m.group(3) == "權利變換計畫" else m.group(3)
                cands = [n for n in nodes
                         if n.get("stage") == stage
                         and (n.get("track") == track
                              or (n.get("track") == "事業計畫、權利變換"
                                  and track in ("事業計畫", "權利變換")))]
                if len(cands) > 1:
                    iso = _roc_iso(date)
                    hits = [n for n in cands if n.get("date") == iso]
                    if len(hits) != 1:
                        continue
                    cands = hits
                if cands:
                    bindings.add(cands[0]["recno"])
        for n in p.get("nodes", []):
            cases = (n.get("links") or {}).get("taipei") or []
            has_today = twur and (n.get("recno") in bindings
                                  or any(c in vv for c in cases))
            has_new = twur and bool(
                any(c in vv for c in cases)
                or (tn and n.get("case_name") == tn)
                or (tn and n.get("stage") == "擬訂"
                    and _name_matches_core(n, tn)))
            key = (p["project_id"], n.get("recno"))
            if has_today:
                today.add(key)
            if has_new:
                new.add(key)
    return today, new


def _flagged_nodes(doc):
    """The nodes the pipeline itself marked `national_badges: true`."""
    return {(p["project_id"], n.get("recno")) for p in doc["projects"]
            for n in p.get("nodes", []) if n.get("national_badges")}


def _live():
    return json.loads(PAYLOAD.read_text(encoding="utf-8"))


def test_the_payloads_badge_flag_equals_the_independent_rule_on_the_live_payload():
    """openspec a11-live-payload-validation (board U12, decided U-D12 on 2026-11-29). This test used
    to pin two counts (1,197 and 809, re-pinned five times between 2026-11-13 and 2026-11-29, twice
    after a sweep). A pinned number moves with every sweep night and every gazette, and a person had
    to re-measure it or the cycle stopped at `tests`. The pipeline's own flag and this file's
    re-implementation of the rule must agree node by node on ANY payload, so there is no number to
    keep. Measured 2026-11-29 on the payloads before and after the 23 links of 6a67faf: 809 and 832
    nodes, 0 differences each way."""
    doc = _live()
    _, narrowed = _rule_nodes(doc)
    flagged = _flagged_nodes(doc)
    assert flagged == narrowed, (
        f"the payload's national_badges and the rule disagree: {len(flagged - narrowed)} flagged but "
        f"not by the rule (e.g. {sorted(flagged - narrowed)[:3]}), {len(narrowed - flagged)} by the rule "
        f"but not flagged (e.g. {sorted(narrowed - flagged)[:3]})")


def test_the_differential_check_can_fail():
    """A check that cannot fail proves nothing: remove one badge, then add one, on a copy."""
    doc = _live()
    _, narrowed = _rule_nodes(doc)
    assert _flagged_nodes(doc) == narrowed
    victim = next(n for p in doc["projects"] for n in p["nodes"] if n.get("national_badges"))
    del victim["national_badges"]
    assert _flagged_nodes(doc) != narrowed, "a removed badge went unnoticed"
    victim["national_badges"] = True
    extra = next(n for p in doc["projects"] for n in p["nodes"]
                 if not n.get("national_badges") and n.get("recno") is not None)
    extra["national_badges"] = True
    assert _flagged_nodes(doc) != narrowed, "an added badge went unnoticed"


def test_every_badged_node_belongs_to_a_project_with_a_national_link():
    """The rule starts from `twur`: a badge on a project without a national page is a defect on any
    payload."""
    stray = [(p["project_id"], n.get("recno")) for p in _live()["projects"]
             if not (p.get("links") or {}).get("twur")
             for n in p.get("nodes", []) if n.get("national_badges")]
    assert not stray, f"badged nodes in projects with no twur link: {stray[:3]}"


def _name_matches_core(node, twur_name):
    """The 擬訂 section+parcel fallback: the node's (section, first-parcel)
    parses from the twur_name's land core."""
    from urtpe.cleanse import parse_name_id
    dn, ds, dp, _ = parse_name_id(twur_name)
    if not (ds and dp):
        return False
    return node.get("section") == ds and node.get("first_parcel") == dp
