/* Draw a dataset with the shipped viewer scripts and print what a reader gets, as JSON:
 *   node _render_probe.js <projects.data.js>
 *   -> {projects: {<project_id>: {html, layout}}}
 *
 * A test that needs more than that loads the page itself:
 *   const { load } = require("./_render_probe.js");
 *   const page = load({ projects, applications, stamp, hash });   // paths of data files, a time, a link
 *   page.rows()  the list, page.open("<title>")  the detail of a row, page.urls  the links that were written
 *
 * The scripts are the ones index.html names, in its order, so a script that index.html
 * does not load is missing here too.
 */
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm");
const VIEWER = path.resolve(__dirname, "..", "..", "..", "viewer");

function el() {
  let html = "";
  const e = {
    children: [], listeners: {}, attrs: {}, style: {}, dataset: {}, className: "", textContent: "", value: "",
    clientHeight: 1e7, scrollTop: 0, hidden: false,
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    appendChild(c) { e.children.push(c); return c; },
    append(...c) { e.children.push(...c); },
    setAttribute(k, v) { e.attrs[k] = v; },
    getAttribute(k) { return k in e.attrs ? e.attrs[k] : null; },
    addEventListener(k, f) { e.listeners[k] = f; },
    removeEventListener() {}, querySelector() { return el(); }, querySelectorAll() { return []; },
    closest() { return null; }, contains() { return false; }, focus() {}, scrollIntoView() {}, remove() {},
    getBoundingClientRect() { return { top: 0, left: 0, width: 0, height: 0 }; },
  };
  Object.defineProperty(e, "innerHTML", { get: () => html, set(v) { html = v; e.children.length = 0; } });
  return e;
}

function load({ projects, applications, stamp, hash, patched }) {
  const byId = {}, ready = [], urls = [];
  const document = {
    getElementById: (id) => (byId[id] = byId[id] || el()),
    createElement: el, body: el(), documentElement: el(),
    addEventListener(ev, fn) { if (ev === "DOMContentLoaded") ready.push(fn); },
  };
  const window = { document, console, setTimeout, clearTimeout, queueMicrotask, URLSearchParams, location: { hash: hash || "" },
    history: { replaceState(state, title, url) { urls.push(url); } } };
  window.window = window;
  document.body.classList.names = [];
  document.body.classList.add = (...names) => { document.body.classList.names.push(...names); };
  vm.createContext(window);
  for (const file of [projects, applications]) if (file) vm.runInContext(fs.readFileSync(file, "utf8"), window);
  if (stamp) window.APPLICATIONS_STAMP = stamp;
  if (patched !== undefined) window.PATCHED_VALUES = patched;       // the published file itself is never read here (U-D12)
  const page = fs.readFileSync(path.join(VIEWER, "index.html"), "utf8");
  for (const [, name] of page.matchAll(/<script src="([\w-]+\.js)\?v=/g)) {
    vm.runInContext(fs.readFileSync(path.join(VIEWER, name), "utf8"), window, { filename: name });
  }
  ready.forEach((fn) => fn());
  const items = () => byId.list.children.filter((c) => /^item\b/.test(c.className));
  const text = (html) => html.replace(/<[^>]*>/g, "").replace(/\s+/g, " ").trim();
  return {
    window, byId, urls, items, text, classes: document.body.classList.names,
    rows: () => items().map((c) => ({ cls: c.className, html: c.innerHTML, text: text(c.innerHTML) })),
    open(title) {
      const row = items().find((c) => text(c.innerHTML).startsWith(title));
      if (!row) throw new Error("no row " + title);
      row.onclick({ stopPropagation() {} });
      return byId.detail.innerHTML;
    },
  };
}
module.exports = { load };

if (require.main === module) {
  const { window, byId } = load({ projects: process.argv[2] });
  const out = { projects: {} };
  for (const p of window.PROJECTS.projects) {
    window.renderDetail(p);
    out.projects[p.project_id] = { html: byId.detail.innerHTML, layout: window.__LAYOUT_RECTS };
  }
  process.stdout.write(JSON.stringify(out));
}
