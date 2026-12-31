# -*- coding: utf-8 -*-
"""The number of the building licence stands below 建照核發日期 in the graph (openspec change
licence-numbers-in-the-graph, board O28, form decided in O-D23). The 編號 that stood there changes with each gazette.

FROM_FILE has 建照核發日期 2025/01/13 and 開工日期, both from the case 11112063. The licences are made here."""
from __future__ import annotations

import html
import re
import shutil

import pytest

from tests.test_viewer_applications import FROM_FILE, Page, _payload

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not available")

DAY = "2025-01-13"
A, B, C, D = "113建字第0123號", "114建字第0002號", "114建字第0003號", "115建字第0004號"


@pytest.fixture
def page(tmp_path) -> Page:
    return Page(tmp_path)


def payload(*licences, **links) -> dict:
    doc = _payload()
    p = next(p for p in doc["projects"] if p["project_id"] == FROM_FILE)
    p["links"].update(links)
    if licences:
        p["links"]["licences"] = [{"no": no, "date": day, "by": "parcels"} for no, day in licences]
    return doc


def events(detail: str) -> dict[str, dict]:
    """{建照核發日期: {"below", "tip"}} of the execution column."""
    out = {}
    for body in re.findall(r'<g class="event-node"[^>]*>(.*?)</g>', detail, re.S):
        label = html.unescape(re.search(r'<text class="event-label[^>]*>([^<]*)<', body)[1])
        below, tip = re.search(r'<text class="chain-prov"[^>]*>([^<]*)<', body), re.search(r"<title>(.*?)</title>", body, re.S)
        out[label.split("：")[0]] = {"label": label, "below": html.unescape(below[1]) if below else "", "tip": html.unescape(tip[1]) if tip else "", "body": body}
    return out


def drawn(page, *licences, **links) -> dict[str, dict]:
    return events(page.detail(FROM_FILE, projects=payload(*licences, **links)))


@pytest.mark.parametrize("licences, line", [
    ([(B, DAY)], B),
    ([(B, "2025-01-14")], f"{B}（2025/01/14）"),
    ([(A, "2024-06-21"), (B, DAY)], f"{A}（2024/06/21）、{B}"),
    ([(B, DAY), (C, DAY)], f"{B}、{C}"),
    ([(A, "2024-06-21"), (B, DAY), (C, DAY), (D, "2026-02-01")], f"{B} 等 4 張"),
    ([(A, "2024-06-21"), (B, "2025-01-14"), (D, "2026-02-01")], f"{D}（2026/02/01） 等 3 張"),
])
def test_the_line_below_the_date_is_the_licence(page, licences, line):
    assert drawn(page, *licences)["建照核發日期"]["below"] == line


def test_the_tooltip_names_the_case_and_each_licence(page):
    tip = drawn(page, (A, "2024-06-21"), (B, DAY), (C, DAY), (D, "2026-02-01"))["建照核發日期"]["tip"]
    assert "案11112063" in tip and "建造執照摘要" in tip
    for part in (f"{A}（2024/06/21）", f"{B}（2025/01/13）", f"{C}（2025/01/13）", f"{D}（2026/02/01）"):
        assert part in tip


def test_without_a_number_the_line_names_the_case(page):
    build = drawn(page)["建照核發日期"]
    assert build["below"].startswith("案11112063") and not build["tip"]


def test_the_other_dates_keep_their_line(page):
    assert drawn(page, (B, DAY))["開工日期"] == drawn(page)["開工日期"]


def test_a_licence_makes_no_date(page):
    """The badge and the filter do not know the licence yet (board step 35), so the graph must not either."""
    doc = payload((B, DAY))
    links = next(p for p in doc["projects"] if p["project_id"] == FROM_FILE)["links"]
    links["milestones_taipei"].pop("建照核發日期")
    assert list(events(page.detail(FROM_FILE, projects=doc))) == ["開工日期"]


def test_the_page_without_application_data_does_not_change(page):
    def alone(*licences):
        doc = payload(*licences)
        doc.pop("applications_observed_at", None)
        return page(f"page.window.renderDetail(page.window.PROJECTS.projects.find(p => p.project_id === '{FROM_FILE}')); return page.byId.detail.innerHTML;", projects=doc, applications=None)
    assert alone((B, DAY)) == alone()


def test_the_canvas_holds_the_longest_line(page):
    def width(*licences):
        return float(re.search(r'<svg viewBox="0 0 ([\d.]+) ', page.detail(FROM_FILE, projects=payload(*licences)))[1])
    assert width((B * 12, DAY)) > width((B, DAY))          # the canvas is never less than 960, so the number is made long


def test_the_number_is_escaped(page):
    assert "<b>" not in drawn(page, ("<b>1", DAY))["建照核發日期"]["body"]
