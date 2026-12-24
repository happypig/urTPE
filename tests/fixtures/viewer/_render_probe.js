/* Draw a dataset with the shipped viewer scripts and print what a reader gets, as JSON:
 *   node _render_probe.js <projects.data.js>
 *   -> {projects: {<project_id>: {html, layout}}}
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

const byId = {}, ready = [];
const document = {
  getElementById: (id) => (byId[id] = byId[id] || el()),
  createElement: el, body: el(), documentElement: el(),
  addEventListener(ev, fn) { if (ev === "DOMContentLoaded") ready.push(fn); },
};
const context = { document, console, setTimeout, clearTimeout, queueMicrotask, URLSearchParams, location: { hash: "" }, history: { replaceState() {} } };
context.window = context;
vm.createContext(context);
vm.runInContext(fs.readFileSync(process.argv[2], "utf8"), context);
const page = fs.readFileSync(path.join(VIEWER, "index.html"), "utf8");
for (const [, name] of page.matchAll(/<script src="([\w-]+\.js)\?v=/g)) {
  vm.runInContext(fs.readFileSync(path.join(VIEWER, name), "utf8"), context, { filename: name });
}
ready.forEach((fn) => fn());

const out = { projects: {} };
for (const p of context.PROJECTS.projects) {
  context.renderDetail(p);
  out.projects[p.project_id] = { html: byId.detail.innerHTML, layout: context.__LAYOUT_RECTS };
}
process.stdout.write(JSON.stringify(out));
