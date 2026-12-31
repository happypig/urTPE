"""One word for one thing on the document pages.

The glossary of `viewer/about.html` names the sources and the units. The pages
beside it used other words for the same things (審議平台, 各區案件頁, 門戶, 專案),
so a reader could take one source for two.

The two reports are made by scripts, and the cycle makes them again in the
gazette night, before it runs this suite. So this reads the *text of the
scripts*, and never the made page: a sentence that is printed rarely is checked
too, and no word inside the data can stop a gazette.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

#: The old word, and the word of the glossary.
OLD = {
    "審議平台": "更新案件進度查詢",
    "臺北市平台": "更新案件進度查詢",
    "平台": "更新案件進度查詢",
    "案件頁": "更新審議辦理情形",
    "全國入口網": "都市更新入口網",
    "國土署入口網": "都市更新入口網",
    "門戶": "都市更新入口網",
    "案號": "案件編號",
    "專案": "核定單元",
}
#: Where an old word is right: a name of the site or of the city, and the text of a flag in the data.
KEPT = ("專案歷史圖", "168 專案", "本專案", "節點未能對應平台案件", "階段與平台案件狀態不一致", "都市更新處的案件平台", "臺北市資料大平臺")


def _html(path: str) -> str:
    text = (ROOT / path).read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->|<style.*?</style>|<script.*?</script>", "", text, flags=re.S)
    return re.sub(r"<[^>]+>", "", text)


def _printed(path: str) -> str:
    """The string constants of a script without its docstrings."""
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    docs = {id(node.body[0].value) for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body
            and isinstance(node.body[0], ast.Expr)}
    return "\n".join(n.value for n in ast.walk(tree)
                     if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs)


PAGES = {
    "viewer/about.html": _html,
    "docs/domain-model.html": _html,
    "docs/etl_process.html": _html,
    "scripts/release_diff_report.py": _printed,
    "scripts/coverage_report.py": _printed,
}


@pytest.mark.parametrize("path", PAGES)
def test_a_page_uses_the_words_of_the_glossary(path):
    text = PAGES[path](path)
    for right in KEPT:
        text = text.replace(right, "")
    found = [(old, OLD[old], text[max(0, m.start() - 12):m.end() + 12].replace("\n", " "))
             for old in OLD for m in re.finditer(old, text)]
    assert not found, "old words on %s: %s" % (path, found[:8])


def test_the_short_and_the_full_name_of_the_agency_never_stand_as_one():
    """國土署 is the label and 國土管理署 the full name (the user, 2026-12-31)."""
    for path in PAGES:
        assert not re.search(r"國土署\s*[（(]\s*國土管理署|國土管理署\s*[（(]\s*國土署", PAGES[path](path)), path


#: Each place that presents a source: its full name, and beside it the label of its agency (the user, 2026-12-31).
NATIONAL, CITY, BUILDING = "國土署", "都更處", "建管處"
PRESENTED = {
    "docs/domain-model.html": [("核定表 PDF", CITY), ("更新案件進度查詢", CITY), ("都市更新入口網", NATIONAL),
                               ("更新審議辦理情形", CITY), ("使用執照", BUILDING)],
    "viewer/about.html": [("核定表 PDF", CITY), ("更新案件進度查詢", CITY), ("更新審議辦理情形", CITY), ("都市更新入口網", NATIONAL)],
    "docs/etl_process.html": [("核定表 PDF", CITY), ("更新案件進度查詢", CITY), ("都市更新入口網", NATIONAL),
                              ("更新審議辦理情形", CITY), ("使用執照與建造執照", BUILDING)],
    "scripts/coverage_report.py": [("168 專案清單", CITY), ("都市更新入口網", NATIONAL)],
    "scripts/release_diff_report.py": [("核定表 PDF", CITY)],
}


@pytest.mark.parametrize("path", PRESENTED)
def test_a_source_stands_with_the_label_of_its_agency(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    for name, label in PRESENTED[path]:
        assert re.search(r'%s(?:</?(?:span|b)[^>]*>|\s)*<span class="org o-\w+" title="[^"]+">(?:<span class="en">[^<]*</span><span class="zh">)?%s<'
                         % (re.escape(name), label), text), "%s has no label %s on %s" % (name, label, path)


def test_the_viewer_names_the_national_source_as_the_glossary_does():
    js = (ROOT / "viewer/app.js").read_text(encoding="utf-8")
    assert "國土署入口網" not in js and "國土管理署" not in js


def test_the_glossary_names_the_national_source_and_its_agency():
    glossary = re.search(r'<section id="glossary">.*?</section>', (ROOT / "viewer/about.html").read_text(encoding="utf-8"), re.S).group(0)
    assert re.search(r'<span class="org o-nlma">國土署</span></td><td>國土管理署</td>', glossary), "the label and the full name are not in cells of their own"
    assert ">都市更新入口網<" in glossary, "the source has another name"
