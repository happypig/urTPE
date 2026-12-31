// Applications beside approvals (openspec applications-in-the-viewer; docs/viewer/applications-page-design.md).
// An application is a case that the city prints on a district page. The gazette is the only source of an approval,
// so every text here names its source, and nothing here computes a date, a state or a membership.
//
// index.html loads this file after ui.js and before app.js, in one scope: no name may stand in two of them.
// app.js asks hasApplications() once. Without application data it calls nothing else of this file.
//
// A row of the list is a project of the payload, or a unit: applications without a project ({kind: "unit"}).
// Both have `apps`. The application itself has the shape of the design, section 7.

const hasApplications = () => !!(window.APPLICATIONS || (window.PROJECTS || {}).applications_observed_at);

const GROUP_LABEL = { review: "審議中", approved: "辦理情形記載核定／核准", execution: "執行階段", withdrawn: "撤回",
  rejected: "駁回", expired: "失效", revoked: "撤銷核准", none: "未載明" };
// The words that isDeadEnd() of app.js knows, so that no line of succession leaves a closed application.
const GROUP_DEAD_END = { withdrawn: "自行撤回", rejected: "已駁回", expired: "已失效", revoked: "已撤銷", none: "無" };
// The kind in the case name selects the application date (O-D12).
const APPLIED_FIELD = { "事業計畫": "申請計畫日期", "事業計畫、權利變換": "申請計畫日期", "權利變換": "申請權變日期", "事業概要": "申請概要日期" };
const STALE_HOURS = 36;   // the limit of the status page for the pending lane

const isUnit = p => p.kind === "unit";
const appsOf = p => p.apps || [];
const titleOf = p => isUnit(p) ? p.unit.name : p.project_id;
const appliedField = a => APPLIED_FIELD[a.track] || "申請日期";
const lastPart = status => String(status || "").split(/[─－_]/).pop().trim();
const toMinute = t => String(t || "").slice(0, 16).replace("T", " ");
// The key (O-D14): four numbers name two cases each, and the two always stand in two districts. Never by the
// number alone, and never by the name, because the city corrects names.
const applicationKey = (cid, district) => `${cid}|${district}`;
// A case number in its order, 0 for a number of another form (20120612). An order only, never a date.
const caseOrder = cid => /^(08|09|1\d)\d{6}$/.test(cid || "") ? Number(cid) : 0;
const newestFirst = (a, b) => caseOrder(b.case_id) - caseOrder(a.case_id);

// ---------- rows ----------

const APPLICATION_ROWS = new Map();   // key -> {a, row}, filled by mergeRows

// The circle of the payload that draws an application: "node" a gazette row, "orphan" a dashed one, "" none.
function drawnBy(p, a) {
  if (a.district !== p.district) return "";
  if (p.nodes.some(n => ((n.links || {}).taipei || []).includes(a.case_id))) return "node";
  const orphans = (p.links || {}).orphan_nodes || [];
  return orphans.some(g => g.case_id === a.case_id && g.case_name && g.stage && g.track) ? "orphan" : "";
}
const applicationOf = (p, cid) => appsOf(p).find(a => a.case_id === cid && a.district === p.district);
// The gazette has the approval of this case, and the city's page still prints it as under review.
const isLate = (p, a) => a.group === "review" && !!(a.late || p.drawn.get(a) === "node");
const stillListed = (p, a) => isLate(p, a) || !!a.gazette_near;

// The rows of both files. The payload wins where both hold an application, and nothing else is left out.
function mergeRows(payload, own) {
  const rows = payload.projects.map(p => ({ ...p, apps: [...((p.links || {}).applications || [])], fresh: 0 }));
  const held = new Set(rows.flatMap(p => p.apps.map(a => applicationKey(a.case_id, a.district))));
  const byProject = new Map(rows.map(p => [p.project_id, p]));
  const addUnit = (unit, apps) => {
    if (!apps.length) return;
    apps.sort(newestFirst);
    rows.push({ kind: "unit", unit, project_id: "", district: unit.district, section: "", name: apps[0].case_name,
      implementer: (apps.find(a => a.applicant) || {}).applicant || "", member_recnos: [], nodes: [], edges: [], links: {}, apps });
  };
  if (own) {
    const left = new Map(own.applications.filter(a => !held.has(applicationKey(a.case_id, a.district))).map(a => [a.id, a]));
    for (const u of own.units) {
      addUnit(u, u.members.map(id => left.get(id)).filter(Boolean));
      u.members.forEach(id => left.delete(id));
    }
    for (const a of left.values()) {
      const p = byProject.get(a.project_id);
      if (p) { p.apps.push(a); p.fresh++; }
      else addUnit({ name: a.case_name, district: a.district, members: [a.id], lost_project: a.project_id }, [a]);
    }
  }
  addUids(rows, own);
  APPLICATION_ROWS.clear();
  for (const p of rows) {
    p.drawn = new Map(p.apps.map(a => [a, drawnBy(p, a)]));
    // The names that the platform gave, before the words of the list come beside them: only these can be named as (進度).
    p.platformNames = (p.links || {}).candidate_names || {};
    // the badge of a circle reads the part of a case, [A基地], from its name
    p.links = { ...p.links, candidate_names: { ...Object.fromEntries(p.apps.map(a => [a.case_id, a.case_name])), ...(p.links || {}).candidate_names } };
    p.sortDate = sortDate(p);
    p.topCase = Math.max(0, ...((p.links || {}).taipei || []).map(caseOrder), ...p.apps.map(a => caseOrder(a.case_id)));
    for (const a of p.apps) {
      APPLICATION_ROWS.set(applicationKey(a.case_id, a.district), { a, row: p });
      for (const pid of a.held_by || []) {
        const q = byProject.get(pid);
        if (q && q !== p && q.district === a.district) (q.unsure = q.unsure || {})[a.case_id] = a;
      }
    }
  }
  return rows;
}

// ---------- the zones of one plan ----------

// The city gives a case number to each zone of a plan, and the zones stand as one (O-D22): one circle, one row of the table, one section.
const partLabel = name => casePartKey(name).replace(/^\[|\]$/g, "");
// The name without its zone, as links.name_without_area() of the pipeline. A note in brackets stays: the 圖冊, or the land of before.
function withoutPart(name) {
  const s = String(name || ""), i = s.lastIndexOf("案");
  if (i < 0 || !partLabel(s)) return s;
  return s.slice(0, i + 1) + (s.slice(i + 1).match(/[(（][^()（）]*[)）]/g) || []).filter(g => g[1] === "原" || g.includes("圖冊")).join("");
}
const plainText = s => String(s || "").normalize("NFKC").replace(/[\s,、。()]/g, "").replace(/台/g, "臺");
const zoneOf = (p, a) => partLabel(((p.links || {}).candidate_names || {})[a.case_id] || a.case_name);
const inZones = (p, cases) => [...cases].sort((a, b) => { const x = zoneOf(p, a), y = zoneOf(p, b); return x < y ? -1 : x > y ? 1 : newestFirst(a, b); });
// What the zones of a plan have in common, "" for a case without a zone. An open and a closed case never stand as one.
const planKey = (p, a) => partLabel(a.case_name) ? [a.stage, a.track, isOpen(p, a), plainText(withoutPart(a.case_name))].join("|") : "";
// The case and the other zones of its plan. Of two cases of one zone the newer one counts.
function zonesOf(p, a) {
  const key = planKey(p, a), found = new Map();
  if (!key) return [a];
  for (const b of [...p.apps].sort(newestFirst)) {
    if (p.drawn.get(b) !== "node" && planKey(p, b) === key && !found.has(partLabel(b.case_name))) found.set(partLabel(b.case_name), b);
  }
  const zones = [...found.values()];
  return zones.includes(a) ? inZones(p, zones) : [a];
}
// The circles of the graph that no gazette row has: the zones of a plan are one, at the place of its newest case.
function joinZones(p, nodes) {
  const nodeOf = new Map(nodes.filter(n => n.app).map(n => [n.app, n])), out = [];
  for (const n of nodes) {
    const zones = n.app ? zonesOf(p, n.app) : [];
    if (zones.length < 2) { out.push(n); continue; }
    if (n.app !== [...zones].sort(newestFirst)[0]) continue;
    // a date that only another zone has counts for the place too
    const dates = zones.map(a => ({ ...(a.applied ? { [appliedField(a)]: a.applied } : {}), ...(nodeOf.get(a) || {}).milestones_taipei_case }));
    out.push({ ...n, zones, case_name: withoutPart(n.case_name), links: { ...n.links, taipei: zones.map(a => a.case_id) }, milestones_taipei_case: Object.assign({}, ...dates, n.milestones_taipei_case) });
  }
  return out;
}
const casesOf = n => n.zones || (n.app ? [n.app] : []);
// The plans of these cases, each with all its zones. A count of plans takes the zones of one plan once (the user, 2026-12-30).
function plansOf(p, cases) {
  const seen = new Set(), plans = [];
  for (const a of cases) {
    if (seen.has(a)) continue;
    const zones = zonesOf(p, a);
    zones.forEach(z => seen.add(z));
    plans.push(zones);
  }
  return plans;
}
// [[value, its cases], ...] in the order of the cases.
function byValue(cases, valueOf) {
  const found = new Map();
  for (const a of cases) { const v = valueOf(a); found.set(v, [...(found.get(v) || []), a]); }
  return [...found];
}
const zoneTag = (p, cases) => { const names = cases.map(a => zoneOf(p, a) || a.case_id); return `<span class="zone">${escapeHtml(names.join("、"))}</span>`; };
// Markup for several cases: an equal value once, another value with its zone. `missing` gives the reason why a case has no value here, or "";
// such a case is named, and it is neither equal nor empty.
function eachCase(p, cases, valueOf, missing = () => "", sep = "<br>") {
  const read = cases.filter(a => !missing(a)), some = read.length ? read : cases, said = byValue(some, valueOf);
  const rest = read.length ? byValue(cases.filter(missing), missing) : [];
  return (said.length === 1 ? said[0][0] : said.map(([v, own]) => `${v} ${zoneTag(p, own)}`).join(sep)) +
    rest.map(([why, own]) => `${sep}<span class="muted">${escapeHtml(why)}：${escapeHtml(own.map(a => zoneOf(p, a) || a.case_id).join("、"))}</span>`).join("");
}
// Nobody asked 更新案件進度查詢 about this case, or its number is another case there.
const wasRead = a => ["phrase", "word_only", "none"].includes((a.header || {}).state);
const NO_ANSWER = { unknown: "進度查詢查無這個編號", other_case: "進度查詢的這個編號是另一件案件" };
const whyUnread = (a, short) => NO_ANSWER[a.platform_note] || short;

// ---------- the uid of a project or of a unit ----------

// project-uid-on-the-page (O18). A project_id moves when a gazette adds an approval, and the uid stays. The daily file names
// the uid of each project, and the retired ones. The payload can be newer than the file, so a uid counts only for a project
// of the payload; a project that the file does not name has none, and nothing says that it is missing.
// uid-for-pending-units (O13): a unit without a project can have a uid too. It keeps it when a gazette approves the unit.
function addUids(rows, own) {
  const uids = (own || {}).project_uids || {}, retired = Object.entries((own || {}).retired_uids || {});
  const units = new Map(((own || {}).units || []).filter(u => u.uid).flatMap(u => u.members.map(i => [i, u.uid])));
  for (const p of rows) {
    const uid = isUnit(p) ? units.get(p.apps[0].id) : uids[p.project_id];
    if (!uid) continue;
    p.uid = uid;
    p.oldUids = retired.filter(([, now]) => now === p.uid).map(([old]) => old);
  }
}
const uidsOf = p => p.uid ? [p.uid, ...p.oldUids] : [];
const rowOfUid = (rows, uid) => rows.find(p => uidsOf(p).includes(uid));
// Only a text that starts as a uid finds one: its random digits hold a part of many case numbers, and the row does not show it.
const uidTexts = (p, query) => query.startsWith("u-") ? uidsOf(p).join(" ") : "";
const uidTitle = p => "本站的永久編號，不是市府的編號。" + (isUnit(p) ? "案件編號可能更正，也會隨新的申請改變；這個編號原則上不變，核定後也相同。" : "專案代碼會隨新的核定表改變，這個編號原則上不變。");
const uidLink = p => p.uid ? `<a class="uid" href="#uid=${escapeHtml(encodeURIComponent(p.uid))}" title="${uidTitle(p)}">${escapeHtml(p.uid)}</a>` : "";

const rowKind = p => !isUnit(p) ? "approval" : p.apps.some(a => a.group === "review") ? "review" : "ended";
// The link of a row holds two names. A unit: its newest application, which still opens after the approval, and its uid for the
// day when the city prints another number. A project: the uid finds it after a new gazette, and the project_id is for a page without the file.
const rowHash = p => (isUnit(p) ? applicationHash(p.apps[0]) : "#project=" + encodeURIComponent(p.project_id))
  + (p.uid ? "&uid=" + encodeURIComponent(p.uid) : "");
const applicationHash = a => "#application=" + encodeURIComponent(a.id);
const applicationLink = (a, text) => `<a href="${escapeHtml(applicationHash(a))}">${escapeHtml(text)}</a>`;
const projectLink = pid => `<a href="#project=${encodeURIComponent(pid)}">${escapeHtml(pid)}</a>`;

// The application that dates a unit: the newest one under review, or the newest one.
const datingApplication = p => p.apps.find(a => a.group === "review") || p.apps[0];
// A project stands at its latest approval, also when it has a newer application (O-D12). A unit without a date
// stands at the month of its case number. That month must never be shown: the city gives a new number at a later
// step (11505036 was filed on 2024-12-13).
function sortDate(p) {
  if (!isUnit(p)) return p.nodes.reduce((d, n) => (n.date > d ? n.date : d), "");
  const a = datingApplication(p);
  return a.applied || (caseOrder(a.case_id) ? `${Number(a.case_id.slice(0, 3)) + 1911}-${a.case_id.slice(3, 5)}` : "");
}
function rowDateText(p) {
  if (!isUnit(p)) return p.sortDate ? `最近核定 ${p.sortDate}` : "核定日期未記錄";
  const a = datingApplication(p);
  return a.applied ? `${appliedField(a)} ${a.applied}` : `編號 ${a.case_id}，${appliedField(a)}未記錄`;
}
function inOrder(rows, order, currentRecno) {
  const byDate = (a, b) => (a.sortDate < b.sortDate ? 1 : a.sortDate > b.sortDate ? -1 : 0);
  const byCase = (a, b) => b.topCase - a.topCase, byRecno = (a, b) => currentRecno(a) - currentRecno(b);
  const keys = { date: [byDate, byRecno, byCase], case: [byCase, byRecno], recno: [byRecno, byCase] }[order];
  return rows.sort((a, b) => keys.reduce((r, k) => r || k(a, b), 0));
}

// ---------- the list and the filters ----------

const mark = (cls, text, title) => `<span class="mark ${cls}"${title ? ` title="${escapeHtml(title)}"` : ""}>${escapeHtml(text)}</span>`;
const districtChip = p => isUnit(p) ? `<span class="chip hollow" style="border-color:${districtColor(p.district)}"></span>`
  : `<span class="chip" style="background:${districtColor(p.district)}"></span>`;

// The platform closed a case that the list still prints as under review. It stays 審議中, with a warning (O-D13).
const closedOnPlatform = a => a.group === "review" && (a.header || {}).differs
  ? (String(a.header.text || "").match(/撤回|駁回|失效|撤銷/) || [""])[0] : "";

function rowMarks(p) {
  // a plan has one mark, also when the platform states the approval for a part of its zones only
  const under = plansOf(p, p.apps.filter(a => a.group === "review")), listed = under.filter(zones => zones.some(a => stillListed(p, a))).length, open = under.length - listed;
  const shut = p.apps.map(closedOnPlatform).find(Boolean);
  return (open ? mark("review", open > 1 ? `審議中 ${open}` : "審議中") : "") +
    (listed ? mark("quiet", "仍列審議中", "更新審議辦理情形仍列審議中，但核定表已有核定") : "") +
    (isUnit(p) && rowKind(p) === "ended" ? mark("quiet", GROUP_LABEL[p.apps[0].group] || GROUP_LABEL.none) : "") +
    (shut ? mark("doubt", `⚠ 進度查詢記載${shut}`, `更新審議辦理情形仍列審議中，更新案件進度查詢記載${shut}`) : "") +
    (p.apps.some(a => a.why) ? mark("doubt", "待人工確認") : "") +
    (p.apps.some(a => isJoined(p, a)) ? mark("quiet", "含人工併入的申請", "這件申請宣告的筆數與本單元不同，由人工併入") : "");
}
function rowHtml(p, chips, area) {
  const others = plansOf(p, p.apps.filter(a => p.drawn.get(a) !== "node")).length;
  const count = isUnit(p) ? `申請 ${others} 件` : `核定 ${p.member_recnos.length} 筆${others ? `，另有申請 ${others} 件` : ""}`;
  return `<div class="pid">${districtChip(p)}<span class="name" title="${escapeHtml(titleOf(p))}">${escapeHtml(titleOf(p))}</span>${chips}${rowMarks(p)}</div>
        <div class="cnt">${count} · ${escapeHtml(p.implementer || "實施者未載明")}${area}</div>
        <div class="cnt when">${escapeHtml(rowDateText(p))}</div>`;
}

const FLAGS = {
  late: ["審議中，但核定表已列", (a, p) => isLate(p, a)],
  differs: ["兩個頁面的目前辦理情形不同", a => wordsDiffer(a)],
  conflict: ["案件編號重複", a => a.conflict],
  person: ["待人工確認", a => a.why],
  joined: ["人工併入的申請", (a, p) => isJoined(p, a)],
  same: ["可能為同一單元", (a, p) => isUnit(p) && p.unit.possible_same],
  changed: ["實施者曾變更", (a, p) => isUnit(p) && p.unit.applicant_changes],
  noname: ["更新審議辦理情形未載明實施者", a => !a.applicant],
  nodate: ["申請日期未記錄", a => !a.applied],
  platform: ["更新案件進度查詢已有核定日期", a => a.platform_approval],
};
function applicationDims(rows, own) {
  const every = rows.flatMap(p => p.apps.map(a => [a, p]));
  const count = test => every.filter(([a, p]) => test(a, p)).length;
  const steps = (own || {}).steps || [...new Set(every.map(([a]) => a.step).filter(Boolean))];
  return [
    { key: "group", box: "申請", label: "目前辦理情形", options: Object.keys(GROUP_LABEL), text: g => GROUP_LABEL[g], count: g => count(a => a.group === g) },
    { key: "step", box: "申請", label: "審議進度", options: steps, count: s => count(a => a.step === s) },
    { key: "flag", box: "申請", label: "標記", options: Object.keys(FLAGS), text: f => FLAGS[f][0], count: f => count(FLAGS[f][1]) },
  ];
}
// One application must pass all filters of 申請: 審議中 with 案件編號重複 must not match two different ones.
function passesApplicationFilters(p, sel) {
  if (!sel.group.size && !sel.step.size && !sel.flag.size) return true;
  return p.apps.some(a => (!sel.group.size || sel.group.has(a.group)) && (!sel.step.size || sel.step.has(a.step)) &&
    (!sel.flag.size || [...sel.flag].some(f => FLAGS[f][1](a, p))));
}
const applicationTexts = p => [titleOf(p), ...p.apps.map(a => [a.case_id, a.printed_as, a.case_name, a.applicant, a.place].filter(Boolean).join(" "))].join(" ");

// The filters in their groups, with the kinds of row before them and the order after them. `view` is
// {kinds: {approval, review, ended}, order}; it is changed in place. Returns a function that shows view.kinds.
function applicationBar(filters, dims, dropdowns, rows, view, changed) {
  const boxes = {};
  const box = name => {
    if (boxes[name]) return boxes[name];
    const group = document.createElement("div"), title = document.createElement("span"), row = document.createElement("div");
    group.className = "fgroup"; title.className = "t"; title.textContent = name; row.className = "r";
    group.append(title, row);
    filters.appendChild(group);
    return (boxes[name] = row);
  };
  const buttons = {};
  const showKinds = () => Object.entries(buttons).forEach(([k, b]) => b.setAttribute("aria-pressed", String(view.kinds[k])));
  for (const [k, label] of [["approval", "核定單元"], ["review", "審議中單元"], ["ended", "其他單元"]]) {
    const n = rows.filter(p => rowKind(p) === k).length;
    if (!n) continue;
    const b = document.createElement("button");
    b.type = "button";
    b.className = k === "approval" ? "kind" : "kind unit-kind";
    b.textContent = `${label} ${n.toLocaleString("en")}`;
    if (k === "review") b.title = "未列核定表、有案件審議中的單元。核定單元的審議中案件不計入此數";
    if (k === "ended") b.title = "撤回、駁回、失效、撤銷，或辦理情形記載核定／核准但未列核定表的單元";
    b.onclick = () => { view.kinds[k] = !view.kinds[k]; showKinds(); changed(); };
    buttons[k] = b;
    box("顯示").appendChild(b);
  }
  showKinds();
  dims.forEach((dim, i) => box(dim.box).appendChild(dropdowns[i]));
  const order = document.createElement("select");
  order.className = "sort";
  order.setAttribute("aria-label", "排序");
  order.title = "核定單元依最近一次核定日期；申請單元依最新申請案的申請日期。申請日期未記錄者，只在排序時以案件編號的年月代替。";
  order.innerHTML = `<option value="date">最新日期</option><option value="case">最新案件編號</option><option value="recno">核定表編號</option>`;
  order.onchange = () => { view.order = order.value; changed(); };
  box("排序").appendChild(order);
  return showKinds;
}

// ---------- the header and the age of the data ----------

const PAGE_TITLE = "臺北市都市更新核定(審議)案件 · 專案歷史圖";
const cityPage = (name, id) => `<a href="https://uro.gov.taipei/cp.aspx?n=${id}" target="_blank" rel="noopener">${name}</a>`;
// Two lines beside the title, one for each page of the city.
function headerLines(payload, own, stamp, rows) {
  const every = rows.flatMap(p => p.apps.map(a => [a, p])), n = x => x.toLocaleString("en"), e = escapeHtml;
  const inside = payload.applications_observed_at, review = every.filter(([a]) => a.group === "review");
  const times = [own && stamp && stamp.confirmed_at ? `${inside ? "申請單元 " : ""}${toMinute(stamp.confirmed_at)} 確認` : "", inside ? `核定單元內的申請 ${toMinute(inside)} 讀取` : ""].filter(Boolean);
  return `<div>${cityPage("事業計畫核定一覽表", "963B15B39CADB94E")}：${e(payload.counts.projects)} 個單元、${e(payload.counts.records)} 筆核定，統計至 ${e(payload.published_date || payload.generated_at || "")}</div>` +
    // The application file holds every application that the payload does not hold, so only with it the number is a total.
    `<div>${cityPage("更新審議辦理情形", "E06DCE2A43AF2B4F")}：${n(every.length)} 案件${own ? "" : "（只含核定單元內的案件）"}，審議中 ${n(review.length)} 件（${n(review.filter(([a, p]) => isLate(p, a)).length)} 件已有核定案件）` +
    `${times.length ? `。${e(times.join("；"))}` : ""}${countBlock(own, rows)}</div>`;
}
// 「怎麼算的？」: from the rows that the city printed to the numbers of the page (pending-count-chain). The daily file gives
// the lines above 申請案件, because only the lane saw the rows. Every number below comes from the rows that the list draws.
// A chain that does not add up is not drawn: the block gives both numbers.
function countBlock(own, rows) {
  if (!own) return "";
  const counts = own.counts || {}, held = k => Number.isInteger(counts[k]) && counts[k] >= 0 ? counts[k] : null, n = x => x.toLocaleString("en");
  const every = rows.flatMap(p => p.apps.map(a => [a, p])), of = test => every.filter(([a, p]) => test(a, p)).length;
  const drawn = every.length, once = new Set(every.map(([a]) => applicationKey(a.case_id, a.district))).size, stated = held("applications");
  const [printed, apart, labels, repeated] = ["rows_printed", "rows_set_aside", "meeting_labels_left_out", "rows_repeated"].map(held);
  const known = [printed, apart, labels, repeated].every(x => x !== null);
  const box = body => ` <details class="count-block"><summary>怎麼算的？</summary><div>${body}</div></details>`;
  const refuse = why => box(`<p>${why}所以不列出算式。</p>`);
  if (stated === null) return refuse("申請資料沒有記載件數，無法核對，");
  if (drawn !== stated || once !== drawn) return refuse(`數字對不上：申請資料記載 ${n(stated)} 件，本頁列出 ${n(drawn)} 件${once === drawn ? "" : `，其中不重複的有 ${n(once)} 件`}，`);
  const left = known ? printed - apart - labels - repeated : stated;
  if (left !== stated) return refuse(`數字對不上：網頁印出的列扣除不採用的列後是 ${n(left)} 件，申請資料記載 ${n(stated)} 件，`);

  const review = (a, p) => a.group === "review" && !isLate(p, a), units = test => rows.filter(p => isUnit(p) && p.apps.some(a => test(a, p))).length;
  const line = (label, value, cls = "") => `<tr${cls && ` class="${cls}"`}><th scope="row">${label}</th><td>${value < 0 ? "−" : ""}${n(Math.abs(value))}</td></tr>`;
  const some = (label, value, cls) => value ? line(label, value, cls) : "";
  return box(`<table>` +
    (known ? line("12 個行政區頁面印出的列", printed) + some("案件編號有誤，暫不採用", -apart) + some("審議會會議名稱，不是案件", -labels) + some("重複印出的案件", -repeated) : "") +
    line("申請案件", stated, "sum") +
    some(`在核定單元內（${n(rows.filter(p => !isUnit(p) && p.apps.length).length)} 個）`, of((a, p) => !isUnit(p))) +
    some("核定表已有核定（實心圓）", of((a, p) => !isUnit(p) && p.drawn.get(a) === "node"), "part") +
    some("核定表沒有核定（虛線圓）", of((a, p) => !isUnit(p) && p.drawn.get(a) !== "node"), "part") +
    some(`在沒有核定的單元內（${n(units(() => true))} 個）`, of((a, p) => isUnit(p))) +
    line("審議中", of(a => a.group === "review"), "sum") +
    line("核定表已有核定", of((a, p) => isLate(p, a)), "part") +
    line("其他，在核定單元內", of((a, p) => review(a, p) && !isUnit(p)), "part") +
    line(`其他，在沒有核定的單元內（${n(units(review))} 個）`, of((a, p) => review(a, p) && isUnit(p)), "part") +
    `</table>` +
    (known ? "" : `<p>申請資料尚未提供列數，所以從申請案件算起。</p>`) +
    (of(a => a.why) ? `<p>其中 ${n(of(a => a.why))} 件的歸屬待人工確認。</p>` : "") +
    `<p>以上由本站計算。核定案件的算法見<a href="../docs/release-diff.html#chain">核定表各期的差異說明</a>。</p>`);
}
// The panel lies over the page, so a click beside it and Escape close it, as with the drop-downs.
function closeCountBlock(meta) {
  const block = () => meta.querySelector(".count-block[open]");
  document.addEventListener("click", ev => { const d = block(); if (d && !d.contains(ev.target)) d.open = false; });
  document.addEventListener("keydown", ev => { const d = block(); if (d && ev.key === "Escape") { d.open = false; d.querySelector("summary").focus(); } });
}
// A failed day writes nothing, so only the clock of the reader can say that the file is old.
function ageWarning(own, stamp, now) {
  if (!own) return "未載入申請資料（缺少 applications.data.js）。以下只有核定單元，以及隨核定表更新的申請狀態。";
  const hours = (now - new Date((stamp || {}).confirmed_at || NaN)) / 36e5;
  if (Number.isNaN(hours)) return `無法確認申請資料的時間：申請單元是 ${toMinute(own.observed_at)} 讀取的內容，可能已過時。核定單元不受影響。`;
  return hours < STALE_HOURS ? "" : `申請單元的資料可能已過時：更新審議辦理情形最後一次確認是 ${toMinute(stamp.confirmed_at)}，距今 ${Math.floor(hours)} 小時。核定單元不受影響。`;
}

// ---------- the graph ----------

// The words of the city's page. A word of approval always names the list as its source.
function appPhrase(a) {
  const s = lastPart(a.status) || "狀態空白";
  if (a.group === "none") return `辦理情形狀態「${s}」`;
  return a.group === "approved" || a.group === "execution" || /核定|核准|執行階段/.test(s) ? `辦理情形記載「${s}」` : s;
}
// The words of a circle. Zones with another word say so, each with its zone.
function circlePhrase(p, n) {
  const said = byValue(casesOf(n), appPhrase);
  return said.length === 1 ? said[0][0] : said.map(([v, own]) => `${own.map(a => zoneOf(p, a)).join("、")} ${v}`).join("／");
}
const circleTip = (p, n) => casesOf(n).map(a => `申請案 ${a.case_id}${n.zones ? ` ${zoneOf(p, a)}` : ""}　${a.status || ""}（未列核定表）${isJoined(p, a) ? `　${joinedText(a)}` : ""}`).join("\n") ||
  `申請案 ${n.case_id}　（未列核定表）`;
// The applications that no circle of the payload draws, in the form of a drawn orphan.
function applicationNodes(p) {
  return appsOf(p).filter(a => !p.drawn.get(a)).map(a => ({
    recno: "v" + a.id, date: "", undated: true, stage: a.stage || "階段未辨識", track: a.track || "種類未辨識", area: "",
    is_current: false, virtual: true, added: true, case_id: a.case_id, case_name: a.case_name, schedule: GROUP_DEAD_END[a.group] || "",
    links: { taipei: [a.case_id] }, milestones_taipei_case: a.applied ? { [appliedField(a)]: a.applied } : {}, app: a,
  }));
}
// A circle without any date stands after the last dated row with a lower case number, above all when there is none.
// Before, "" sorted it above every approval. rowDate and caseKey are the ones of the graph.
function placeUndated(members, rowDate, caseKey) {
  const undated = members.filter(m => m.virtual && !rowDate(m)), dated = members.filter(m => !undated.includes(m));
  if (!undated.length || !dated.length) return members;
  const top = [], after = dated.map(() => []);
  for (const m of undated) {
    let i = dated.length - 1;
    while (i >= 0 && !(caseOrder(caseKey(dated[i])) && caseOrder(caseKey(dated[i])) < caseOrder(caseKey(m)))) i--;
    (i < 0 ? top : after[i]).push(m);
  }
  return [...top, ...dated.flatMap((m, i) => [m, ...after[i]])];
}
// Two parts of one unit run side by side, so no line of succession joins them (A基地, B基地).
const sideBySide = (p, a, b) => (isUnit(p) || a.added || b.added) && casePartKey(a.case_name) !== casePartKey(b.case_name);

// ---------- a case that a person joined ----------

// The land rule leaves a case outside that declares another parcel count, and the identity ledger can join it. The strength, the
// applicant and the counts are statements of the record (joined-application-notice, O15); a part that it does not state is left out.
const JOINED = { parcels_most: "抽查的地號多數相同，筆數相近", parcels_part: "抽查的地號有相同者，但筆數不同，可能是範圍調整",
  parcel_named: "只確認案名的地號在本單元內，其他範圍未確認" };
const JOINED_APPLICANT = { same: "申請人是本單元核定案的實施者", different: "更新審議辦理情形的申請人與本單元實施者的名稱不同", unknown: "更新審議辦理情形沒有可比對的申請人" };
// A row without a project of the payload has no 本單元 to compare with.
const isJoined = (p, a) => !isUnit(p) && !!a.joined;
function joinedText(a) {
  const j = a.joined, counts = j.counts || [];
  const parts = [JOINED[j.strength], j.declared && counts.length ? `案名記載 ${j.declared} 筆，本單元的核定記載 ${counts.join("、")} 筆` : "",
    JOINED_APPLICANT[j.applicant], j.later ? "編號晚於本單元最早的案件" : ""].filter(Boolean);
  return `由人工併入本單元${parts.length ? `：${parts.join("；")}` : ""}。`;
}

function detailHead(p, hasOrphans, hasCallouts, districtMark = "") {
  const facts = [p.district, p.section, p.implementer || "實施者未載明",
    p.nodes.length ? `核定 ${p.member_recnos.length} 筆` : p.apps.some(a => a.held_by) ? "歸屬待人工確認" : "未列核定表",
    p.apps.length ? `更新審議辦理情形 ${p.apps.length} 個案件編號` : ""];
  return `<h2>${districtChip(p)}${escapeHtml(titleOf(p))}${uidLink(p)}</h2>
      <div class="district">${facts.filter(Boolean).map(escapeHtml).join(" · ")}${districtMark}</div>
      <div class="legend">
        ${p.nodes.length ? `<span class="dot">核定（見事業計畫核定一覽表）</span><span class="dot now">現況</span>` : ""}
        ${hasOrphans ? `<span class="dot app">審議案件（見更新審議辦理情形）</span>` : ""}
        ${p.nodes.length ? `<span class="rev">版本（核定時序）</span>` : ""}
        ${hasCallouts ? `<span class="lead-line">異動摘要</span>` : ""}
      </div>`;
}

// ---------- the table ----------

const APPLICATION_COLUMNS = { case_ids: "案件編號", applied: "申請日期", page_status: "目前辦理情形" };
// The columns of the table in the order of the user (2026-12-29); 展開全部 adds the others at the end.
const RECORD_COLUMNS = ["recno", "case_ids", "is_current", "stage", "track", "case_name", "applied", "date", "page_status", "land", "section", "implementer", "planner",
  "review_flags", "auto_fixes", "recovery", "milestones"];
const casePage = cid => `<a href="https://gis.uro.taipei/r_progress_detail.aspx?case_id=${encodeURIComponent(cid)}" target="_blank" rel="noopener">${escapeHtml(cid)}</a>`;
function caseLink(a) {
  return casePage(a.case_id) +
    (a.printed_as ? `<span class="muted">（更新審議辦理情形印為 ${escapeHtml(a.printed_as)}）</span>` : "") +
    (a.conflict ? mark("doubt", "編號重複", `同一編號也印在：${a.conflict.join("；")}`) : "") +
    (a.known_as ? mark("doubt", "同名另有編號", `同名案件另有編號 ${a.known_as.join("、")}`) : "");
}
// What the platform prints, "" when nobody read it or when it prints nothing. 無 is a word of the page, and no step of the case.
const platformText = a => ["phrase", "word_only"].includes((a.header || {}).state) ? String(a.header.text || "") : "";
const platformWord = a => platformText(a) === "無" ? "" : platformText(a);
const plainWord = s => String(s || "").replace(/\s/g, "").replace("事事業", "事業");          // as _plain() of application_records.py
// `differs` of the data leaves out a list that says 無 or 其他. The page compares the two texts itself, so no word stays hidden.
const wordsDiffer = a => (a.header || {}).state === "phrase" && !!platformWord(a) && plainWord(platformWord(a)) !== plainWord(a.status);
const PAGE_HINT = { list: `<abbr class="from" title="更新審議辦理情形">(審議)</abbr>`, platform: `<abbr class="from" title="更新案件進度查詢">(進度)</abbr>` };
// One column for the two pages of the city: one word when they agree. When they do not, both words in full, always in this order (O-D20).
function pageStatus(a, p) {
  const e = escapeHtml, list = a.status || "（空白）", word = platformText(a);
  const marks = isLate(p, a) ? mark("quiet", "核定表已列") : a.group === "approved" && p.drawn.get(a) !== "node" ? mark("doubt", "未列核定表") : "";
  if (!word) return e(list) + PAGE_HINT.list + marks;
  if (plainWord(word) === plainWord(a.status)) return e(list) + marks;
  return `${e(list)}${PAGE_HINT.list}/${e(word)}${a.header.state === "word_only" ? "（簡化狀態）" : ""}${PAGE_HINT.platform}` +
    (wordsDiffer(a) ? mark("doubt", "與更新審議辦理情形不同") : "") + marks;
}
// The word of several cases. A zone that nobody asked about has only the word of the list; when that is the one of a zone that was read, it stands once.
const statusOf = (p, cases) => eachCase(p, cases, a => a.id ? pageStatus(a, p) : elsewhere(p, a.case_id),
  a => a.id && !wasRead(a) && cases.some(b => b.id && wasRead(b) && b.status === a.status) ? whyUnread(a, "進度查詢未讀取") : "");
const appliedOf = (p, cases, sep) => eachCase(p, cases, a => a.applied ? `${escapeHtml(a.applied)}<br><span class="muted">${appliedField(a)}</span>` : "—",
  a => a.id && !a.applied && !wasRead(a) && cases.length > 1 ? whyUnread(a, "未讀取") : "", sep);
// The cell of a drawn case whose application is not in this row (萬隆519 and 623 both draw 09611281).
function elsewhere(p, cid) {
  const unsure = (p.unsure || {})[cid], other = APPLICATION_ROWS.get(applicationKey(cid, p.district));
  if (unsure) return applicationLink(unsure, "歸屬待人工確認");
  if (other) return applicationLink(other.a, `見 ${titleOf(other.row)}`);
  // "not printed" is a statement about the whole list, and only with the application file the whole list is here
  return `<span class="muted">${window.APPLICATIONS ? "更新審議辦理情形未刊載" : "未載入"}</span>`;
}
function applicationCell(col, p, n) {
  const cases = n.app ? casesOf(n) : inZones(p, ((n.links || {}).taipei || []).map(cid => applicationOf(p, cid) || { case_id: cid }));
  if (!cases.length) return "—";
  if (col === "page_status") return statusOf(p, cases);
  if (col === "applied") return appliedOf(p, cases);
  // the zone stands beside the number when the name of the row does not say it
  const named = a => zoneOf(p, a) && (cases.length > 1 || zoneOf(p, a) !== partLabel(n.case_name)) ? ` ${zoneTag(p, [a])}` : "";
  return cases.map(a => caseLink(a) + named(a) + (isJoined(p, a) ? mark("quiet", "人工併入", joinedText(a)) : "")).join("<br>");
}
// What a row without an approval knows of the gazette columns; the others show —.
const applicationRecord = n => ({ stage: n.stage, track: n.track, case_name: n.case_name, implementer: (n.app || {}).applicant });

// ---------- the stage of both plans, and the short labels of the table ----------

// One case can be the third change of 事業計畫 and the first of 權利變換 (the user, 2026-12-31). An approval holds both stages. The record of an
// application holds the first one only, and its name holds both; the rule is the one of cleanse.py: a second stage stands directly after 及.
function bothStages(n) {
  if (!n.virtual) return perTrackStageText(n).trim();
  const second = /事業計畫案?及(擬訂|變更(?:\(第[一二三四五六七八九十]+次\))?)(?:都市更新)?權利變換/.exec(String(n.case_name || "").replace(/（/g, "(").replace(/）/g, ")"));
  return perTrackStageText({ ...n, stage_權利變換: second ? second[1] : "" }).trim();
}
const SHORT_TRACK = { 事業概要: "概要", 事業計畫: "事計", 權利變換: "權變" };
// The label is short and the tooltip has the words of the city. 變更 without a number stays 變更: nobody says that it is the first one.
function shortCell(n, col) {
  const track = n.track || "", stage = bothStages(n), label = (long, short) => `<abbr title="${escapeHtml(long)}">${escapeHtml(short)}</abbr>`;
  if (col === "track") return track ? label(track, track.split("、").map(t => SHORT_TRACK[t] || t).join("、")) : "—";
  if (!stage) return "—";
  const plans = track.split("、"), stages = stage.split("/");
  return label(stages.length > 1 ? plans.map((t, i) => `${t}：${stages[i]}`).join("；") : `${track}：${stage}`, stage.replace(/變更\(第([一二三四五六七八九十]+)次\)/g, "變$1"));
}

// ---------- a difference between the pages of the city ----------

// The base of a field is 更新案件進度查詢 for an application and 事業計畫核定一覽表 for an approval (O-D20). Another value stands beside it with its source.
// Spaces, commas, full stops, brackets, 臺/台 and the small words 等, 案, 與, 及 are no difference (the user, 2026-12-30). The hyphen stays: 14-2 is not 142.
const sameText = (a, b) => { const bare = s => plainText(s).replace(/[等案與及]/g, ""); return bare(a) === bare(b); };
// A zone that only one page writes is no difference; two different zones are one.
const sameName = (a, b) => sameText(withoutPart(a), withoutPart(b)) && (!partLabel(a) || !partLabel(b) || partLabel(a) === partLabel(b));
const APPLICATION_SAYS = {          // [the base, the other page]; a field of the platform stands in the record only when it differs
  case_name: a => a.platform_name ? [a.platform_name, a.case_name] : [a.case_name, ""],
  implementer: a => a.platform_applicant ? [a.platform_applicant, a.applicant] : [a.applicant, ""],
  place: a => a.platform_place ? [a.platform_place, a.place] : [a.place, ""],
};
const APPROVED_FIELDS = { "事業計畫": ["核定日期"], "事業計畫、權利變換": ["核定日期", "權變核定日期"], "權利變換": ["權變核定日期"], "事業概要": ["概要核准日期"] };
// The approval date of the platform for this kind of plan, "" when one of them is the date of the row or when there is none.
function otherApprovalDate(p, n, cid) {
  const held = ((p.links || {}).case_milestones || {})[cid] || {}, days = (APPROVED_FIELDS[n.track] || []).map(k => held[k]).filter(Boolean).map(d => fmtDate(String(d)));
  return days.includes(n.date) ? "" : days[0] || "";
}
const APPROVAL_SAYS = {             // [[text, source], ...]. The site holds no 實施者 of the platform for an approval, so it says nothing about it.
  case_name: (p, n, cid) => [[(applicationOf(p, cid) || {}).case_name, "list"], [p.platformNames[cid], "platform"]],
  implementer: (p, n, cid) => [[(applicationOf(p, cid) || {}).applicant, "list"]],
  date: (p, n, cid) => [[otherApprovalDate(p, n, cid), "platform"]],
};
// [the other text in full with the part that differs in bold, the part of the base that it lacks]: two names of forty characters can differ in one word.
function differingPart(base, other) {
  const a = [...String(base || "")], b = [...other], e = s => escapeHtml(s.join(""));
  let i = 0, j = 0;
  while (i < a.length && i < b.length && a[i] === b[i]) i++;
  while (j < a.length - i && j < b.length - i && a[a.length - 1 - j] === b[b.length - 1 - j]) j++;
  return i + j < b.length ? [`${e(b.slice(0, i))}<b>${e(b.slice(i, b.length - j))}</b>${e(b.slice(b.length - j))}`, ""] : [e(b), `，少「${e(a.slice(i, a.length - j))}」`];
}
// The markup of each other value with its source and, when only some zones have it, their zones.
function compared(p, n, col) {
  const cases = n.virtual ? casesOf(n) : inZones(p, ((n.links || {}).taipei || []).map(cid => ({ case_id: cid }))), many = cases.length > 1;
  const same = col === "case_name" ? sameName : sameText, show = t => col === "case_name" && many ? withoutPart(t) : t, found = new Map();
  for (const a of cases) {
    const [base, said] = n.virtual ? (([b, other]) => [b, [[other, "list"]]])(APPLICATION_SAYS[col](a)) : [n[col], APPROVAL_SAYS[col](p, n, a.case_id)];
    for (const [text, from] of said) {
      if (!text || !base || same(base, text)) continue;
      const known = found.get(show(text)) || { base: show(base), from: new Set(), cases: new Set() };
      found.set(show(text), { ...known, from: known.from.add(from), cases: known.cases.add(a) });
    }
  }
  return [...found].map(([text, x]) => {
    const [shown, lacks] = differingPart(x.base, text);
    return shown + ["list", "platform"].filter(k => x.from.has(k)).map(k => PAGE_HINT[k]).join("") + lacks + (many && x.cases.size < cases.length ? ` ${zoneTag(p, [...x.cases])}` : "");
  });
}
const baseOf = (p, n, col) => n.app ? eachCase(p, casesOf(n), a => escapeHtml(n.zones && col === "case_name" ? withoutPart(APPLICATION_SAYS[col](a)[0]) : APPLICATION_SAYS[col](a)[0] || "—"))
  : escapeHtml(String(n[col] || "—"));
const COMPARED_COLUMNS = ["case_name", "implementer", "date"];
const comparedCell = (p, n, col) => n.virtual && (col === "date" || !n.app) ? escapeHtml(col === "date" ? "—" : applicationRecord(n)[col] || "—")
  : baseOf(p, n, col) + compared(p, n, col).map(x => `<span class="other">⚠ ${x}</span>`).join("");
const differenceLines = (p, n, fields) => fields.flatMap(([col, name]) => compared(p, n, col).map(x => `<p class="flag">⚠ ${name}不同：${x}</p>`)).join("");

function sourceTimes(p) {
  const own = window.APPLICATIONS || {}, read = t => t ? `${toMinute(t)} 讀取` : "讀取時間未記錄";
  const inside = isUnit(p) ? 0 : p.apps.length - p.fresh, list = [];
  if (inside) list.push(`${read(window.PROJECTS.applications_observed_at)}（隨核定表更新）`);
  if (isUnit(p)) list.push(read(own.observed_at));
  else if (p.fresh) list.push(`${inside ? `另 ${p.fresh} 件 ` : ""}${read(own.observed_at)}`);
  const noApproval = isUnit(p) && !p.apps.some(a => a.held_by) ? "，沒有找到這個單元的核定" : "";
  return [list.length ? `更新審議辦理情形：${list.join("；")}` : "", p.apps.length ? `更新案件進度查詢：${platformTimes(p, read)}` : "",
    `事業計畫核定一覽表：統計至 ${window.PROJECTS.published_date || ""}${noApproval}`].filter(Boolean).map(escapeHtml).join("　·　");
}
// The platform is read case by case, so each case can have a time of its own.
function platformTimes(p, read) {
  const asked = p.apps.filter(a => ["phrase", "word_only", "none"].includes((a.header || {}).state)), timed = asked.filter(a => a.header.at);
  const byTime = [...new Set(timed.map(a => read(a.header.at)))].map(t => `${t}（${timed.filter(a => read(a.header.at) === t).map(a => a.case_id).join("、")}）`);
  if (asked.length > timed.length) byTime.push(`${timed.length ? "其他" : ""}讀取時間未記錄`);
  return byTime.join("；") || "未讀取";
}

// ---------- what is not certain ----------

// One notice for a plan (the user, 2026-12-30): the zones with the same text are named together, and a zone with another text has its own sentence in it.
function oneNotice(p, zones, cases, textOf, numberOf) {
  const named = a => numberOf(a) + (zones.length > 1 ? ` ${zoneTag(p, [a])}` : "");
  return byValue(cases, textOf).map(([text, own]) => text.replace("{no}", () => own.map(named).join("、"))).join(" ");
}
// The date of an approval that the platform holds. A zone without it is named, because the others do not speak for it.
function approvalNotice(p, zones) {
  const stated = zones.filter(a => a.platform_approval), rest = zones.filter(a => !a.platform_approval), number = a => escapeHtml(a.case_id);
  if (!stated.length) return "";
  return oneNotice(p, zones, stated, a => `{no}：${platformApproval(a)}`, number) +
    (rest.length ? ` ${oneNotice(p, zones, rest, a => `{no}：${wasRead(a) ? "更新案件進度查詢沒有核定日期" : whyUnread(a, "更新案件進度查詢未讀取")}。`, number)}` : "");
}
function notesOf(p) {
  const newest = shownCases(p)[0], shown = newest ? zonesOf(p, newest) : [];       // the section has the notice of the newest plan only
  const out = [], u = p.unit || {}, e = escapeHtml, projects = ids => ids.map(projectLink).join("、");
  const plain = a => e(a.case_id);
  const kinds = [      // [is it about this case?, its text with {no} for the number, the number]
    [a => a.why, a => `{no} 待人工確認：${e(a.why)}。` + ((a.fits || []).length ? `可能的單元：${projects(a.fits)}。` : "") +
      (a.held_by ? `目前收錄這個編號的單元：${projects(a.held_by)}。` : ""), plain],
    [a => a.conflict, a => `編號 {no} 重複：更新審議辦理情形也把${a.printed_as ? e(a.printed_as) : "它"}印在「${a.conflict.map(e).join("」「")}」。個案連結可能開啟另一件。`,
      a => `${e(a.case_id)}${a.printed_as ? `（更新審議辦理情形印為 ${e(a.printed_as)}）` : ""}`],
    [a => a.known_as, a => `{no}：同名案件在本單元另有編號 ${a.known_as.map(e).join("、")}。更新審議辦理情形兩個編號都有刊載，未合併。`, plain],
    [a => isJoined(p, a), a => `{no} ${e(joinedText(a))}`, plain],
    [a => a.maybe, a => `{no} 可能就是本圖的 ${e(a.maybe)}：案名不完全相同，未自動合併。`, plain],
  ];
  for (const zones of plansOf(p, p.apps)) {
    out.push(...kinds.map(([about, text, no]) => oneNotice(p, zones, zones.filter(about), text, no)), approvalNotice(p, zones.filter(a => !shown.includes(a))));
  }
  if (u.lost_project) out.push(`這件申請符合單元 ${e(u.lost_project)}，但目前的核定表資料沒有這個單元。`);
  for (const x of u.applicant_changes || []) out.push(`實施者曾變更：${e(x.from)} → ${e(x.to)}`);
  for (const x of u.possible_same || []) out.push(`可能為同一單元（未合併）：${applicationLink(x, x.name)}${x.place ? `（${e(x.place)}）` : ""}`);
  return out.filter(Boolean).map(t => `<p class="flag flag-app">⚠ ${t}</p>`).join("");
}

// ---------- which applications have a section ----------

// Open: one of the two pages of the city has the case under review, the first page does not call it approved, and no gazette row holds it.
// The words of an end are those of `platform_answers.is_open()`, which decides what the lane asks; a test compares them.
const PLATFORM_SHUT = /撤回|駁回|失效|撤銷|廢止|執行階段|業經本府核|^已核|完工|備查|施工/;
const stillOpenThere = a => !["", "其他"].includes(platformWord(a)) && !PLATFORM_SHUT.test(platformWord(a));
const isOpen = (p, a) => p.drawn.get(a) !== "node" && !isLate(p, a) &&
  (a.group === "review" || (!["approved", "execution"].includes(a.group) && stillOpenThere(a)));
// Newer than the approvals (O-D18): the first seven digits of the number, or the application date. The last digit is not a safe order:
// 10705046 was filed three weeks after 10705045, and 64 of 1,357 pairs stand the other way round. A number of another form is no order.
const sevenDigits = cid => Math.floor(caseOrder(cid) / 10);
function isNewer(p, a) {
  if (!p.nodes.length) return true;
  const own = sevenDigits(a.case_id), approved = p.nodes.flatMap(n => (n.links || {}).taipei || []).map(sevenDigits);
  return (own > 0 && own >= Math.max(0, ...approved)) || (!!a.applied && a.applied > p.sortDate);
}
const openCases = p => appsOf(p).filter(a => isOpen(p, a)).sort(newestFirst);
const shownCases = p => openCases(p).filter(a => isNewer(p, a));
// The cases that the section 審議中案件 speaks about: the newer open ones, and each zone of the plan of the newest one.
const sectionCases = p => { const shown = shownCases(p); return shown.length ? [...new Set([...shown, ...zonesOf(p, shown[0])])] : []; };

// ---------- one section for each case below the table ----------

// Each figure of a section belongs to the case that its title names (one-form-for-every-row, O19).
const listOf = names => names.length > 1 ? `${names.slice(0, -1).join("、")}與${names[names.length - 1]}` : names.join("");
const OWN_KEYS = ["case_id", "review_flags", "area", "approved"];          // of a record, and of a column of implementation_by_area
const filledFields = o => Object.fromEntries(Object.entries(o || {}).filter(([k, v]) => !OWN_KEYS.includes(k) && String(v).trim() !== "" && Number(v) !== 0));
const cityCard = (title, fields, labels, of = "") => renderObjectCard(title, "taipei", "北", fields, labels, of);
const cardRow = cards => `<div class="lead-cards">${cards.join("")}</div>`;
const whoAndWhere = (who, where) => `<p class="muted">${[`實施者：${who || "未載明"}`, where && `位置：${where}`].filter(Boolean).join("　·　")}</p>`;
// The same two for the cases of an application section, from the base of each field.
const whoAndWhereOf = (p, n) => { const said = col => eachCase(p, casesOf(n), a => escapeHtml(APPLICATION_SAYS[col](a)[0] || ""), () => "", "；"); return whoAndWhere(said("implementer"), said("place")); };
// A card of a section with more than one case: one table, one column for each case (O-D22). A column is {head, values, note}; `note` says why it has no
// value. A field with 0 in every column is not listed; 0 beside a value is a statement. "" when no column has a value.
function columnCard(title, columns, labels) {
  const filled = columns.map(c => filledFields(c.values)), some = new Set(filled.flatMap(Object.keys)), keys = [];
  if (!some.size) return "";
  for (const c of columns) {                    // a field that only a later column has stands where that column has it
    let at = -1;
    for (const k of Object.keys(c.values || {})) if (some.has(k)) { const i = keys.indexOf(k); at = i < 0 ? at + 1 : i; if (i < 0) keys.splice(at, 0, k); }
  }
  const order = Object.keys(labels), place = k => order.includes(k) ? order.indexOf(k) : order.length;
  keys.sort((a, b) => place(a) - place(b));
  const stated = v => v !== "" && v !== null && v !== undefined;
  const rows = keys.map((k, i) => `<tr><th scope="row">${escapeHtml(labels[k] || k)}</th>` + columns.map((c, j) => Object.keys(filled[j]).length
    ? `<td>${stated(c.values[k]) ? escapeHtml(fmtDate(String(c.values[k]))) : "—"}</td>` : i ? "" : `<td class="unread" rowspan="${keys.length}">${escapeHtml(c.note)}</td>`).join("") + "</tr>");
  return `<div class="wide"><details class="milestone-card" open>
    <summary class="milestone-summary"><span class="milestone-title">${escapeHtml(title)}</span> <span class="milestone-badge taipei">北</span></summary>
    <div class="area-table-scroll"><table class="area-table"><thead><tr><td></td>${columns.map(c => `<th scope="col">${c.head}</th>`).join("")}</tr></thead>
      <tbody>${rows.join("")}</tbody></table></div></details></div>`;
}

// A date that the platform holds for a case that the list still calls 審議中. It stands in the section of the case, or in the notes.
function platformApproval(a) {
  if (!a.platform_approval) return "";
  const e = escapeHtml, near = a.gazette_near;
  return `更新案件進度查詢已有 ${Object.entries(a.platform_approval).map(([k, v]) => `${e(k)} ${e(v)}`).join("、")}，但更新審議辦理情形仍為「${e(lastPart(a.status))}」。` +
    (near ? `核定表在 ${e(near.date)} 有這個單元的核定，編號是 ${near.cases.map(e).join("、")}。兩者可能是同一件，未自動合併。` : "核定表還沒有對應的核定。");
}
// A function, because app.js loads after this file and holds the labels.
const platformCards = () => [["階段辦理過程", "dates", {}], ["執行階段", "plan", IMPL_LABELS], ["獎勵資料", "rewards", REWARD_LABELS]];
// The numbers of a section, each with its zone when the section has more than one.
const numbersOf = (p, cases) => cases.map(a => caseLink(a) + (cases.length > 1 ? ` ${zoneTag(p, [a])}` : "")).join("、");
function openSection(p, open) {
  const a = open[0], e = escapeHtml, zones = zonesOf(p, a), many = zones.length > 1, others = open.filter(x => !zones.includes(x)), read = zones.filter(z => z.detail);
  const n = { virtual: true, app: a, zones: many ? zones : null };
  const where = a.gazette_near ? mark("quiet", "更新審議辦理情形仍列審議中") : mark("review", `審議中，見${a.group === "review" ? "更新審議辦理情形" : "更新案件進度查詢"}`);
  let s = `<section class="case-section app"><h3>審議中案件　${numbersOf(p, zones)} ${where}</h3><p>${baseOf(p, n, "case_name")}</p>${whoAndWhereOf(p, n)}
    <p>目前辦理情形：${statusOf(p, zones)}</p>${differenceLines(p, n, [["case_name", "案名"], ["implementer", "實施者"], ["place", "位置"]])}`;
  if (others.length) s += `<p class="muted">同時審議中：${others.map(caseLink).join("、")}</p>`;
  const late = many ? approvalNotice(p, zones) : platformApproval(a);
  if (late) s += `<p class="flag">⚠ ${late}</p>`;
  if (!read.length) {
    const why = z => ({ unknown: "更新案件進度查詢查無這個編號。", other_case: "更新案件進度查詢的這個編號是另一件案件，所以不顯示它的資料。" }[z.platform_note] || "更新案件進度查詢的資料未讀取。");
    return s + `<p class="muted">${eachCase(p, zones, why)}</p></section>`;
  }
  const times = eachCase(p, read, z => z.detail.at ? `${e(toMinute(z.detail.at))} 讀取` : "讀取時間未記錄", () => "", "；");
  const kinds = platformCards(), cards = kinds.map(([name, key, labels]) => !many ? cityCard(name, key === "dates" ? a.detail.dates : filledFields(a.detail[key]), labels)
    : columnCard(name, zones.map(z => ({ head: `${e(zoneOf(p, z))}<br>${casePage(z.case_id)}`, values: (z.detail || {})[key],
      note: !z.detail ? whyUnread(z, "未讀取") : z.detail[key] ? "尚無資料" : "未讀取" })), labels));
  s += `<p class="muted">資料來源：更新案件進度查詢，${times}。這些是審議中的數據，核定時可能改變。數值為 0 的欄位不列出。</p>` + cardRow(cards);
  // Two different facts: the city has nothing, and nobody asked.
  const empty = kinds.filter(([, key], i) => !cards[i] && key !== "dates"), asked = ([, key]) => read.some(z => z.detail[key]);
  const nothing = empty.filter(asked).map(x => x[0]), unread = empty.filter(x => !asked(x)).map(x => x[0]);
  if (nothing.length) s += `<p class="muted">更新案件進度查詢還沒有這個案件的${listOf(nothing)}。</p>`;
  if (unread.length) s += `<p class="muted">${listOf(unread)}未讀取。</p>`;
  return s + "</section>";
}
// A unit without an open application: the words of the city for its newest plan. The site asks the platform only about open cases.
function closedSection(p) {
  const a = p.apps[0], zones = zonesOf(p, a), n = { virtual: true, app: a, zones: zones.length > 1 ? zones : null };
  const applied = eachCase(p, zones, z => z.applied ? `${appliedField(z)} ${escapeHtml(z.applied)}` : "", () => "", "；");
  return `<section class="case-section app ended"><h3>最新的申請　${numbersOf(p, zones)} ${mark("quiet", GROUP_LABEL[a.group] || GROUP_LABEL.none)}</h3><p>${baseOf(p, n, "case_name")}</p>${whoAndWhereOf(p, n)}
    <p>目前辦理情形：${statusOf(p, zones)}${applied ? `　·　${applied}` : ""}</p>${differenceLines(p, n, [["case_name", "案名"], ["implementer", "實施者"], ["place", "位置"]])}
    <p class="muted">這裡沒有階段辦理過程、執行階段與獎勵資料：本站只在「更新案件進度查詢」讀取審議中的案件。案件編號連到該案的頁面。</p></section>`;
}
// The dates of a case: its own ones, and those that a permit gave to it, which stand only in the merged list of the project under its number.
function datesOf(p, cid) {
  const links = p.links || {}, own = (links.case_milestones || {})[cid] || {}, merged = links.milestones_taipei || {}, out = Object.fromEntries(Object.entries(own).filter(([, day]) => day));
  for (const [label, c] of Object.entries(links.milestones_source || {})) if (c === cid && !out[label] && merged[label]) out[label] = merged[label];
  return out;
}
// Only the current approval (the user, 2026-12-29): an older one can hold other data, and it stays in the graph and in the table.
function approvedSection(p) {
  const e = escapeHtml, links = p.links || {}, now = p.nodes.find(n => n.is_current) || p.nodes[0], areas = p.implementation_by_area || [];
  const cases = inZones(p, ((now.links || {}).taipei || []).map(cid => ({ case_id: cid }))), ids = cases.map(a => a.case_id);
  const figures = now.implementation_by_case || (now.implementation ? { [now.implementation.case_id]: now.implementation } : {}), rewards = now.rewards_by_case || {};
  // One column for each case. The areas of a split unit are the columns of every card, also when the newest case of one stands on an older row
  // (逸仙151, 玉成166, 懷生931, 萬隆463; the user, 2026-12-30).
  const columns = areas.length ? areas.map(a => ({ cid: a.case_id, zone: a.area, day: a.approved, plan: a }))
    : cases.map(a => ({ cid: a.case_id, zone: zoneOf(p, a), day: now.date, plan: figures[a.case_id] }));
  const older = columns.length > 1 ? columns.filter(c => !ids.includes(c.cid)) : [], missing = [], national = links.milestones_national || {};
  // 玉成166: no column is a current case, because the city gives the figures of the whole unit to both. The dates are still those of the
  // current cases (the user, 2026-12-30), and only the figures come from the older ones.
  const allOlder = older.length > 0 && older.length === columns.length;
  const dated = allOlder && cases.length ? cases.map(a => ({ cid: a.case_id, zone: zoneOf(p, a), day: now.date })) : columns;
  const card = (name, valuesOf, labels, own = columns) => {
    const html = own.length > 1 ? columnCard(name, own.map(c => ({ head: [e(c.zone), casePage(c.cid), c.day && `核定 ${e(c.day)}`].filter(Boolean).join("<br>"), values: valuesOf(c), note: "本站沒有資料" })), labels)
      : own.map(c => cityCard(name, name === "階段辦理過程" ? valuesOf(c) : filledFields(valuesOf(c)), labels)).join("");
    if (!html) missing.push(name);
    return html;
  };
  const cards = [card("階段辦理過程", c => datesOf(p, c.cid), {}, dated),
    Object.keys(national).length ? renderObjectCard("推動歷程（國土署）", "national", "國", national, {}, links.twur ? `<a href="${e(links.twur)}" target="_blank" rel="noopener">都市更新入口網</a>` : "") : "",
    card("執行階段", c => c.plan, IMPL_LABELS), card("獎勵資料", c => rewards[c.cid], REWARD_LABELS)];
  const numbers = cases.map(a => casePage(a.case_id) + (cases.length > 1 && zoneOf(p, a) ? ` ${zoneTag(p, [a])}` : "")).join("、");
  return `<section class="case-section approved"><h3>核定案件　${numbers || "案件編號未記錄"} <span class="mark solid">核定 ${e(now.date)}，見核定表</span></h3><p>${e(now.case_name || "")}</p>
    ${whoAndWhere(e(now.implementer || p.implementer))}${differenceLines(p, now, [["case_name", "案名"], ["implementer", "實施者"], ["date", "核定日期"]])}
    <p class="muted">${allOlder ? "現況案件沒有分區的數據。階段辦理過程是現況案件的日期；其他各欄是該區最近一次有分區數據的核定，見欄首的日期。數值為 0 的欄位不列出。" : `只列現況案件的資料。數值為 0 的欄位不列出。${
    older.length ? `${older.map(c => `${e(c.zone)}（${casePage(c.cid)}）`).join("、")}不是現況案件，是該區最近一次有分區數據的核定，見欄首的日期。` : ""}`}</p>${cardRow(cards)}${missing.length ? `<p class="muted">本站沒有這個案件的${listOf(missing)}。</p>` : ""}</section>`;
}
// What the graph and the table hold and no section shows is said once, so that nobody looks for it.
function restLine(p, shown) {
  const rest = p.apps.filter(a => p.drawn.get(a) !== "node" && !shown.includes(a)), open = rest.filter(a => isOpen(p, a)), out = [];
  const ended = plansOf(p, rest.filter(a => !open.includes(a))).length;
  if (open.length) out.push(`另有 ${plansOf(p, open).length} 件仍列審議中（${open.map(a => casePage(a.case_id)).join("、")}），但編號與申請日期都不晚於已核定的案件`);
  if (ended) out.push(`其他已結束或未列核定表的申請 ${ended} 件`);
  return out.length ? `<p class="muted rest">${out.join("；")}。只列在上方的圖與表格。</p>` : "";
}
function renderSections(p) {
  const shown = shownCases(p), first = shown.length ? openSection(p, shown) : "";
  return isUnit(p) ? first || closedSection(p) : first + approvedSection(p) + restLine(p, sectionCases(p));
}
