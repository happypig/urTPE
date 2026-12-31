# -*- coding: utf-8 -*-
"""`viewer/ui.js`: the parts of the viewer that know neither a project nor an application (board item O4, step 17).

They stood in `viewer/app.js`, the drop-down inside `init()`. The applications (step 16) use the same list and the same
filters, so they need one copy. A reader sees no difference. The scripts are classic scripts and share one scope: a
name that both declare with `const` stops the second script, and then the page is empty.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / "viewer"
PARTS = ("escapeHtml", "districtColor", "renderWindowedList", "filterDropdowns")


def _read(name: str) -> str:
    return (VIEWER / name).read_text(encoding="utf-8")


def _names(js: str) -> list[str]:
    return re.findall(r"^(?:async )?(?:function|const|let|var|class) (\w+)", js, re.M)


def test_the_page_loads_the_shared_parts_before_the_viewer_with_one_version():
    scripts = re.findall(r'<script src="([\w.-]+)\?v=(\w+)"></script>', _read("index.html"))
    assert [n for n, _ in scripts] == ["projects.data.js", "patched_values.data.js", "ui.js", "applications.js", "app.js"]
    assert len({version for _, version in scripts[2:]}) == 1


def test_each_part_is_declared_once():
    ui, applications, app = (_names(_read(n)) for n in ("ui.js", "applications.js", "app.js"))
    assert set(PARTS) <= set(ui)
    every = [*ui, *applications, *app]
    assert sorted(set(every)) == sorted(every), "a name in two scripts stops the second one"


def test_the_shared_parts_know_no_data():
    code = re.sub(r"//[^\n]*|/\*.*?\*/", "", _read("ui.js"), flags=re.S)
    assert not re.search(r"PROJECTS|APPLICATIONS|project|recno|case_id|links|專案", code)


@pytest.mark.parametrize("name", ["ui.js", "applications.js"])
def test_the_scripts_beside_app_js_are_versioned_and_deployed(name):
    from urtpe import viewer
    assert name in viewer._SITE_ASSETS
    assert viewer._UNVERSIONED_ASSET_RE.search(f'<script src="{name}">')
    assert f"viewer/{name}" in json.loads(_read("deploy.json"))["artifacts"]


def test_the_smoke_check_runs_the_scripts_of_the_page(tmp_path):
    """A page without the script tag must fail, although the script exists."""
    if not shutil.which("node"):
        pytest.skip("node not available")
    shutil.copytree(VIEWER, tmp_path / "viewer", ignore=shutil.ignore_patterns("projects.data.js"))
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts" / "viewer_smoke.js", tmp_path / "scripts")
    run = lambda: subprocess.run(["node", str(tmp_path / "scripts" / "viewer_smoke.js"),
                                  str(ROOT / "tests" / "fixtures" / "viewer" / "boxes_fixture.data.js")],
                                 capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert run().returncode == 0
    page = tmp_path / "viewer" / "index.html"
    page.write_text(re.sub(r'<script src="ui\.js[^\n]*\n', "", page.read_text(encoding="utf-8")), encoding="utf-8")
    assert run().returncode != 0


# --- the parts, without the viewer ---------------------------------------------

_DOM = """
function el() { const e = { children: [], style: {}, dataset: {}, className: "", textContent: "", hidden: false, checked: false,
  appendChild(c) { e.children.push(c); return c; }, append(...c) { e.children.push(...c); },
  querySelectorAll() { const all = x => x.children.flatMap(c => [c, ...all(c)]); return all(e).filter(c => c.type === "checkbox"); } };
  let h = ""; Object.defineProperty(e, "innerHTML", { get: () => h, set(v) { h = v; e.children.length = 0; } }); return e; }
const clicks = []; const document = { createElement: el, addEventListener(ev, fn) { if (ev === "click") clicks.push(fn); } };
const ev = { stopPropagation() {} };
"""


def _run(body: str):
    if not shutil.which("node"):
        pytest.skip("node not available")
    r = subprocess.run(["node", "-e", _DOM + _read("ui.js") + "\nconsole.log(JSON.stringify((() => {" + body + "})()));"],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_the_dropdown_fills_the_set_and_tells_the_page():
    out = _run("""
      const chosen = { a: new Set(), b: new Set() }, kept = chosen.a; let calls = 0; const seen = [];
      const [A, B] = filterDropdowns([{ key: "a", label: "地區", options: ["x", "y"] }, { key: "b", label: "年度", options: ["1"] }], chosen, () => { calls++; });
      const [btn, panel] = A.children, [btnB, panelB] = B.children;
      seen.push(btn.textContent, panel.hidden);
      btn.onclick(ev); seen.push(panel.hidden);
      const [all, clear] = panel.children[0].children, box = panel.children[1].children[0];
      box.checked = true; box.onchange(); seen.push(btn.textContent, [...chosen.a], calls);
      all.onclick(ev); seen.push(btn.textContent, [...chosen.a], panel.querySelectorAll().every(c => c.checked));
      btnB.onclick(ev); seen.push(panel.hidden, panelB.hidden);
      clicks.forEach(f => f()); seen.push(panelB.hidden);
      btn.onclick(ev); panel.children[0].children[1].onclick(ev); seen.push(btn.textContent, chosen.a.size, calls, chosen.a === kept);
      return seen;""")
    assert out == ["地區 ▾", True, False, "地區（1） ▾", ["x"], 1, "地區（2） ▾", ["x", "y"], True, True, False, True, "地區 ▾", 0, 3, True]


def test_the_list_draws_the_rows_near_the_window_and_says_when_it_is_empty():
    out = _run("""
      const box = el(); box.clientHeight = 640; box.scrollTop = 6400; const rows = [...Array(500).keys()];
      renderWindowedList(box, rows, i => { const e = el(); e.textContent = i; return e; }, 64, "nothing");
      const drawn = box.children.slice(1, -1).map(c => c.textContent), pads = [box.children[0], box.children.at(-1)].map(c => c.style.height);
      renderWindowedList(box, [], () => el(), 64, "nothing");
      return [drawn[0], drawn.at(-1), pads, box.children.map(c => [c.className, c.textContent])];""")
    assert out == [92, 117, [f"{92 * 64}px", f"{(500 - 118) * 64}px"], [["empty-item", "nothing"]]]


def test_the_small_parts_give_what_they_gave():
    assert _run("return [escapeHtml(`<a href=\"x\">'&`), escapeHtml(5), districtColor('大安區') === districtColor('大安區')];") == [
        "&lt;a href=&quot;x&quot;&gt;&#39;&amp;", "5", True]
