# -*- coding: utf-8 -*-
"""The boxes beside the history graph: a line that a reader can see, sections side by side, no
label that is cut off (openspec `connect-change-boxes`, board item O12).

From the first box to 2026-12-25 no style sheet had a rule for `.callout-leader`, so no line was
ever visible, and 425 of 964 ended beside their record. The smoke check compared coordinates and
said nothing. The sizes are checked here, on three projects of the payload of 2026-12-17 that do
not change; `viewer_smoke.js` runs in the gazette cycle and only checks that the line has a stroke.
"""
from __future__ import annotations

import copy
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / "viewer"
FIXTURE = ROOT / "tests" / "fixtures" / "viewer" / "boxes_fixture.data.js"
PROBE = ROOT / "tests" / "fixtures" / "viewer" / "_render_probe.js"
SMOKE = ROOT / "scripts" / "viewer_smoke.js"

TWO_SECTIONS = "信義區-逸仙段二小段-151地號等21筆"   # three records, two of them with A區 and B區; a permit number
FIVE_SECTIONS = "中正區-中正段一小段-446-1地號等1筆"
ONE_BOX = "信義區-犁和段二小段-302地號等8筆"

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not available")


def _fixture() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8")[len("window.PROJECTS = "):].rstrip().rstrip(";"))


def _draw(path: Path) -> dict:
    r = subprocess.run(["node", str(PROBE), str(path)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)["projects"]


@pytest.fixture(scope="module")
def drawn() -> dict:
    return _draw(FIXTURE)


def _numbers(text: str) -> list[float]:
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", text)]


def _attr(tag: str, name: str) -> float:
    return float(re.search(rf'\b{name}="(-?[\d.]+)"', tag).group(1))


def _width(text: str, size: float) -> float:
    """The width of a label: 1 em for a full-width character, 0.6 em for any other."""
    return sum(size if ord(c) > 255 else 0.6 * size for c in html.unescape(text))


def _canvas(page: str) -> float:
    return _numbers(re.search(r'<svg viewBox="([^"]+)"', page).group(1))[2]


def _labels(page: str) -> list[tuple[str, float, float, float]]:
    """Every label of a node or an execution date: text, left, right and its row."""
    out = []
    for g in re.findall(r'<g class="(?:node|event-node)[^>]*transform="translate\([^)]*\)">.*?</g>', page, re.S):
        x, y = _numbers(re.search(r"translate\(([^)]*)\)", g).group(1))
        for tag, text in re.findall(r"(<text[^>]*>)([^<]*)</text>", g):
            size = 11 if "event-label" in tag else 10
            left = x + _attr(tag, "x")
            out.append((html.unescape(text), left, left + _width(text, size), y))
    return out


def _nodes(page: str) -> dict[str, tuple[float, float]]:
    out = {}
    for x, y, title in re.findall(r'<g class="node[^"]*" transform="translate\(([-\d.]+),([-\d.]+)\)">.*?'
                                  r'<text class="title"[^>]*>([^<]*)', page, re.S):
        out[title.split(" · ")[0]] = (float(x), float(y))
    return out


def _boxes(page: str) -> list[dict]:
    """Each box with its rectangle, its content and the line drawn before it."""
    out = []
    for lead, frame, body in re.findall(
            r'(<(?:path|line) class="callout-leader"[^>]*>)(?:</(?:path|line)>)?\s*'
            r'(<foreignObject[^>]*>)(<div[^>]*class="impl-callout">.*?)</foreignObject>', page, re.S):
        if lead.startswith("<path"):
            v = _numbers(re.search(r' d="([^"]+)"', lead).group(1))
            points = list(zip(v[::2], v[1::2]))
        else:
            points = [(_attr(lead, "x1"), _attr(lead, "y1")), (_attr(lead, "x2"), _attr(lead, "y2"))]
        out.append({"points": points, "body": body, **{k: _attr(frame, k) for k in ("x", "y", "width", "height")}})
    return out


# --- the line --------------------------------------------------------------------

def test_every_line_starts_at_its_box_and_ends_at_the_circle_of_its_record(drawn):
    moved = 0
    for pid, p in drawn.items():
        nodes, boxes = _nodes(p["html"]), _boxes(p["html"])
        owners = [c["id"].split(":")[1] for c in p["layout"]["callouts"]]
        assert len(boxes) == len(owners) > 0, pid
        for box, owner in zip(boxes, owners):
            (x0, y0), (x1, y1), (nx, ny) = box["points"][0], box["points"][-1], nodes[owner]
            assert x0 == pytest.approx(box["x"] + box["width"]), (pid, owner)
            assert box["y"] < y0 < box["y"] + box["height"], (pid, owner)
            assert 0 <= ((x1 - nx) ** 2 + (y1 - ny) ** 2) ** 0.5 <= 11, (pid, owner, (x1, y1), (nx, ny))
            moved += abs(box["y"] + box["height"] / 2 - ny) > 20
    assert moved, "the fixture must hold a box that moved away from the row of its record"


def test_no_line_crosses_another_box_or_a_label(drawn):
    def hits(a, b, left, top, right, bottom):
        steps = [i / 200 for i in range(201)]
        return any(left < a[0] + (b[0] - a[0]) * t < right and top < a[1] + (b[1] - a[1]) * t < bottom for t in steps)

    for pid, p in drawn.items():
        boxes = _boxes(p["html"])
        for i, box in enumerate(boxes):
            for a, b in zip(box["points"], box["points"][1:]):
                for j, other in enumerate(boxes):
                    if i != j:
                        assert not hits(a, b, other["x"], other["y"], other["x"] + other["width"], other["y"] + other["height"]), (pid, i, j)
                for text, left, right, y in _labels(p["html"]):
                    if y != box["points"][-1][1]:
                        assert not hits(a, b, left, y - 27, right, y + 16), (pid, i, text)


def test_the_guard_of_the_smoke_check_reads_the_drawn_line(drawn):
    """fix-callout-wrap-height D2: a guard once policed a line that nobody drew."""
    for pid, p in drawn.items():
        parts = {}
        for s in p["layout"]["leaders"]:
            parts.setdefault(s["owns"], []).append(((s["x1"], s["y1"]), (s["x2"], s["y2"])))
        for box, owner in zip(_boxes(p["html"]), p["layout"]["callouts"]):
            assert parts[owner["id"]] == list(zip(box["points"], box["points"][1:])), pid


def test_the_line_has_a_dashed_stroke():
    rule = re.search(r"\.callout-leader\s*\{([^}]*)\}", (VIEWER / "app.css").read_text(encoding="utf-8"))
    assert rule, "no style for the line: nobody can see it"
    assert re.search(r"stroke:\s*#[0-9a-f]{3,6}", rule.group(1)) and "stroke-dasharray" in rule.group(1)
    assert re.search(r"fill:\s*none", rule.group(1)), "a line with a bend is filled black without it"


# --- the sections ----------------------------------------------------------------

def _grid(body: str) -> tuple[list[str], list[list[str]]]:
    """The headers and the rows (label, then one value for each section) of a box with sections."""
    grid = re.search(r'<div class="impl-callout-grid"[^>]*>(.*)</div>\s*</div>$', body, re.S)
    assert grid, body[:200]
    cells = re.findall(r"<(span|b)\b[^>]*>([^<]*)</\1>", grid.group(1))
    heads = [html.unescape(t) for _, t in re.findall(r'(<span class="impl-callout-section">)([^<]*)', grid.group(1))]
    n = len(heads) + 1
    assert len(cells) % n == 0 and int(re.search(r"repeat\((\d+),", body).group(1)) == n
    rows = [[html.unescape(t) for _, t in cells[i:i + n]] for i in range(0, len(cells), n)]
    assert rows[0] == ["", *heads]
    return heads, rows[1:]


def test_two_sections_stand_side_by_side(drawn):
    first = _boxes(drawn[TWO_SECTIONS]["html"])[0]
    heads, rows = _grid(first["body"])
    assert heads == ["[A區]", "[B區]"]
    assert rows == [["實施方式", "權利變換", "權利變換"], ["基地面積", "4926.0", "1177.0"],
                    ["原戶數", "0.0", "22.0"], ["使用分區", "住四/住四之一", "住四/住四之一"]]


def test_five_sections_are_one_frame_and_each_label_stands_once(drawn):
    boxes = _boxes(drawn[FIVE_SECTIONS]["html"])
    assert len(boxes) == 1
    heads, rows = _grid(boxes[0]["body"])
    assert len(heads) == 5 and len(set(heads)) == 5
    assert [r[1:] for r in rows if r[0] == "基地面積"] == [["13578.0", "662.0", "1079.0", "6640.12", "588.0"]]
    assert len({r[0] for r in rows}) == len(rows)


def test_a_value_that_a_section_does_not_have_is_a_dash(tmp_path):
    doc = _fixture()
    p = next(p for p in doc["projects"] if p["project_id"] == TWO_SECTIONS)
    node = next(n for n in p["nodes"] if len(n.get("implementation_by_case") or {}) == 2 and n["recno"] == 1217)
    second = list(node["implementation_by_case"].values())[1]
    del second["Old_Doors"]
    path = tmp_path / "d.js"
    path.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    _, rows = _grid(_boxes(_draw(path)[TWO_SECTIONS]["html"])[0]["body"])
    assert ["原戶數", "0.0", "—"] in rows


def test_a_changed_value_is_red_in_its_own_section_only(tmp_path):
    """The comparison stays inside a section: B區 changes, A區 does not."""
    doc = _fixture()
    p = next(p for p in doc["projects"] if p["project_id"] == TWO_SECTIONS)
    nodes = {n["recno"]: n for n in p["nodes"]}
    for old, new in zip(nodes[1217]["implementation_by_case"].values(), list(nodes[1080]["implementation_by_case"])):
        nodes[1080]["implementation_by_case"][new] = {**copy.deepcopy(old), "case_id": new}
    second = list(nodes[1080]["implementation_by_case"])[1]
    nodes[1080]["implementation_by_case"][second]["Old_Doors"] = "23.0"
    path = tmp_path / "d.js"
    path.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    page = _draw(path)[TWO_SECTIONS]
    box = _boxes(page["html"])[[c["id"] for c in page["layout"]["callouts"]].index("callout:1080")]
    assert re.findall(r'<b class="callout-diff"[^>]*>([^<]*)', box["body"]) == ["23.0"]
    assert ["原戶數", "0.0", "23.0"] in _grid(box["body"])[1]


def test_a_box_holds_its_content(drawn):
    for pid in (TWO_SECTIONS, FIVE_SECTIONS):
        for box in _boxes(drawn[pid]["html"]):
            if "impl-callout-grid" not in box["body"]:
                continue
            _, rows = _grid(box["body"])
            heads = _grid(box["body"])[0]
            columns = list(zip(*[["", *heads], *rows]))
            need = sum(max(_width(c, 10) for c in col) for col in columns) + 10 * (len(columns) - 1) + 14
            assert need <= box["width"] + 1, (pid, need, box["width"])
            assert box["height"] >= 14 * (len(rows) + 1) + 6


def test_a_box_with_one_section_stays_a_list(drawn):
    (box,) = _boxes(drawn[ONE_BOX]["html"])
    assert "impl-callout-grid" not in box["body"] and "impl-callout-section" not in box["body"]
    assert re.findall(r'<div class="impl-callout-row"><span>([^<]*)</span><b[^>]*>([^<]*)', box["body"]) == [("基地面積", "4654.0")]


# --- the canvas ------------------------------------------------------------------

def test_no_label_and_no_box_leaves_the_canvas(drawn):
    permits = 0
    for pid, p in drawn.items():
        width = _canvas(p["html"])
        for text, left, right, _ in _labels(p["html"]):
            assert left >= 0 and right <= width, (pid, text, round(right), width)
            permits += "使字第" in text
        for box in _boxes(p["html"]):
            assert box["x"] >= 0 and box["x"] + box["width"] <= width, pid
    assert permits, "the fixture must hold a label with a permit number"


def test_a_long_label_makes_the_canvas_wider(tmp_path):
    doc = _fixture()
    p = next(p for p in doc["projects"] if p["project_id"] == TWO_SECTIONS)
    p["links"]["permit"]["permit_no"] = "107使字第0159號、107使字第0160號、107使字第0161號、107使字第0162號"
    path = tmp_path / "d.js"
    path.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    page = _draw(path)[TWO_SECTIONS]["html"]
    (long,) = [l for l in _labels(page) if "0162號" in l[0]]
    assert long[2] <= _canvas(page)


def test_a_box_beside_a_small_graph_uses_the_free_space(drawn):
    page = drawn[ONE_BOX]["html"]
    assert _canvas(page) == 960, "the canvas grew, although the box and the graph fit in the minimum width"
    left = min(b["x"] for b in _boxes(page))
    right = max(l[2] for l in _labels(page))
    assert abs(left - (960 - right)) < 80, "the box and the graph stand in the middle together"


# --- the step of the gazette cycle -------------------------------------------------

def _smoke(root: Path, data: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["node", str(root / "scripts" / "viewer_smoke.js"), str(data)],
                          capture_output=True, text=True, encoding="utf-8", timeout=120)


def test_the_smoke_check_fails_when_the_line_has_no_stroke(tmp_path):
    (tmp_path / "scripts").mkdir()
    shutil.copy(SMOKE, tmp_path / "scripts")
    shutil.copytree(VIEWER, tmp_path / "viewer", ignore=shutil.ignore_patterns("projects.data.js"))
    good = _smoke(tmp_path, FIXTURE)
    assert good.returncode == 0, good.stdout
    assert re.search(r"ok\s+change boxes: every box has a line", good.stdout), good.stdout
    css = tmp_path / "viewer" / "app.css"
    css.write_text(re.sub(r"\.callout-leader\s*\{[^}]*\}", "", css.read_text(encoding="utf-8")), encoding="utf-8")
    bad = _smoke(tmp_path, FIXTURE)
    assert bad.returncode == 1 and re.search(r"FAIL\s+change boxes", bad.stdout), bad.stdout


def test_the_smoke_check_passes_on_a_dataset_without_a_box(tmp_path):
    doc = _fixture()
    for p in doc["projects"]:
        p.pop("implementation", None)
        for n in p["nodes"]:
            n.pop("implementation", None)
            n.pop("implementation_by_case", None)
    path = tmp_path / "d.js"
    path.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    r = _smoke(ROOT, path)
    assert r.returncode == 0, r.stdout
