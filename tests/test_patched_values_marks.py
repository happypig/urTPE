# -*- coding: utf-8 -*-
"""A patched value has a mark on the page (openspec patched-values-on-the-page, board step 20b, part 2).

The data is the frozen one of `test_viewer_applications.py` with patches that are made here, so no test reads the published
file: a new gazette changes that one (U-D12).
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess

import pytest

from tests.test_viewer_applications import APPLICATIONS, PROBE, ROOT, SPLIT, VIEWER, _own, _payload, _text
from urtpe import viewer

node_only = pytest.mark.skipif(not shutil.which("node"), reason="node not available")
FILE = "patched_values.data.js"
TIME = "2026-12-31T07:10:49+08:00"
MARK = re.compile(r'<details class="patched">.*?</details>', re.S)


class Marked:
    """The page of SPLIT with these patches. A test may change `node` first."""

    def __init__(self, tmp):
        self.tmp, self.doc = tmp, _payload()
        self.doc["generated_at"] = TIME
        self.project = next(p for p in self.doc["projects"] if p["project_id"] == SPLIT)
        self.node = next(n for n in self.project["nodes"] if n["is_current"])

    def entry(self, field, original, source="ledger", **other):
        return {"case_name": self.node["case_name"], "date": self.node["date"], "field": field, "source": source, "original": original,
                "original_recorded": True, "new": self.node.get(field) if field else None, **other}

    def file(self, *entries, **other):
        return {"schema_version": 1, "generated_at": TIME, "published_date": "2026-12-23", "entries": list(entries), **other}

    def detail(self, patched=None, title=SPLIT, applications=APPLICATIONS) -> str:
        paths = {}
        for key, name, data in (("projects", "PROJECTS", self.doc), ("applications", "APPLICATIONS", _own() if applications else None)):
            if data:
                paths[key] = str(self.tmp / f"{key}.data.js")
                (self.tmp / f"{key}.data.js").write_text(f"window.{name} = {json.dumps(data, ensure_ascii=False)};", encoding="utf-8")
        given = "" if patched is None else f", patched: {json.dumps(patched, ensure_ascii=False)}"
        (self.tmp / "run.js").write_text(f"""const page = require({json.dumps(str(PROBE))}).load({{ ...{json.dumps(paths)}{given} }});
            console.log(JSON.stringify(page.open({json.dumps(title)})));""", encoding="utf-8")
        r = subprocess.run(["node", str(self.tmp / "run.js")], capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0, r.stderr[-2000:]
        return json.loads(r.stdout)

    def cells(self, patched, **kw) -> dict[str, list[str]]:
        """The marks of each column of the table, over all rows; `head` is what stands above the table."""
        page = self.detail(patched, **kw)
        above, table = page.split('<table class="recs">')
        table, below = table.split("</table>")
        names = [_text(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", table, re.S)]
        out = {"head": MARK.findall(above), "below": MARK.findall(below)}
        for row in re.findall(r"<tr class=[^>]*>(.*?)</tr>", table, re.S):
            for name, cell in zip(names, re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)):
                out.setdefault(name, []).extend(MARK.findall(cell))
        return {k: v for k, v in out.items() if v}


@pytest.fixture
def page(tmp_path):
    return Marked(tmp_path)


def _tip(mark: str) -> str:
    return html.unescape(re.search(r'<summary[^>]* title="([^"]*)"', mark)[1])


# --- what a mark says ---------------------------------------------------------------------

@node_only
@pytest.mark.parametrize("applications", [APPLICATIONS, None])
def test_a_corrected_date_has_a_mark_beside_the_date(page, applications):
    marks = page.cells(page.file(page.entry("date", "2017-05-10")), applications=applications)
    assert list(marks) == ["核定日期"]
    (mark,) = marks["核定日期"]
    assert _tip(mark) == f"人工修正：核定表印為「2017-05-10」，本站採用「{page.node['date']}」"
    said = _text(mark)
    assert all(t in said for t in ("人工修正", "核定表印為", "2017-05-10", "本站採用", page.node["date"]))


@node_only
@pytest.mark.parametrize("source, kind", [("auto_fix", "自動修正"), ("ledger", "人工修正"), ("completion", "由另一期核定表補全"),
                                          ("recovery", "由市府網站查詢補全"), ("a later one", "修正")])
def test_each_source_has_its_words(page, source, kind):
    (mark,) = page.cells(page.file(page.entry("land", "士林區測試段 501、502、", source)))["地號"]
    assert _tip(mark).startswith(f"{kind}：核定表印為「士林區測試段 501、502、」") and _text(mark).split("修正", 1)[1].strip().startswith(kind)


@node_only
@pytest.mark.parametrize("field, column, original, shown", [("parcels", "地號清單", ["1"], "1"), ("land_count", "地號數", 1, "1"), ("stage", "階段", "擬訂", "擬訂")])
def test_a_value_that_the_gazette_does_not_print_was_read_from_it(page, field, column, original, shown):
    page.node["stage"] = "變更"
    (mark,) = page.cells(page.file(page.entry(field, original)))[column]
    assert f"由核定表讀得「{shown}」" in _tip(mark) and "印為" not in _text(mark)


@node_only
def test_an_empty_cell_is_a_known_original(page):
    (mark,) = page.cells(page.file(page.entry("land", "", "recovery")))["地號"]
    assert "核定表印為空白" in _tip(mark)


@node_only
def test_an_original_that_is_not_recorded(page):
    lost = page.entry(None, None, "auto_fix", original_recorded=False)
    marks = page.cells(page.file(lost, dict(lost)))
    assert list(marks) == ["自動修正"] and len(marks["自動修正"]) == 1
    assert _tip(marks["自動修正"][0]) == "自動修正：原本的值沒有紀錄"
    (mark,) = page.cells(page.file(page.entry("date", None, original_recorded=False)))["核定日期"]
    assert "原本的值沒有紀錄" in _tip(mark) and f"本站採用「{page.node['date']}」" in _tip(mark) and "null" not in mark


@node_only
def test_two_changes_of_one_field_are_one_mark(page):
    (mark,) = page.cells(page.file(page.entry("case_name", "印出的案名", "auto_fix", new="中間的案名"), page.entry("case_name", "印出的案名")))["案名"]
    assert _tip(mark) == f"自動修正、人工修正：核定表印為「印出的案名」，本站採用「{page.node['case_name']}」"
    assert "中間的案名" not in mark


@node_only
def test_a_long_name_shows_the_part_that_differs(page):
    now = page.node["case_name"]
    (mark,) = page.cells(page.file(page.entry("case_name", now.replace("事業計畫", "事業換計畫", 1), "auto_fix")))["案名"]
    assert "<b>換</b>" in mark
    (mark,) = page.cells(page.file(page.entry("case_name", now.replace("事業計畫", "計畫", 1), "auto_fix")))["案名"]
    assert "少「事業」" in _text(mark)


@node_only
def test_the_district_has_its_mark_in_the_line_below_the_title(page):
    marks = page.cells(page.file(page.entry("district", "松化區", "auto_fix")))
    assert list(marks) == ["head"]
    assert _tip(marks["head"][0]) == f"行政區（{page.node['date']} 核定）自動修正：核定表印為「松化區」，本站採用「{page.node['district']}」"
    marks = page.cells(page.file(page.entry("district", "松化區", "auto_fix")), applications=None)
    assert list(marks) == ["head"]


@node_only
def test_a_field_that_the_page_does_not_show_has_no_mark(page):
    page.node["a_later_field"] = "x"
    assert page.cells(page.file(page.entry("a_later_field", "y"))) == {}


@node_only
def test_the_text_of_the_file_is_no_markup(page):
    (mark,) = page.cells(page.file(page.entry("implementer", '<img src=x onerror=alert(1)>"')))["實施者"]
    assert "<img" not in mark and "&lt;img" in mark


@node_only
def test_a_mark_opens_with_mouse_keyboard_and_tap_without_a_script(page):
    """A `<details>` does all three. No handler, so nothing of ours can break it, and the row has no click of its own."""
    (mark,) = page.cells(page.file(page.entry("date", "2017-05-10")))["核定日期"]
    assert re.match(r'<details class="patched"><summary title="[^"]+">修正</summary><div>', mark)
    assert "onclick" not in mark and "tabindex" not in mark
    css = (VIEWER / "app.css").read_text(encoding="utf-8")
    assert ".patched summary:focus-visible" in css and re.search(r"\.patched > div \{[^}]*white-space: normal", css)
    assert not re.search(r"\.patched[^{]*\{[^}]*position: *absolute", css), "the table scrolls sideways and would cut it off"


# --- when there is none ---------------------------------------------------------------------

@node_only
def test_without_a_file_that_can_be_used_the_page_is_the_same(page):
    before = page.detail()
    assert not MARK.search(before)
    good = page.entry("date", "2017-05-10")
    broken = ["x", 7, [], {}, {"generated_at": TIME}, page.file(entries=None), page.file(entries={"a": 1}), page.file(),
              page.file(None, "x", 3, {}, [], {"field": "date"}), page.file(good, generated_at="2026-12-27T16:00:34+08:00"), page.file(good, generated_at="")]
    for file in broken:
        assert page.detail(file) == before, file
    page.doc.pop("generated_at")
    assert not MARK.search(page.detail({k: v for k, v in page.file(good).items() if k != "generated_at"})), "two missing times are not one time"


@node_only
def test_two_approvals_that_fit_give_no_mark(page):
    other = next(p for p in page.doc["projects"] if p is not page.project)["nodes"][0]
    entry = page.entry("date", "2017-05-10")
    other.update(case_name=page.node["case_name"], date=page.node["date"])
    assert page.cells(page.file(entry)) == {}


@node_only
def test_an_entry_of_another_approval_or_with_another_value_gives_no_mark(page):
    for change in ({"new": "2018-05-11"}, {"date": "1999-01-01"}, {"case_name": "另一個案名"}):
        assert page.cells(page.file(page.entry("date", "2017-05-10", **change))) == {}, change
    assert page.cells(page.file(page.entry("land_count", 1, new=str(page.node["land_count"])))) == {}, "a text is not a number"
    # the last step decides, and the other field of the same approval keeps its mark
    file = page.file(page.entry("date", "2017-05-10"), page.entry("date", "2017-05-10", new="2018-05-11"), page.entry("land", "x"))
    assert list(page.cells(file)) == ["地號"]


@node_only
def test_only_the_project_of_the_approval_has_the_mark(page):
    other = next(p["project_id"] for p in page.doc["projects"] if p is not page.project)
    assert page.cells(page.file(page.entry("date", "2017-05-10")), title=other) == {}


# --- the version of the file --------------------------------------------------------------------

@pytest.fixture
def site(tmp_path):
    (tmp_path / "index.html").write_text(
        f'<script src="projects.data.js?v=2026082700aa"></script>\n<script src="{FILE}?v=0"></script>\n<script src="app.js?v=1"></script>\n', encoding="utf-8")
    (tmp_path / "app.js").write_text("1", encoding="utf-8")
    return tmp_path


def _versions(site) -> dict[str, str]:
    return dict(re.findall(r'src="([\w.]+)\?v=(\w+)"', (site / "index.html").read_text(encoding="utf-8")))


def _patched(*entries, day="2026-08-27"):
    return {"schema_version": 1, "generated_at": TIME, "published_date": day, "entries": list(entries)}


def test_the_version_of_the_file_follows_its_content_and_nothing_else(site):
    viewer.write_patched_values_js(str(site), _patched())
    viewer.stamp_assets(str(site))
    first = _versions(site)
    assert first[FILE] != "0" and len({*first.values()}) == 3
    path = site / FILE
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))          # a Windows checkout
    assert not viewer.stamp_assets(str(site)) and _versions(site) == first
    viewer.write_patched_values_js(str(site), _patched({"field": "date"}))
    viewer.stamp_assets(str(site))
    second = _versions(site)
    assert second[FILE] != first[FILE] and {**second, FILE: ""} == {**first, FILE: ""}


def test_an_ingest_stamps_the_file_of_the_same_run(site):
    doc = {"generated_at": TIME, "published_date": "2026-09-24", "counts": {"projects": 1, "records": 1}, "projects": []}
    viewer.write_patched_values_js(str(site), _patched(day="2026-09-24"))
    viewer.write_projects_js(str(site), doc)
    after = _versions(site)
    viewer.write_projects_js(str(site), {**doc, "generated_at": "later"})
    assert _versions(site) == after, "a rebuild leaves the version of the file alone"
    (site / FILE).unlink()
    viewer.write_projects_js(str(site), doc)
    assert _versions(site)[FILE] == after[FILE], "no file, no new version"


def test_a_reference_without_a_version_is_reported(site, capsys):
    page = site / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace(f"{FILE}?v=0", FILE), encoding="utf-8")
    viewer.stamp_assets(str(site))
    assert FILE in capsys.readouterr().err


def test_the_file_is_no_script_of_the_site():
    """A new gazette must not make the scripts look changed (design D5)."""
    assert FILE not in viewer._SITE_ASSETS


# --- the smoke check -----------------------------------------------------------------------------

@node_only
@pytest.mark.parametrize("content", [None, "window.PATCHED_VALUES = {", "window.PATCHED_VALUES = {entries: [null]};"])
def test_a_missing_or_damaged_file_does_not_stop_the_smoke_check(tmp_path, content):
    """The gazette cycle runs it, and a browser goes on past a script that it cannot read."""
    shutil.copytree(VIEWER, tmp_path / "viewer", ignore=shutil.ignore_patterns("projects.data.js", FILE))
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts" / "viewer_smoke.js", tmp_path / "scripts")
    if content:
        (tmp_path / "viewer" / FILE).write_text(content, encoding="utf-8")
    r = subprocess.run(["node", str(tmp_path / "scripts" / "viewer_smoke.js"), str(ROOT / "tests/fixtures/viewer/boxes_fixture.data.js")],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
