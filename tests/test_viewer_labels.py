# -*- coding: utf-8 -*-
"""Structural regression tests for viewer/app.js field-label tables.

Pins the official label inventory captured in docs/portals/facts_2_portals.md §12.1
(r_progress_detail.aspx DOM, 2026-08-25) so every key observed in emitted
implementation/rewards payloads renders with its portal label instead of a raw
English key, plus the construction-phase graph annotation constants
(chain slots / national provenance / implementation callout).
"""
import re
import shutil
from pathlib import Path

import pytest

APP_JS = Path(__file__).resolve().parents[1] / "viewer" / "app.js"

# Official labels transcribed verbatim from facts §12.1.
REWARD_INVENTORY = {
    "F1": "△F1(㎡)",
    "F2": "△F2(㎡)",
    "F4": "△F4(㎡)",
    "F6": "△F6(㎡)",
    "F4_1": "△F4-1(㎡)",
    "F4_2": "△F4-2(㎡)",
    "F4_3": "△F4-3(㎡)",
    "F5_1": "△F5-1(㎡)",
    "F5_2": "△F5-2(㎡)",
    "F5_4": "△F5-4(㎡)",
    "F5_5": "△F5-5(㎡)",
    "F5_6": "△F5-6(㎡)",
    "Park_Area": "停車獎勵(㎡)",
    "Park_Cars": "停車獎勵部數",
    "TIME_REWARD": "時程獎勵",
    "SCALE_REWARD": "規模獎勵",
    "GREENBUILD_DESIGN": "綠建築標章之建築設計",
    "SEISMIC_DESIGN": "耐震設計",
    "WISDOMBUILD_DESIGN": "智慧建築標章之建築設計",
    "ACCESSIBLE_DESIGN": "無障礙環境設計",
    "NEWTECH": "新技術之應用",
    "IMENVIRON": "改善都市環境",
    "BUILDPLANDES1": "建築規劃設計(一)",
    "BUILDPLANDES2": "建築規劃設計(二)",
    "BUILDPLANDES3": "建築規劃設計(三)",
    "BUILDPLANDES4": "建築規劃設計(四)",
    "BUILDSAFE_CONDITION": "建築物結構安全條件",
    "CHARITY_BUILD": "公益設施",
    "CULTURAL_MAINTAIN": "文資保存及維護",
    "DEVELOP_PUBFACILITY": "協助開闢公共設施用地",
    "AGREEMENT_CONSTRUCTION": "全體同意採協議合建實施",
    "PROREGENERAT1": "促進都市更新(一)",
    "PROREGENERAT2": "促進都市更新(二)",
    "VOLUME_HIGHER_REWARD": "高於法定容積部份核計之獎勵",
    "ILLEGAL_FLOORAREA_REWARD": "處理違建戶之樓地板面積獎勵",
    "name_reward_no": "獎勵上限規定",
}

# Semantic labels retained in place of △F/accounting notation.
SEMANTIC_EXCEPTIONS = {
    "F": "允建容積",
    "F0": "基準容積",
    "F3": "都市更新獎勵",
    "F5": "其他容積獎勵",
    "F5_3": "人行步道面積",
}

IMPL_DATE_FIELDS = {
    "Eng_Start_Date": "開工日期",
    "Ulic_Date": "使照核發日期",
    "Report_Date": "成果報備日期",
}

# Implementation statistics keys found unlabeled by the §3.1 corpus sweep;
# labels from the same r_progress_detail.aspx DOM (STATELAND2_OWNER is an
# upstream all-caps variant of StateLand2_Owner — same official label).
IMPL_STAT_FIELDS = {
    "Bui_Owners_Legal": "合法建物所有權人數",
    "Land_Owners_Pub": "公有土地所有權人數",
    "pc_afterUpdTotalValue": "總銷售金額",
    "Welfare_Area": "公益設施面積",
    "Road_Cost": "捐贈道路成本",
    "STATELAND2_OWNER": "國有土地管理機關2所有人",
}


def _js() -> str:
    return APP_JS.read_text(encoding="utf-8")


def _extract_object(js: str, name: str) -> dict[str, str]:
    m = re.search(rf"const {name}\s*=\s*\{{(.*?)\}}\s*;", js, re.S)
    assert m, f"const {name} = {{...}} not found in viewer/app.js"
    pairs = re.findall(r"(?:\"([^\"]+)\"|([A-Za-z0-9_]+))\s*:\s*\"([^\"]*)\"", m.group(1))
    return {(q or bare): v for q, bare, v in pairs}


def _extract_array(js: str, name: str) -> list[str]:
    m = re.search(rf"const {name}\s*=\s*\[(.*?)\]\s*;", js, re.S)
    assert m, f"const {name} = [...] not found in viewer/app.js"
    return re.findall(r"\"([^\"]+)\"", m.group(1))


def test_reward_labels_cover_official_inventory():
    labels = _extract_object(_js(), "REWARD_LABELS")
    missing = [k for k in REWARD_INVENTORY if not labels.get(k)]
    assert not missing, f"REWARD_LABELS missing official inventory keys: {missing}"
    wrong = {
        k: (labels.get(k), want)
        for k, want in REWARD_INVENTORY.items()
        if labels.get(k) != want
    }
    assert not wrong, f"REWARD_LABELS diverge from §12.1 official labels: {wrong}"


def test_reward_semantic_exceptions_preserved():
    labels = _extract_object(_js(), "REWARD_LABELS")
    for key, want in SEMANTIC_EXCEPTIONS.items():
        got = labels.get(key)
        assert got == want, (
            f"{key} should keep its semantic label {want!r}, got {got!r}"
        )
        assert not str(got).startswith("△"), f"{key} must not use △ notation"


def test_impl_labels_carry_construction_dates():
    labels = _extract_object(_js(), "IMPL_LABELS")
    for key, want in {**IMPL_DATE_FIELDS, **IMPL_STAT_FIELDS}.items():
        got = labels.get(key)
        assert got == want, f"IMPL_LABELS[{key}] should be {want!r}, got {got!r}"


def test_construction_chain_slots_exact():
    slots = _extract_array(_js(), "CONSTRUCTION_CHAIN_SLOTS")
    assert slots == ["建照核發日期", "開工日期", "使照核發日期"], (
        f"construction chain must have exactly the three phase slots, got {slots}"
    )


def test_national_provenance_labels():
    mapped = _extract_object(_js(), "NATIONAL_MAPPED_LABELS")
    assert "使用核發日期" in mapped.values(), (
        f"NATIONAL_MAPPED_LABELS must map the 使照 slot to national 使用核發日期, got {mapped}"
    )
    slots = _extract_array(_js(), "CONSTRUCTION_CHAIN_SLOTS")
    unknown = [k for k in mapped if k not in slots]
    assert not unknown, f"NATIONAL_MAPPED_LABELS keys outside chain slots: {unknown}"


def test_implementation_callout_fields_exact():
    fields = _extract_object(_js(), "IMPLEMENTATION_CALLOUT_FIELDS")
    assert fields == {
        "Exe_Way": "實施方式",
        "Base_Area": "基地面積",
        "Old_Doors": "原戶數",
    }, f"callout must show exactly 實施方式/基地面積/原戶數, got {fields}"


def test_annotation_leader_and_tail_present():
    js = _js()
    css = (APP_JS.parent / "app.css").read_text(encoding="utf-8")
    # timeline-event redesign: per-event attribution edges + per-record callout leaders
    assert "event-edge" in js, "app.js must draw source-colored attribution edges"
    assert "event-link" in js, "app.js must draw the 開工→使照 connector"
    assert "callout-leader" in js, "app.js must draw per-record callout leaders"
    assert "callout-diff" in js, "app.js must red-highlight changed callout values"
    assert ".event-edge" in css and ".callout-diff" in css, (
        "app.css must style .event-edge/.callout-diff"
    )
    # replaced by the gutter placement (spec §1)
    assert "callout-tail" not in js, "callout-tail polygon replaced by callout-leader"
    # replaced by the gutter placement (spec §1)
    assert "canvas-extension fallback" not in js, "dodging fallback replaced by gutter sweep"
    # superseded by the timeline redesign
    assert "chain-leader" not in js, "lane leader must be gone"
    # 相關連結 survives only as a debug toggle, hidden by default
    assert 'id="links-section" hidden' in js, (
        "link section must default to hidden"
    )
    assert "links-toggle" in js, "a toggle must control the link section"
    assert "buildRelatedLinkLabels" in js, "debug section keeps its 案名 builder"
    # fallback precedence: candidate_names (harvested) and orphan_nodes real names
    # must be consulted BEFORE the synthetic case_milestones label (里程碑 N 筆)
    i_ghost = js.index("links.orphan_nodes || []")
    i_miles = js.index("links.case_milestones && links.case_milestones[cid]")
    i_cand = js.index("links.candidate_names && links.candidate_names[cid]")
    assert i_ghost < i_miles, (
        "orphan_nodes real case names must take precedence over the "
        "case_milestones fallback label in buildRelatedLinkLabels"
    )
    assert i_cand < i_miles, (
        "candidate_names must take precedence over the case_milestones "
        "fallback label in buildRelatedLinkLabels"
    )
    # 7.2.3: schedule badge in 相關連結; the family "never-approved" note and
    # the 未核定 chip are retired (D4c, viewer-deadend-and-filters).
    assert "case_schedules" in js, "相關連結 must read links.case_schedules"
    assert "link-schedule" in js, "schedule badge must render in 相關連結"
    assert "no-twur-reason" not in js, "the never-approved note must be removed"
    assert "virtual" in js and "schedule:" in js, "virtual nodes must carry the schedule into the graph"
    assert "neverApproved" not in js and "never-badge" not in js, (
        "the never-approved classification must be removed (D4c)")
    # D12 (add-virtual-node-ordering-and-chain): effective-case_id comparator
    # precedes the 區段 tie-break; chain edges only for virtual-involved pairs
    i_key = js.index("effectiveCaseKey(a)")
    i_sec = js.index("localeCompare(_secTokenOf(b)")
    assert i_key < i_sec, "case_id ordering must precede the 區段 tie-break"
    assert "virtualChainPairs(clusters).forEach" in js, "chain edges render from the pure helper"
    assert 'class="edge virtual"' in js, "virtual chain edges use the dashed virtual style"
    # 7.2.8: 已核准 is the default focus — its schedule badge is skipped
    assert 's === "已核准"' in js, "schedule badge must skip the default 已核准 state"
    # mockup-only annotation aids stay unrendered
    assert "phase-header" not in js, "grey grid/phase headers are mockup aids only"


def test_graph_links_live_on_nodes():
    js = _js()
    # event labels hyperlink to their portal (Taipei case / twur view)
    assert "r_progress_detail.aspx?case_id=" in js, (
        "event/approval labels must link to Taipei case pages"
    )
    # 北/國 badges wrapped as anchors (search the whole file: the badge
    # function's comment grew, so a fixed 600-char window no longer reaches
    # the anchors)
    assert re.search(r"<a[^>]+class=\"badge-link\"", js) or "<a " in js.split("getNodeMilestoneBadges")[1], (
        "node badges must be hyperlinks"
    )


def test_chain_builder_carries_case_provenance():
    m = re.search(r"function buildConstructionChain\s*\([^)]*\)\s*\{[\s\S]*?\n\}", _js())
    assert m, "buildConstructionChain not found in viewer/app.js"
    body = m.group(0)
    assert "case_id" in body, (
        "builder must read implementation.case_id for carrying-case provenance"
    )
    # exact-match guard: label only when slot value equals the payload date
    assert re.search(r"(===|==)\s*(impl|p\.implementation)", body) or "===" in body, (
        "builder must exact-match the payload date before labeling provenance"
    )
    # owner record: carrying case anchors to a recno via nodes[].links.taipei
    assert "編號" in body and ".taipei" in body, (
        "provenance must name the owning record's 編號 when anchored"
    )


def test_national_dates_converted_to_western():
    body = re.search(
        r"function buildConstructionChain\s*\([^)]*\)\s*\{[\s\S]*?\n\}", _js()
    ).group(0)
    assert "1911" in body, (
        "national 民國 dates (e.g. 110.10.25) must convert to western for display and sorting"
    )


def test_shizhao_national_flag_requires_city_date_absent():
    """D4a (inspection-batchD): the national source flag fires only when the
    city slot is empty. 使照 with both a city date (milestones_taipei) and a
    national corroboration (使用核發日期) is a TAIPEI event — one city group,
    solid chain from 開工, no 現況 → 使照 edge — that keeps the 國 badge as
    corroboration. Measured: 287 such events drew a wrong 現況 edge today."""
    import subprocess, json
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    jsn = _js().replace("\r\n", "\n")
    m_slots = re.search(r"const CONSTRUCTION_CHAIN_SLOTS = \[[^\n]*\];", jsn)
    assert m_slots, "CONSTRUCTION_CHAIN_SLOTS not found"
    m = re.search(r"function buildConstructionChain[\s\S]*?\n\}\n", jsn)
    assert m, "buildConstructionChain not found"
    m_mapped = re.search(r"const NATIONAL_MAPPED_LABELS = \{[^}]*\};", jsn)
    assert m_mapped, "NATIONAL_MAPPED_LABELS not found"
    prog = (m_slots.group(0) + "\n" + m_mapped.group(0) + "\n" + m.group(0) + """
const p = {
  nodes: [{recno: 1, date: "2010-01-01", links: {taipei: ["10000001"]}}],
  implementation: {case_id: "10000001", Ulic_Date: "2019/09/10"},
  links: {
    milestones_taipei: {"使照核發日期": "2019/09/10"},
    milestones_national: {"使用核發日期": "108.09.10"},
  },
};
const ev = buildConstructionChain(p);
const s = ev.find(e => e.label === "使照核發日期");
if (!s || s.national !== false) throw new Error("city-dated 使照 must not be national");
if (!s.natCorroborated) throw new Error("city-dated 使照 must keep the 國 corroboration flag");
const p2 = {nodes: p.nodes, links: {milestones_taipei: {}, milestones_national: {"使用核發日期": "108.09.10"}}};
const s2 = buildConstructionChain(p2).find(e => e.label === "使照核發日期");
if (!s2 || s2.national !== true || s2.natCorroborated !== true) throw new Error("national-only 使照 must be national and corroborated");
""")
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    print(r.stdout)


def test_construction_chain_prefers_source_map_provenance():
    """D4a rule 1: milestones_source is the per-date provenance (data2 for
    建照, data3 for 開工/使照). The implementation payload is the statistics
    pick, not a date source — checked only when the source map does not name
    the slot. 潭美579's 開工 matched the statistics payload of a different
    case and split the chain."""
    import subprocess, json
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    jsn = _js().replace("\r\n", "\n")
    m_slots = re.search(r"const CONSTRUCTION_CHAIN_SLOTS = \[[^\n]*\];", jsn)
    assert m_slots, "CONSTRUCTION_CHAIN_SLOTS not found"
    m = re.search(r"function buildConstructionChain[\s\S]*?\n\}\n", jsn)
    prog = (m_slots.group(0) + "\nconst NATIONAL_MAPPED_LABELS = {};\n" + m.group(0) + """
const p = {
  nodes: [{recno: 1, date: "2013-07-11", links: {taipei: ["09809151"]}},
          {recno: 2, date: "2016-05-24", links: {taipei: ["10209171"]}}],
  implementation: {case_id: "10209171", Eng_Start_Date: "2017/03/13"},
  links: {
    milestones_taipei: {"建照核發日期": "2016/12/26", "開工日期": "2017/03/13", "使照核發日期": "2020/06/12"},
    milestones_national: {},
    milestones_source: {"建照核發日期": "09809151", "開工日期": "09809151", "使照核發日期": "09809151"},
  },
};
const ev = buildConstructionChain(p);
console.log(JSON.stringify(ev.map(e => [e.label, e.case, e.anchored, e.ownerRecno])));
const kai = ev.find(e => e.label === "開工日期");
if (!kai || kai.case !== "09809151") throw new Error("source map must win the 開工 provenance over the statistics payload");
const shi = ev.find(e => e.label === "使照核發日期");
if (!shi || shi.case !== "09809151") throw new Error("使照 must stay in the 09809151 group");
""")
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    print(r.stdout)


def test_source_group_edges_and_hyperlink_rule():
    js = _js()
    body = re.search(
        r"function buildConstructionChain\s*\([^)]*\)\s*\{[\s\S]*?\n\}", js
    ).group(0)
    assert "milestones_source" in body, (
        "builder must resolve stage slots (建照) via the milestones_source map"
    )
    assert "anchored" in body, (
        "builder must mark whether each slot's carrying case anchors to a record"
    )
    assert "event-link" in js and "dashed" in js, (
        "group transitions must render dashed connectors"
    )
    assert "event-edge" in js, "group source attachment must use event-edge"
    assert re.search(r"e\.anchored", js), (
        "event hyperlinks must be dropped when the carrying case anchors"
    )


def test_badge_tooltips_carry_ids():
    m = re.search(r"function getNodeMilestoneBadges\s*\([^)]*\)\s*\{[\s\S]*?\n\}\nfunction nationalBadge[\s\S]*?\n\}", _js().replace("\r\n", "\n"))
    assert m, "getNodeMilestoneBadges and nationalBadge not found"
    body = m.group(0)
    assert "案" in body, "北 tooltip must name the case (案<case_id>)"
    assert "view/" in body, "國 tooltip must name the view id"


def test_callout_zone_row_and_selection():
    """The callout keeps the 使用分區 row, the zone abbreviator, the
    first-carrier selection and the leader. The 160 px gutter cap is retired
    (joined-node-section-callouts E9): a callout row never wraps — the gutter
    grows to the widest box."""
    js = _js()
    m = re.search(r"function buildImplCallout\s*\([^)]*\)\s*\{[\s\S]*?\n\}", js)
    assert m, "buildImplCallout not found"
    assert "Landkind" in m.group(0), "callout must include the 使用分區 row"
    assert "abbreviateZone" in js, "zone abbreviator must exist"
    assert "firstCarrier" in js, "callout selection must keep the first carrier"
    assert "callout-leader" in js, "callout must render a leader to its node"
    assert "CALLOUT_GUTTER_CAP" not in js, "the 160 px gutter cap is retired"
    assert "white-space: nowrap" in (APP_JS.parent / "app.css").read_text(encoding="utf-8"), (
        "the callout row must not wrap (CSS nowrap)")


def test_callout_sections_render_per_case():
    """E7: a joined node's callout renders one section group per case, headed
    with the area suffix; the sizing counts the headers and the widest
    section; the diff comparison keys by section."""
    js = _js()
    assert "impl-callout-section" in js, "the section header is missing"
    assert "section: nodeAreaLabel(" in js, "the box header is not the label of the case's badge"
    assert "implementation_by_case" in js, "the per-case snapshots are not read"
    assert "prevSection" in js, "the diff comparison is not keyed by section"

def test_list_stage_badge():
    """one-stage-for-each-unit (board step 35, O-D28): the badge reads the pipeline's
    links.stage, the same field the dashboard reads — not the latest-date derivation."""
    js = _js()
    assert "constructionStage" not in js, "the date-word chip derivation is retired"
    m = re.search(r"const stageChip = p => \{[\s\S]*?\n    \};", js)
    assert m, "stageChip not found in viewer/app.js"
    body = m.group(0)
    assert "links || {}).stage" in body, "the chip must read links.stage"
    for word in ("已完工", "施工中", "已領建照未開工"):
        assert word in js, f"the chip must be able to show {word}"
    assert "stage-badge" in js, "list items must render the stage-badge chip"
    # colours follow the old slots: 已領建照未開工 orange, 施工中 red, 已完工 green
    for color in ("#f59e0b", "#dc2626", "#16a34a"):
        assert color in js, f"badge colour {color} missing"


def test_stage_filter_dimension():
    js = _js()
    m = re.search(r"const DIMS = \[[\s\S]*?\];", js)
    assert m, "DIMS not found in viewer/app.js"
    assert 'key: "stage"' in m.group(0), "DIMS must include the stage dimension"
    assert 'label: "計畫與執行"' in m.group(0), "stage dimension labelled 計畫與執行 (D4d)"
    for opt in ("已完工", "施工中", "已領建照未開工"):
        assert f'"{opt}"' in m.group(0), f"stage option {opt} missing"
    i = js.find("function matches(p)")
    assert i >= 0, "matches() not found"
    seg = js[i:js.find("\n  }", i) + 3]
    assert "sel.stage" in seg, "matches() must apply the stage dimension"
    assert "execStateOf(p)" in seg, (
        "stage filter must derive via execStateOf — the exclusive 計畫與執行 state (D4d)"
    )


def test_app_js_parses():
    import shutil
    import subprocess

    node = shutil.which("node")
    if not node:
        import pytest
        pytest.skip("node not available")
    r = subprocess.run([node, "--check", str(APP_JS)], capture_output=True, text=True)
    assert r.returncode == 0, f"viewer/app.js has a syntax error: {r.stderr[:400]}"
class TestConstructionEdgeSemantics:
    """Final edge model (design D3 third amendment, 2026-08-27):
    R1 slanted solid pink/green source edge from record OR ghost anchor to the
       group's earliest event (national-fallback groups attach to 現況);
    R2 vertical solid connector between adjacent same-source events;
    R3 vertical dashed connector between different-source events (incoming color);
    single-render: ghost columns hold anchor nodes only — execution dates never
    duplicate; compact ROW pitch (32px); dotted chain styling retired."""

    def _js(self):
        return APP_JS.read_text(encoding="utf-8")

    def test_rule1_source_edge_slants_from_record_to_first_event(self):
        js = self._js()
        assert 'line class="event-edge ${colorCls}"' in js
        assert 'line class="event-edge national"' in js
        assert "pos[e.ownerRecno]" in js
        assert "nodes.find(n => n.is_current)" in js

    def test_rule1b_orphan_ghost_acts_as_source(self):
        js = self._js()
        assert "orphanSources" in js, (
            "ghost anchors must be wired as slanted solid sources for their events")
        assert "orphanSources[e.case]" in js

    def test_rule2_same_source_connects_solid(self):
        js = self._js()
        assert re.search(
            r"else \{\s*s \+= `<line class=\"event-link \$\{colorCls\}\" x1", js), (
            "same-source neighbors must fall through to a solid event-link")

    def test_rule3_cross_source_transition_dashed(self):
        js = self._js()
        assert 'class="event-link ${colorCls} dashed"' in js

    def test_dashed_has_css_rule(self):
        css = (APP_JS.parent / "app.css").read_text(encoding="utf-8")
        assert ".event-link.dashed" in css, (
            "cross-source dashed transitions need an actual dash pattern")

    def test_dotted_chain_styling_retired(self):
        js = self._js()
        assert "event-link ${colorCls} dotted" not in js
        css = (APP_JS.parent / "app.css").read_text(encoding="utf-8")
        assert ".event-link.dotted" not in css

    def test_execution_dates_render_once_no_ghost_events(self):
        js = self._js()
        assert "orphan-event" not in js, (
            "ghost columns hold anchor nodes only; events must not duplicate")
        assert "ghostChains" not in js

    def test_content_addressed_pitch(self):
        js = self._js()
        assert "NODE_ROW = 64" in js and "EVENT_ROW = 32" in js
        # §3: an event after an approval starts ½ row (NODE_ROW/2) under it
        assert "NODE_ROW / 2" in js, (
            "execution events must start ½ node row under the approval above them (§3)")
        assert "EVENT_ROW" in js, "event-to-event pitch must use EVENT_ROW"
        assert "* 64" not in js, "row math must use NODE_ROW/EVENT_ROW, not literal 64"

    def test_undated_only_cluster_rows_interleave_by_their_own_event_key(self):
        """The interleave key must be the same key the allMembers sort used.

        The timeline loop read mDate = m.date || cluster.effDate. effDate is a
        SORT SENTINEL, not a row key: an undated orphan in a dated cluster read
        the cluster's real date (北投區-桃源段四小段-424-8: the orphan sat in the
        變更 cluster, read 2026-09-29, so 建照 2021/10/28 and 開工 2022/07/27
        interleaved ABOVE recno 615's 2021-01-12 approval); an undated-only
        cluster read "9999-12-31" and every event landed above it. Corpus
        2026-11-10: 8 projects, 22 inverted pairs. The row order says one
        thing and the event positions another; one key for both — the
        member's own event key.
        """
        js = self._js()
        # the old effDate read must be gone from the interleave
        assert not re.search(
            r"m\.date \|\| \(clusterOfRecno\[m\.recno\]", js), (
            "the interleave must not read the cluster's effDate — it is a sort "
            "sentinel, and an undated orphan then reads its CLUSTER's date, so "
            "execution events interleave above approvals they post-date")
        # Since 2026-12-25 the key is one function, rowDate, so the two cannot
        # drift apart again: the sort and the interleave must both call it.
        assert "const mDate = rowDate(m);" in js, (
            "the interleave must use the key of the allMembers sort")
        assert "const da = rowDate(a), db = rowDate(b);" in js, (
            "the allMembers sort must use the key of the interleave")
        key = re.search(r"const rowDate = m => [^\n]*;", js)
        assert key, "the row key not found"
        assert re.search(r"m\.date \|\| ownEventDate\(m, p\)", key.group(0)), (
            "the key must fall back to the member's own event key")
        assert "effDate" not in key.group(0), "the cluster's sort sentinel is no row key"

    def test_orphan_shift_and_edge_target_are_row_based(self):
        # §4: "between 2 consecutive recnos" and "nearest recno" mean RENDERED
        # ROWS in the timeline, not dates. An undated orphan (11012301:
        # applies 2021-12-29, withdraws, renders between 734@2019 and
        # 393@2022 by case_id interleave) has no date of its own, so a
        # date-based test can never fire for it (corpus: 30 undated vs 7 dated).
        js = self._js()
        assert "nearestRecnoRowAbove" in js and "nearestRecnoRowUnder" in js, (
            "orphan edge target must come from timeline rows, not date scan")
        assert "allRecnosByDate" not in js and "recnosByTrack" not in js, (
            "date-based placement helpers must be gone")
        # branch-off point: the recno row directly above the orphan's row wins;
        # the under-fallback is gated on a non-dead-end schedule (D4b — a
        # dead-end orphan above every recno row renders no dotted edge).
        assert re.search(r"const to = nearestRecnoRowAbove\(i\)[\s\S]{0,400}?nearestRecnoRowUnder\(i\)", js), (
            "dotted edge must target the recno row directly above the orphan's row, "
            "falling to the row under only when none sits above (11012301 -> 734)")
        assert re.search(r"nearestRecnoRowUnder\(i\)\s*:\s*null", js), (
            "the under-fallback must be gated on the orphan not being a dead end (D4b)")

    def test_four_column_grid_mapping(self):
        js = self._js()
        assert '"事業概要", "事業計畫", "都市更新計畫"' in js
        assert '"事業計畫、權利變換", "都市計畫、權利變換"' in js

    def test_virtual_nodes_present(self):
        js = self._js()
        assert "virtualNodes" in js
        assert "node virtual" in js or 'virtualCls' in js
        css = (APP_JS.parent / "app.css").read_text(encoding="utf-8")
        assert ".node.virtual circle" in css

    def test_graph_viewport_zoom_pan(self):
        js = self._js()
        assert "graph-viewport" in js and "attachGraphViewport" in js
        assert "pointerdown" in js and "ctrlKey" in js
        css = (APP_JS.parent / "app.css").read_text(encoding="utf-8")
        assert ".graph-viewport" in css

    def test_rwd_list_cap(self):
        css = (APP_JS.parent / "app.css").read_text(encoding="utf-8")
        assert "max-width: 767px" in css and "max-height: 32vh" in css

    def test_callout_gutter_present(self):
        js = self._js()
        assert "callout-leader" in js, "callout leaders replace dodging fallback"
        assert re.search(r"y: q\.y - 30", js), "node boxes must cover the badge strip"


def test_list_shows_orphan_count_after_records():
    js = APP_JS.read_text(encoding="utf-8")
    assert re.search(r"\(\+\$\{orphanCount\}\)", js), (
        "left list must append (+N) after the record count when orphan nodes exist")
    assert "orphan_nodes" in js


def test_section_token_extraction_wiring():
    js = APP_JS.read_text(encoding="utf-8")
    assert "function areaTokenFromName" in js
    assert "areaTokenFromName(n.case_name)" in js
    assert "（西區）" not in js  # label is built from the token, not hard-coded


def test_stage_key_cluster_order_kept_bands_removed():
    # clustering still orders rows & tags undated; stage-band rendering removed (spec §2.5)
    js = APP_JS.read_text(encoding="utf-8")
    assert "stageClusters" in js
    assert "clusterDate" in js
    assert "未核定" in js
    assert "stage-band" not in js, "stage bands removed from rendering per spec §2.5"
    css = (APP_JS.parent / "app.css").read_text(encoding="utf-8")
    assert ".stage-band" not in css


def test_is_current_branch_removed_from_國_badge():
    # §2: the 現況 rule no longer grants 國 alone.
    js = APP_JS.read_text(encoding="utf-8")
    assert "node.is_current" not in js, "國 badge must not be granted by is_current alone"


def test_related_link_labels_use_the_city_name():
    """C7/S9: an anchored case is labelled by its own city name; the 國 anchor
    label is the national page's own name (twur_name, C10)."""
    import subprocess, json
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    js = APP_JS.read_text(encoding="utf-8").replace("\r\n", "\n")
    if "twur_name" not in js:
        pytest.fail("twur_name not implemented yet (S9 test-first)")
    m = re.search(r"(function buildRelatedLinkLabels[\s\S]*?\n\}\n)", js)
    assert m, "buildRelatedLinkLabels must exist in app.js"
    prog = (m.group(1) + "\n"
        + """
const p = {
  nodes: [
    {recno: 1376, is_current: false, case_name: "擬訂臺北市中山區吉林段四小段705地號等47筆土地都市更新事業計畫案",
     links: {taipei: ["09307102"]}},
    {recno: 1311, is_current: true, case_name: "變更臺北市中山區吉林段四小段705地號等47筆土地都市更新權利變換計畫(含釐正圖冊)案",
     links: {taipei: ["09307100", "09307101"]}}
  ],
  links: {
    twur: "https://twur.nlma.gov.tw/zh/urban/rebuild/view/57",
    twur_name: "擬訂臺北市中山區吉林段四小段705地號等47筆土地都市更新事業計畫案",
    candidate_names: {
      "09307100": "擬訂臺北市中山區吉林段四小段705地號等47筆土地都市更新事業概要案",
      "09307101": "變更臺北市中山區吉林段四小段705地號等47筆土地都市更新事業計畫及擬訂權利變換計畫案"
    }
  }
};
const r = buildRelatedLinkLabels(p);
console.log(JSON.stringify({byCase: r.byCase, anchorName: r.anchorName}));
""")
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["byCase"]["09307100"] == "擬訂臺北市中山區吉林段四小段705地號等47筆土地都市更新事業概要案", out["byCase"]
    assert out["byCase"]["09307101"] == "變更臺北市中山區吉林段四小段705地號等47筆土地都市更新事業計畫及擬訂權利變換計畫案", out["byCase"]
    assert out["anchorName"] == "擬訂臺北市中山區吉林段四小段705地號等47筆土地都市更新事業計畫案", out["anchorName"]


def test_fmt_date_rejects_an_out_of_range_roc_year():
    """S15 D5: 橋北574-1's 291.08.02 rendered 2202 — an ROC year above the
    current 民國 year is a source typo; it renders verbatim. A normal ROC
    year still converts."""
    import subprocess, json
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    js = APP_JS.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.search(r"(function currentRocYear\(\) \{[\s\S]*?\n\}\n)(function fmtDate\(text\) \{[\s\S]*?\n\}\n)", js)
    assert m, "fmtDate + currentRocYear must exist in app.js"
    prog = (m.group(1) + "\n" + m.group(2) + "\n"
        + """
console.log(JSON.stringify([
  fmtDate("291.08.02"),          // out-of-range ROC year: verbatim
  fmtDate("111.08.02"),          // a normal ROC year converts
  fmtDate("115.09.24"),          // the current 民國 year converts
  fmtDate("2022/08/02"),         // slash-western converts
]));
""")
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True,
                       encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out[0] == "291.08.02", f"out-of-range renders verbatim: {out[0]}"
    assert out[1] == "2022-08-02", f"a normal ROC year converts: {out[1]}"
    assert out[2] == "2026-09-24", f"the current year converts: {out[2]}"
    assert out[3] == "2022-08-02", f"slash-western converts: {out[3]}"


def test_the_permit_witness_reaches_the_event_label():
    """S15: the 使照 event's label names the building authority's permit when
    the project carries links.permit."""
    import subprocess, json
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    js = APP_JS.read_text(encoding="utf-8").replace("\r\n", "\n")
    if "執照${permit.permit_no" not in js and "執照" not in js:
        pytest.fail("the permit witness not implemented yet (S15 test-first)")
    # structural: the render path reads links.permit beside the 使照 slot
    assert "}).permit || null" in js, "the render path must read links.permit"
    i = js.index("}).permit || null")
    span = js[max(0, i - 600):i + 600]
    assert "使照核發日期" in span, "the witness rides the 使照 slot"
    assert "permit_no" in span and "permit.date" in span, "the label carries the permit number and date"


def test_chain_edges_never_start_at_a_dead_end():
    """D4b (inspection-batchD): no dashed chain edge starts at a virtual node
    whose schedule is 已失效/自行撤回/已駁回. The shipped scenario's example
    (吉林1021 09902261 已失效 → 10201171) is one of the 36 removed."""
    import subprocess, json
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    jsn = _js().replace("\r\n", "\n")
    m = re.search(r"function virtualChainPairs[\s\S]*?\n\}\n", jsn)
    assert m, "virtualChainPairs not found"
    m_dead = re.search(r"const isDeadEnd = [^\n]*\n", jsn)
    assert m_dead, "isDeadEnd not found"
    prog = (m_dead.group(0) + m.group(0) + """
const mk = (case_id, schedule) => ({recno: "v" + case_id, virtual: true, case_id, stage: "擬訂", track: "事業概要", schedule});
const clusters = [{stage: "擬訂", members: [
  mk("09902261", "已失效"), mk("10201171", "已駁回"),   // dead → dead: no edge
  mk("10302261", ""), mk("10401171", "已核准"),          // live → live: edge
  mk("10502261", "自行撤回"), mk("10601171", "施工中"),  // dead start: no edge
]}];
// 10401171 → 10502261 also chains (the live member is not a dead end);
// only edges STARTING at a dead end are removed.
const pairs = virtualChainPairs(clusters).map(p => [p[0].case_id, p[1].case_id]);
console.log(JSON.stringify(pairs));
const want = [["10302261","10401171"],["10401171","10502261"]];
if (JSON.stringify(pairs) !== JSON.stringify(want)) throw new Error("chain pairs wrong: " + JSON.stringify(pairs));
""")
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr


def test_dotted_edge_under_fallback_skips_dead_end_orphans():
    """D4b: a dead-end orphan above every recno row renders no dotted edge;
    a live orphan in the same shape keeps it; the row-above branch (edges INTO
    a dead end, 78 kept) is untouched."""
    import subprocess, json
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    jsn = _js().replace("\r\n", "\n")
    m = re.search(r"const isDeadEnd = [\s\S]*?;\n", jsn)
    assert m, "isDeadEnd helper not found"
    prog = (m.group(0) + """
for (const [cid, sched, expect] of [["09609061", "已失效", true], ["10209172", "施工中", false]])
  if (isDeadEnd(sched) !== expect) throw new Error("isDeadEnd wrong for " + cid);
console.log("ok");
""")
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr


def test_is_dead_end_covers_wu_the_missing_state():
    """E12 (inspection-batchE, user decision 2026-11-12): 無 joins the dead
    set. 無 is a *missing* state, not a terminal one — the pipeline's
    TERMINAL/_DEAD sets stay as they are; the viewer's chain-edge refusal
    gains it so the 11 無 orphans render undotted like the 240 dead ones."""
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    jsn = _js().replace("\r\n", "\n")
    m = re.search(r"const isDeadEnd = [\s\S]*?;\n", jsn)
    assert m, "isDeadEnd helper not found"
    prog = (m.group(0) + """
for (const [sched, expect] of [["無", true], ["已失效", true], ["自行撤回", true],
                                ["已駁回", true], ["已撤銷", true],
                                ["施工中", false], ["已核准", false], ["", false]]) {
  if (isDeadEnd(sched) !== expect) throw new Error("isDeadEnd wrong for " + sched);
}
console.log("ok");
""")
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr


def test_the_link_badge_suppresses_construction_and_completion_states():
    """E11 (inspection-batchE, user decision 2026-11-12): the 相關連結 badge
    names a case's APPROVAL state — 施工中 (463) and 已完工 (5) do not render
    there; the dead/in-review states do (they are what the list exists to
    name). The suppression lives at the 相關連結 call site, not in
    scheduleBadgeText — the graph's event rows and chips keep the full
    vocabulary."""
    js = _js()
    m = re.search(r"LINK_BADGE_SUPPRESSED = new Set\(\[([^\]]*)\]\)", js)
    assert m, "the 相關連結 suppression set is not found"
    assert "施工中" in m.group(1) and "已完工" in m.group(1), (
        "the suppression set does not name 施工中 and 已完工: %s" % m.group(1))
    # the call site applies it (succ || suppressed → no badge)
    m2 = re.search(r"schedBadge = \(succ \|\| LINK_BADGE_SUPPRESSED\.has\(sched\)\)", js)
    assert m2, "the 相關連結 badge does not read the suppression set"
    # scheduleBadgeText itself is untouched — the graph keeps the vocabulary
    assert 's === "已核准" || s === "已核定"' in js, (
        "scheduleBadgeText changed; the graph's event rows lose their badges")


def test_list_chips_replaced_by_dead_end_badge():
    """D4c: the family chips (審查中/撤回/未核定) are gone; the dead-end badge
    reads the is_current node's own case schedule and renders after the
    construction badge."""
    js = _js()
    assert "status-chip" not in js, "grey 審查中/撤回 chips must be removed"
    assert "never-badge" not in js and "neverApproved" not in js, (
        "未核定 badge and neverApproved must be removed")
    assert not re.search(r"statusChip\s*\(", js), "statusChip must be gone"
    assert "deadEndChip" in js, "dead-end badge helper must exist"
    m = re.search(r"function deadEndChip[\s\S]*?\n\}\n", js)
    assert m, "deadEndChip not found"
    body = m.group(0)
    assert "is_current" in body, "deadEndChip must read the is_current node"
    assert "isDeadEnd" in body, "deadEndChip must test the three dead-end schedules (via isDeadEnd)"
    order = re.search(r'stageChip\(p\)\$\{[^}]*\}\$\{deadEndChip', js) or \
            re.search(r'stageChip\(p\)[\s\S]{0,40}deadEndChip', js)
    assert order, "dead-end badge must render after the construction badge"    # the 相關連結 never-approved note goes with it
    assert "未曾核定" not in js, "the never-approved 相關連結 note must be removed"

def test_filter_dimensions_after_d4d():
    """D4d: 事業種類 drops 其他/都市更新計畫; 施工階段 becomes 計畫與執行 with
    the ten options; every project matches at most one state; the combined
    track matches only its own option."""
    js = _js()
    m = re.search(r"const TRACK_ORDER = \[[^\n]*\];", js)
    assert m, "TRACK_ORDER not found"
    opts = m.group(0)
    assert "其他" not in opts and "都市更新計畫" not in opts, (
        "事業種類 must drop 其他 and 都市更新計畫")
    for t in ("事業計畫", "權利變換", "事業計畫、權利變換", "事業概要"):
        assert t in opts, f"事業種類 must keep {t}"
    assert '"計畫與執行"' in js or "'計畫與執行'" in js, "dimension must be labelled 計畫與執行"
    assert "施工階段" not in js, "施工階段 label must be gone"
    m2 = re.search(r'key: "stage", label: "計畫與執行", options: \[([^\]]*)\]', js)
    assert m2, "計畫與執行 options list not found"
    for o in ("已完工", "施工中", "已領建照未開工", "已失效", "自行撤回", "已駁回",
              "事業概要", "事業計畫", "事業計畫、權利變換", "權利變換"):
        assert o in m2.group(1), f"計畫與執行 must offer {o}"


def test_execution_state_is_exclusive():
    """D4d + one-stage-for-each-unit (board step 35): a project matches at most one
    計畫與執行 state — the pipeline's links.stage first (the three decided construction
    words), then dead end, then the exact current-node track."""
    import subprocess, json
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    jsn = _js().replace("\r\n", "\n")
    for name in (r"const isDeadEnd = [\s\S]*?;\n",
                 r"function execStateOf[\s\S]*?\n\}\n"):
        assert re.search(name, jsn), f"{name} not found (execStateOf implements the exclusive state)"
    prog = "".join(re.search(n, jsn).group(0) for n in (
        r"const isDeadEnd = [\s\S]*?;\n", r"function execStateOf[\s\S]*?\n\}\n")) + """
const mk = (stage, cur, cs) => ({links: {stage: stage || "", case_schedules: cs || {}},
  nodes: cur ? [{is_current: true, track: cur, links: {taipei: ["10000001"]}}] : []});
const cases = [
  [mk("施工中", "事業計畫", {}), "施工中"],
  [mk("已完工", "事業計畫", {}), "已完工"],
  [mk("已領建照未開工", "事業計畫", {}), "已領建照未開工"],
  [mk("已核定未領建照", "事業計畫", {"10000001": "已失效"}), "已失效"],
  [mk("已核定未領建照", "事業概要", {"10000001": "已失效"}), "已失效"],
  [mk("已核定未領建照", "事業計畫、權利變換", {}), "事業計畫、權利變換"],
  [mk("已核定未領建照", "權利變換", {}), "權利變換"],
  [mk("已核定未領建照", "事業計畫", {"10000001": "已核准"}), "事業計畫"],
  [mk("", "事業計畫", {}), "事業計畫"],
];
for (const [p, want] of cases) {
  const got = execStateOf(p);
  if (got !== want) throw new Error("execStateOf: got " + got + ", want " + want);
}
console.log("ok");
"""
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr


def test_is_dead_end_gains_the_revoked_state():
    """revoke-dead-schedule (2026-11-10): the platform's revoked state
    (header 業經本府撤銷核准, 7 corpus cases) is a dead end — the chain-edge
    refusal, the dead-end badge and the 計畫與執行 dead-end state all read
    isDeadEnd, so one word here covers them."""
    import subprocess, json
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    jsn = _js().replace("\r\n", "\n")
    m = re.search(r"const isDeadEnd = [\s\S]*?;\n", jsn)
    assert m, "isDeadEnd helper not found"
    prog = (m.group(0) + """
for (const [sched, expect] of [["已撤銷", true], ["已失效", true],
                                ["自行撤回", true], ["已駁回", true],
                                ["施工中", false], ["已核准", false], ["", false]])
  if (isDeadEnd(sched) !== expect) throw new Error("isDeadEnd wrong for " + sched);
console.log("ok");
""")
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr


def test_the_event_national_badge_fires_only_on_a_national_hit():
    """E5 (inspection-batchE, user decision 2026-11-12): the construction
    event's 國 badge means "this date came from the national page because
    the city had none" — natCorroborated (a national hit alongside a city
    date) no longer drives it; nationalHit alone does. Measured: 288
    corroborated badges go, 2 national-only stay."""
    js = _js()
    # the flag natCorroborated survives as data (provenance); the pin is the
    # DRIVER: the event badge template reads e.national, not e.natCorroborated.
    m = re.search(r"\$\{e\.natCorroborated \? `<foreignObject", js)
    assert m is None, (
        "the event badge is still driven by natCorroborated; it must read "
        "e.national (nationalHit alone — a corroborated date is not a witness)")
    m2 = re.search(r"\(e\.national && viewUrl\)", js)
    assert m2, "the event badge must read e.national (the nationalHit flag)"


def test_the_event_national_badge_is_a_link_to_the_view_page():
    """E6: the event 國 opens the project's national page (view/<id>) — a
    badge that names a portal must open it. The node badges already do."""
    js = _js()
    # the event-node template's 國 badge: an <a> to the view URL with the
    # badge-link class, not a bare span
    m = re.search(r"const nationalBadge = \(e\.national && viewUrl\)\s*\? `[\s\S]*?</foreignObject>`", js)
    assert m, "the event badge template not found"
    seg = m.group(0)
    assert "<a " in seg and "badge-link" in seg and 'href=' in seg, (
        "the event 國 badge renders a span; it must be a link to the view page")


def test_the_milestone_cards_national_badges_are_links():
    """E6: the 推動歷程 card's 國 badges (summary + per-row) link to the
    national page; the 階段辦理過程 card's 北 badges stay spans (the Taipei
    case link lives on the node's 北 badge)."""
    js = _js()
    # the 推動歷程 (national) card block
    m = re.search(r"// National portal milestones \(推動歷程\)([\s\S]*?)// Taipei platform milestones", js)
    assert m, "the milestone-card block not found"
    national_block = m.group(1)
    assert 'href="${escapeHtml(twurUrl)}"' in national_block, (
        "the 推動歷程 card's 國 badges must link to the national page")
    # the 階段辦理過程 (taipei) card keeps its spans (the block has no
    # comment marker; read from the taipei branch to the placeholder branch)
    i1 = js.find("if (Object.keys(taipei).length > 0)")
    i2 = js.find("} else if (twurUrl)")
    assert -1 not in (i1, i2) and i1 < i2, "the taipei card block not found"
    taipei_block = js[i1:i2]
    assert 'milestone-badge taipei">北</span>' in taipei_block, (
        "the taipei card block moved")
    assert 'href="${escapeHtml(twurUrl)}" target="_blank" rel="noopener" title=' not in taipei_block, (
        "the 階段辦理過程 card's 北 badge must stay a span")


def test_the_node_badge_row_is_sized_from_its_badges_and_never_clipped():
    """華中247 (2026-11-15): three badges were built for a joined node and one
    was visible. The row sits in an SVG foreignObject, which clips what
    overflows its width, and the width was a fixed 34 — enough for 北 + 國
    until each 北 carried its [A區] label. The width now comes from the row's
    own badges and the row sets overflow:visible."""
    js = APP_JS.read_text(encoding="utf-8")
    m = re.search(r'<foreignObject x="14" y="-27" width="([^"]+)" height="15"([^>]*)>', js)
    assert m, "the node badge row's foreignObject was not found"
    assert m.group(1) != "34", "the badge row is a fixed 34 wide again"
    assert "nodeBadgeRowWidth(" in m.group(1), m.group(1)
    assert re.search(r"overflow:\s*visible", m.group(2)), m.group(2)
    assert "function nodeBadgeRowWidth(" in js


# ── F9 (docs/inspections/inspection-batchF.md, D10 = A): the badge label reads 基地 and 甲/乙區段 ──

def _run_label_js(body: str) -> str:
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    jsn = (APP_JS.with_name("ui.js").read_text(encoding="utf-8") + _js()).replace("\r\n", "\n")
    parts = []
    for pat, what in (
        (r"function escapeHtml[\s\S]*?\n\}\n", "escapeHtml"),
        (r"function nodeAreaLabel[\s\S]*?\n\}\n", "nodeAreaLabel"),
        (r"function caseTail[\s\S]*?\n\}\n", "caseTail"),
        (r"function caseSites[\s\S]*?\n\}\n", "caseSites"),
        (r"function casePartKey[\s\S]*?\n\}\n", "casePartKey"),
        (r"function markWholeUnitArea[\s\S]*?\n\}\n", "markWholeUnitArea"),
        (r"function getNodeMilestoneBadges[\s\S]*?\n\}\n", "getNodeMilestoneBadges"),
        (r"function nationalBadge[\s\S]*?\n\}\n", "nationalBadge"),
        (r"const BADGE_W = [^\n]*;", "BADGE_W"),
        (r"function nodeBadgeRowWidth[\s\S]*?\n\}\n", "nodeBadgeRowWidth"),
    ):
        m = re.search(pat, jsn)
        assert m, f"{what} not found in app.js"
        parts.append(m.group(0))
    r = subprocess.run([node, "-e", "\n".join(parts) + "\n" + body],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_the_badge_label_keeps_the_area_letter_and_reads_the_new_tokens():
    out = _run_label_js(r"""
const cases = [
  ["擬訂臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫案-A區", "[A區]"],
  ["擬訂臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫案-A區(A1基地)", "[A區]"],
  ["擬訂臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫案-C區(A2基地)", "[C區]"],
  ["變更臺北市文山區木柵段三小段623地號等39筆土地都市更新權利變換計畫案-甲區段(A1基地、B基地)", "[A1、B基地]"],
  ["變更臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫及權利變換計畫案(甲區段)(A1基地)", "[A1基地]"],
  ["變更臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫及權利變換計畫案(甲區段)A2基地", "[A2基地]"],
  ["變更臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫及權利變換計畫案(甲區段)B基地", "[B基地]"],
  ["變更臺北市松山區寶清段一小段353-2地號等10筆土地都市更新事業計畫案(A基地及道路用地)", "[A基地]"],
  ["變更臺北市某區某段某小段1地號等3筆土地都市更新事業計畫案(乙區段)", "[乙區段]"],
  // match-part-labelled-cases: any other part text, without 區域; a note is no part
  ["擬訂臺北市中正區成功段三小段3地號等46筆土地都市更新事業計畫及權利變換計畫案(成功段區域住宅棟)", "[成功段住宅棟]"],
  ["擬訂臺北市中正區成功段三小段3地號等46筆土地都市更新事業計畫及權利變換計畫案(臨沂段區域)", "[臨沂段]"],
  ["擬訂臺北市某區某段一小段1地號等3筆土地都市更新事業計畫案(含釐正圖冊)", ""],
  ["擬訂臺北市某區某段一小段1地號等3筆土地都市更新事業計畫案(原468地號等58筆)", ""],
  ["擬訂臺北市某區某段一小段1地號等3筆土地都市更新事業計畫案核定公告_", ""],
  // a historical site name sits BEFORE 案, not in the section suffix (逸仙34)
  ["擬訂臺北市信義區逸仙段三小段32地號等5筆土地(原基隆路整宅B基地)都市更新事業概要案", ""],
  ["擬訂臺北市中山區中山段一小段246地號等2筆土地都市更新事業計畫案", ""],
  ["", ""],
];
for (const [name, want] of cases) {
  const got = nodeAreaLabel(name);
  if (got !== want) throw new Error(`label of ${name.slice(-18)}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}
""")


def test_three_cases_of_one_node_carry_three_different_labels_and_fit_the_row():
    _run_label_js(r"""
const names = {
  "11509002": "變更臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫及權利變換計畫案(甲區段)(A1基地)",
  "11509003": "變更臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫及權利變換計畫案(甲區段)A2基地",
  "11509004": "變更臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫及權利變換計畫案(甲區段)B基地",
};
const node = {links: {taipei: Object.keys(names)}};
const project = {links: {candidate_names: names}};
const html = getNodeMilestoneBadges(node, project);
for (const lab of ["[A1基地]", "[A2基地]", "[B基地]"]) {
  if (!html.includes(`<span class="badge-area">${lab}</span>`)) throw new Error("missing label " + lab);
}
const w = nodeBadgeRowWidth(node, project);
// each badge needs at least 18 + its label; the old fixed label width (22) is too narrow for [A1基地]
if (w < 3 * (18 + 30) + 2 * 2) throw new Error("row too narrow for three 基地 labels: " + w);
const bare = nodeBadgeRowWidth({links: {taipei: ["x"]}}, {links: {candidate_names: {x: "某案"}}});
if (bare !== 18) throw new Error("a bare badge must stay 18 wide: " + bare);
const a = nodeBadgeRowWidth({links: {taipei: ["y"]}}, {links: {candidate_names: {y: "某案-A區"}}});
if (a < 40) throw new Error("an [A區] badge must keep its label width: " + a);
""")


def _callouts(cases: dict, nodes: list) -> list:
    """Run the viewer's own callout loop: [[recno, [[header, [[value, changed], ...]], ...]], ...]."""
    import json
    js = _js().replace("\r\n", "\n")
    loop = re.search(r"    const normForCompare = [\s\S]*?\n    \}\);\n", js[js.index("const callouts = []") - 400:])
    assert loop, "the callout loop was not found"
    out = _run_label_js("const buildImplCallout = impl => [{label: '原戶數', value: impl.v}];\n"
                        f"const p = {{links: {{candidate_names: {json.dumps(cases, ensure_ascii=False)}}}}};\n"
                        f"const nodes = {json.dumps(nodes, ensure_ascii=False)};\n" + loop.group(0) +
                        "console.log(JSON.stringify(callouts.map(c => [c.n.recno, c.sections.map(s => "
                        "[s.section, s.rows.map(r => [r.value, r.changed])])])));")
    return json.loads(out)


def test_a_later_record_with_a_changed_value_gets_its_box():
    """history-graph, "Diff-triggered record renders with red values". From 59b9087 (2026-11-13) the
    last values were made again for every node, so 283 later records in 212 projects had no box."""
    name = "擬訂臺北市某區某段一小段1地號等3筆土地都市更新事業計畫案"
    nodes = [{"recno": r, "links": {"taipei": [c]}, "implementation": {"case_id": c, "v": v}}
             for r, c, v in ((9, "a", "12"), (5, "b", "12"), (2, "c", "15"))]
    assert _callouts({"a": name, "b": name, "c": name}, nodes) == [
        [9, [["", [["12", False]]]]], [2, [["", [["15", True]]]]]]


def test_a_callout_box_follows_its_part_through_the_years():
    """match-part-labelled-cases D4 and D5: 木柵623 wrote -A區(A1基地) in 2019 and (甲區段)(A1基地) in
    2026. The box has the label of its badge, and the comparison follows the 基地."""
    n = "變更臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫案"
    cases = {"a1": n + "-A區(A1基地)", "b1": n + "-B區(B基地)", "a2": n + "(甲區段)(A1基地)", "b2": n + "(甲區段)B基地"}
    node = lambda r, **v: {"recno": r, "links": {"taipei": list(v)}, "implementation": {"case_id": min(v), "v": min(v.values())},
                           "implementation_by_case": {c: {"case_id": c, "v": x} for c, x in v.items()}}
    assert _callouts(cases, [node(9, a1="54", b1="8"), node(2, a2="54", b2="9")]) == [
        [9, [["A區", [["54", False]]], ["B區", [["8", False]]]]],
        [2, [["A1基地", [["54", False]]], ["B基地", [["9", True]]]]]]


# ── F8 option B (docs/inspections/inspection-batchF.md, D9): the list marks an entry with no node ──

def test_a_case_has_a_graph_node_when_a_node_or_a_drawn_orphan_anchors_it():
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    jsn = _js().replace("\r\n", "\n")
    m = re.search(r"function caseHasGraphNode[\s\S]*?\n\}\n", jsn)
    assert m, "caseHasGraphNode not found in app.js"
    prog = m.group(0) + r"""
const project = {
  nodes: [{links: {taipei: ["a1", "a2"]}}, {links: {}}],
  links: {orphan_nodes: [
    {case_id: "b1", case_name: "某案", stage: "擬訂", track: "事業計畫"},
    {case_id: "c1"},                                   // nameless: the viewer draws no node
    {case_id: "d1", case_name: "某案", stage: "", track: "事業計畫"},   // no stage: no node
  ]},
};
const want = {a1: true, a2: true, b1: true, c1: false, d1: false, zz: false};
for (const [cid, w] of Object.entries(want)) {
  if (caseHasGraphNode(cid, project) !== w) throw new Error(`${cid}: want ${w}`);
}
if (caseHasGraphNode("a1", {}) !== false) throw new Error("an empty project anchors nothing");
"""
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True,
                       encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr


def test_the_list_marks_an_unanchored_entry_and_never_a_superseded_one():
    jsn = _js()
    i = jsn.index("links.taipei.forEach(cid =>")
    block = jsn[i:i + 2500]
    assert "caseHasGraphNode(cid, p)" in block, "the list must ask caseHasGraphNode"
    assert "link-no-node" in block and "圖中無節點" in block
    # a superseded entry is already named by its successor: it takes no second note
    assert re.search(r"!succ\s*&&\s*!caseHasGraphNode", block), \
        "the no-node note must skip a superseded entry"


# The pin "the unanchored list entries on the live payload are 28" (F8) is removed:
# openspec a11-live-payload-validation, board U12, decided U-D12 on 2026-11-29. It counted city-
# platform entries with no graph node and had no independent oracle, only "a change names the
# drift", and it moved with every gazette and city-cache refresh (26, then 33 less 5 superseded =
# 28). The viewer behaviour it observed (the 圖中無節點 note, `caseHasGraphNode`, the superseded
# skip) keeps its own tests above in this file.


def test_the_live_payload_has_sibling_label_groups_for_the_smoke_check_to_judge():
    """The smoke check derives its groups from the data, so it passes on a stripped
    payload; this keeps it from proving nothing on the live one (6 groups of two or
    more orphan nodes of one stage and date whose names carry a section token)."""
    import json
    doc = json.loads((APP_JS.parents[1] / "data" / "projects.json").read_text(encoding="utf-8"))
    tok = re.compile(r"[-(（]\s*[A-E北南東西]區|[甲乙丙丁戊]區段|[A-Za-z]\d?基地")
    groups = 0
    for p in doc["projects"]:
        by = {}
        for g in (p.get("links") or {}).get("orphan_nodes") or []:
            if g.get("case_name") and g.get("stage") and g.get("track"):
                nm = g["case_name"]
                if tok.search(nm[nm.rfind("案") + 1:]):
                    by.setdefault((g["stage"], g["track"], g.get("node_date") or ""), []).append(g)
        groups += sum(1 for v in by.values() if len(v) >= 2)
    # Non-vacuity, not a pin (openspec a11-live-payload-validation, U-D12 2026-11-29): the stated
    # purpose is that the smoke check must not prove nothing on the live payload, so one group is
    # enough. The exact number was 6, then 5 (2026-11-18) and moved with the data.
    assert groups >= 1, f"the live payload has no sibling label group for the smoke check to judge ({groups}; 5 on 2026-11-18)"
