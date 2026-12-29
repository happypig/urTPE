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

// ---------- the uid of a project ----------

// project-uid-on-the-page (O18). A project_id moves when a gazette adds an approval, and the uid stays. The daily file names
// the uid of each project, and the retired ones. The payload can be newer than the file, so a uid counts only for a project
// of the payload; a project that the file does not name has none, and nothing says that it is missing.
function addUids(rows, own) {
  const uids = (own || {}).project_uids || {}, retired = Object.entries((own || {}).retired_uids || {});
  for (const p of rows) {
    if (isUnit(p) || !uids[p.project_id]) continue;
    p.uid = uids[p.project_id];
    p.oldUids = retired.filter(([, now]) => now === p.uid).map(([old]) => old);
  }
}
const uidsOf = p => p.uid ? [p.uid, ...p.oldUids] : [];
const rowOfUid = (rows, uid) => rows.find(p => uidsOf(p).includes(uid));
// Only a text that starts as a uid finds one: its random digits hold a part of many case numbers, and the row does not show it.
const uidTexts = (p, query) => query.startsWith("u-") ? uidsOf(p).join(" ") : "";
const uidLink = p => p.uid ? `<a class="uid" href="#uid=${escapeHtml(encodeURIComponent(p.uid))}" title="本站的永久編號，不是市府的編號。專案代碼會隨新的核定表改變，這個編號原則上不變。">${escapeHtml(p.uid)}</a>` : "";

const rowKind = p => !isUnit(p) ? "approval" : p.apps.some(a => a.group === "review") ? "review" : "ended";
// A unit has no durable id, so its link names its newest application. It still opens after the approval, in the project.
// The link of a project holds both names: the uid finds it after a new gazette, and the project_id is for a page without the file.
const rowHash = p => isUnit(p) ? applicationHash(p.apps[0])
  : "#project=" + encodeURIComponent(p.project_id) + (p.uid ? "&uid=" + encodeURIComponent(p.uid) : "");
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
  const open = p.apps.filter(a => a.group === "review" && !stillListed(p, a)).length;
  const shut = p.apps.map(closedOnPlatform).find(Boolean);
  return (open ? mark("review", open > 1 ? `審議中 ${open}` : "審議中") : "") +
    (p.apps.some(a => stillListed(p, a)) ? mark("quiet", "仍列審議中", "更新審議辦理情形仍列審議中，但核定表已有核定") : "") +
    (isUnit(p) && rowKind(p) === "ended" ? mark("quiet", GROUP_LABEL[p.apps[0].group] || GROUP_LABEL.none) : "") +
    (shut ? mark("doubt", `⚠ 進度查詢記載${shut}`, `更新審議辦理情形仍列審議中，更新案件進度查詢記載${shut}`) : "") +
    (p.apps.some(a => a.why) ? mark("doubt", "待人工確認") : "") +
    (p.apps.some(a => isJoined(p, a)) ? mark("quiet", "含人工併入的申請", "這件申請宣告的筆數與本專案不同，由人工併入") : "");
}
function rowHtml(p, chips, area) {
  const others = p.apps.filter(a => p.drawn.get(a) !== "node").length;
  const count = isUnit(p) ? `申請 ${p.apps.length} 件` : `核定 ${p.member_recnos.length} 筆${others ? `，另有申請 ${others} 件` : ""}`;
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
  for (const [k, label] of [["approval", "核定專案"], ["review", "審議中的申請單元"], ["ended", "其他申請單元"]]) {
    const n = rows.filter(p => rowKind(p) === k).length;
    if (!n) continue;
    const b = document.createElement("button");
    b.type = "button";
    b.className = k === "approval" ? "kind" : "kind unit-kind";
    b.textContent = `${label} ${n.toLocaleString("en")}`;
    if (k === "ended") b.title = "撤回、駁回、失效、撤銷，或辦理情形記載核定／核准但未列核定表的申請單元";
    b.onclick = () => { view.kinds[k] = !view.kinds[k]; showKinds(); changed(); };
    buttons[k] = b;
    box("顯示").appendChild(b);
  }
  showKinds();
  dims.forEach((dim, i) => box(dim.box).appendChild(dropdowns[i]));
  const order = document.createElement("select");
  order.className = "sort";
  order.setAttribute("aria-label", "排序");
  order.title = "專案依最近一次核定日期；申請單元依最新申請案的申請日期。申請日期未記錄者，只在排序時以案件編號的年月代替。";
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
  const times = [own && stamp && stamp.confirmed_at ? `${inside ? "申請單元 " : ""}${toMinute(stamp.confirmed_at)} 確認` : "", inside ? `專案內的申請 ${toMinute(inside)} 讀取` : ""].filter(Boolean);
  return `<div>${cityPage("事業計畫核定一覽表", "963B15B39CADB94E")}：${e(payload.counts.projects)} 個專案、${e(payload.counts.records)} 筆核定，統計至 ${e(payload.published_date || payload.generated_at || "")}</div>` +
    // The application file holds every application that the payload does not hold, so only with it the number is a total.
    `<div>${cityPage("更新審議辦理情形", "E06DCE2A43AF2B4F")}：${n(every.length)} 案件${own ? "" : "（只含專案內的案件）"}，審議中 ${n(review.length)} 件（${n(review.filter(([a, p]) => isLate(p, a)).length)} 件已有核定案件）` +
    `${times.length ? `。${e(times.join("；"))}` : ""}</div>`;
}
// A failed day writes nothing, so only the clock of the reader can say that the file is old.
function ageWarning(own, stamp, now) {
  if (!own) return "未載入申請資料（缺少 applications.data.js）。以下只有核定專案，以及隨核定表更新的申請狀態。";
  const hours = (now - new Date((stamp || {}).confirmed_at || NaN)) / 36e5;
  if (Number.isNaN(hours)) return `無法確認申請資料的時間：申請單元是 ${toMinute(own.observed_at)} 讀取的內容，可能已過時。核定專案不受影響。`;
  return hours < STALE_HOURS ? "" : `申請單元的資料可能已過時：更新審議辦理情形最後一次確認是 ${toMinute(stamp.confirmed_at)}，距今 ${Math.floor(hours)} 小時。核定專案不受影響。`;
}

// ---------- the graph ----------

// The words of the city's page. A word of approval always names the list as its source.
function appPhrase(a) {
  const s = lastPart(a.status) || "狀態空白";
  if (a.group === "none") return `辦理情形狀態「${s}」`;
  return a.group === "approved" || a.group === "execution" || /核定|核准|執行階段/.test(s) ? `辦理情形記載「${s}」` : s;
}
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
const JOINED_APPLICANT = { same: "申請人是本專案核定案的實施者", different: "更新審議辦理情形的申請人與本專案實施者的名稱不同", unknown: "更新審議辦理情形沒有可比對的申請人" };
// A row without a project of the payload has no 本專案 to compare with.
const isJoined = (p, a) => !isUnit(p) && !!a.joined;
function joinedText(a) {
  const j = a.joined, counts = j.counts || [];
  const parts = [JOINED[j.strength], j.declared && counts.length ? `案名記載 ${j.declared} 筆，本專案的核定記載 ${counts.join("、")} 筆` : "",
    JOINED_APPLICANT[j.applicant], j.later ? "編號晚於本專案最早的案件" : ""].filter(Boolean);
  return `由人工併入本專案${parts.length ? `：${parts.join("；")}` : ""}。`;
}

function detailHead(p, hasOrphans, hasCallouts) {
  const facts = [p.district, p.section, p.implementer || "實施者未載明",
    p.nodes.length ? `核定 ${p.member_recnos.length} 筆` : p.apps.some(a => a.held_by) ? "歸屬待人工確認" : "未列核定表",
    p.apps.length ? `更新審議辦理情形 ${p.apps.length} 件申請` : ""];
  return `<h2>${districtChip(p)}${escapeHtml(titleOf(p))}${uidLink(p)}</h2>
      <div class="district">${facts.filter(Boolean).map(escapeHtml).join(" · ")}</div>
      <div class="legend">
        ${p.nodes.length ? `<span class="dot">核定（見事業計畫核定一覽表）</span><span class="dot now">現況</span>` : ""}
        ${hasOrphans ? `<span class="dot app">審議案件（見更新審議辦理情形）</span>` : ""}
        ${p.nodes.length ? `<span class="rev">版本（核定時序）</span>` : ""}
        ${hasCallouts ? `<span class="lead-line">異動摘要</span>` : ""}
      </div>`;
}

// ---------- the table ----------

const APPLICATION_COLUMNS = {
  case_ids: ["案件編號", (a, p) => caseLink(a) + (isJoined(p, a) ? mark("quiet", "人工併入", joinedText(a)) : "")],
  applied: ["申請日期", a => a.applied ? `${escapeHtml(a.applied)}<br><span class="muted">${appliedField(a)}</span>` : "—"],
  page_status: ["目前辦理情形", pageStatus],
};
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
// The word of the platform, "" when nobody read it or when the platform holds none.
const platformWord = a => ["phrase", "word_only"].includes((a.header || {}).state) && a.header.text !== "無" ? String(a.header.text || "") : "";
const plainWord = s => String(s || "").replace(/\s/g, "").replace("事事業", "事業");          // as _plain() of application_records.py
// `differs` of the data leaves out a list that says 無 or 其他. The page compares the two texts itself, so no word stays hidden.
const wordsDiffer = a => (a.header || {}).state === "phrase" && !!platformWord(a) && plainWord(platformWord(a)) !== plainWord(a.status);
const stagePart = status => plainWord(status).split(/[─－_]/)[0];
const PAGE_HINT = { list: `<abbr class="from" title="更新審議辦理情形">(審議)</abbr>`, platform: `<abbr class="from" title="更新案件進度查詢">(進度)</abbr>` };
// One column for the two pages of the city: one word when they agree, both words with their source when they do not.
function pageStatus(a, p) {
  const e = escapeHtml, list = a.status || "（空白）", word = platformWord(a);
  const marks = isLate(p, a) ? mark("quiet", "核定表已列") : a.group === "approved" && p.drawn.get(a) !== "node" ? mark("doubt", "未列核定表") : "";
  if (!word) return e(list) + PAGE_HINT.list + marks;
  if (plainWord(word) === plainWord(a.status)) return e(list) + marks;
  const second = stagePart(word) === stagePart(a.status) ? lastPart(word) : word;
  return `${e(list)}${PAGE_HINT.list}/${e(second)}${a.header.state === "word_only" ? "（簡化狀態）" : ""}${PAGE_HINT.platform}` +
    (wordsDiffer(a) ? mark("doubt", "與更新審議辦理情形不同") : "") + marks;
}
// The cell of a drawn case whose application is not in this row (萬隆519 and 623 both draw 09611281).
function elsewhere(p, cid) {
  const unsure = (p.unsure || {})[cid], other = APPLICATION_ROWS.get(applicationKey(cid, p.district));
  if (unsure) return applicationLink(unsure, "歸屬待人工確認");
  if (other) return applicationLink(other.a, `見 ${titleOf(other.row)}`);
  // "not printed" is a statement about the whole list, and only with the application file the whole list is here
  return `<span class="muted">${window.APPLICATIONS ? "更新審議辦理情形未刊載" : "未載入"}</span>`;
}
function applicationCell(col, p, n) {
  const cases = n.app ? [n.app] : ((n.links || {}).taipei || []).map(cid => applicationOf(p, cid) || { case_id: cid });
  const cell = a => a.id || col === "case_ids" ? APPLICATION_COLUMNS[col][1](a, p) : col === "page_status" ? elsewhere(p, a.case_id) : "—";
  return cases.map(cell).join("<br>") || "—";
}
// What a row without an approval knows of the gazette columns; the others show —.
const applicationRecord = n => ({ stage: n.stage, track: n.track, case_name: n.case_name, implementer: (n.app || {}).applicant });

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

function notesOf(p) {
  const out = [], shown = shownCases(p), u = p.unit || {}, e = escapeHtml, projects = ids => ids.map(projectLink).join("、");
  for (const a of p.apps) {
    const cid = e(a.case_id);
    if (a.why) out.push(`${cid} 待人工確認：${e(a.why)}。` + ((a.fits || []).length ? `可能的專案：${projects(a.fits)}。` : "") +
      (a.held_by ? `目前收錄這個編號的專案：${projects(a.held_by)}。` : ""));
    if (a.conflict) out.push(`編號 ${cid}${a.printed_as ? `（更新審議辦理情形印為 ${e(a.printed_as)}）` : ""} 重複：更新審議辦理情形也把${a.printed_as ? e(a.printed_as) : "它"}印在「${a.conflict.map(e).join("」「")}」。個案連結可能開啟另一件。`);
    if (a.known_as) out.push(`${cid}：同名案件在本專案另有編號 ${a.known_as.map(e).join("、")}。更新審議辦理情形兩個編號都有刊載，未合併。`);
    if (isJoined(p, a)) out.push(`${cid} ${e(joinedText(a))}`);
    if (a.platform_approval && !shown.includes(a)) out.push(`${cid}：${platformApproval(a)}`);
    if (a.maybe) out.push(`${cid} 可能就是本圖的 ${e(a.maybe)}：案名不完全相同，未自動合併。`);
  }
  if (u.lost_project) out.push(`這件申請符合專案 ${e(u.lost_project)}，但目前的核定表資料沒有這個專案。`);
  for (const x of u.applicant_changes || []) out.push(`實施者曾變更：${e(x.from)} → ${e(x.to)}`);
  for (const x of u.possible_same || []) out.push(`可能為同一單元（未合併）：${applicationLink(x, x.name)}${x.place ? `（${e(x.place)}）` : ""}`);
  return out.map(t => `<p class="flag flag-app">⚠ ${t}</p>`).join("");
}

// ---------- which applications have a section ----------

// Open: one of the two pages of the city has the case under review, the first page does not call it approved, and no gazette row holds it.
const PLATFORM_SHUT = /撤回|駁回|失效|撤銷|執行階段|業經本府核[定准]/;
const isOpen = (p, a) => p.drawn.get(a) !== "node" && !isLate(p, a) &&
  (a.group === "review" || (!["approved", "execution"].includes(a.group) && !!platformWord(a) && !PLATFORM_SHUT.test(platformWord(a))));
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

// ---------- one section for each case below the table ----------

// Each figure of a section belongs to the case that its title names (one-form-for-every-row, O19).
const listOf = names => names.length > 1 ? `${names.slice(0, -1).join("、")}與${names[names.length - 1]}` : names.join("");
const filledFields = o => Object.fromEntries(Object.entries(o || {}).filter(([k, v]) => !["case_id", "review_flags"].includes(k) && String(v).trim() !== "" && Number(v) !== 0));
const cityCard = (title, fields, labels, of = "") => renderObjectCard(title, "taipei", "北", fields, labels, of);
const cardRow = cards => `<div class="lead-cards">${cards.join("")}</div>`;
const whoAndWhere = (who, where) => `<p class="muted">${[`實施者：${who || "未載明"}`, where && `位置：${where}`].filter(Boolean).map(escapeHtml).join("　·　")}</p>`;

// A date that the platform holds for a case that the list still calls 審議中. It stands in the section of the case, or in the notes.
function platformApproval(a) {
  if (!a.platform_approval) return "";
  const e = escapeHtml, near = a.gazette_near;
  return `更新案件進度查詢已有 ${Object.entries(a.platform_approval).map(([k, v]) => `${e(k)} ${e(v)}`).join("、")}，但更新審議辦理情形仍為「${e(lastPart(a.status))}」。` +
    (near ? `核定表在 ${e(near.date)} 有這個專案的核定，編號是 ${near.cases.map(e).join("、")}。兩者可能是同一件，未自動合併。` : "核定表還沒有對應的核定。");
}
function openSection(open) {
  const a = open[0], e = escapeHtml, d = a.detail, word = platformWord(a);
  const where = a.gazette_near ? mark("quiet", "更新審議辦理情形仍列審議中") : mark("review", `審議中，見${a.group === "review" ? "更新審議辦理情形" : "更新案件進度查詢"}`);
  let s = `<section class="case-section app"><h3>審議中案件　${caseLink(a)} ${where}</h3><p>${e(a.platform_name || a.case_name)}</p>${whoAndWhere(a.applicant, a.place)}`;
  if (a.platform_name) s += `<p class="muted">更新審議辦理情形的案名不同：${e(a.case_name)}</p>`;
  if (open.length > 1) s += `<p class="muted">同時審議中：${open.slice(1).map(caseLink).join("、")}</p>`;
  if (a.platform_approval) s += `<p class="flag">⚠ ${platformApproval(a)}</p>`;
  if (wordsDiffer(a)) {
    const short = lastPart(word) === lastPart(a.status) ? x => x : lastPart;          // two stages can have the same last part
    s += `<p class="flag">⚠ 兩個頁面的目前辦理情形不同。更新案件進度查詢：「${e(short(word))}」。更新審議辦理情形：「${e(short(a.status) || "空白")}」。</p>`;
  }
  if (!d) {
    return s + `<p class="muted">${{ unknown: "更新案件進度查詢查無這個編號。", other_case: "更新案件進度查詢的這個編號是另一件案件，所以不顯示它的資料。" }[a.platform_note] || "更新案件進度查詢的資料未讀取。"}</p></section>`;
  }
  const parts = [["執行階段", d.plan, IMPL_LABELS], ["獎勵資料", d.rewards, REWARD_LABELS]];
  s += `<p class="muted">資料來源：更新案件進度查詢，${d.at ? `${e(toMinute(d.at))} 讀取` : "讀取時間未記錄"}。這些是審議中的數據，核定時可能改變。數值為 0 的欄位不列出。</p>` +
    cardRow([cityCard("階段辦理過程", d.dates, {}), ...parts.map(([name, o, labels]) => cityCard(name, filledFields(o), labels))]);
  // Two different facts: the city has nothing, and nobody asked.
  const nothing = parts.filter(([, o]) => o && !Object.keys(filledFields(o)).length).map(x => x[0]), unread = parts.filter(([, o]) => !o).map(x => x[0]);
  if (nothing.length) s += `<p class="muted">更新案件進度查詢還沒有這個案件的${listOf(nothing)}。</p>`;
  if (unread.length) s += `<p class="muted">${listOf(unread)}未讀取。</p>`;
  return s + "</section>";
}
// A unit without an open application: the word of the list for its newest one. The site asks the platform only about open cases.
function closedSection(p) {
  const a = p.apps[0], e = escapeHtml, word = platformWord(a);
  return `<section class="case-section app ended"><h3>最新的申請　${caseLink(a)} ${mark("quiet", GROUP_LABEL[a.group] || GROUP_LABEL.none)}</h3><p>${e(a.case_name)}</p>${whoAndWhere(a.applicant, a.place)}
    <p>更新審議辦理情形記載「${e(lastPart(a.status) || "空白")}」${a.applied ? `，${appliedField(a)} ${e(a.applied)}` : ""}。${word ? `更新案件進度查詢記載「${e(lastPart(word))}」。` : ""}</p>
    <p class="muted">這裡沒有階段辦理過程、執行階段與獎勵資料：本站只在「更新案件進度查詢」讀取審議中的案件。案件編號連到該案的頁面。</p></section>`;
}
// The dates of the current approval: its own ones, and those that a permit gave to it, which stand only in the merged list of the project
// under the number of the case. Two cases of one gazette row can differ (吉林508, 3 of 25); then both values stand with their numbers.
function currentDates(p, cases) {
  const links = p.links || {}, own = links.case_milestones || {}, merged = links.milestones_taipei || {}, source = links.milestones_source || {}, found = {};
  for (const c of cases) for (const [label, day] of Object.entries(own[c] || {})) if (day) (found[label] = found[label] || []).push([fmtDate(day), c]);
  for (const [label, c] of Object.entries(source)) if (!found[label] && cases.includes(c) && merged[label]) found[label] = [[fmtDate(merged[label]), c]];
  return Object.fromEntries(Object.entries(found).map(([label, days]) => [label, new Set(days.map(([day]) => day)).size > 1 ? days.map(([day, c]) => `${day}（${c}）`).join("、") : days[0][0]]));
}
// Only the current approval (the user, 2026-12-29): an older one can hold other data, and it stays in the graph and in the table.
function approvedSection(p) {
  const e = escapeHtml, links = p.links || {}, now = p.nodes.find(n => n.is_current) || p.nodes[0], areas = p.implementation_by_area || [];
  const cases = [...((now.links || {}).taipei || [])].sort((a, b) => caseOrder(b) - caseOrder(a));
  // The title has the number. Only a gazette row with more than one case (18 projects) needs it at each card too.
  const of = list => cases.length > 1 ? `案件 ${list.map(casePage).join("、")}` : "";
  const dates = currentDates(p, cases), national = links.milestones_national || {}, cards = [], missing = [];
  if (Object.keys(dates).length) cards.push(cityCard("階段辦理過程", dates, {}, of(cases)));
  else missing.push("階段辦理過程");
  if (Object.keys(national).length) {
    cards.push(renderObjectCard("推動歷程（國土署）", "national", "國", national, {}, links.twur ? `<a href="${e(links.twur)}" target="_blank" rel="noopener">都市更新入口網</a>` : ""));
  }
  const figures = now.implementation_by_case || (now.implementation ? { [now.implementation.case_id]: now.implementation } : {});
  const add = (name, byCase, labels) => {
    const own = cases.map(c => [c, filledFields(byCase[c])]), held = own.filter(([, o]) => Object.keys(o).length);
    held.forEach(([c, o]) => cards.push(cityCard(name, o, labels, of([c]))));
    if (held.length < own.length || !own.length) missing.push(held.length ? `${name}（${own.filter(x => !held.includes(x)).map(([c]) => c).join("、")}）` : name);
  };
  // Each column of this table names its case and its approval, also when that approval is an older one (4 of 19 split units).
  if (areas.length) {
    const some = k => areas.some(a => k in filledFields(a));          // 0 in every area is not listed; 0 beside a value is a statement
    const rows = areas.map(a => Object.fromEntries(Object.entries(a).filter(([k]) => k === "case_id" || some(k))));
    cards.push(`<div class="wide">${renderAreaTable("執行階段", "taipei", "北", rows, IMPL_LABELS)}</div>`);
  }
  else add("執行階段", figures, IMPL_LABELS);
  add("獎勵資料", now.rewards_by_case || {}, REWARD_LABELS);
  return `<section class="case-section approved"><h3>核定案件　${cases.map(casePage).join("、") || "案件編號未記錄"} <span class="mark solid">核定 ${e(now.date)}，見核定表</span></h3><p>${e(now.case_name || "")}</p>
    ${whoAndWhere(now.implementer || p.implementer)}<p class="muted">只列現況案件的資料。數值為 0 的欄位不列出。</p>${cardRow(cards)}${missing.length ? `<p class="muted">本站沒有這個案件的${listOf(missing)}。</p>` : ""}</section>`;
}
// What the graph and the table hold and no section shows is said once, so that nobody looks for it.
function restLine(p, shown) {
  const rest = p.apps.filter(a => p.drawn.get(a) !== "node" && !shown.includes(a)), open = rest.filter(a => isOpen(p, a)), out = [];
  if (open.length) out.push(`另有 ${open.length} 件仍列審議中（${open.map(a => casePage(a.case_id)).join("、")}），但編號與申請日期都不晚於已核定的案件`);
  if (rest.length > open.length) out.push(`其他已結束或未列核定表的申請 ${rest.length - open.length} 件`);
  return out.length ? `<p class="muted rest">${out.join("；")}。只列在上方的圖與表格。</p>` : "";
}
function renderSections(p) {
  const shown = shownCases(p), first = shown.length ? openSection(shown) : "";
  return isUnit(p) ? first || closedSection(p) : first + approvedSection(p) + restLine(p, shown);
}
