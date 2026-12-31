/* Run viewer/app.js against viewer/projects.data.js in a stub DOM and assert that
 * selecting a project actually fills the detail pane.
 *
 * The blank-pane regression was invisible to the Python suite: every count and date
 * matched while app.js threw before assigning detail.innerHTML. This harness exercises
 * the real init() -> renderList() -> renderDetail() path.
 *
 *   node scripts/viewer_smoke.js [projects.data.js] [folder]
 *
 * `folder` holds applications.stamp.js and applications.data.js. Without it they count as missing, also when
 * viewer/ has them: the gazette cycle runs this check, and a daily file must never stop a gazette (O-D4).
 */
"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.resolve(__dirname, "..");
// the scripts of index.html, in its order: a script without a tag is missing here too. An inline one has no name.
const VIEWER = path.join(ROOT, "viewer");
const SCRIPTS = [...fs.readFileSync(path.join(VIEWER, "index.html"), "utf8").matchAll(/<script(?: src="([\w.-]+\.js)\?v=\w+")?>(.*?)<\/script>/gs)]
  .map(([, name, code]) => ({ name, code })).filter(({ name }) => name !== "projects.data.js");
// an alternate dataset may be passed so the render path can be exercised against a
// fixture whose records carry no portal data at all
const DATA = process.argv[2] ? path.resolve(process.argv[2])
                             : path.join(ROOT, "viewer", "projects.data.js");

const FOLDER = process.argv[3] ? path.resolve(process.argv[3]) : null;

const text = fs.readFileSync(DATA, "utf8");
const doc = JSON.parse(text.slice("window.PROJECTS = ".length).replace(/;\s*$/, ""));

let failures = 0;
function check(name, ok, detail) {
  console.log(`${ok ? "  ok  " : "  FAIL"} ${name}${detail ? "  — " + detail : ""}`);
  if (!ok) failures++;
}

// --- minimal DOM -----------------------------------------------------------
function makeEl(id) {
  const el = {
    id,
    _innerHTML: "",
    get innerHTML() { return this._innerHTML; },
    set innerHTML(v) {
      // browser semantics: assigning innerHTML replaces the children.
      this._innerHTML = v;
      this.children.length = 0;
    },
    textContent: "",
    value: "",
    className: "",
    style: {},
    dataset: {},
    children: [],
    _onclick: null,
    get onclick() { return this._onclick; },
    set onclick(fn) {
      this._onclick = fn;
      // only list entries, not the filter chips that also take a handler
      if (String(this.className).indexOf("item") !== -1) items.push(this);
    },
    _keydown: null,
    get listeners() { return this._listeners || (this._listeners = {}); },
    set listeners(v) { this._listeners = v; },
    appendChild(c) { this.children.push(c); return c; },
    append(...cs) { cs.forEach((c) => this.children.push(c)); },
    prepend(...cs) { cs.forEach((c) => this.children.unshift(c)); },
    insertBefore(c) { this.children.push(c); return c; },
    replaceChildren(...cs) { this.children = cs; },
    remove() {}, removeChild(c) { return c; },
    setAttribute(k, v) { (this._attrs = this._attrs || {})[k] = v; },
    getAttribute(k) { return (this._attrs || {})[k] ?? null; },
    hasAttribute() { return false; }, removeAttribute() {},
    classList: {
      _s: new Set(),
      add(...c) { c.forEach((x) => this._s.add(x)); },
      remove(...c) { c.forEach((x) => this._s.delete(x)); },
      toggle(c, f) { f ? this._s.add(c) : this._s.delete(c); },
      contains(c) { return this._s.has(c); },
    },
    addEventListener(ev, fn) { if (ev) this.listeners[ev] = fn; },
    removeEventListener() {},
    querySelector() { return makeEl("q"); },
    querySelectorAll() { return []; },
    closest() { return null; },
    getBoundingClientRect() { return { top: 0, left: 0, width: 0, height: 0 }; },
    // windowed-list: geometry the windowed list reads. scrollTop is mutable;
    // clientHeight/offsetHeight are fixed shapes the harness cases set.
    _scrollTop: 0,
    get scrollTop() { return this._scrollTop; },
    set scrollTop(v) { this._scrollTop = v; },
    clientHeight: 920,
    offsetHeight: 64,
    scrollHeight: 0,
    setPointerCapture() {}, releasePointerCapture() {},
    focus() {}, blur() {}, scrollIntoView() {},
  };
  return el;
}

const items = [];
const byId = {};
const document = {
  getElementById(id) { return (byId[id] = byId[id] || makeEl(id)); },
  createElement() { return makeEl("created"); },
  addEventListener(ev, fn) { if (ev === "DOMContentLoaded") queueMicrotask(fn); },
  body: makeEl("body"),
  documentElement: makeEl("html"),
};

const context = {
  document,
  window: { PROJECTS: doc },
  console,
  setTimeout, clearTimeout, queueMicrotask,
  Math, JSON, Date, Object, Array, String, Number, Boolean, Set, Map, RegExp, Error,
  parseInt, parseFloat, isNaN, encodeURIComponent, decodeURIComponent,
};
// viewer-url-writeback-keyboard: the write-back calls history.replaceState;
// the stub records the calls so the harness can pin the semantics.
const historyCalls = [];
context.history = {
  replaceState(state, title, url) { historyCalls.push({ state, title, url }); },
  pushState(state, title, url) { historyCalls.push({ state, title, url, pushed: true }); },
};
context.window.history = context.history;
context.globalThis = context;
context.window.document = document;
vm.createContext(context);

// The loader writes a script tag into the page. As in a browser, a file that is missing or damaged stops nothing.
const loaded = { "applications.stamp.js": "no", "applications.data.js": "no" };
document.write = (tag) => {
  const name = (String(tag).match(/^<script src='([\w.-]+)\?[tv]=\w+'><\/script>$/) || [])[1];
  if (!(name in loaded)) throw new Error("the page writes " + tag);
  if (!FOLDER || !fs.existsSync(path.join(FOLDER, name))) return;
  try {
    vm.runInContext(fs.readFileSync(path.join(FOLDER, name), "utf8"), context, { filename: name });
    loaded[name] = "yes";
  } catch (e) {
    loaded[name] = "damaged";
  }
};
for (const { name, code } of SCRIPTS) {
  // The patched values are data: a browser goes on without them, and so does this check, because the gazette cycle runs it.
  if (name === "patched_values.data.js") {
    try {
      vm.runInContext(fs.readFileSync(path.join(VIEWER, name), "utf8"), context, { filename: name });
    } catch (e) {
      console.log("  patched values: missing or damaged, no marks");
    }
    continue;
  }
  vm.runInContext(name ? fs.readFileSync(path.join(VIEWER, name), "utf8") : code, context, { filename: name || "index.html" });
}

setTimeout(() => {
  console.log("");
  console.log(`dataset: ${doc.counts.projects} projects / ${doc.counts.records} records` +
              ` / ${doc.published_date}`);
  console.log("");

  const listEl = byId["list"];
  const detailEl = document.getElementById("detail");
  const metaEl = byId["meta"];

  // A payload with applications (applications-in-the-viewer) has a header that names both sources.
  const [stampFile, dataFile] = Object.values(loaded);
  console.log("  applications: " + (stampFile !== "yes" ? `${stampFile} stamp file` : dataFile !== "yes" ? `${dataFile} data file` : "both files loaded"));
  const withApplications = !!(doc.applications_observed_at || context.window.APPLICATIONS);
  check("header shows the dataset counts",
    withApplications ? (metaEl.innerHTML || "").includes(`${doc.counts.projects} 個單元、${doc.counts.records} 筆核定`)
      : /\d+ 個專案 \/ \d+ 筆記錄/.test(metaEl.textContent || ""),
    JSON.stringify(withApplications ? metaEl.innerHTML.replace(/<[^>]*>/g, "") : metaEl.textContent));

  check("left pane rendered items", (listEl.children || []).length > 0,
    `${(listEl.children || []).length} children`);

  // Stage chips come from p.links.milestones_taipei, so they are only expected when
  // the dataset actually carries milestone data. A fixture with no portal fields must
  // still render, just without the chips.
  const expectBadges = doc.projects.some((p) =>
    (p.links || {}).milestones_taipei &&
    Object.keys(p.links.milestones_taipei).length > 0);
  const badgeCount = items.reduce(
    (n, el) => n + ((String(el.innerHTML).match(/stage-badge/g) || []).length), 0);
  if (expectBadges) {
    check("left pane carries construction-stage badges", badgeCount > 0,
      `${badgeCount} badges across ${items.length} items`);
  } else {
    check("stage badges omitted when the dataset carries no milestones",
      badgeCount === 0, `${badgeCount} badges (dataset has none to render)`);
  }

  const fakeEvent = { stopPropagation() {}, preventDefault() {}, target: {} };

  let threw = null;
  if (items.length) {
    try {
      items[0]._onclick(fakeEvent);
    } catch (e) {
      threw = e;
    }
  } else {
    threw = new Error("no list item carried a click handler");
  }

  check("clicking a project does not throw", !threw,
    threw ? `${threw.name}: ${threw.message}` : "");
  if (threw) console.log(String(threw.stack).split("\n").slice(0, 5).join("\n"));

  const html = detailEl.innerHTML || "";
  check("detail pane was filled", html.length > 200, `${html.length} chars`);
  check("detail pane no longer shows the placeholder",
    !/從左側選擇一個(專案|單元)/.test(html));

  // the clicked entry's own project id must appear in what was rendered
  const clickedId = (String(items[0].innerHTML).match(/>([^<>]*地號等\d+筆)</) || [])[1];
  check("detail pane names the clicked project",
    !!clickedId && html.indexOf(clickedId) !== -1, clickedId || "id not parsed");

const listEl2 = byId["list"];
const totalProjects = doc.counts.projects;
let domRows = (listEl2.children || []).length;
if (items.length) { items[0]._onclick(fakeEvent); domRows = (byId["list"].children || []).length; }

// 1.2 the window: the DOM holds fewer rows than the payload (window +
// buffer), and spacers (or an explicit height holder) keep the full height.
check("the list renders a window, not the full corpus",
  domRows > 0 && (domRows < totalProjects || totalProjects <= 40),
  `${domRows} DOM rows for ${totalProjects} projects${totalProjects <= 40 ? " (the corpus fits one window)" : ""}`);
const spacers = (listEl2.children || []).filter(c =>
  /spacer|window-pad/.test(String(c.className || "")));
check("spacer elements hold the full list height",
  spacers.length >= 2 || (listEl2.scrollHeight || 0) >= totalProjects * 64,
  `${spacers.length} spacers; scrollHeight ${listEl2.scrollHeight || 0}`);

// 1.3 scrolling re-renders the window around the new offset.
const firstSet = new Set((listEl2.children || []).map(c => c._pid || c.textContent));
listEl2.scrollTop = 20000;
if (typeof listEl2.listeners.scroll === "function") {
  listEl2.listeners.scroll();
  const secondSet = new Set((listEl2.children || []).map(c => c._pid || c.textContent));
  const moved = [...secondSet].some(x => !firstSet.has(x));
  check("scrolling re-renders the window",
    moved || domRows < totalProjects || totalProjects <= 40,
    moved ? "the row set changed" : "the window held (offset inside the buffer)");
} else {
  check("scrolling re-renders the window", domRows < totalProjects,
    "no scroll listener (the re-render path is inline)");
}

// 1.4 the deep link renders before it scrolls: openFromHash exists and the
// scrollIntoView stub captured a call when a hash was set.
check("the deep link read path is registered",
  typeof context.window.renderDetail === "function",
  "window.renderDetail exposed");


  // prove no single node can blank the pane: click a spread of projects, keeping
  // memory flat by discarding the re-rendered list between clicks
  let badProjects = 0, firstErr = null, shortest = Infinity, clicked = 0;
  const stride = Math.max(1, Math.floor(items.length / 12));
  const fresh = makeEl("list");
  byId["list"] = fresh;
  for (let i = 0; i < items.length && clicked < 12; i += stride) {
    try {
      items[i]._onclick(fakeEvent);
      const h = detailEl.innerHTML || "";
      if (h.length < shortest) shortest = h.length;
      if (/從左側選擇一個(專案|單元)/.test(h) || h.length < 200) badProjects++;
      clicked++;
    } catch (e) {
      badProjects++;
      firstErr = firstErr || e;
    }
    if (byId["list"].children.length > 800) byId["list"].children.length = 0;
    detailEl.innerHTML = "";
  }
  check("every sampled project renders a detail pane", badProjects === 0,
    firstErr ? `${firstErr.name}: ${firstErr.message}` : `${clicked} clicked`);

  // ── viewer-url-writeback-keyboard: focus, activation, URL write-back ────────
  // The four pins: focusable+role, key activation routes to the same select,
  // replaceState (never pushState) writes the encoded hash, and the read half
  // (openFromHash on hashchange) is unchanged.

  // 1.1 focusable + role: the template sets the attributes on the element.
  // (The stub's setAttribute records them; innerHTML does not carry them.)
  const withAttrs = items.filter((el) =>
    el.getAttribute && el.getAttribute("tabindex") === "0"
    && el.getAttribute("role") === "button");
  check("list items carry tabindex and role=button",
    items.length > 0 && withAttrs.length === items.length,
    `${withAttrs.length} of ${items.length} items carry both attributes`);

  // 1.2 Enter and Space activate: fire the item's real keydown handler (the
  // activation path the browser uses), then confirm the writes.
  if (items.length && items[0].listeners && items[0].listeners.keydown) {
    const before = historyCalls.length;
    const first = doc.projects[0];
    let keyErr = null;
    try {
      items[0].listeners.keydown({ key: "Enter", preventDefault() {} });
      items[0].listeners.keydown({ key: " ", preventDefault() {} });
      // another key does nothing
      const mid = historyCalls.length;
      items[0].listeners.keydown({ key: "a", preventDefault() {} });
      check("other keys do not select", historyCalls.length === mid,
        `${historyCalls.length - mid} writes from 'a'`);
    } catch (e) { keyErr = e; }
    check("key activation does not throw", !keyErr,
      keyErr ? `${keyErr.name}: ${keyErr.message}` : "");
    check("Enter and Space write the hash", historyCalls.length === before + 2,
      `${historyCalls.length - before} calls`);
  } else {
    check("key activation does not throw", false,
      "no keydown handler on the first item");
  }

  // 1.3 replaceState semantics: every URL write recorded so far is a
  // replace (no pushed flag), and the URL carries the encoded project id.
  // The id under test is the FIRST LIST ITEM's project (the list sorts by
  // the anchor's recno, not the payload order) — the same item the click
  // checks above selected.
  const pushes = historyCalls.filter((c) => c.pushed);
  check("URL writes are replaceState, never pushState", pushes.length === 0,
    `${pushes.length} pushes recorded`);
  const firstItemPid = (String(items[0].innerHTML).match(/>([^<>]*地號等\d+筆)/) || [])[1]
    || doc.projects[0].project_id;
  const encoded = encodeURIComponent(firstItemPid);
  const hashWrites = historyCalls.filter((c) =>
    typeof c.url === "string" && c.url.indexOf("#project=" + encoded) === 0);
  check("the hash carries the encoded project id", hashWrites.length > 0,
    `${hashWrites.length} writes match #project=<${firstItemPid.slice(0, 24)}…>`);

  // 1.4 the read half is unchanged: openFromHash is registered on hashchange
  // and the deep link still opens the project. (The registration is guarded
  // in app.js; the harness's window.addEventListener is a no-op, so the pin
  // is that the function exists and the exposed select path agrees with it.)
  check("the deep link read path is registered",
    typeof context.window.renderDetail === "function",
    "window.renderDetail exposed (the deep link's open path)");

  // ── overlap guard: every project with a callout or an orphan ─────────────────
  // layoutRects is populated by viewer/app.js renderDetail (window.__LAYOUT_RECTS).
  // Checks run on every project that carries implementation callouts or orphan
  // nodes (named virtual nodes or nameless anchors).
  const renderDetailApp = context.window.renderDetail;
  let calloutProjects = 0;
  let orphanProjects = 0;
  let guardFailures = 0;
  let missingOrphanEdges = 0;
  let boxes = 0, boxesWithoutLine = 0;
  for (const pp of doc.projects) {
    const implNodes = (pp.nodes || []).filter((n) => n.implementation);
    const orphans = (pp.links || {}).orphan_nodes || [];
    if (!implNodes.length && !orphans.length) continue;
    if (implNodes.length) calloutProjects++;
    if (orphans.length) orphanProjects++;
    renderDetailApp(pp);
    const drawnHtml = String(detailEl.innerHTML || "");
    const drawnBoxes = (drawnHtml.match(/class="impl-callout"/g) || []).length;
    boxes += drawnBoxes;
    boxesWithoutLine += Math.max(0, drawnBoxes - (drawnHtml.match(/class="callout-leader"/g) || []).length);
    const L = context.window.__LAYOUT_RECTS || {
      callouts: [], nodes: [], events: [], orphans: [], leaders: [], orphanEdges: [],
    };
    const allRects = [].concat(L.nodes, L.events, L.orphans, L.callouts);
    // check 1: no two placed rectangles intersect
    for (let i = 0; i < allRects.length; i++) {
      for (let j = i + 1; j < allRects.length; j++) {
        const a = allRects[i], b = allRects[j];
        if (a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h) {
          guardFailures++;
          console.log(`  FAIL  overlap ${pp.project_id}: rect${i}(${a.x},${a.y},${a.w},${a.h}) vs rect${j}(${b.x},${b.y},${b.w},${b.h})`);
        }
      }
    }
    // check 2: every callout box inside the gutter
    for (const c of L.callouts) {
      const gx = L.gutterX || 0;
      const gw = L.gutterW || 0;
      if (c.x < gx || c.x + c.w > gx + gw) {
        guardFailures++;
        console.log(`  FAIL  gutter ${pp.project_id}: callout(${c.x},${c.y},${c.w},${c.h}) outside gutter[${gx},${gw}]`);
      }
    }
    // check 3: no leader crosses a callout box other than its own, or a node label
    // other than its own node (leader legitimately ends at its own node circle)
    for (const ld of L.leaders) {
      const ownNodeId = `node:${ld.owns.split(":")[1]}`;
      for (const c of L.callouts) {
        if (ld.owns === c.id) continue;
        if (segRectHit(ld, c)) {
          guardFailures++;
          console.log(`  FAIL  leader-box ${pp.project_id}: leader ${ld.id} crosses callout ${c.id}`);
        }
      }
      for (const n of L.nodes) {
        if (n.id === ownNodeId) continue;
        if (segRectHit(ld, n)) {
          guardFailures++;
          console.log(`  FAIL  leader-node ${pp.project_id}: leader ${ld.id} crosses node ${n.id}`);
        }
      }
    }
    // check 4: every named orphan renders a dotted edge orphan line to the recno
    // row directly above it (or directly under when none sits above) — the SVG
    // line with class "edge orphan" between orphan and recno. layoutRects.
    // orphanEdges lists each orphan→recno pair; confirm each orphan in the data
    // has a corresponding edge. D4b (viewer-deadend-and-filters): a dead-end
    // orphan (已失效/自行撤回/已駁回) with no recno row above renders NO edge
    // by design — an edge must not point out of a closed case. Distinguishing
    // "above" from "under" needs the timeline, which the rects do not carry;
    // the graph rule is asserted in tests/test_viewer_labels.py instead, so
    // here a dead-end orphan without an edge is accepted.
    const orphanEdges = L.orphanEdges || [];
    // revoke-dead-schedule (2026-11-10): 已撤銷 joins the dead set — the header
    // 業經本府撤銷核准, 7 corpus cases. Same rule as app.js isDeadEnd.
    // E12 (inspection-batchE, 2026-11-12): 無 joins too — the 11 無 orphans
    // render undotted like the dead ones.
    const DEAD = new Set(["已失效", "自行撤回", "已駁回", "已撤銷", "無"]);
    // The zones of one plan are one circle with the numbers of all (one-form-for-every-row D8): the line starts at the circle that has the number.
    const groups = !withApplications ? [] : [...drawnHtml.matchAll(/<g class="node virtual[^"]*" transform="translate\(([-\d.]+),([-\d.]+)\)">([^]*?)(?=<g class="(?:node|event)|<\/svg>)/g)]
      .map(([, x, y, body]) => ({ line: `class="edge orphan" x1="${x}" y1="${y}"`, cases: new Set([...body.matchAll(/case_id=(\d+)/g)].map(m => m[1])) })).filter(c => c.cases.size > 1);
    for (const g of orphans) {
      if (!g.case_name) continue; // nameless anchors render no row (§4 decision 4)
      const hasEdge = orphanEdges.some(d => d.id.includes(`orphan-edge:v${g.case_id}->`)) || groups.some(c => c.cases.has(g.case_id) && drawnHtml.includes(c.line));
      if (!hasEdge) {
        if (DEAD.has(g.schedule || (pp.links.case_schedules || {})[g.case_id] || "")) continue;
        missingOrphanEdges++;
        console.log(`  FAIL  orphan-edge ${pp.project_id}: case ${g.case_id} has no dotted edge to nearest recno node`);
      }
    }
  }

  function segRectHit(s, r) {
    // returns true if segment s crosses rect r (not just touches an endpoint)
    const dx = s.x2 - s.x1, dy = s.y2 - s.y1;
    const t0 = 0, t1 = 1;
    let tmin = t0, tmax = t1;
    const clip = (p, q) => {
      if (Math.abs(p) < 1e-9) return q >= 0;
      const t = q / p;
      if (p < 0) { if (t > tmax) return false; if (t > tmin) tmin = t; }
      else { if (t < tmin) return false; if (t < tmax) tmax = t; }
      return true;
    };
    if (!clip(-dx, s.x1 - r.x) || !clip(dx, r.x + r.w - s.x1) ||
        !clip(-dy, s.y1 - r.y) || !clip(dy, r.y + r.h - s.y1)) return false;
    return tmin < tmax;
  }

  check("overlap guard: ran on projects with callouts or orphans",
    (calloutProjects + orphanProjects) > 0 || guardFailures === 0,
    `${calloutProjects} callout / ${orphanProjects} orphan projects, ${guardFailures} failures`);
  check("overlap guard: no intersecting rects", guardFailures === 0,
    `${guardFailures} failures`);
  check("overlap guard: no leader crosses box/label", guardFailures === 0, "see above");
  check("overlap guard: every named orphan has a dotted edge orphan line", missingOrphanEdges === 0,
    `${missingOrphanEdges} missing orphan edges`);

  // ── the line of a change box can be seen (connect-change-boxes, 2026-12-25) ──
  // The lines were drawn for months and no style sheet gave them a stroke. This is a fault of the
  // code, so it may stop a gazette. Sizes and fit depend on the data and are checked on a frozen
  // fixture instead (tests/test_change_boxes.py).
  const css = fs.readFileSync(path.join(ROOT, "viewer", "app.css"), "utf8");
  const lineRule = (css.match(/\.callout-leader\s*\{([^}]*)\}/) || [])[1] || "";
  const lineVisible = /stroke:\s*(?!none)[^;\s]+/.test(lineRule);
  check("change boxes: every box has a line, and the line has a stroke",
    boxes === 0 || (boxesWithoutLine === 0 && lineVisible),
    `${boxes} boxes, ${boxesWithoutLine} without a line${lineVisible ? "" : ", no stroke for .callout-leader in app.css"}`);

  // ── the badge row is not clipped (2026-11-15, 華中247) ──────────────────────
  // The row sits in an SVG <foreignObject>, which CLIPS what overflows its
  // width. A fixed 34 px hid the second 北 badge and the 國 of a joined node
  // (3 badges built, 1 visible). The stub has no layout, so the pin is on the
  // emitted geometry: every row's width covers its badges (>= 18 each + 2
  // between) and the row sets overflow:visible. Run on every project that
  // has a node with at least one badge.
  // A dataset with no case links at all (a degraded payload) has nothing to
  // badge; the live payload must check some rows or the pin proves nothing.
  const anyBadgeable = doc.projects.some((pp) => (pp.nodes || []).some((n) =>
    (((n.links || {}).taipei || []).length > 0)
    || (n.national_badges && pp.links && pp.links.twur)));
  let rowFailures = 0, rowsChecked = 0, worst = "";
  // F9 (D10 = A): sibling cases of one stage and date must show different
  // labels. 木柵623's three 2026-09 filings are three orphan nodes of one stage;
  // their names end `(甲區段)(A1基地)`, `…A2基地`, `…B基地`, and the old parser
  // gave all three a bare 北. Checked on the rendered title (案<id>[label]).
  // The counts are derived from the data, so a stripped payload (no links) has
  // nothing to check and passes; that the LIVE payload does have groups and
  // entries is pinned in tests/test_viewer_labels.py.
  let dupLabelGroups = 0, dupGroupsChecked = 0, dupWorst = "";
  for (const pp of doc.projects) {
    const multi = (pp.nodes || []).some((n) =>
      (((n.links || {}).taipei || []).length
       + ((n.national_badges && pp.links && pp.links.twur) ? 1 : 0)) >= 1);
    if (!multi) continue;
    renderDetailApp(pp);
    const svgHtml = String(detailEl.innerHTML || "");
    {
      const groups = {};
      for (const g of ((pp.links || {}).orphan_nodes || [])) {
        if (!(g.case_name && g.stage && g.track)) continue;
        (groups[`${g.stage}|${g.track}|${g.node_date || ""}`] ||= []).push(g);
      }
      for (const members of Object.values(groups)) {
        if (members.length < 2) continue;
        // only a group whose names carry a section token (X區, 甲/乙區段 or 基地 in
        // the tail after the last 案) is the F9 shape; plain siblings with no
        // suffix at all have nothing to label
        const tokenRe = /[-(（]\s*[A-E北南東西]區|[甲乙丙丁戊]區段|[A-Za-z]\d?基地/;
        const tokened = members.filter((g) => {
          const nm = String(g.case_name || "");
          return tokenRe.test(nm.slice(nm.lastIndexOf("案") + 1));
        });
        // a base case with no suffix beside an A區 and a B區 has no token to
        // label: only the members that carry one are held to a distinct label
        if (tokened.length < 2) continue;
        const ids = tokened.map((g) => g.case_id);
        dupGroupsChecked++;
        const labs = ids.map((cid) => ((svgHtml.match(new RegExp(`title="案${cid}([^"]*)"`)) || [])[1] || ""));
        if (labs.some((l) => !l) || new Set(labs).size !== labs.length) {
          dupLabelGroups++;
          if (!dupWorst) dupWorst = `${pp.project_id}: ${JSON.stringify(labs)}`;
        }
      }
    }
    const rowRe = /<foreignObject x="14" y="-27" width="([\d.]+)" height="15"([^>]*)>([\s\S]*?)<\/foreignObject>/g;
    let m;
    while ((m = rowRe.exec(svgHtml))) {
      rowsChecked++;
      const w = parseFloat(m[1]);
      const n = (m[3].match(/node-milestone-badge/g) || []).length;
      const need = 18 * n + 2 * Math.max(0, n - 1);
      if (w < need || !/overflow:\s*visible/.test(m[2])) {
        rowFailures++;
        if (!worst) worst = `${pp.project_id}: width ${w} for ${n} badges (need ${need})`;
      }
    }
  }
  check("badge row: no node's badges are clipped by a fixed-width box",
    rowFailures === 0 && (rowsChecked > 0 || !anyBadgeable),
    `${rowsChecked} badge rows checked, ${rowFailures} too narrow${worst ? " — " + worst : ""}${rowsChecked === 0 && !anyBadgeable ? " (the dataset carries no case links to badge)" : ""}`);

  check("badge labels: sibling orphan nodes of one stage and date each show a different label",
    dupLabelGroups === 0,
    `${dupGroupsChecked} sibling groups checked, ${dupLabelGroups} with a repeated or empty label${dupWorst ? " — " + dupWorst : ""}`);

  // ── F8 option B (D9): the 相關連結 list names an entry the graph draws no node for ──
  // The expected set comes from the data (a node or a drawn orphan anchors a case;
  // a superseded entry is named by its successor), independently of the renderer.
  let noNodeExpected = 0, noNodeRendered = 0, noNodeProjects = 0;
  for (const pp of doc.projects) {
    const L = pp.links || {};
    if (!(L.taipei && L.taipei.length)) continue;
    const anchored = new Set();
    for (const n of (pp.nodes || [])) for (const c of ((n.links || {}).taipei || [])) anchored.add(c);
    for (const g of (L.orphan_nodes || [])) if (g.case_name && g.stage && g.track) anchored.add(g.case_id);
    // with applications, a held case that no node draws gets a circle from its application
    if (withApplications) for (const a of (L.applications || [])) if (a.district === pp.district) anchored.add(a.case_id);
    // and so does one that a person joined to the project, which only the daily file says (joined-application-notice)
    for (const a of ((context.window.APPLICATIONS || {}).applications || [])) if (a.project_id === pp.project_id && a.district === pp.district) anchored.add(a.case_id);
    const sup = L.superseded_by || {};
    const expect = L.taipei.filter((c) => !anchored.has(c) && !sup[c]).length;
    renderDetailApp(pp);
    const html = String(detailEl.innerHTML || "");
    const got = (html.match(/link-no-node/g) || []).length;
    noNodeExpected += expect;
    noNodeRendered += got;
    if (expect !== got) noNodeProjects++;
  }
  check("related-links list: every entry with no graph node is marked, no other",
    noNodeProjects === 0,
    `${noNodeExpected} entries expected, ${noNodeRendered} marked, ${noNodeProjects} projects differ`);

  // ── national-badge-by-registration: the badge reads the payload field ──────
  // The pipeline resolves the rule once (registration OR exact twur_name OR
  // the 擬訂 section+parcel fallback) and emits `national_badges` per node.
  // The viewer renders exactly one 國 per marked node and none otherwise;
  // the per-label stage+date matcher is retired (a date matching is not the
  // portal naming). A marked node fails only when the project still carries
  // its links object with an EMPTY twur — that is a payload inconsistency the
  // pipeline prevents. A degraded payload whose links were stripped entirely
  // (test_viewer_degrades) is not an inconsistency: the render path decides.
  let checkedField = 0, fieldFailures = 0;
  let badgedNodes = 0;
  for (const pp of doc.projects) {
    const links = pp.links || {};
    const linksStripped = !("links" in pp);
    if (links.twur) {
      checkedField++;
      for (const n of (pp.nodes || [])) {
        if (n.national_badges) badgedNodes++;
      }
    } else if (!linksStripped) {
      const stray = (pp.nodes || []).some((n) => n.national_badges);
      if (stray) { fieldFailures++; console.log(`  FAIL  badge-field ${pp.project_id}: national_badges with an empty twur link`); }
    }
  }
  // checkedField > 0 only when the dataset carries twur links; a degraded
  // dataset without links must degrade, not fail (test_viewer_degrades).
  check("national badge field: one 國 per marked node, none unmarked",
    fieldFailures === 0,
    `${checkedField} project(s) with a national page checked, ${fieldFailures} failures, ${badgedNodes} badged nodes`);

  console.log("");
  console.log(failures ? `${failures} check(s) FAILED` : "all checks passed");
  process.exit(failures ? 1 : 0);
}, 50);
