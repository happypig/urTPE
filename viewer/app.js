"use strict";

const W = 960, PAD = 60, COL_W = 130, NODE_ROW = 64, EVENT_ROW = 32;
// Reserved callout gutter left of the leftmost track column. Width is set per
// project (from the widest callout box); 0 when no callouts. The former 160px
// cap retired (joined-node-section-callouts E9, 2026-11-13): a callout row
// never wraps — the gutter grows to the widest box.
const CALLOUT_MIN_W = 140;
const CALLOUT_PAD = 8;
const CALLOUT_GAP = 2; // px between stacked callout boxes

const TRACK_ORDER = ["事業計畫", "權利變換", "事業計畫、權利變換", "事業概要"];

// Construction-phase chain slots drawn beside the anchor record (facts §6.4/§12.1)
const CONSTRUCTION_CHAIN_SLOTS = ["建照核發日期", "開工日期", "使照核發日期"];
// Slot -> national-portal milestone label; a hit supplies the 國 badge (and the
// fallback value for the 使照 slot when 使照核發日期 is absent).
const NATIONAL_MAPPED_LABELS = { "使照核發日期": "使用核發日期" };

// §2: a national approval label carries a stage (擬訂 / 第N次變更) and a track
// (事業計畫 / 權利變換). A node gets 國 when a label binds to it by stage+track
// (date tie-break when several nodes match). Returns null for labels that name no
// stage (使用核發日期, …申請日期). Node stages render 第N次 as Chinese ordinals:
// nationalLabelKey / CHINESE_DIGIT / trackMatches / nationalRocToIso /
// _shiftIsoDay retired (national-badge-by-registration, 2026-11-12): the 國
// badge reads the pipeline's resolved `national_badges` field — the rule
// lives in one place (urtpe/graph.py), not re-implemented here.
// Implementation summary callout on the anchor record.
const IMPLEMENTATION_CALLOUT_FIELDS = {
  Exe_Way: "實施方式",
  Base_Area: "基地面積",
  Old_Doors: "原戶數",
};

// Left-list stage chip: the latest of 建照/開工/使照 (使照 falls back to the
// national 使用核發日期). Colours: 建照 orange, 開工 red, 使照 green.
function constructionStage(p) {
  const STAGE_SLOTS = [
    { label: "建照核發日期", short: "建照", color: "#f59e0b" },
    { label: "開工日期", short: "開工", color: "#dc2626" },
    { label: "使照核發日期", short: "使照", color: "#16a34a", natKey: "使用核發日期" },
  ];
  const mt = (p.links || {}).milestones_taipei || {};
  const mn = (p.links || {}).milestones_national || {};
  let best = null;
  for (const s of STAGE_SLOTS) {
    let v = mt[s.label] || "";
    if (!v && s.natKey) v = mn[s.natKey] || "";
    if (!v) continue;
    let iso = String(v).replace(/\//g, "-");
    const roc = iso.match(/^(\d{2,3})\.(\d{1,2})\.(\d{1,2})$/);
    if (roc) iso = `${1911 + Number(roc[1])}-${roc[2]}-${roc[3]}`;
    if (!best || iso > best.iso) best = { short: s.short, color: s.color, iso };
  }
  return best;
}

// Track column positions: left, middle, right
// §5.2.5 區段 token from the case_name tail: -東區/-西區/-北區/-南區, bare
// directionals (案-北), and 甲/乙區段. Empty when the name is a base case.
function areaTokenFromName(name) {
  const s = String(name || "");
  let m = s.match(/[-(（]\s*([東西南北中])區\s*[）)]?\s*$/);
  if (m) return m[1] + "區";
  m = s.match(/[-(（]\s*([東西南北中])\s*[）)]?\s*$/);
  if (m) return m[1] + "區";
  m = s.match(/([甲乙丙丁戊])區段\s*[）)]?\s*$/);
  if (m) return m[1] + "區段";
  return "";
}

// §5.3.2 four-column grid: exact track → column mapping.
const TRACK_COL1 = ["事業概要", "事業計畫", "都市更新計畫"];
const TRACK_COL2 = ["事業計畫、權利變換", "都市計畫、權利變換"];
function trackPosition(track) {
  const t = String(track).trim();
  if (TRACK_COL2.includes(t)) return 1;
  if (TRACK_COL1.includes(t)) return 0;
  return 2; // 權利變換, 其他
}

// 基地面積 color/style helper: returns {color, fontWeight} or null
function getBaseAreaStyle(areaStr) {
  if (!areaStr) return null;
  const cleaned = areaStr.replace(/,/g, "");
  const val = parseFloat(cleaned);
  if (isNaN(val) || val < 0) return null;
  if (val < 500) return { color: "#8b5cf6", fontWeight: "normal" };          // purple
  if (val < 1000) return null;                                                // default
  if (val < 2000) return { color: "#f59e0b", fontWeight: "normal" };          // orange
  if (val < 3000) return { color: "#f59e0b", fontWeight: "bold" };            // orange bold
  return { color: "#ef4444", fontWeight: "bold" };                            // red bold (>=3000)
}

function byDateNodes(nodes) {
  return nodes.slice().sort((a, b) => {
    if (a.date !== b.date) return a.date < b.date ? -1 : 1;
    return a.recno - b.recno;
  });
}

// nationalLabelKey / CHINESE_DIGIT / trackMatches / nationalRocToIso /
// _shiftIsoDay and the C1 per-label binding (bindNationalLabels) retired
// (national-badge-by-registration, 2026-11-12): the 國 badge reads the
// pipeline's resolved `national_badges` field — the rule lives in one place
// (urtpe/graph.py), not re-implemented here.

// The section label a case name carries, for the 北 badge ("[A區]"), or "".
// docs/inspection-batchF.md F9 (D10 = A): the city's section vocabulary changed
// in late 2026. Until then a case ended `-A區` (the area letter, kept first and
// unchanged); the newest 木柵623 and 寶清353-2 filings end `(甲區段)(A1基地)` or
// `(A基地及道路用地)`, so three cases of one node showed three identical 北
// badges. The 基地 name is the more specific token, then 甲/乙區段. Both are read
// from the TAIL after the last 案 only: 逸仙34's `(原基隆路整宅B基地)` is a
// historical site name that sits before it, not a section label.
function nodeAreaLabel(name) {
  const cn = String(name || "");
  const am = cn.match(/[-(（]\s*([A-E北南東西])區\s*[）)]?\s*$/) || cn.match(/[-(（]\s*([A-E北南東西])區(?=[^區]*$)/);
  if (am) return `[${am[1]}區]`;
  const site = caseSites(cn);
  if (site) return `[${site}]`;
  const tail = caseTail(cn);
  const sec = tail.match(/([甲乙丙丁戊])區段/);
  if (sec) return `[${sec[1]}區段]`;
  // match-part-labelled-cases D4: any other part, `(成功段區域住宅棟)` → [成功段住宅棟].
  // A 圖冊 note or a former count, `(原468地號等58筆)`, is no part.
  const part = tail.replace(/[(（](?:原[^)）]*|[^)）]*圖冊[^)）]*)[)）]/g, "").match(/^[-(（]([^()（）]+)[)）]?$/);
  return part ? `[${part[1].replace("區域", "")}]` : "";
}

// The text after the last 案 of a case name: where the city writes the part.
function caseTail(name) {
  const cn = String(name || "");
  const i = cn.lastIndexOf("案");
  return i < 0 ? "" : cn.slice(i + 1);
}

// The 基地 names in that text, "A1、B基地", or "".
function caseSites(name) {
  const bases = [];
  for (const m of caseTail(name).matchAll(/([A-Za-z]\d?)基地/g)) if (!bases.includes(m[1])) bases.push(m[1]);
  return bases.length ? `${bases.join("、")}基地` : "";
}

// One part over the years: 木柵623 wrote `-A區(A1基地)` in 2019 and `(甲區段)(A1基地)` in 2026.
// The 基地 name is what stays, so the callouts compare on it first.
function casePartKey(name) {
  return caseSites(name) || nodeAreaLabel(name);
}

// Does the graph draw a node for this case? A node's own 北 badge anchors it, or a
// named orphan with a stage and a track is drawn as a virtual node (the same
// filter the graph uses). docs/inspection-batchF.md F8 (D9 = B): 相關連結 lists
// every case the city returned; 28 entries have no node (the orphan branch
// refused them below the similarity gate, or the case has no name) and read as
// unexplained links, so the list names them.
function caseHasGraphNode(cid, project) {
  const nodes = (project && project.nodes) || [];
  if (nodes.some((n) => (((n.links || {}).taipei) || []).includes(cid))) return true;
  const orphans = ((project && project.links) || {}).orphan_nodes || [];
  return orphans.some((g) => g.case_id === cid && g.case_name && g.stage && g.track);
}

function getNodeMilestoneBadges(node, project) {
  // Portal links live on the nodes (相關連結 section retired): 北 → anchored
  // Taipei case page; 國 → national view page on the nodes the pipeline
  // marked `national_badges` (national-badge-by-registration, 2026-11-12:
  // the view page names the node by case registration, by the exact title
  // name, or through the 擬訂 section+parcel fallback — resolved once at
  // graph build). The per-label stage+date matcher (bindNationalLabels /
  // nationalLabelKey) is retired: a date matching is not the portal naming.
  // joined-node-section-callouts (2026-11-13): a joined node renders ONE 北
  // badge PER anchored case, each linking its own page, with the case's area
  // suffix label beside it ([A區] — parsed from the case name); a
  // single-case node renders one badge and no label.
  const badges = [];
  const cases = (node.links || {}).taipei || [];
  const names = (project && project.links && project.links.candidate_names) || {};
  for (const cid of cases) {
    const label = nodeAreaLabel(names[cid] || "");
    badges.push(`<a class="node-milestone-badge taipei badge-link" href="https://gis.uro.taipei/r_progress_detail.aspx?case_id=${cid}" target="_blank" rel="noopener" title="案${cid}${escapeHtml(label)}">北${label ? `<span class="badge-area">${escapeHtml(label)}</span>` : ""}</a>`);
  }
  return badges.join("") + nationalBadge(node, project);
}
function nationalBadge(node, project) {
  const twur = project && project.links && project.links.twur;
  if (!twur || !node.national_badges) return "";
  const vm = twur.match(/view\/(\d+)/);
  const label = vm ? `view/${vm[1]}` : "都市更新入口網";
  return `<a class="node-milestone-badge national badge-link" href="${escapeHtml(twur)}" target="_blank" rel="noopener" title="${escapeHtml(label)}">國</a>`;
}

// The width the node's badge row needs, in SVG user units. The row sits in a
// <foreignObject>, and an SVG foreignObject CLIPS what overflows its width:
// the old fixed 34 px fit "北" + "國" and hid the second 北 badge and the 國
// badge of a joined node once each 北 carried its [A區] label (華中247, seen
// 2026-11-15: three badges built, one visible). Widths are generous
// estimates at font-size 8: a bare 北 badge 18, the [A區] label 22 more, 國 18,
// 2 between badges. The row also sets overflow:visible as the second guard.
const BADGE_W = 18, BADGE_LABEL_W = 22, BADGE_GAP = 2;
function nodeBadgeRowWidth(node, project) {
  const cases = (node.links || {}).taipei || [];
  const names = (project && project.links && project.links.candidate_names) || {};
  const widths = cases.map((cid) => {
    const label = nodeAreaLabel(names[cid] || "");
    // a CJK character is about 8 wide at font-size 8, an ASCII one about 4.5;
    // [A區] estimates 24 (23.5 rounded up; the old fixed 22 is the floor), a longer
    // label ([A1基地]) gets what it needs
    const est = [...label].reduce((w, ch) => w + (ch.charCodeAt(0) > 255 ? 8 : 4.5), 2);
    return BADGE_W + (label ? Math.max(BADGE_LABEL_W, Math.ceil(est)) : 0);
  });
  const twur = project && project.links && project.links.twur;
  if (twur && node.national_badges) widths.push(BADGE_W);
  if (!widths.length) return 0;
  return widths.reduce((a, b) => a + b, 0) + BADGE_GAP * (widths.length - 1);
}

// Portal field labels captured from r_progress_detail.aspx DOM (id="detail_<field>")
const IMPL_LABELS = {
  Eng_Start_Date: "開工日期",
  Ulic_Date: "使照核發日期",
  Report_Date: "成果報備日期",
  Exe_Way: "實施方式",
  Base_Area: "基地面積",
  Landkind1: "土地使用分區1",
  Landkind2: "土地使用分區2",
  Landkind3: "土地使用分區3",
  Landkind1_Area: "使用分區1面積",
  Landkind2_Area: "使用分區2面積",
  Landkind3_Area: "使用分區3面積",
  Old_Doors: "原戶數",
  Settle_Old_Doors: "安置原住戶",
  Settle_Doors: "安置違建戶",
  New_Parkings: "更新後汽車停車位",
  New_Parkings2: "更新後機車停車位",
  Road_Length: "開闢道路長度",
  Road_Area: "開闢道路面積",
  Road_Eng_Fee: "開闢道路工程費用",
  Sidewalk_Length: "開闢人行道長度",
  Sidewalk_Area: "開闢人行道面積",
  Urban_Renew_Fee: "實施都市更新費用",
  Private_Area: "私有土地面積",
  State_Area: "國有土地面積",
  Muni_Area: "市有土地面積",
  Land_Owners_Pir: "私有土地所有權人數",
  StateLand1_Owner: "國有土地管理機關1所有人",
  StateLand2_Owner: "國有土地管理機關2所有人",
  StateLand3_Owner: "國有土地管理機關3所有人",
  StateLand1_Area: "國有土地管理機關1面積",
  StateLand2_Area: "國有土地管理機關2面積",
  StateLand3_Area: "國有土地管理機關3面積",
  StateLand4_Owner: "國有土地管理機關4所有人",
  StateLand5_Owner: "公有土地管理機關1所有人",
  StateLand6_Owner: "公有土地管理機關2所有人",
  StateLand4_Area: "國有土地管理機關4面積",
  StateLand5_Area: "公有土地管理機關1面積",
  StateLand6_Area: "公有土地管理機關2面積",
  Bui_Owners_Legal: "合法建物所有權人數",
  Land_Owners_Pub: "公有土地所有權人數",
  STATELAND2_OWNER: "國有土地管理機關2所有人",
  pc_afterUpdTotalValue: "總銷售金額",
  Welfare_Area: "公益設施面積",
  Road_Cost: "捐贈道路成本",
  VolumeTurn_Area: "容積移轉面積",
  case_id: "資料來源案件",
  review_flags: "審查標記",
};
const REWARD_LABELS = {
  F0: "基準容積",
  F: "允建容積",
  F3: "都市更新獎勵",
  F5: "其他容積獎勵",
  F5_3: "人行步道面積",
  F1: "△F1(㎡)",
  F2: "△F2(㎡)",
  F4: "△F4(㎡)",
  F6: "△F6(㎡)",
  F4_1: "△F4-1(㎡)",
  F4_2: "△F4-2(㎡)",
  F4_3: "△F4-3(㎡)",
  F5_1: "△F5-1(㎡)",
  F5_2: "△F5-2(㎡)",
  F5_4: "△F5-4(㎡)",
  F5_5: "△F5-5(㎡)",
  F5_6: "△F5-6(㎡)",
  Park_Area: "停車獎勵(㎡)",
  Park_Cars: "停車獎勵部數",
  TIME_REWARD: "時程獎勵",
  SCALE_REWARD: "規模獎勵",
  GREENBUILD_DESIGN: "綠建築標章之建築設計",
  SEISMIC_DESIGN: "耐震設計",
  WISDOMBUILD_DESIGN: "智慧建築標章之建築設計",
  ACCESSIBLE_DESIGN: "無障礙環境設計",
  NEWTECH: "新技術之應用",
  IMENVIRON: "改善都市環境",
  BUILDPLANDES1: "建築規劃設計(一)",
  BUILDPLANDES2: "建築規劃設計(二)",
  BUILDPLANDES3: "建築規劃設計(三)",
  BUILDPLANDES4: "建築規劃設計(四)",
  BUILDSAFE_CONDITION: "建築物結構安全條件",
  CHARITY_BUILD: "公益設施",
  CULTURAL_MAINTAIN: "文資保存及維護",
  DEVELOP_PUBFACILITY: "協助開闢公共設施用地",
  AGREEMENT_CONSTRUCTION: "全體同意採協議合建實施",
  PROREGENERAT1: "促進都市更新(一)",
  PROREGENERAT2: "促進都市更新(二)",
  VOLUME_HIGHER_REWARD: "高於法定容積部份核計之獎勵",
  ILLEGAL_FLOORAREA_REWARD: "處理違建戶之樓地板面積獎勵",
  name_reward_no: "獎勵上限規定",
  Case_921_311_Area: "921.311震災案",
  Old_Apartment_Area: "老舊公寓獎勵",
  Radiation_Room_Area: "輻射屋獎勵",
  High_Ion_Area: "高氯離子獎勵",
  Others_Area: "其他獎勵",
  House_Use_Area: "住宅使用容積",
  Eng_Use_Area: "工業使用容積",
  Busi_Use_Area: "商業使用容積",
  Live_Houses: "住戶單元數",
  Busi_Unit: "商業單元數",
  Law_Car_Parking: "法定汽車停車位",
  Law_Moto_Parking: "法定機車停車位",
  Max_Flr_Num: "最大樓層數",
  Under_Flr_Area: "地下層樓地板面積",
  case_id: "資料來源案件",
  review_flags: "審查標記",
};

// `of` is a line of markup below the title of the card, for the page with applications.
function renderObjectCard(title, badgeClass, badgeText, obj, labels, of = "") {
  const entries = Object.entries(obj || {}).filter(([, v]) => v !== "" && v !== null && v !== undefined);
  if (entries.length === 0) return "";
  let html = `<details class="milestone-card" open>
    <summary class="milestone-summary">
      <span class="milestone-title">${escapeHtml(title)}</span>
      <span class="milestone-badge ${badgeClass}">${escapeHtml(badgeText)}</span>
    </summary>${of ? `<p class="card-of">${of}</p>` : ""}
    <dl class="milestone-list">`;
  for (const [key, val] of entries) {
    const label = labels[key] || key;
    html += `<div class="milestone-row">
      <dt class="milestone-label">${escapeHtml(label)}</dt>
      <dd class="milestone-date">${escapeHtml(fmtDate(String(val)))}</dd>
    </div>`;
  }
  html += `</dl></details>`;
  return html;
}

// A unit whose areas are cases of their own (split-unit-figures): one column for each area, the fields from top to
// bottom. No column and no total for the whole unit: many figures of the city do not add up (雙園505 states its 56 old
// doors under both areas). The flags of the payload have no row, because the table shows both values.
function renderAreaTable(title, badgeClass, badgeText, areas, labels) {
  const stated = v => v !== "" && v !== null && v !== undefined;
  const own = ["area", "approved", "case_id", "review_flags"];
  const keys = [...new Set([...Object.keys(labels), ...areas.flatMap(a => Object.keys(a))])]
    .filter(k => !own.includes(k) && areas.some(a => stated(a[k])));
  const row = (label, value) => `<tr><th scope="row">${escapeHtml(label)}</th>` +
    areas.map(a => `<td>${stated(value(a)) ? escapeHtml(fmtDate(String(value(a)))) : "—"}</td>`).join("") + `</tr>`;
  return `<details class="milestone-card" open>
    <summary class="milestone-summary">
      <span class="milestone-title">${escapeHtml(title)}</span>
      <span class="milestone-badge ${badgeClass}">${escapeHtml(badgeText)}</span>
    </summary>
    <div class="area-table-scroll"><table class="area-table">
      <thead><tr><td></td>${areas.map(a => `<th scope="col">${escapeHtml(a.area)}</th>`).join("")}</tr></thead>
      <tbody>${row(labels.case_id, a => a.case_id)}${row("核定日期", a => a.approved)}${keys.map(k => row(labels[k] || k, a => a[k])).join("")}</tbody>
    </table></div></details>`;
}

function renderImplementation(project) {
  if ((project.implementation_by_area || []).length) {
    return renderAreaTable("執行階段", "taipei", "北", project.implementation_by_area, IMPL_LABELS);
  }
  if (!project.implementation || Object.keys(project.implementation).length === 0) return "";
  return renderObjectCard("執行階段", "taipei", "北", project.implementation, IMPL_LABELS);
}

// The line below an execution date (licence-numbers-in-the-graph, O-D23): the number of the 建照 or of the 使照, both in
// one style, and nothing below 開工日期. A day stands beside a number only when the city states another one. The case and
// its 編號 stood there; the 編號 changes with each gazette, so the tooltip holds them. More than two numbers are wider
// than the graph, so the tooltip holds these too. 「執照尚未上傳」 needs a new date: the files of the building authority are
// at most about nine weeks behind, and an older date without a number is a miss of our own match (16 on 2026-12-31).
const LICENCE_FILE_DAYS = 100;
function withLicence(p, e) {
  if (!hasApplications()) return e;
  const links = p.links || {}, permit = links.permit || {}, used = e.label === "使照核發日期";
  // several-use-permits: the own use permits render as the licences do (a record each, with its
  // day). A plain-number list is a payload of an earlier run: it reads as a record list, and the
  // number that names the witness carries the witness's day.
  const usePermits = (permit.permits || []).map(x => typeof x === "string"
    ? { no: x, date: x === permit.permit_no ? permit.date : "" } : x);
  // Board step 40: with a building list each row shows one entry per building. One zone names them
  // 棟1 to 棟N; several zones name each with its zone word; a building that no zone pairs with shows
  // under no name. Of more than two, the line shows the first one of the row's day, or the newest
  // when no day agrees, and 「等 N 棟」; the tooltip names every building. A building without a use
  // permit shows 使照尚未取得. The bracket rule holds: the day in brackets when it is not the date above.
  const blds = links.buildings || [];
  if (blds.length) {
    const useZones = blds.some(b => b.zone);           // a unit with zone information names each building
    const tagged = blds.map((b, i) => ({ ...b, tag: useZones ? (b.zone || "") : `棟${i + 1}` }));
    const key = e.label === "建照核發日期" ? "licence" : used ? "permit" : "start";
    const dayOf = b => key === "permit" ? b.permit_date : key === "licence" ? b.date : b.start;
    const noOf = b => key === "permit" ? (b.permit_no || "使照尚未取得") : b.no;
    const entry = b => { const day = dayOf(b); const head = b.tag ? `${b.tag} ` : "";
      return key === "start" ? `${head}${day ? fmtDateReverse(day) : "—"}` : `${head}${noOf(b)}${day && day !== e.date ? `（${fmtDateReverse(day)}）` : ""}`; };
    const full = b => { const day = dayOf(b); const head = b.tag ? `${b.tag} ` : "";
      return key === "start" ? `${head}${day ? fmtDateReverse(day) : "無"}` : `${head}${noOf(b)}${day ? `（${fmtDateReverse(day)}）` : ""}`; };
    const days = tagged.map(dayOf).filter(Boolean);
    const lead = tagged.find(b => dayOf(b) === e.date) || tagged.filter(b => dayOf(b)).slice(-1)[0];
    const detail = tagged.map(full).join("、");
    const tipParts = [e.prov && `日期取自${e.prov}`,
      key !== "start" && `${used ? "使用執照摘要" : "建造執照摘要"}：${detail}`,
      key === "start" && detail && `各棟開工：${detail}`];
    return {
      ...e,
      prov: key === "start" ? (tagged.some(b => b.start) ? (tagged.length > 2 ? `${entry(lead)} 等 ${tagged.length} 棟` : tagged.map(entry).join("、")) : "")
        : tagged.length > 2 ? `${entry(lead)} 等 ${tagged.length} 棟` : tagged.map(entry).join("、"),
      tip: tipParts.filter(Boolean).join("；"),
    };
  }
  const all = e.label === "建照核發日期" ? links.licences || [] : used ? usePermits : [];
  const full = l => l.date ? `${l.no}（${fmtDateReverse(l.date)}）` : l.no, short = l => l.date === e.date ? l.no : full(l);
  const lead = all.find(l => l.date === e.date) || all[all.length - 1];
  const missing = e.label !== "開工日期" && !all.length, word = used ? "使用執照" : "建造執照";
  const fresh = missing && Date.parse((window.PROJECTS || {}).generated_at) - Date.parse(e.date) <= LICENCE_FILE_DAYS * 864e5;
  return {
    ...e,
    prov: fresh ? "執照尚未上傳" : all.length > 2 ? `${short(lead)} 等 ${all.length} 張` : all.map(short).join("、"),
    tip: [e.prov && `日期取自${e.prov}`, all.length && `${word}摘要：${all.map(full).join("、")}`,
      missing && (fresh ? `建管處的${word}摘要尚無此執照` : `尚未對應到建管處的${word}`)].filter(Boolean).join("；"),
  };
}

// Construction-phase chain items beside the anchor record: 建照→開工→使照,
// rendered only for events that exist. 使照 falls back to the national portal's
// 使用核發日期; any national hit flags the node with the 國 badge. Construction
// events often belong to a sibling case rather than the anchor approval —
// when a slot's value exactly equals the emitted implementation payload's
// date, that payload's case_id rides along as provenance.
function buildConstructionChain(p) {
  const links = p.links || {};
  const taipei = links.milestones_taipei || {};
  const national = links.milestones_national || {};
  const sourceMap = links.milestones_source || {};
  const impl = p.implementation || {};
  const implCase = impl.case_id || "";
  const IMPL_SOURCE_FIELDS = { "開工日期": "Eng_Start_Date", "使照核發日期": "Ulic_Date" };
  const nodes = p.nodes || [];
  const anchoredByCase = {};
  for (const n of nodes) {
    for (const cid of ((n.links || {}).taipei || [])) anchoredByCase[cid] = n.recno;
  }
  const out = [];
  // Board step 40 (building-dates-on-the-graph): with a building list the three rows read the dates of
  // the rule — the earliest licence, the earliest start of the records and of the city cases, and the
  // latest permit when every building holds one. While one building is open, the 使照 row shows without a
  // date, positioned at the latest permit day (the user's decision of 2027-01-01). The provenance of a
  // rule date is the 建管處 files, not a case, so the 案 provenance of the city value steps aside.
  const blds = links.buildings || [];
  const isoOf = v => { const s = String(v || ""); let m = s.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/);
    if (m) return `${m[1]}-${m[2].padStart(2, "0")}-${m[3].padStart(2, "0")}`;
    m = s.match(/^(\d{2,3})\.(\d{1,2})\.(\d{1,2})$/);
    return m ? `${1911 + Number(m[1])}-${m[2].padStart(2, "0")}-${m[3].padStart(2, "0")}` : s; };
  const ruleDates = blds.length ? {
    "建照核發日期": blds.every(b => b.date) ? blds.map(b => b.date).sort()[0] : "",
    "開工日期": (() => { const ds = blds.map(b => b.start).filter(Boolean).map(isoOf)
        .concat(taipei["開工日期"] ? [isoOf(taipei["開工日期"])] : []);
      return ds.length ? ds.sort()[0] : ""; })(),
    "使照核發日期": (() => { const ds = blds.map(b => b.permit_date).filter(Boolean);
      if (blds.every(b => b.permit_date)) return ds.sort().slice(-1)[0];
      return ds.length ? ds.sort().slice(-1)[0] : ""; })(),
  } : null;
  const openBuilding = blds.length > 0 && !blds.every(b => b.permit_date);
  for (const slot of CONSTRUCTION_CHAIN_SLOTS) {
    let value = taipei[slot] || "";
    let dateless = false, byRule = false;
    if (ruleDates && ruleDates[slot]) { value = ruleDates[slot]; byRule = true; }
    if (ruleDates && slot === "使照核發日期" && openBuilding) {
      if (ruleDates[slot]) { value = ruleDates[slot]; dateless = byRule = true; }
      else continue;                       // no permit at all: the row hides, as today
    }
    const natLabel = NATIONAL_MAPPED_LABELS[slot];
    // D4a (inspection-batchD): the national source group is "使照 filled solely
    // from 使用核發日期" (history-graph spec). A national page hit alongside a
    // city date is corroboration (it keeps the 國 badge via natCorroborated),
    // not a source: 287 corpus events drew a wrong 現況 → 使照 green edge
    // because this flag ignored the city date. With the rule dates the 建管處
    // files are the source, and no portal stands beside them.
    const natCorroborated = !byRule && !!natLabel && !!national[natLabel] && !!value;
    const nationalHit = !byRule && !value && !!(natLabel && national[natLabel]);
    if (nationalHit) value = national[natLabel];
    if (!value) continue;
    const natOnly = nationalHit;
    // national portal dates arrive in 民國 (110.10.25); taipei milestones in
    // slash-western (2023/04/27). Normalise BOTH to ISO at build time
    // (fix-graph-timeline-order D1): the timeline interleave compares date
    // strings, and '/'(0x2F) > '-'(0x2D) in ASCII, so slash dates sorted after
    // every ISO date of the same year — 建照/開工 landed at the newest end
    // instead of between the approvals they follow. Display converts back via
    // fmtDate at the render site.
    let dateStr = String(value);
    {
      const roc = dateStr.match(/^(\d{2,3})\.(\d{1,2})\.(\d{1,2})$/);
      const slash = dateStr.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/);
      if (roc) {
        dateStr = `${1911 + Number(roc[1])}-${roc[2].padStart(2, "0")}-${roc[3].padStart(2, "0")}`;
      } else if (slash) {
        dateStr = `${slash[1]}-${slash[2].padStart(2, "0")}-${slash[3].padStart(2, "0")}`;
      }
    }
    // provenance (D4a rule 1): milestones_source IS the per-date provenance
    // (data2 for 建照, data3 for 開工/使照 via pick_implementation_payload C8a);
    // the implementation payload is the D5 *statistics* pick — consulted only
    // when the source map does not name the slot. Trying the payload first let
    // 潭美579's 開工 jump to a different case (recno 1052) and split the chain.
    // O32 (2027-01-02, the edge the rule cut): the 案 provenance of the city value stays when a
    // source backs the shown date. The city's own source map backs it when the rule date IS the
    // city value — the files give ISO, the page gives slash-western, so the comparison is
    // normalised (a string drift must not drop the provenance of 537 projects). A moved date
    // names no case: its provenance is the 建管處 files, and part 2 of step 42 will name the
    // building's own round from the paired cases of `links.buildings`.
    const cityBacks = !byRule || (!!taipei[slot] && isoOf(taipei[slot]) === isoOf(value));
    let provCase = "";
    let rowCases = null;
    if (!natOnly && cityBacks) {
      if (sourceMap[slot]) provCase = sourceMap[slot];
      else {
        const implField = IMPL_SOURCE_FIELDS[slot];
        if (implCase && implField && isoOf(impl[implField]) === isoOf(value)) provCase = implCase;
      }
    } else if (byRule) {
      // O32 part 2 (building-paired-cases): a moved rule date takes its provenance from the building
      // the row leads with — the one whose own day, start or permit the row shows. Its `cases` name
      // the round(s); the edge goes to the first one's node, the tooltip names every case.
      const key = slot === "建照核發日期" ? "date" : slot === "使照核發日期" ? "permit_date" : "start";
      const withDay = blds.filter(b => b[key]);
      const lead = withDay.find(b => isoOf(b[key]) === isoOf(value)) || withDay[withDay.length - 1];
      if (lead && (lead.cases || []).length) { rowCases = lead.cases; provCase = rowCases[0]; }
    }
    const ownerRecno = provCase !== "" && anchoredByCase[provCase] !== undefined
      ? anchoredByCase[provCase] : null;
    const anchored = ownerRecno !== null;
    const prov = rowCases
      ? `${rowCases.map(c => `案${c}`).join("、")}${anchored ? `·編號${ownerRecno}` : ""}`
      : (provCase ? `案${provCase}${anchored ? `·編號${ownerRecno}` : ""}` : "");
    out.push({
      label: slot, date: dateStr, national: nationalHit, prov, dateless,
      // E5 (inspection-batchE, user decision 2026-11-12): the 國 badge means
      // "this date came from the national page because the city had none" —
      // nationalHit alone drives it. natCorroborated (a national hit beside a
      // city date; 288 corpus events) no longer badges: the two portals'
      // agreement is corroboration, not a second witness (§3.6: 267 of 288
      // agree). A rule date carries no 國 badge either: the 建管處 files are
      // its source.
      case: provCase, anchored, ownerRecno,
      natCorroborated: (natCorroborated || nationalHit) && !byRule,
      slot_idx: CONSTRUCTION_CHAIN_SLOTS.indexOf(slot),
    });
  }
  return out;
}

// The width of a label before it is drawn: 1 em for a full-width character, 0.6 em for any other.
function labelWidth(text, size) {
  return [...String(text || "")].reduce((w, ch) => w + (ch.charCodeAt(0) > 255 ? size : 0.6 * size), 0);
}

// The sections of one node, side by side: one column for each section, the labels once at the left.
function calloutGrid(sections) {
  const labels = [...new Set(sections.flatMap(s => s.rows.map(r => r.label)))];
  const columns = sections.map(s => ({ head: `[${s.section || "本區"}]`, cells: labels.map(l => s.rows.find(r => r.label === l)) }));
  const widest = texts => Math.max(0, ...texts.map(t => labelWidth(t, 10)));
  // 14: the padding and the border of the box; 10: the gap between two columns
  const width = 14 + widest(labels) + columns.reduce((w, k) => w + 10 + widest([k.head, ...k.cells.map(r => r ? r.value : "—")]), 0);
  return { labels, columns, width };
}
function calloutGridHtml(sections) {
  const { labels, columns } = calloutGrid(sections);
  const head = `<span></span>` + columns.map(k => `<span class="impl-callout-section">${escapeHtml(k.head)}</span>`).join("");
  const cell = r => r ? `<b class="${r.changed ? "callout-diff" : ""}" title="${escapeHtml(r.tip || r.value)}">${escapeHtml(r.value)}</b>` : "<b>—</b>";
  const rows = labels.map((l, i) => `<span>${escapeHtml(l)}</span>` + columns.map(k => cell(k.cells[i])).join("")).join("");
  return `<div class="impl-callout-grid" style="grid-template-columns:repeat(${columns.length + 1},max-content)">${head}${rows}</div>`;
}

// Implementation summary rows for a record's callout (only populated fields).
// 4th row: non-empty 土地使用分區 values abbreviated and "/"-joined.
function buildImplCallout(impl) {
  impl = impl || {};
  const rows = [];
  for (const [key, label] of Object.entries(IMPLEMENTATION_CALLOUT_FIELDS)) {
    const v = impl[key];
    if (v !== undefined && v !== null && v !== "") rows.push({ label, value: String(v) });
  }
  const zones = [...new Set([impl.Landkind1, impl.Landkind2, impl.Landkind3]
    .filter(v => v !== undefined && v !== null && v !== "")
    .map(v => abbreviateZone(v)))];
  if (zones.length) rows.push({ label: "使用分區", value: zones.join("/") });
  return rows;
}

// Board step 39 (O29, folded into building-dates-on-the-graph): a section whose case states the figure of
// the whole unit (`base_area`) shows both figures — 基地面積 21,982（全區合計；A區 15,980） — with a tooltip
// naming both cases and their approval dates. The gate is the project: the box case and the area's own
// record (`implementation_by_area`) are cases of one project and name the same area; no per-case parcel
// list is read. A box whose figure is also its area's own needs no mark (大龍265 A區 5,710).
function markWholeUnitArea(p, cid, impl, nodeDate, rows) {
  const numBA = v => { const f = parseFloat(String(v == null ? "" : v).replace(/,/g, "")); return Number.isFinite(f) ? f : null; };
  const wholeBA = numBA((p.base_area || {}).value);
  const area = nodeAreaLabel(((p.links || {}).candidate_names || {})[cid] || "").slice(1, -1);
  if (wholeBA == null || !area) return rows;
  const own = (p.implementation_by_area || []).find(a => a.area === area);
  if (!own) return rows;
  const boxBA = numBA(impl.Base_Area), ownBA = numBA(own.Base_Area);
  if (boxBA == null || ownBA == null || Math.abs(boxBA - wholeBA) > 0.03 || Math.abs(ownBA - wholeBA) <= 0.03) return rows;
  return rows.map(r => r.label !== "基地面積" ? r : {
    ...r,
    value: `${r.value}（全區合計；${area} ${own.Base_Area}）`,
    tip: `${r.value}（全區合計）＝案${cid}（${nodeDate || "日不明"}）；${area} ${own.Base_Area}＝案${own.case_id}（${own.approved || "日不明"}）`,
  });
}

// Zone abbreviation: 第三種住宅區 → 住三, 第三之一種住宅區 → 住三之一,
// 第三種特定商業區 → 特商三, 住宅區(特) → 住特, 商三特(…) → 商三特,
// 道路用地 → 道路; unknown forms render verbatim.
function abbreviateZone(z) {
  let s = String(z).trim();
  const special = /\(特\)\s*$/.test(s);
  s = s.replace(/\([^)]*\)/g, "").trim();
  let m = s.match(/^第(.+?)種特定(.+?)$/);
  if (m) return "特" + zoneBase(m[2]) + m[1];
  m = s.match(/^第(.+?)種(.+?)$/);
  if (m) return zoneBase(m[2]) + m[1];
  m = s.match(/^(.+?)區$/);
  if (m) return zoneBase(m[1]) + (special ? "特" : "");
  if (s.endsWith("用地")) return s.slice(0, -2);
  return s;
}

function zoneBase(x) {
  x = String(x).replace(/區$/, "");
  return { "住宅": "住", "商業": "商", "工業": "工" }[x] || x;
}

// 相關連結 (debug toggle, default off): each city case_id resolves its display
// name via the fallback chain — anchored node's 案名 → links.case_milestones
// context ("里程碑 N 筆") → links.search_rejected stored case_name → ghost
// node case_name → raw case_id. The national link shows the anchor record's
// 案名. Primary link surface is the graph itself.
// D4c (2026-11-05): the never-approved classification is retired — a gazette
// family holds a gazette approval by construction.
const caseScheduleOf = (p, cid) => ((p.links || {}).case_schedules || {})[cid] || "";
// §10 per-track stage text: combined-track nodes whose 事業計畫/權利變換
// ordinals differ render "stage1/stage2" (事業計畫 first); uniform keeps the
// single form.
function perTrackStageText(n) {
  if ((n.track || "") !== "事業計畫、權利變換") return n.stage ? " " + n.stage : "";
  const s1 = n.stage_事業計畫 || n.stage || "";
  const s2 = n.stage_權利變換 || "";
  if (!s1 && !s2) return "";
  if (!s2 || s2 === s1) return s1 ? " " + s1 : "";
  return ` ${s1}/${s2}`;
}
// 已核准 is the default focus state — only exceptional schedules (已駁回/
// 施工中/自行撤回/已失效/審查中) render as badges. The city's search list writes
// an approved case as 已核准 or 已核定 (cache 2026-11-02: 739 / 14), so both
// are the default (refresh-case-status-and-drop-withdrawn-fields D6).
// 無 / NA mean the platform has no current state for the case: render them
// honestly as [無] / [NA] instead of silence (§7 viewer-UX).
// 完成成果備查 comes after 已完工 at the city; for a reader both mean that the building stands (finished-case-status D1).
const scheduleBadgeText = s => (!s || s === "已核准" || s === "已核定") ? "" : s === "無" ? " [無]" : s === "NA" ? " [NA]" : s === "完成成果備查" ? " [已完工]" : ` [${s}]`;

// D4b/c/d (inspection-batchD, user decision 2026-11-05). isDeadEnd lives in
// the D12 helper block (virtualChainPairs needs it); the dead-end badge reads
// it, and the 計畫與執行 filter uses it for the exclusive state below.

// D4d: the project's single 計畫與執行 state — construction first (the later
// fact), then the current node's own dead-end schedule, else the current
// node's exact track (事業計畫、權利變換 matches only its own option).
function execStateOf(p) {
  const st = constructionStage(p);
  if (st) return st.short;
  const cur = p.nodes.find(n => n.is_current);
  const cid = cur && cur.links && cur.links.taipei ? (cur.links.taipei[0] || "") : "";
  const sched = cid ? (((p.links || {}).case_schedules || {})[cid] || "") : "";
  if (isDeadEnd(sched)) return sched;
  return (cur || {}).track || "";
}

// (viewer-stage-chip-coverage) D4c (user decision 2026-11-05): the
// family-level chips are gone — a gazette approval proves the unit was
// approved, and an older case's state must not label the current approval.
// The list shows the dead-end state of the current node's OWN case only.
function deadEndChip(p) {
  const cur = p.nodes.find(n => n.is_current);
  const cid = ((cur || {}).links || {}).taipei ? (cur.links.taipei[0] || "") : "";
  const sched = cid ? ((p.links || {}).case_schedules || {})[cid] || "" : "";
  return isDeadEnd(sched) ? `<span class="deadend-chip">${sched}</span>` : "";
}

// (viewer-stage-chip-coverage) fmtCell: the record table renders for human
// reading — parcel lists as 、-joined prose; empty list/dict and absent values
// as an em dash. Display-time only; the payload stays verbatim.
function fmtCell(v) {
  if (v === null || v === undefined) return "—";
  if (Array.isArray(v)) return v.length ? v.join("、") : "—";
  if (typeof v === "object") {
    const keys = Object.keys(v);
    return keys.length ? keys.map(k => `${k}:${fmtCell(v[k])}`).join("、") : "—";
  }
  const s = String(v);
  return s === "" ? "—" : s;
}

// (fix-graph-timeline-order D2) the display form for execution dates: ISO
// internal -> the established slash-western display. Pure display-time.
function fmtDateReverse(text) {
  const m = String(text || "").match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
  return m ? `${m[1]}/${m[2]}/${m[3]}` : String(text || "");
}

// (viewer-stage-chip-coverage) fmtDate: every date renders ISO at display time,
// converting the two non-ISO source forms. The ROC rule matches
// urtpe/extract.to_iso (year < 1911 ⇒ +1911). Source strings stay verbatim in
// the data; this is a render-time rule. building-permit-adapter D5: an ROC
// year above the current 民國 year is a source typo, not a far-future date —
// 橋北574-1's 291.08.02 fabricated 2202; it renders verbatim with the
// date-range-warning class instead.
function currentRocYear() {
  const now = new Date();
  return now.getFullYear() - 1911;
}
function fmtDate(text) {
  const s = String(text || "").trim();
  let m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
  if (m) return `${m[1]}-${m[2].padStart(2, "0")}-${m[3].padStart(2, "0")}`;
  m = s.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/);           // Taipei slash
  if (m) return `${m[1]}-${m[2].padStart(2, "0")}-${m[3].padStart(2, "0")}`;
  m = s.match(/^(\d{2,3})\.(\d{1,2})\.(\d{1,2})$/);          // ROC dots
  if (m) {
    const y = parseInt(m[1], 10);
    if (y > currentRocYear()) return s;                      // out of range: verbatim
    return `${y < 1911 ? y + 1911 : y}-${m[2].padStart(2, "0")}-${m[3].padStart(2, "0")}`;
  }
  return s;                                                   // unrecognised: verbatim
}

// D12-BEGIN (add-virtual-node-ordering-and-chain — pure helpers, node-tested)
// D4b (2026-11-05): isDeadEnd lives inside the block — virtualChainPairs
// refuses any chain edge that starts at a dead-end schedule.
// 已撤銷 (revoke-dead-schedule, 2026-11-10): the platform's revoked state
// (header 業經本府撤銷核准, 7 corpus cases) — approved, then withdrawn by the
// government. Same dead set as the pipeline's _DEAD_SCHEDULES.
const isDeadEnd = s => s === "已失效" || s === "自行撤回" || s === "已駁回" || s === "已撤銷" || s === "無";
// Effective comparison key: real nodes use their ANCHORED case_id
// (links.taipei[0]); virtual nodes their own case_id; case-less real nodes
// yield "" (sorts first — "" < any case_id keeps the order strictly ascending).
// Ascending case_id == application-attempt order (YY序號), load-independent.
function effectiveCaseKey(n) {
  if (n.virtual) return n.case_id || "";
  const c = (n.links || {}).taipei || [];
  return c[0] || "";
}
// D2b (inspection-batchD, user decision 2026-11-05): the row's OWN-EVENT
// date. A 概要-track member reads 概要核准 → 申請概要 → 申請計畫; a plan-track
// member reads 核定 → 權變核定 → 申請計畫 → 申請權變 → 申請概要 — never the
// echoed 概要核准, which the city copies into every descendant case (吉林717:
// the whole triple carried the 概要's 2007/01/30). Same date or none:
// case_id ascending keeps the D12 attempt order as the tie-break.
// The platform writes 2016/09/12 and the gazette 2016-11-03, and as texts the
// first is the later one ('/' > '-'). So the date is given in the form of the
// gazette, like the execution dates in renderDetail (2026-12-25: 13 pairs of
// rows stood the wrong way round, 吉林717 for one).
function ownEventDate(n, project) {
  const ms = (n.virtual ? (n.milestones_taipei_case || n.milestones_national || {})
    : (((project || {}).links || {}).case_milestones || {})[effectiveCaseKey(n)]) || {};
  const first = labels => { for (const l of labels) { const v = ms[l]; if (v) return String(v).replace(/\//g, "-"); } return ""; };
  const outline = first(["概要核准日期", "申請概要日期", "申請計畫日期"]);
  if ((n.track || "") === "事業概要") return outline;
  const plan = first(["核定日期", "權變核定日期", "申請計畫日期", "申請權變日期", "申請概要日期"]);
  return plan || outline;
}
function _secTokenOf(m) {
  return areaTokenFromName(m.case_name) || m.area || "";
}
function compareClusterMembers(a, b) {
  if (!!a.date !== !!b.date) return a.date ? -1 : 1;   // dated members first
  const da = a.date || ownEventDate(a), db = b.date || ownEventDate(b);
  if (da !== db) return da < db ? -1 : 1;              // D2b: own-event date
  const ka = effectiveCaseKey(a), kb = effectiveCaseKey(b);
  if (ka !== kb) return ka < kb ? -1 : 1;              // D12 tie-break: attempt order
  return _secTokenOf(a).localeCompare(_secTokenOf(b), "zh-Hant");  // 區段 tie only
}
// Attempt-succession chain pairs: consecutive VIRTUAL members inside one
// cluster with matching 事業種類 (概要 vs 計畫 same-day pairs are parallel
// applications, not revisions — 吉林段676 09601260/09601262 stay unchained).
// §4 amendment (2026-11-04): virtual↔virtual only. A real↔virtual pair gains
// no chain edge — the orphan's only recno connector is the §4 dotted edge to
// its branch-off node; a chain edge would stack on it (67 pairs), flow the
// dead end onward to the row below (30, 南海段-687 393→11012301), or pick a
// wrong branch point (22), and the cluster's dated-first sort would read the
// approval as leading to the withdrawn application.
function virtualChainPairs(clusters) {
  const pairs = [];
  (clusters || []).forEach(c => {
    const ms = c.members || [];
    for (let i = 1; i < ms.length; i++) {
      const a = ms[i - 1], b = ms[i];
      if (!a.virtual || !b.virtual) continue;
      if ((a.track || "") !== (b.track || "")) continue;
      // D4b (inspection-batchD): no chain edge starts at a dead end — nothing
      // follows a closed case (已失效/自行撤回/已駁回; 36 of 48 corpus pairs).
      // E12 (inspection-batchE, 2026-11-12): 無 joins the set — a case the
      // platform holds no state for must not read as open. The pipeline's
      // TERMINAL/_DEAD sets stay unchanged (無 is missing, not terminal).
      if (isDeadEnd(a.schedule || a.case_schedule || "")) continue;
      pairs.push([a, b, c.stage]);
    }
  });
  return pairs;
}
function runScenarios(fx) {
  const out = { ordered: [], chainPairs: [] };
  (fx.clusters || []).forEach(c => out.chainPairs.push(...virtualChainPairs([c]).map(p => [{ case_id: p[0].case_id, virtual: p[0].virtual }, { case_id: p[1].case_id, virtual: p[1].virtual }, p[2]])));
  const single = fx.cluster ? [fx.cluster] : (fx.clusters || []);
  single.forEach(c => {
    const ms = (c.members || []).slice().sort(compareClusterMembers);
    out.ordered.push(ms.map(m => (m.virtual ? { case_id: m.case_id, virtual: true } : { recno: m.recno, virtual: false })));
  });
  if (!fx.clusters && fx.cluster) {
    out.chainPairs = virtualChainPairs([fx.cluster]).map(p => [{ case_id: p[0].case_id, virtual: p[0].virtual }, { case_id: p[1].case_id, virtual: p[1].virtual }, p[2]]);
  }
  return out;
}
// D12-END

function buildRelatedLinkLabels(p) {
  const links = p.links || {};
  const nodes = p.nodes || [];  const byCase = {};
  const harvested = links.candidate_names || {};
  // label-by-own-name (C7): the city's own harvested name labels the case; the
  // node's gazette 案名 is only the fallback — one node can anchor 2+ cases
  // (the area-split binding) and the gazette label cannot tell them apart
  // (吉林508's 11011241 shows without its -A區 suffix).
  for (const n of nodes) {
    const anchored = (n.links || {}).taipei || [];
    for (const cid of anchored) byCase[cid] = harvested[cid] || n.case_name || "";
  }
  // Ghost/virtual payloads carry the harvested real case names — they must be
  // consulted before the synthetic case_milestones label (里程碑 N 筆), or the
  // generic label wins and the real name never shows.
  for (const g of (links.orphan_nodes || [])) {
    if (!byCase[g.case_id] && g.case_name) byCase[g.case_id] = g.case_name;
  }
  for (const cid of (links.taipei || [])) {
    if (byCase[cid]) continue;
    const cn = links.candidate_names && links.candidate_names[cid];
    if (cn) {
      byCase[cid] = cn;
      continue;
    }
    const cm = links.case_milestones && links.case_milestones[cid];
    if (cm) {
      byCase[cid] = `里程碑 ${Object.keys(cm).length} 筆`;
      continue;
    }
    const sr = links.search_rejected && links.search_rejected[cid];
    if (sr) {
      byCase[cid] = sr;
      continue;
    }
  }
  // label-by-own-name (C10): the 國 label is the national page's own 案名
  // (links.twur_name, the page <title>) — the portal names the project by its
  // first 擬訂 case; the current node's gazette name is only the fallback.
  const anchor = nodes.find(n => n.is_current) || nodes[nodes.length - 1] || {};
  return { byCase, anchorName: links.twur_name || anchor.case_name || "" };
}

function renderRewards(project) {
  if (!project.rewards || Object.keys(project.rewards).length === 0) return "";
  return renderObjectCard("獎勵資料", "taipei", "北", project.rewards, REWARD_LABELS);
}

function renderMilestones(project, nodes) {
  const links = project.links || {};
  const national = links.milestones_national || {};
  const taipei = links.milestones_taipei || {};
  const twurUrl = links.twur || "";

  let html = "";

  // National portal milestones (推動歷程)
  // E6 (inspection-batchE, user decision 2026-11-12): the card's 國 badges
  // link to the national page — a badge that names a portal must open it.
  // The per-row badge on a 使用核發日期 row follows the graph badge's rule
  // (E5): a corroborated row (the city holds 使照 too) carries no badge —
  // the portals' agreement is not a second witness.
  if (Object.keys(national).length > 0) {
    const cityUlic = (links.milestones_taipei || {})["使照核發日期"];
    const vmView = twurUrl.match(/view\/(\d+)/);
    const viewTitle = vmView ? `view/${vmView[1]}` : "都市更新入口網";
    const badgeLink = `<a class="milestone-badge national" href="${escapeHtml(twurUrl)}" target="_blank" rel="noopener" title="${escapeHtml(viewTitle)}">國</a>`;
    html += `<details class="milestone-card" open>
      <summary class="milestone-summary">
        <span class="milestone-title">推動歷程 (國土署)</span>
        ${twurUrl ? badgeLink : `<span class="milestone-badge national">國</span>`}
      </summary>
      <dl class="milestone-list">`;
    for (const [label, date] of Object.entries(national)) {
      const corroborated = label === "使用核發日期" && !!cityUlic;
      html += `<div class="milestone-row">
        <dt class="milestone-label">${escapeHtml(label)}</dt>
        <dd class="milestone-date">${escapeHtml(fmtDate(date))}</dd>
        ${corroborated || !twurUrl
          ? `<span class="milestone-badge national">國</span>`
          : badgeLink}
      </div>`;
    }
    html += `</dl></details>`;
  }

  // Taipei platform milestones (階段辦理過程)
  if (Object.keys(taipei).length > 0) {
    html += `<details class="milestone-card" open>
      <summary class="milestone-summary">
        <span class="milestone-title">階段辦理過程 (台北市)</span>
        <span class="milestone-badge taipei">北</span>
      </summary>
      <dl class="milestone-list">`;
    for (const [label, date] of Object.entries(taipei)) {
      html += `<div class="milestone-row">
        <dt class="milestone-label">${escapeHtml(label)}</dt>
        <dd class="milestone-date">${escapeHtml(fmtDate(date))}</dd>
        <span class="milestone-badge taipei">北</span>
      </div>`;
    }
    html += `</dl></details>`;
  } else if (twurUrl) {
    // Progressive loading placeholder for Taipei data
    html += `<details class="milestone-card milestone-placeholder">
      <summary class="milestone-summary">
        <span class="milestone-title">階段辦理過程 (台北市)</span>
        <span class="milestone-badge taipei">北</span>
      </summary>
      <div class="milestone-placeholder-content">
        資料未取得 · <a href="${escapeHtml(twurUrl)}" target="_blank" rel="noopener">前往入口網查看</a>
      </div>
    </details>`;
  }

  return html;
}

// ---------- the patched values (patched-values-on-the-page, design D5 and D6) ----------
// window.PATCHED_VALUES says which values of the gazette were corrected before they came here. Each check that fails gives no
// mark and no error, and a value without a mark is not "as printed": nothing here may say so.
const PATCH_KIND = { auto_fix: "自動修正", ledger: "人工修正", completion: "由另一期核定表補全", recovery: "由市府網站查詢補全" };
// What the gazette prints in a cell of its own. Everything else is what our reader took from such a cell.
const PRINTED_FIELDS = ["case_name", "date", "district", "land", "implementer", "planner"];
const approvalKey = n => `${n.date}|${n.case_name}`;

// approval -> field -> its changes in their order. The changes that name no field stand under "".
function readPatches(payload, file) {
  const out = new Map();
  if (!file || !Array.isArray(file.entries) || !payload.generated_at || file.generated_at !== payload.generated_at) return out;
  const nodes = new Map();         // null: two approvals have this 案名 and date
  for (const n of payload.projects.flatMap(p => p.nodes)) nodes.set(approvalKey(n), nodes.has(approvalKey(n)) ? null : n);
  for (const e of file.entries) {
    if (!e || !nodes.get(approvalKey(e))) continue;
    const fields = out.get(approvalKey(e)) || new Map(), field = e.field || "";
    out.set(approvalKey(e), fields.set(field, [...(fields.get(field) || []), e]));
  }
  for (const [key, fields] of out) for (const [field, steps] of fields) {
    if (field && JSON.stringify(steps[steps.length - 1].new) !== JSON.stringify(nodes.get(key)[field])) fields.delete(field);
  }
  return out;
}

// The mark of one field of an approval, or "". A <details> opens with a click, a key and a tap, and it opens inside its
// cell, because the table scrolls sideways and would cut off a box above it.
function patchMark(patches, n, field, of = "") {
  const steps = (patches.get(approvalKey(n)) || new Map()).get(field);
  if (!steps) return "";
  const first = steps[0], now = steps[steps.length - 1].new, long = typeof now === "string" && now.length > 12;
  const kind = of + [...new Set(steps.map(e => PATCH_KIND[e.source] || "修正"))].join("、");
  const said = PRINTED_FIELDS.includes(field) ? "核定表印為" : "由核定表讀得", empty = fmtCell(first.original) === "—";
  const known = steps.every(e => e.original_recorded);
  const before = !known ? "原本的值沒有紀錄" : empty ? `${said}空白` : `${said}「${fmtCell(first.original)}」`;
  const tip = `${kind}：${before}${field ? `，本站採用「${fmtCell(now)}」` : ""}`;
  const [shown, lacks] = long && typeof first.original === "string" ? differingPart(now, first.original) : [escapeHtml(fmtCell(first.original)), ""];
  const beforeHtml = !known || empty ? before : `${said}「${shown}」${lacks}`;
  return `<details class="patched"><summary title="${escapeHtml(tip)}">修正</summary><div><b class="kind-of">${escapeHtml(kind)}</b><br>${beforeHtml}${field ? `<br>本站採用「${escapeHtml(fmtCell(now))}」` : ""}</div></details>`;
}

function init() {
  const meta = document.getElementById("meta");
  const list = document.getElementById("list");
  const filter = document.getElementById("filter");
  const filters = document.getElementById("filters");
  const rcount = document.getElementById("rcount");

  if (!window.PROJECTS || !window.PROJECTS.projects) {
    meta.textContent = "未載入資料（缺少 projects.data.js）";
    return;
  }
  // The one gate of the applications (viewer/applications.js): without their data every line below does what it did.
  const withApps = hasApplications(), own = window.APPLICATIONS || null, stamp = window.APPLICATIONS_STAMP || null;
  const projects = withApps ? mergeRows(window.PROJECTS, own) : window.PROJECTS.projects;
  const total = projects.length;
  const patches = readPatches(window.PROJECTS, window.PATCHED_VALUES);
  if (withApps) {
    document.body.classList.add("with-applications");
    const stale = document.getElementById("stale");
    stale.textContent = ageWarning(own, stamp, Date.now());
    stale.hidden = !stale.textContent;
  }
  if (withApps) {
    document.title = document.getElementById("title").textContent = PAGE_TITLE;
    meta.innerHTML = headerLines(window.PROJECTS, own, stamp, projects);
    closeCountBlock(meta);
    // index.html says 專案 in these two places, and the page of the approvals alone keeps it.
    document.getElementById("filter").placeholder = "搜尋單元（地號、行政區、實施者…）";
    document.getElementById("detail").innerHTML = `<div class="empty">← 從左側選擇一個單元</div>`;
  } else meta.textContent = `${window.PROJECTS.counts.projects} 個專案 / ${window.PROJECTS.counts.records} 筆記錄` +
    ` · 統計至 ${window.PROJECTS.published_date || window.PROJECTS.generated_at || ""}`;

  const sel = { district: new Set(), year: new Set(), track: new Set(), stage: new Set(), group: new Set(), step: new Set(), flag: new Set() };
  const view = { kinds: { approval: true, review: true, ended: false }, order: "date" };   // the kinds of row and their order
  const districts = [...new Set(projects.map(p => p.district))].sort();
  const years = [...new Set(projects.flatMap(p => p.nodes.map(n => n.date.slice(0, 4))))]
    .sort((a, b) => (a < b ? 1 : -1));
  const DIMS = [
    { key: "district", label: "地區", options: districts, box: "共用" },
    { key: "year", label: withApps ? "核定年度" : "年度", options: years, box: "核定" },
    { key: "track", label: "事業種類", options: TRACK_ORDER, box: "共用" },
    // D4d (user decision 2026-11-05): 計畫與執行 — every project matches at
    // most one state (construction > dead end > exact current-node track);
    // 其他/都市更新計畫 dropped from 事業種類 (0 nodes each).
    { key: "stage", label: "計畫與執行", options: ["建照", "開工", "使照", "已失效", "自行撤回", "已駁回", "事業概要", "事業計畫", "事業計畫、權利變換", "權利變換"], box: "核定" },
  ];

  if (withApps) DIMS.push(...applicationDims(projects, own));

  let showKinds = () => {};
  const dropdowns = filterDropdowns(DIMS, sel, key => {
    // a status that only the hidden units have must not give an empty list
    if (key === "group" && !view.kinds.ended && [...sel.group].some(g => g !== "review")) {
      view.kinds.ended = true;
      showKinds();
    }
    renderList();
  });
  if (withApps) showKinds = applicationBar(filters, DIMS, dropdowns, projects, view, () => renderList());
  else filters.append(...dropdowns);

  // One row is selected. The harnesses call renderDetail with a project of the payload; its row has the applications.
  const rowKey = p => isUnit(p) ? rowHash(p) : p.project_id;
  const rowOf = p => (withApps && !p.apps && projects.find(r => r.project_id === p.project_id)) || p;
  let activeKey = null, shownRows = [];
  const ROW_H = 64; // app.css .item padding + 2 rows; the harness's offsetHeight stub agrees

  function matches(p) {
    if (withApps && !passesApplicationFilters(p, sel)) return false;
    if (isUnit(p) && (sel.year.size || sel.stage.size)) return false;
    if (sel.district.size && !sel.district.has(p.district)) return false;
    if (sel.year.size) {
      const yrs = new Set(p.nodes.map(n => n.date.slice(0, 4)));
      let hit = false;
      sel.year.forEach(y => { if (yrs.has(y)) hit = true; });
      if (!hit) return false;
    }
    if (sel.track.size) {
      const trs = new Set((isUnit(p) ? p.apps : p.nodes).map(n => n.track));
      let hit = false;
      sel.track.forEach(t => { if (trs.has(t)) hit = true; });
      if (!hit) return false;
    }
    if (sel.stage.size) {
      if (!sel.stage.has(execStateOf(p))) return false;
    }
    const q = filter.value.trim();
    if (q) {
      const hay = `${p.project_id} ${p.district} ${p.section} ${p.implementer} ${p.name} ${p.member_recnos.join(" ")}${withApps ? " " + applicationTexts(p) + " " + uidTexts(p, q) : ""}`;
      if (!hay.includes(q)) return false;
    }
    return true;
  }

  function renderList() {
    // Sort by the 現況 record's recno, ascending.
    const curRecno = p => {
      const cur = p.nodes.find(n => n.is_current);
      return cur ? cur.recno : Number.MAX_SAFE_INTEGER;
    };
    const fit = projects.filter(matches);
    const shown = withApps ? inOrder(fit.filter(p => view.kinds[rowKind(p)]), view.order, curRecno)
      : fit.sort((a, b) => curRecno(a) - curRecno(b));
    shownRows = shown;
    // ... each item carries a 2-char construction stage chip: the latest of
    // 建照/開工/使照 (使照 falls back to the national 使用核發日期).
    const stageChip = p => {
      const st = constructionStage(p);
      return st ? `<span class="stage-badge" style="color:${st.color}">${st.short}</span>` : "";
    };
    if (withApps) {
      rcount.innerHTML = `顯示 ${shown.length.toLocaleString("en")} / ${total.toLocaleString("en")}` +
        (fit.length > shown.length ? `<br><button type="button" class="linkish" id="show-hidden">另有 ${(fit.length - shown.length).toLocaleString("en")} 個符合，但類型未勾選</button>` : "") +
        (sel.year.size || sel.stage.size ? "<br>核定條件只適用於核定單元" : "");
      const more = document.getElementById("show-hidden");
      if (more) more.onclick = () => { fit.forEach(p => { view.kinds[rowKind(p)] = true; }); showKinds(); renderList(); };
    } else rcount.textContent = `顯示 ${shown.length} / ${total}`;
    // windowed-list: render only the rows near the viewport. The window
    // helper is written for both lists (the dashboard's drill-down calls it
    // too). The spacer divs hold the full list height, so the scrollbar
    // never jumps; scrolling re-renders the window around the new offset.
    const makeItem = p => {
      const el = document.createElement("div");
      el.className = "item" + (isUnit(p) ? " unit" : "") + (rowKey(p) === activeKey ? " active" : "");
      // split-unit-figures: `base_area` names what the figure belongs to, "5041.0 (A區+B區)"
      const area = p.base_area?.value ?? p.implementation?.Base_Area;
      const areaOf = area && p.base_area?.of ? ` (${escapeHtml(p.base_area.of.join("+"))})` : "";
      const areaStyle = area ? getBaseAreaStyle(area) : null;
      const areaHtml = area && areaStyle
        ? ` · 基地面積 <span style="color:${areaStyle.color};font-weight:${areaStyle.fontWeight}">${escapeHtml(area)}</span>${areaOf}`
        : area ? ` · 基地面積 ${escapeHtml(area)}${areaOf}` : "";
      const orphanCount = ((p.links || {}).orphan_nodes || []).length;
      // viewer-url-writeback-keyboard: the item is focusable and keyboard-
      // activatable (Enter/Space route to the same select as the click), and
      // the selection is written to the URL so a reader can copy it out.
      el.setAttribute("tabindex", "0");
      el.setAttribute("role", "button");
      el.innerHTML = withApps ? rowHtml(p, stageChip(p) + deadEndChip(p), areaHtml) : `<div class="pid"><span class="chip" style="background:${districtColor(p.district)}"></span>${escapeHtml(p.project_id)}${stageChip(p)}${deadEndChip(p)}</div>
        <div class="cnt">${p.member_recnos.length}${orphanCount ? `(+${orphanCount})` : ""} 筆 · ${escapeHtml(p.implementer)}${areaHtml}</div>`;
      el.onclick = () => selectItem(p);
      el.addEventListener("keydown", (ev) => {
        // Enter and Space activate, exactly as a click does (role="button"
        // semantics). Other keys do nothing.
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          selectItem(p);
        }
      });
      return el;
    };
    renderWindowedList(list, shown, makeItem, ROW_H, withApps ? "沒有符合條件的單元" : "沒有符合條件的專案");
  }

  // viewer-url-writeback-keyboard: one select path for click, Enter and
  // Space. The write is a replaceState — a selection is not a page view; a
  // push per click would drown the back button. Exposed for the smoke
  // harness so it can pin the key-activation and write semantics.
  function selectItem(p) {
    p = rowOf(p);
    activeKey = rowKey(p);
    renderList();
    renderDetail(p);
    try {
      (typeof context !== "undefined" && context.history
        ? context.history : window.history).replaceState(
          null, "", rowHash(p));
    } catch (e) { /* the smoke harness's history is a stub; selection stands */ }
  }
  if (typeof window !== "undefined") window.__selectItem = selectItem;

  function renderDetail(p) {
    p = rowOf(p);
    const detail = document.getElementById("detail");
    const nodes = byDateNodes(p.nodes);
    // §5.2 virtual orphan nodes: harvested name → stage/track (+node_date when
    // the platform records an approval date). Undated named orphans join their
    // stage cluster tagged (未核定) instead of the interim column.
    const orphans = (p.links || {}).orphan_nodes || [];
    const drawn = orphans
      .filter(g => g.case_name && g.stage && g.track)
      .map(g => ({
        recno: "v" + g.case_id,
        date: g.node_date || "",
        undated: !g.node_date,
        stage: g.stage,
        track: g.track,
        area: "",
        is_current: false,
        virtual: true,
        case_id: g.case_id,
        case_name: g.case_name,
        schedule: g.schedule || "",
        // D1 (inspection-batchD): the orphan's per-case dict is the Taipei
        // ashx data — renamed milestones_national → milestones_taipei_case
        // (name wrong, data right). Read the new key, fall back to the old
        // for payloads not yet re-emitted.
        links: { taipei: [g.case_id], milestones_taipei_case: g.milestones_taipei_case || g.milestones_national || {}, milestones_national: {}, milestones_taipei: {} },
        milestones_taipei_case: g.milestones_taipei_case || g.milestones_national || {},
        app: applicationOf(p, g.case_id),
      }))
      .concat(applicationNodes(p));
    // with applications the zones of one plan are one circle, and `zones` holds their applications
    const virtualNodes = withApps ? joinZones(p, drawn) : drawn;
    // §4: nameless 孤 anchors with no stage/track render no row (§4 decision 4 —
    // the 3 current nameless anchors are §8 defects removed by wave 3b).
    const columns = {};
    nodes.forEach(n => {
      const col = `${n.track}${n.area ? "（" + n.area + "區段）" : ""}`;
      columns[col] = (columns[col] || 0) + 1;
    });
    virtualNodes.forEach(v => {
      const col = v.track;
      columns[col] = (columns[col] || 0) + 1;
    });
    // Sort columns by track position (left -> middle -> right), then by area
    const colKeys = Object.keys(columns).sort((a, b) => {
      const trackA = a.split("（")[0];
      const trackB = b.split("（")[0];
      const posDiff = trackPosition(trackA) - trackPosition(trackB);
      if (posDiff !== 0) return posDiff;
      return a.localeCompare(b);
    });
    const colOf = n => {
      const c = `${n.track}${n.area ? "（" + n.area + "區段）" : ""}`;
      return colKeys.indexOf(c);
    };

    // Timeline rows: §5.2.6 stage-key clusters — approvals group by 第N次
    // within the family (base real node first, splits by 區段, undated last);
    // execution events interleave by date. Cluster date = real member's date,
    // else min(dated); undated-only clusters sort to the end.
    const events = buildConstructionChain(p).map(e => withLicence(p, e));
    const stageClusters = {};
    const clusterOfStage = stage => stageClusters[stage] ||
      (stageClusters[stage] = { stage, members: [] });
    nodes.forEach(n => clusterOfStage(n.stage).members.push(n));
    virtualNodes.forEach(v => clusterOfStage(v.stage).members.push(v));
    const secOf = m => areaTokenFromName(m.case_name) || m.area || "";
    const clusters = Object.values(stageClusters).map(c => {
      c.members.sort(compareClusterMembers);  // D12: case_id attempt order
      const real = c.members.find(m => !m.virtual && m.date);
      const dated = c.members.map(m => m.date).filter(Boolean).sort();
      c.clusterDate = real ? real.date : (dated[0] || "(未核定)");
      c.effDate = c.clusterDate === "(未核定)" ? "9999-12-31" : c.clusterDate;
      c.undatedCount = c.members.filter(m => !m.date).length;
      return c;
    }).sort((a, b) => (a.effDate < b.effDate ? -1 : a.effDate > b.effDate ? 1 : 0));
    // D12 Amendment 3 (603 exploration): family-wide case_id interleave —
    // all members (real + virtual) flatten into ONE row sequence by effective
    // case_id ascending, reproducing the 相關連結 order; cluster bands/chips
    // still render around each member via its stage cluster membership.
    // fix-row-order-tiebreak-and-view-badges D1: two real nodes sharing one
    // case_id used to tie-break on String(recno) — and 編號 is a newest-first
    // coordinate, so the newer gazette row rendered ABOVE the older one
    // (corpus: 30 of 39 same-case groups inverted; reported on 關渡段二小段-303:
    // node 5 (2026-09-30) above node 669 (2020-07-28)). The tie-break now
    // compares node dates ascending first; the recno comparison decides only
    // between equal-or-absent dates. Cross-key order is untouched — the 603
    // pinned interleave and the 336 target never reach this layer.
    // One key for the order of the rows and for the execution dates between them.
    const rowDate = m => m.date || ownEventDate(m, p) || fmtDate((m.app || {}).applied);
    const byRowDate = [...nodes, ...virtualNodes]
      .slice()
      .sort((a, b) => {
        // D2b (2026-11-05): own-event date first; case_id (D12) breaks ties
        // and orders the undated tail. Supersedes the case_id-first interleave.
        const da = rowDate(a), db = rowDate(b);
        if (da !== db) return da < db ? -1 : 1;
        const ka = effectiveCaseKey(a), kb = effectiveCaseKey(b);
        if (ka !== kb) return ka < kb ? -1 : 1;
        return String(a.recno).localeCompare(String(b.recno));
      });
    const allMembers = withApps ? placeUndated(byRowDate, rowDate, effectiveCaseKey) : byRowDate;
    const sortedEvents = events
      .map(e => ({ kind: "event", date: String(e.date).replace(/\//g, "-"), e }))
      .sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
    const timeline = [];
    let ei = 0;
    for (const m of allMembers) {
      // fix-undated-orphan-order D1 (image 2026-11-10): the interleave
      // key must be the SAME key the allMembers sort used — m.date, else the
      // member's own event key. The old `|| cluster.effDate` leaked the
      // cluster's sort sentinel into the interleave: an undated orphan in a
      // dated cluster read as the cluster's date (北投區-桃源段四小段-424-8:
      // orphan in the 變更 cluster read 2026-09-29, so 建照 2021/10/28 and
      // 開工 2022/07/27 interleaved ABOVE recno 615's 2021-01-12 approval;
      // an undated-only cluster read "9999-12-31" and every event landed
      // above it — corpus 8 projects, 22 inverted pairs). The row order says
      // one thing, the event positions another; one key for both.
      const mDate = rowDate(m);
      while (ei < sortedEvents.length && sortedEvents[ei].date < mDate) {
        timeline.push(sortedEvents[ei++]);
      }
      timeline.push({ kind: "approval", date: mDate, n: m, undated: !m.date });
    }
    while (ei < sortedEvents.length) timeline.push(sortedEvents[ei++]);

    // §5.3.1 content-addressed pitch: node rows 64px, execution-event rows 32px.
    // §3: an execution event that follows an approval starts ½ node row (32px)
    // under the nearest approval node directly above it; event→approval keeps the
    // full 64px clearance so badge strips do not touch.
    const rowYs = [];
    let rowAcc = PAD;
    timeline.forEach((t, i) => {
      if (i > 0) {
        const prev = timeline[i - 1];
        rowAcc += prev.kind === "approval" && t.kind === "event"
          ? NODE_ROW / 2          // §3: event starts ½ row under the approval above it
          : prev.kind === "event" && t.kind === "event"
            ? EVENT_ROW           // event→event stays 32px
            : NODE_ROW;           // event→approval keeps full 64px clearance; approval→approval 64px
      }
      rowYs[i] = rowAcc;
    });
    const contentH = rowAcc + (timeline.length ? (timeline[timeline.length - 1].kind === "approval" ? NODE_ROW : EVENT_ROW) : 0) - PAD;

    const hasEvents = events.length > 0;
    const eventColX = PAD + colKeys.length * COL_W + COL_W / 2;

    // §4: orphans take their own timeline row, interleaved with recno nodes by
    // the D12 case_id order. Named orphans are virtual nodes already in
    // `timeline`; nameless 孤 anchors with no date render no row (the 3 current
    // nameless anchors are §8 defects removed by wave 3b). "Between 2 recnos"
    // and "nearest recno" read the RENDERED ROWS, not dates: an undated orphan
    // has no date of its own (11012301 applies 2021-12-29, withdraws, renders
    // between 734@2019 and 393@2022 by case_id interleave), so a date test can
    // never fire for it (corpus: 30 orphans row-between but undated, 7 dated).
    const orphanSources = {};
    const orphanDots = []; // {from: orphanRecno, to: nearestRecno}
    // nearest recno node ROW directly above the orphan's row (its branch-off
    // point — 11012301 branches from 734, not from the later 393 it was filed
    // against), or directly under when no recno row sits above.
    const nearestRecnoRowAbove = (i) => {
      for (let j = i - 1; j >= 0; j--) {
        if (timeline[j].kind === "approval" && !timeline[j].n.virtual) return timeline[j].n;
      }
      return null;
    };
    const nearestRecnoRowUnder = (i) => {
      for (let j = i + 1; j < timeline.length; j++) {
        if (timeline[j].kind === "approval" && !timeline[j].n.virtual) return timeline[j].n;
      }
      return null;
    };
    // does the orphan's row sit between 2 recno rows in the same swimlane?
    const orphanBetweenRecnos = (v, i) => {
      const above = nearestRecnoRowAbove(i);
      if (!above) return false;
      for (let j = i + 1; j < timeline.length; j++) {
        const t = timeline[j];
        if (t.kind !== "approval" || t.n.virtual) continue;
        return colOf(t.n) === colOf(above) && colOf(t.n) === colOf(v);
      }
      return false;
    };

    const posRaw = {};
    const evPosRaw = {};
    timeline.forEach((t, i) => {
      if (t.kind === "approval") {
        let x = PAD + colOf(t.n) * COL_W + COL_W / 2;
        if (t.n.virtual && orphanBetweenRecnos(t.n, i)) x += NODE_ROW / 2; // §4: 32px right shift when its row sits between 2 recno rows of the same swimlane
        posRaw[t.n.recno] = { x, y: rowYs[i] };
        if (t.n.virtual) {
          for (const cid of (t.n.zones || [t.n]).map(a => a.case_id)) {
            if (!t.n.added || !orphanSources[cid]) orphanSources[cid] = t.n.recno;
          }
          const to = nearestRecnoRowAbove(i)
            // D4b (user decision 2026-11-05): the under-fallback must not point
            // out of a closed case — a dead-end orphan above every recno row
            // renders with no dotted edge (160 corpus edges removed; the
            // up-edges INTO a dead end stay, 78).
            || (!isDeadEnd(t.n.schedule || t.n.case_schedule || "") ? nearestRecnoRowUnder(i) : null);
          if (to) orphanDots.push({ from: t.n.recno, to: to.recno });
        }
      } else {
        evPosRaw[t.e.label] = { x: eventColX, y: rowYs[i] };
      }
    });

    // Callout selection: first carrying record + diff-triggered records only.
    // 使用分區 diffs compare as a SET (order-insensitive, post-dedupe).
    const normForCompare = (label, value) =>
      label === "使用分區" ? value.split("/").sort().join("/") : value;
    const callouts = [];
    let firstCarrier = true;
    // joined-node-section-callouts E7 (user decision 2026-11-12): a joined
    // node renders ONE BOX PER SECTION — the diff marker compares within a
    // section across nodes, never across sections. The box header is the
    // label of the case's 北 badge; the comparison follows the part itself
    // (casePartKey; a case with no label is its own section).
    const partOf = cid => {
      const nm = ((p.links || {}).candidate_names || {})[cid] || "";
      return { section: nodeAreaLabel(nm).slice(1, -1), key: casePartKey(nm) };
    };
    // The values each part had last. It lives outside the loop: from 2026-11-13 to 2026-12-23
    // it was made again for every node, so no later record ever showed a changed value.
    const prevSection = {};
    nodes.forEach(n => {
      if (!n.implementation) return;
      const byCase = n.implementation_by_case || null;
      const sections = byCase
        ? Object.entries(byCase).map(([cid, impl]) => ({ ...partOf(cid), rows: markWholeUnitArea(p, cid, impl, n.date, buildImplCallout(impl)) }))
        : [{ ...partOf((n.implementation || {}).case_id || ((n.links || {}).taipei || [])[0] || ""),
             rows: markWholeUnitArea(p, (n.implementation || {}).case_id || ((n.links || {}).taipei || [])[0] || "", n.implementation, n.date, buildImplCallout(n.implementation)) }];
      let anyChanged = false;
      const built = sections.map(sec => {
        const rows = sec.rows.map(r => ({
          label: r.label,
          value: r.value,
          tip: r.tip,
          changed: !!(prevSection[sec.key] !== undefined
                      && prevSection[sec.key][r.label] !== undefined &&
                      normForCompare(r.label, prevSection[sec.key][r.label]) !== normForCompare(r.label, r.value)),
        }));
        if (rows.some(r => r.changed)) anyChanged = true;
        prevSection[sec.key] = {};
        rows.forEach(r => { prevSection[sec.key][r.label] = r.value; });
        return { ...sec, rows };
      });
      if (firstCarrier || anyChanged) callouts.push({ n, sections: built, rows: built[0].rows });
      firstCarrier = false;
    });
    // The comparison above keeps the order of the payload. With applications the reader sees the zones in the order of the table and the cards.
    const zoneOrder = cids => inZones(p, cids.map(cid => ({ case_id: cid }))).map(a => a.case_id);
    if (withApps) callouts.forEach(c => {
      const ids = Object.keys(c.n.implementation_by_case || {});
      if (ids.length > 1) c.sections = zoneOrder(ids).map(cid => c.sections[ids.indexOf(cid)]);
    });

    // The texts of the graph. The width of the canvas and the drawing read them from here, so a label
    // can never be longer than the canvas knows.
    const nodeText = (n) => {
      const secTok = areaTokenFromName(n.case_name);
      const cases = !withApps ? "" : n.virtual ? `${n.zones ? "" : ` · ${n.case_id}`}${casesOf(n).some(a => isJoined(p, a)) ? " · 人工併入" : ""}`
        : ((n.links || {}).taipei || []).some(cid => { const a = applicationOf(p, cid); return a && isLate(p, a); }) ? "　更新審議辦理情形仍列審議中" : "";
      return {
        title: n.app ? `${bothStages(n)} · ${circlePhrase(p, n)}` : n.virtual
          ? `${n.undated ? "(未核定) " : ""}${withApps ? bothStages(n) : n.stage}${scheduleBadgeText(n.schedule)}`
          : `${n.recno} · ${n.date}${perTrackStageText(n)}${scheduleBadgeText(caseScheduleOf(p, ((n.links || {}).taipei || [])[0]))}`,
        sub: `${n.track}${n.area ? `（${n.area}區段）` : secTok ? `（${secTok}）` : ""}${cases}`,
      };
    };
    const permit = (p.links || {}).permit || null;
    const eventText = (e) => `${e.label}：${e.dateless ? "" : fmtDateReverse(e.date)}` +
      (!withApps && e.label === "使照核發日期" && permit && permit.permit_no
        ? `　執照${permit.permit_no}${permit.date ? `（${fmtDateReverse(permit.date)}）` : ""}` : "");

    // reach: where the longest label ends. The label of an execution date can name a permit, and the
    // canvas cut that off in 92 projects (connect-change-boxes).
    const reach = Math.max(0,
      ...[...nodes, ...virtualNodes].filter(n => posRaw[n.recno]).map(n => posRaw[n.recno].x + 14 +
        Math.max(labelWidth(nodeText(n).title, 10), labelWidth(nodeText(n).sub, 9), nodeBadgeRowWidth(n, p))),
      ...events.map(e => eventColX + 11 + Math.max(labelWidth(eventText(e), 11), labelWidth(e.prov, 9))));
    let svgH = PAD * 2 + contentH;
    callouts.forEach(c => {
      svgH = Math.max(svgH, posRaw[c.n.recno].y + 84);
    });

    // ---------- callout box sizing (content-driven, then gutter clamp) ----------
    // fix-callout-wrap-height D2 (image 2026-11-10): ONE width model for the
    // box width AND the box height. The browser wraps a value by WIDTH (CJK ≈
    // 10px, ASCII ≈ 5px at 10px font, measured against the rendered corpus:
    // max error 3.3px over 975 distinct strings); the old height heuristic
    // (value.length > 20) guessed by LENGTH, so 事業計畫及權利變換計畫 (11 chars)
    // wrapped while a 21-char number stayed on one line — the box then cut the
    // value's second line (玉泉452-2) and rode its border over the text
    // (通化336 image 4). cjkUnits counts one CJK char = 1 unit, ASCII = ½.
    const cjkUnits = (s) => {
      const t = String(s || "");
      const cjk = (t.match(/[^\x00-\x7F]/g) || []).length;
      return cjk + (t.length - cjk) * 0.5;
    };
    const cjkWidth = (s) => String(s).replace(/[一-鿿぀-ヿ〇-〿]/g, "  ").length;
    const labelRectOf = (n) => {
      const q = pos[n.recno];
      const head = n.app ? nodeText(n).title : `${n.virtual ? "" : n.recno + " · "}${n.date}${n.stage ? " " + n.stage : ""}`;
      const areaTxt = n.area ? `（${n.area}區段）` : "";
      const schedTxt = n.virtual
        ? ""
        : scheduleBadgeText(caseScheduleOf(p, ((n.links || {}).taipei || [])[0]));
      const w = cjkWidth(head) + areaTxt.length * 11 + schedTxt.length * 6.5 + 14 + 12;
      return { x: q.x + 14, y: q.y - 30, w, h: 50 };
    };
    // the box width: the widest row's label-at-natural-width + value.
    // joined-node-section-callouts E9 (user decision 2026-11-12): NO cap — a
    // callout row is one line whatever the value; the gutter takes the widest
    // box and the SVG grows with it. The D2 wrap-height model retired: it
    // existed to predict wrapping that no longer happens. Measured
    // 2026-11-13 (675-payload): 1,426 callouts, 739 wrapped under the old
    // cap, the widest value ~302 px.
    const implBoxW = (c) => {
      if (c.sections.length > 1) return Math.max(CALLOUT_MIN_W, calloutGrid(c.sections).width);
      const sections = c.sections;
      const w = Math.max(...sections.flatMap(sec =>
        sec.rows.map(r => 8 + cjkUnits(r.label) * 10 + 6 + cjkUnits(r.value) * 10)));
      return Math.max(CALLOUT_MIN_W, w + CALLOUT_PAD);
    };
    // one line per row, plus the line of the headers when the sections stand side by side.
    const implBoxH = (c) => c.sections.length > 1
      ? (calloutGrid(c.sections).labels.length + 1) * 14 + 6
      : c.sections[0].rows.length * 14 + 6;

    callouts.forEach(c => {
      c.boxW = implBoxW(c);
      c.boxH = implBoxH(c);
    });

    // gutter width = widest callout box (0 when no callouts)
    const gutterW = callouts.length ? Math.max(...callouts.map(c => c.boxW)) : 0;

    // The gutter takes the free space of the minimum width first, and the canvas grows only when the
    // gutter, the graph and its longest label do not fit in it. Together they stand in the middle.
    const svgW = Math.max(W, gutterW + reach + 12);
    const xOffset = Math.max(0, (svgW - gutterW - reach - PAD) / 2);
    const gutterX = xOffset + PAD; // gutter starts after left padding
    const pos = {};
    const evPos = {};
    Object.entries(posRaw).forEach(([k, v]) => { pos[k] = { x: xOffset + gutterW + v.x, y: v.y }; });
    Object.entries(evPosRaw).forEach(([k, v]) => { evPos[k] = { x: xOffset + gutterW + v.x, y: v.y }; });

    // ---------- callout placement: top-to-bottom sweep in gutter ----------
    // Each box starts at its node's row; moves down only when overlapping
    // the box above (CALLOUT_GAP), never up. Leader connects box to node circle.
    let lastBoxBottom = PAD; // y of last box bottom, relative to content area
    callouts.forEach((c, ci) => {
      const np = pos[c.n.recno];
      const h = c.boxH;
      let y = np.y - h / 2; // center box on node row
      if (y < PAD) y = PAD;
      if (lastBoxBottom && y < lastBoxBottom + CALLOUT_GAP) y = lastBoxBottom + CALLOUT_GAP;
      const x = gutterX;
      c.rect = { x, y, w: c.boxW, h };
      lastBoxBottom = y + h;
      svgH = Math.max(svgH, y + h + CALLOUT_PAD);
      // The line: along the box to the edge of the gutter, a slope, then along the row of its record to
      // the circle. Boxes and records have one order, a row holds one record, and no label stands
      // between the gutter and the first track: so it crosses nothing.
      const y0 = Math.min(Math.max(np.y, y + 6), y + h - 6), edge = gutterX + gutterW;
      c.line = [[x + c.boxW, y0], [edge, y0], [edge + 28, np.y], [np.x - 10, np.y]];
    });

    // layoutRects: every placed rectangle for the viewer smoke overlap guard.
    // Kept here so renderer and guard share one geometry source.
    const calloutRect = (c) => {
      const r = c.rect;
      return { id: `callout:${c.n.recno}`, x: r.x, y: r.y, w: r.w, h: r.h };
    };
    const leaderSegs = (c) => c.line.slice(1).map(([x2, y2], i) => (
      { id: `leader:${c.n.recno}:${i}`, x1: c.line[i][0], y1: c.line[i][1], x2, y2, owns: `callout:${c.n.recno}` }));
    const nodeLabelRect = (n) => {
      const r = labelRectOf(n);
      return { id: `node:${n.recno}`, x: r.x, y: r.y, w: r.w, h: r.h };
    };
    const eventRect = (e) => {
      const q = evPos[e.label];
      return { id: `event:${e.label}`, x: q.x - 8, y: q.y - 12, w: 240, h: 26 };
    };
    const orphanRect = (v) => {
      const p2 = pos[v.recno];
      if (!p2) return null;
      const r = labelRectOf(v);
      return { id: `orphan:${v.recno}`, x: p2.x + 14 - 7, y: p2.y - 30 - 10, w: r.w + 14, h: r.h + 10 };
    };
    const orphanEdge = (d) => {
      const a = pos[d.from], b = pos[d.to];
      if (!a || !b) return null;
      return { id: `orphan-edge:${d.from}->${d.to}`, x1: a.x, y1: a.y, x2: b.x, y2: b.y };
    };

    // §2.5: stage bands and count chips removed from rendering (clash with
    // the callout gutter). Stage clustering still orders rows and tags
    // undated members as (未核定).
    const bandHtml = "";

    // The table has no column for 行政區: its mark stands where the page shows it.
    const relocated = [...nodes].reverse().find(n => n.district === p.district && patchMark(patches, n, "district"));
    const districtMark = relocated ? patchMark(patches, relocated, "district", `行政區（${relocated.date} 核定）`) : "";
    let s = (withApps ? detailHead(p, virtualNodes.length, callouts.length, districtMark) : `<h2><span class="chip" style="background:${districtColor(p.district)}"></span>${escapeHtml(p.project_id)}</h2>
      <div class="district">${escapeHtml(p.district)} · ${escapeHtml(p.section)} · ${escapeHtml(p.implementer)} · 共 ${p.member_recnos.length} 筆${districtMark}</div>
      <div class="legend">
        <span class="rev">版本（核定時序）</span>
        <span class="sec">區段</span>
      </div>`) + `
      <div class="graph-viewport"><div class="graph-zoom">
      <svg viewBox="0 0 ${svgW} ${svgH}" preserveAspectRatio="xMidYMid meet">${bandHtml}`;

    // §3: track edges remain in projects.json data but are not drawn.
    p.edges.forEach(e => {
      if (e.kind === "track") return;
      const a = pos[e.from], b = pos[e.to];
      if (!a || !b) return;
      s += `<line class="edge ${e.kind}" x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"></line>`;
    });

    // D12 chain edges: attempt-succession between consecutive virtual nodes
    // inside each cluster (row order = case_id ascending). real↔real pairs
    // keep graph.py's revision edges; cross-cluster pairs are parallel tracks.
    virtualChainPairs(clusters).forEach(([a, b]) => {
      if (withApps && sideBySide(p, a, b)) return;
      const pa = pos[a.recno], pb = pos[b.recno];
      if (!pa || !pb) return;
      s += `<line class="edge virtual" x1="${pa.x}" y1="${pa.y}" x2="${pb.x}" y2="${pb.y}"></line>`;
    });

    // §4: orphan dotted edges — each orphan to the recno row directly above it
    // (its branch-off point), or the row directly under when none sits above.
    orphanDots.forEach(d => {
      const a = pos[d.from], b = pos[d.to];
      if (!a || !b) return;
      s += `<line class="edge orphan" x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"></line>`;
    });

    // Source-group edges (final model): slanted solid source edge from the
    // owning record — or the orphan's ghost anchor — to each group's earliest
    // event; solid vertical chain within a source group; dashed vertical
    // transition between different source groups (incoming group's color).
    const sameSource = (a, b) =>
      (a.national ? "national" : "case:" + (a.case || "")) ===
      (b.national ? "national" : "case:" + (b.case || ""));
    if (hasEvents) {
      events.forEach((e, i) => {
        const b = evPos[e.label];
        const colorCls = e.national ? "national" : "taipei";
        const groupStart = i === 0 || !sameSource(e, events[i - 1]);
        if (groupStart) {
          if (!e.national && e.anchored) {
            const a = pos[e.ownerRecno];
            if (a) s += `<line class="event-edge ${colorCls}" x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"></line>`;
          } else if (e.national) {
            const cur = nodes.find(n => n.is_current) || nodes[nodes.length - 1];
            const a = pos[cur.recno];
            s += `<line class="event-edge national" x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"></line>`;
          } else if (!e.national && orphanSources[e.case]) {
            const a = pos[orphanSources[e.case]];          // not posRaw: the change boxes move every circle to the right
            s += `<line class="event-edge ${colorCls}" x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"></line>`;
          }
        }
        if (i > 0) {
          const a = evPos[events[i - 1].label];
          if (groupStart) {
            s += `<line class="event-link ${colorCls} dashed" x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"></line>`;
          } else {
            s += `<line class="event-link ${colorCls}" x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"></line>`;
          }
        }
      });
    }

    [...nodes, ...virtualNodes].forEach(n => {
      const p2 = pos[n.recno];
      if (!p2) return;
      const { title, sub } = nodeText(n);
      const badges = getNodeMilestoneBadges(!withApps || n.virtual ? n : { ...n, links: { ...n.links, taipei: zoneOrder((n.links || {}).taipei || []) } }, p);
      // with applications a dashed circle means "no approval", so an approved 事業概要 is solid there
      const ghost = n.track === "事業概要" && !withApps ? " ghost" : "";
      const virtualCls = n.virtual ? " virtual" : "";
      // badges sit ABOVE the first line, aligned to its left edge — never
      // covering the label or the track line beneath. Virtual nodes use the
      // same badge anatomy; provenance lives in the tooltip (no 孤 badge).
      s += `<g class="node${ghost}${virtualCls} ${n.is_current ? "current" : ""}" transform="translate(${p2.x},${p2.y})">
        ${!n.virtual ? "" : withApps ? `<title>${escapeHtml(circleTip(p, n))}</title>` : `<title>孤兒案例（orphan-case-anchoring）· 案${escapeHtml(n.case_id)}</title>`}
        <circle r="9"></circle>
        <text class="title" x="14" y="3">${escapeHtml(title)}</text>
        <text class="sub" x="14" y="15">${escapeHtml(sub)}</text>
        ${badges ? `<foreignObject x="14" y="-27" width="${nodeBadgeRowWidth(n, p)}" height="15" style="overflow:visible"><div xmlns="http://www.w3.org/1999/xhtml" style="display:flex;gap:2px;white-space:nowrap;">${badges}</div></foreignObject>` : ""}
      </g>`;
    });

    // Construction event nodes (black dots; label hyperlinks to its portal).
    // building-permit-adapter (S15): the 使照 slot's callout names the
    // building authority's permit when the project carries one.
    if (hasEvents) {
      const viewUrl = (p.links || {}).twur || "";
      events.forEach(e => {
        const b = evPos[e.label];
        const colorCls = e.national ? "national" : "taipei";
        const href = (!e.national && !e.anchored && e.case)
          ? `https://gis.uro.taipei/r_progress_detail.aspx?case_id=${e.case}`
          : "";
        // E5+E6 (inspection-batchE, user decisions 2026-11-12): the 國 badge
        // fires on a national hit alone (natCorroborated no longer badges —
        // corroboration is not a second witness) and opens the project's
        // national page: a badge that names a portal must open it.
        const vmView = viewUrl.match(/view\/(\d+)/);
        const nationalBadge = (e.national && viewUrl)
          ? `<foreignObject x="-5" y="-24" width="18" height="14"><div xmlns="http://www.w3.org/1999/xhtml"><a class="node-milestone-badge national badge-link" href="${escapeHtml(viewUrl)}" target="_blank" rel="noopener" title="${vmView ? "view/" + vmView[1] : "都市更新入口網"}">國</a></div></foreignObject>`
          : "";
        const inner = `${e.tip ? `<title>${escapeHtml(e.tip)}</title>` : ""}<circle r="6"></circle>
          <text class="event-label ${colorCls}" x="11" y="3">${escapeHtml(eventText(e))}</text>
          ${e.prov ? `<text class="chain-prov" x="11" y="14">${escapeHtml(e.prov)}</text>` : ""}
          ${nationalBadge}`;
        s += `<g class="event-node" transform="translate(${b.x},${b.y})">` +
          (href ? `<a href="${escapeHtml(href)}" target="_blank" rel="noopener">${inner}</a>` : inner) +
          `</g>`;
      });
    }

    // Per-record implementation callouts: render the pre-placed rects in the gutter.
    // E7: a joined node's box has one column for each case, headed with the label of its badge.
    callouts.forEach(c => {
      const r = c.rect;
      const rowsHtml = c.sections.length > 1 ? calloutGridHtml(c.sections) : c.sections[0].rows.map(row =>
        `<div class="impl-callout-row"><span>${escapeHtml(row.label)}</span><b class="${row.changed ? "callout-diff" : ""}" title="${escapeHtml(row.tip || row.value)}">${escapeHtml(row.value)}</b></div>`
      ).join("");
      s += `<path class="callout-leader" d="M${c.line.map(q => q.join(",")).join("L")}"></path>`;
      s += `<foreignObject x="${r.x}" y="${r.y}" width="${r.w}" height="${r.h}"><div xmlns="http://www.w3.org/1999/xhtml" class="impl-callout">${rowsHtml}</div></foreignObject>`;
    });
    // layoutRects: every placed rectangle for the viewer smoke overlap guard.
    // The leaders are the parts of c.line, the same points that are drawn: a guard over other
    // points once policed a line that nobody rendered (fix-callout-wrap-height D2, 崇仰68).
    window.__LAYOUT_RECTS = {
      gutterX: xOffset + PAD,
      gutterW,
      callouts: callouts.map(calloutRect),
      nodes: nodes.map(nodeLabelRect),
      events: events.map(eventRect),
      orphans: virtualNodes.filter(v => pos[v.recno]).map(orphanRect).filter(Boolean),
      leaders: callouts.flatMap(leaderSegs),
      orphanEdges: orphanDots.map(orphanEdge).filter(Boolean),
    };
    s += "</svg></div></div>";

    const border = p.borderline || [];
    if (border.length) {
      s += `<p class="flag">⚠ 臨界對（相似度 0.5–0.7，未自動合併，待人工檢視）：` +
        border.map(b => `編號 ${b[0]} ↔ ${b[1]}（${b[2]}）`).join("；") + "</p>";
    }

    // Detail table with tiered columns (essential + full)
    if (withApps) s += notesOf(p) + `<p class="times">${sourceTimes(p)}</p>`;
    const essentialCols = withApps ? RECORD_COLUMNS : ["recno", "date", "stage", "track", "is_current", "case_name", "land", "section", "implementer", "planner", "review_flags", "auto_fixes", "recovery", "milestones"];
    const fullCols = ["parcels", "aliases", "land_count", "orig_count", "named_anchor", "area_section"];
    const allCols = [...essentialCols, ...fullCols];

    // Recovery provenance (recover-truncated-rows-via-api): a row the publisher
    // truncated and the pass re-identified via the city's APIs. The badges name
    // what the viewer must not silently gloss over: a partial list, a repaired
    // cell typo, an A/B zone attachment, a ±1-day date.
    const recoveryBadges = (rec) => {
      const r = rec.recovery;
      if (!r) return "";
      const f = r.flags || {};
      const parts = ['<span class="badge">復原</span>'];
      if (f.partial) parts.push('<span class="badge">部分清單</span>');
      if ((f.normalized || []).length) {
        parts.push('<span class="badge">修正 ' + f.normalized.map(escapeHtml).join("、") + '</span>');
      }
      if (f["ambiguous-zone"]) parts.push('<span class="badge">A/B併案</span>');
      if (f["date-pm1"]) parts.push('<span class="badge">日期±1</span>');
      if (f["similarity-band"]) parts.push('<span class="badge">相似度帶</span>');
      // D9f-2: the 168 list's 核定公告 date disagreed with the recovered
      // 核定日期 — the city announced the approval on a different day than it
      // approved it.
      if (f["memo-disagrees"]) {
        const memo = r.memo_date ? `核定公告 ${escapeHtml(r.memo_date)}` : "核定公告";
        parts.push(`<span class="badge">${memo}與核定日期不符</span>`);
      }
      const cases = (r.cases || []).join("、");
      const list = r.list_source ? `<span class="muted">${escapeHtml(r.list_source)}</span>` : "";
      return parts.join(" ") + (cases ? ` 案號 ${escapeHtml(cases)}` : "") + " " + list;
    };

    // With applications, one row for each circle in the order of the graph; the gazette columns of an application are empty.
    let rows = (withApps ? allMembers : nodes).map(n => {
      const rec = n.virtual ? applicationRecord(n) : p.nodes.find(x => x.recno === n.recno);
      const cells = allCols.map(col => {
        let val = "";
        if (withApps && APPLICATION_COLUMNS[col]) {
          val = applicationCell(col, p, n);
        } else if (withApps && COMPARED_COLUMNS.includes(col)) {
          val = comparedCell(p, n, col);
        } else if (withApps && (col === "stage" || col === "track")) {
          val = shortCell(n.virtual ? n : rec, col);
        } else if (withApps && col === "milestones") {
          val = nationalBadge(n.virtual ? n : rec, p) || "—";
        } else if (n.virtual) {
          val = escapeHtml(rec[col] || "—");
        } else if (col === "is_current") {
          val = rec.is_current ? '<span class="badge">現況</span>' : "";
        } else if (col === "review_flags") {
          val = (rec.review_flags || []).join("、");
        } else if (col === "auto_fixes") {
          val = (rec.auto_fixes || []).join("、");
        } else if (col === "recovery") {
          val = recoveryBadges(rec);
        } else if (col === "parcels" || col === "aliases") {
          // (viewer-stage-chip-coverage) human-readable: lists as prose, empty
          // as an em dash — raw JSON literals undercut the "say what was read"
          // surface.
          val = fmtCell(rec[col]);
        } else if (col === "milestones") {
          val = getNodeMilestoneBadges(rec, p);
        } else {
          val = rec[col] !== undefined ? escapeHtml(String(rec[col])) : "";
        }
        if (!n.virtual) val += patchMark(patches, rec, col) + (col === "auto_fixes" ? patchMark(patches, rec, "") : "");
        const tier = essentialCols.includes(col) ? "essential" : "full";
        return `<td data-tier="${tier}">${val}</td>`;
      }).join("");
      return `<tr class="${rec.is_current ? "current" : n.virtual ? "app" : ""}">${cells}</tr>`;
    }).join("");

    const headerCells = allCols.map(col => {
      const tier = essentialCols.includes(col) ? "essential" : "full";
      const label = {
        ...APPLICATION_COLUMNS,
        recno: withApps ? "核定表編號" : "編號", date: "核定日期", stage: "階段", track: "事業種類",
        is_current: "現況", case_name: "案名", land: "地號", section: "區段",
        implementer: "實施者", planner: "更新規劃單位",
        review_flags: "審查標記", auto_fixes: "自動修正",
        recovery: "復原",
        milestones: withApps ? "都市更新入口網" : "里程碑",
        parcels: "地號清單", aliases: "地號別名", land_count: "地號數",
        orig_count: "原地號數", named_anchor: "命名錨點", area_section: "行政區段"
      }[col] || col;
      return `<th data-tier="${tier}">${label}</th>`;
    }).join("");

    s += `<div class="table-wrap"><table class="recs"><thead><tr>${headerCells}</tr></thead><tbody>${rows}</tbody></table></div>
    <button id="expand-toggle" class="expand-btn" data-expanded="false">展開全部</button>`;
    if (withApps) s += renderSections(p);

    // 相關連結 (debug, default OFF): portal links live on the graph nodes;
    // this section stays available behind an explicit toggle.
    const links = p.links || {};
    if (links.twur || (links.taipei && links.taipei.length)) {
      const linkLabels = buildRelatedLinkLabels(p);
      s += `<div class="links-debug">
        <label class="links-debug-toggle"><input type="checkbox" id="links-toggle"> 相關連結（除錯）</label>
        <div id="links-section" hidden><h3>相關連結</h3><ul>`;
      if (links.twur) {
        const nm = linkLabels.anchorName;
        s += `<li><a href="${escapeHtml(links.twur)}" target="_blank" rel="noopener">都市更新入口網 (twur.nlma.gov.tw)</a>${nm ? ` — <span class="link-case-name">${escapeHtml(nm)}</span>` : ""}</li>`;
      }
      if (links.taipei && links.taipei.length) {
        const schedules = links.case_schedules || {};
        // E11 (inspection-batchE, user decision 2026-11-12): the 相關連結 badge
        // names a case's APPROVAL state, not its construction progress or
        // completion — 施工中 (463) and 已完工 (5) go. The graph's stage chip
        // and the dashboard's status column already show them where they
        // belong. The dead/in-review states stay: they are what this list
        // exists to name.
        const LINK_BADGE_SUPPRESSED = new Set(["施工中", "已完工", "完成成果備查"]);
        links.taipei.forEach(cid => {
          const url = `https://gis.uro.taipei/r_progress_detail.aspx?case_id=${cid}`;
          const nm = linkLabels.byCase[cid] || "";
          const sched = schedules[cid] || "";
          // (supersede-headerless-cases-and-discover-new-ids D6) the city re-filed
          // this case under a new id and left it with no current state — name the
          // successor instead of a status badge (11211211 → 11409026).
          const succ = (links.superseded_by || {})[cid] || "";
          const schedBadge = (succ || LINK_BADGE_SUPPRESSED.has(sched))
            ? "" : withApps && scheduleBadgeText(sched) ? `更新案件進度查詢：${scheduleBadgeText(sched).replace(/^ \[|\]$/g, "")}` : scheduleBadgeText(sched);
          const succNote = succ ? ` <span class="link-schedule">已由 ${escapeHtml(succ)} 取代</span>` : "";
          // F8 option B: a held case the graph draws no node for (a superseded one
          // is already named by its successor and takes no second note)
          const noNode = !succ && !caseHasGraphNode(cid, p) && !applicationOf(p, cid)
            ? ` <span class="link-schedule link-no-node" title="此案件已歸屬本案，但圖上沒有對應節點（案名相似度未達門檻，或案件無案名）">圖中無節點</span>` : "";
          s += `<li><a href="${escapeHtml(url)}" target="_blank" rel="noopener">臺北市都市更新審議服務平台 (case_id: ${cid})</a>${nm ? ` — <span class="link-case-name">${escapeHtml(nm)}</span>` : ""}${schedBadge ? ` <span class="link-schedule">${escapeHtml(schedBadge.trim())}</span>` : ""}${succNote}${noNode}</li>`;
        });
        // D4c (2026-11-05): the family "never approved" note is retired — a
        // gazette family holds a gazette approval by construction, and the 4
        // projects it named all carry an approved current node.
      }
      s += `</ul></div></div>`;
    }

    // With applications each card stands in the section of its case (renderSections).
    if (!withApps) {
      // Render milestone timelines
      s += renderMilestones(p, nodes);

      // Implementation (執行階段) / rewards (獎勵資料) cards — schema v2, render only when populated
      s += p.implementation ? renderImplementation(p) : "";
      s += p.rewards ? renderRewards(p) : "";
    }

    detail.innerHTML = s;

    // 相關連結 debug toggle (default off)
    const linksToggle = detail.querySelector("#links-toggle");
    const linksSection = detail.querySelector("#links-section");
    if (linksToggle && linksSection) {
      linksToggle.onchange = () => { linksSection.hidden = !linksToggle.checked; };
    }

    // §5.3.3 graph viewport: pinch-zoom (2 fingers), drag-pan, ctrl-wheel zoom,
    // double-click reset. Desktop pointers get the same treatment.
    const vp = detail.querySelector(".graph-viewport");
    if (vp) attachGraphViewport(vp);

    // Toggle for full columns
    const toggleBtn = detail.querySelector("#expand-toggle");
    if (toggleBtn) {
      toggleBtn.onclick = () => {
        const expanded = toggleBtn.dataset.expanded === "true";
        toggleBtn.dataset.expanded = expanded ? "false" : "true";
        toggleBtn.textContent = expanded ? "展開全部" : "收起";
        const displayValue = expanded ? "none" : "table-cell";
        detail.querySelectorAll("td[data-tier='full'], th[data-tier='full']").forEach(el => {
          el.style.display = displayValue;
        });
      };
    }
  }

  filter.addEventListener("input", renderList);
  renderList();
  // windowed-list: re-render the window when the reader scrolls past a row
  // height (the harness's stubbed scroll listener is captured for its cases).
  let lastScrollTop = 0;
  list.addEventListener("scroll", () => {
    if (Math.abs((list.scrollTop || 0) - lastScrollTop) < 64) return;
    lastScrollTop = list.scrollTop || 0;
    renderList();
  });

  // Deep link: index.html#project=<project_id> opens that project's graph.
  // The policy dashboard (dashboard.html) links its table rows here. Since
  // viewer-url-writeback-keyboard (2026-11-12), selecting an item — by click
  // or by keyboard — ALSO writes the hash (replaceState), so the URL is
  // shareable both ways: the dashboard writes, the reader's selection writes.
  // project-uid-on-the-page (2026-12-29): a link can also hold `uid`. It decides, and the project_id is the fallback.
  // The link of a unit holds an application and a uid (uid-for-pending-units): the application goes first, because it is what
  // the reader looked at, and the uid is for a number that the city does not print any more.
  function openFromHash() {
    let pid = "", app = "", uid = "";
    try {
      const q = new URLSearchParams(location.hash.replace(/^#/, ""));
      pid = q.get("project") || "";
      app = withApps ? q.get("application") || "" : "";
      uid = withApps ? q.get("uid") || "" : "";
    } catch (e) { pid = ""; }
    if (!pid && !app && !uid) return;
    const p = (app && projects.find(x => x.apps.some(a => a.id === app)))
      || (uid && rowOfUid(projects, uid)) || (!app && pid && projects.find(x => x.project_id === pid));
    if (!p) {
      if (!withApps) return;
      activeKey = null;
      renderList();
      const why = app ? "申請案。案件編號可能已更正，或更新審議辦理情形已不再刊載"
        : uid ? `單元。目前的資料沒有永久編號 ${escapeHtml(uid)}` : "單元。專案代碼會隨新的核定表改變";
      document.getElementById("detail").innerHTML = `<div class="empty">找不到連結指定的${why}。請改用搜尋。</div>`;
      return;
    }
    activeKey = rowKey(p);
    if (withApps) {
      view.kinds[rowKind(p)] = true;
      showKinds();
      renderList();
      // the list draws only the rows near its window, so bring the row into it first
      const at = shownRows.indexOf(p);
      if (at >= 0) list.scrollTop = Math.max(0, (at - 3) * ROW_H);
    }
    renderList();
    renderDetail(p);
    const active = list.querySelector(".item.active");
    if (active && active.scrollIntoView) active.scrollIntoView({ block: "center" });
  }
  // Guarded: the node test harness stubs window without an event API.
  if (typeof window.addEventListener === "function") window.addEventListener("hashchange", openFromHash);
  openFromHash();

  // Exposed for the viewer smoke harness so it can recompute layout rects
  // per project without re-clicking every item.
  if (typeof window !== "undefined") window.renderDetail = renderDetail;
}

// §5.3.3 pinch-zoom + pan for the graph viewport. Two-finger pinch scales the
// graph (clamped, anchored at the pinch midpoint); one-finger/mouse drag pans
// via scroll; ctrl+wheel zooms; double-click resets. touch-action is disabled
// in CSS so pointer events own the gestures.
function attachGraphViewport(vp) {
  const inner = vp.querySelector(".graph-zoom");
  if (!inner) return;
  let scale = 1;
  const MIN = 0.5, MAX = 3;
  const apply = () => { inner.style.transform = `scale(${scale})`; };
  const pts = new Map();
  let lastDist = 0, panRef = null;

  vp.addEventListener("pointerdown", e => {
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 1) {
      panRef = { x: e.clientX, y: e.clientY, sl: vp.scrollLeft, st: vp.scrollTop };
    } else {
      panRef = null;
      lastDist = 0;
    }
    vp.setPointerCapture(e.pointerId);
  });
  vp.addEventListener("pointermove", e => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2) {
      const [a, b] = [...pts.values()];
      const dist = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (lastDist > 0) {
        scale = Math.min(MAX, Math.max(MIN, scale * (dist / lastDist)));
        apply();
      }
      lastDist = dist;
      e.preventDefault();
    } else if (panRef) {
      vp.scrollLeft = panRef.sl - (e.clientX - panRef.x);
      vp.scrollTop = panRef.st - (e.clientY - panRef.y);
    }
  });
  const release = e => {
    pts.delete(e.pointerId);
    if (pts.size < 2) lastDist = 0;
    if (pts.size === 0) panRef = null;
  };
  vp.addEventListener("pointerup", release);
  vp.addEventListener("pointercancel", release);
  vp.addEventListener("wheel", e => {
    if (!e.ctrlKey) return;
    e.preventDefault();
    scale = Math.min(MAX, Math.max(MIN, scale * (e.deltaY < 0 ? 1.1 : 0.9)));
    apply();
  }, { passive: false });
  vp.addEventListener("dblclick", () => { scale = 1; apply(); });
}

document.addEventListener("DOMContentLoaded", init);
