# -*- coding: utf-8 -*-
"""The page explains its counts (openspec pending-count-chain, board step 19b).

The data is the frozen one of `test_viewer_applications.py`, in the form that the page reads since 2026-12-29: the daily
file holds every application, and the payload none. No test reads the published file (U-D12).
"""
from __future__ import annotations

import re

import pytest

from tests.test_viewer_applications import FROM_FILE, VIEWER, Page, _own, _payload, _text
from tests.test_viewer_applications import pytestmark  # noqa: F401  (needs node)

ROWS = {"rows_printed": 0, "rows_set_aside": 1, "rows_repeated": 2, "meeting_labels_left_out": 3}


def _data(**counts):
    """(payload, daily file) with the same applications as the fixtures, and counts that add up."""
    doc, own = _payload(), _own()
    doc.pop("applications_observed_at", None)
    for p in doc["projects"]:
        own["applications"] += [{**a, "project_id": p["project_id"]} for a in p["links"].pop("applications")]
    n = len(own["applications"])
    own["counts"] = {**ROWS, "applications": n, "rows_printed": n + 6, **counts}
    return doc, own


@pytest.fixture
def block(tmp_path):
    def draw(doc, own) -> str:
        meta = Page(tmp_path)("return page.byId.meta.innerHTML;", projects=doc, applications=own)
        found = re.findall(r'<details class="count-block".*?</details>', meta, re.S)
        assert len(found) <= 1
        return found[0] if found else ""
    return draw


def _lines(markup) -> dict[str, int]:
    """{label without its number of units: number}, in the order of the page; a label that stands twice fails."""
    pairs = [(_text(a), int(_text(b).replace(",", "").replace("−", "-"))) for a, b in re.findall(r"<tr[^>]*><t[dh][^>]*>(.*?)</t[dh]><td[^>]*>(.*?)</td></tr>", markup, re.S)]
    assert len(dict(pairs)) == len(pairs)
    return dict(pairs)


def _one(lines, start) -> int:
    (n,) = [v for k, v in lines.items() if k.startswith(start)]
    return n


def _adds_up(lines):
    total, review = _one(lines, "申請案件"), _one(lines, "審議中")
    inside, units = _one(lines, "在核定單元內"), _one(lines, "在沒有核定的單元內")
    assert total == inside + units
    assert inside == sum(v for k, v in lines.items() if "實心圓" in k or "虛線圓" in k)
    keys = list(lines)
    assert review == sum(lines[k] for k in keys[keys.index("審議中") + 1:]) and len(keys) - keys.index("審議中") == 4


def test_the_chain_adds_up_and_agrees_with_the_header(block, tmp_path):
    doc, own = _data()
    markup = block(doc, own)
    lines, meta = _lines(markup), _text(Page(tmp_path)("return page.byId.meta.innerHTML;", projects=doc, applications=own))
    _adds_up(lines)
    assert list(lines.values())[:4] == [len(own["applications"]) + 6, -1, -3, -2]
    assert f"{_one(lines, '申請案件')} 案件，審議中 {lines['審議中']} 件（{_one(lines, '核定表已有核定')} 件已有核定案件）" in re.sub(r"怎麼算的.*", "", meta)
    assert lines["審議中"] == sum(a["group"] == "review" for a in own["applications"])
    waiting = sum(bool(a.get("why")) for a in own["applications"])
    assert waiting and f"{waiting} 件的歸屬待人工確認" in _text(markup)
    assert '<details class="count-block">' in markup and "<summary>怎麼算的？</summary>" in markup      # closed, and native: mouse, key and tap
    assert "../docs/release-diff.html#chain" in markup


def test_a_line_with_nothing_is_left_out_but_the_parts_under_review_stay(block):
    doc, own = _data()
    for a in own["applications"]:
        a["group"], a["why"] = "withdrawn", ""
    own["counts"].update(rows_printed=len(own["applications"]), rows_set_aside=0, rows_repeated=0, meeting_labels_left_out=0)
    markup = block(doc, own)
    lines = _lines(markup)
    _adds_up(lines)
    assert lines["審議中"] == 0 and list(lines)[1].startswith("申請案件")
    assert "待人工確認" not in markup


def test_rows_that_have_no_place_stop_the_chain(block):
    doc, own = _data()
    own["counts"]["rows_printed"] += 1
    markup = block(doc, own)
    n = len(own["applications"])
    assert "<table" not in markup and f"{n + 1} " in _text(markup) and f"{n} " in _text(markup) and "對不上" in markup


@pytest.mark.parametrize("change", ["fewer", "twice"])
def test_the_file_and_the_page_must_hold_the_same_applications(block, change):
    doc, own = _data()
    n = len(own["applications"])
    if change == "fewer":
        own["applications"].pop()
    else:
        own["applications"][0] = {**own["applications"][-1], "id": own["applications"][0]["id"]}
    markup = block(doc, own)
    assert "<table" not in markup and "對不上" in markup and f"{n} 件" in _text(markup) and f"{n - 1} 件" in _text(markup)


@pytest.mark.parametrize("missing", [["rows_printed"], ["rows_set_aside"], ["rows_repeated"], ["meeting_labels_left_out"], list(ROWS)])
def test_without_the_row_counts_the_block_says_so_and_goes_on(block, missing):
    doc, own = _data()
    for k in missing:
        del own["counts"][k]
    markup = block(doc, own)
    lines = _lines(markup)
    _adds_up(lines)
    assert list(lines)[0].startswith("申請案件") and "尚未提供列數" in markup


@pytest.mark.parametrize("bad", ["12", -1, 1.5, None, "<b>", [3]])
def test_a_damaged_count_is_no_count(block, bad):
    doc, own = _data(rows_printed=bad)
    markup = block(doc, own)
    assert "尚未提供列數" in markup and "NaN" not in markup and "<b>" not in markup.replace("</b>", "")
    _adds_up(_lines(markup))
    doc, own = _data(applications=bad)
    markup = block(doc, own)
    assert "<table" not in markup and "NaN" not in markup and "件數" in markup


def test_a_file_without_any_counts_leaves_the_page(tmp_path):
    doc, own = _data()
    del own["counts"]
    out = Page(tmp_path)("return [page.rows().length, page.byId.meta.innerHTML];", projects=doc, applications=own)
    assert out[0] > 0 and "怎麼算的" in out[1] and "<table" not in out[1]


def test_a_project_that_is_gone_counts_among_the_units(block):
    """After a gazette the payload can be newer than the daily file. The page then draws the application as a unit."""
    doc, own = _data()
    before = _lines(block(doc, own))
    moved = [a for a in own["applications"] if a.get("project_id") == FROM_FILE]
    assert moved
    moved[0].update(group="review", late=True)         # late in a row without an approval: only the header's rule says where it counts
    doc["projects"] = [p for p in doc["projects"] if p["project_id"] != FROM_FILE]
    after = _lines(block(doc, own))
    _adds_up(after)
    assert _one(after, "在沒有核定的單元內") == _one(before, "在沒有核定的單元內") + len(moved)
    assert _one(after, "申請案件") == _one(before, "申請案件")


def test_no_block_without_the_daily_file(block):
    assert block(_payload(), None) == ""                # the payload of the fixture holds applications of its own
    doc, _ = _data()
    assert block(doc, None) == ""


def test_the_panel_lies_over_the_page():
    css = (VIEWER / "app.css").read_text(encoding="utf-8")
    panel = re.search(r"\.count-block > div \{([^}]*)\}", css)[1]
    assert "position: absolute" in panel and "white-space: normal" in panel
