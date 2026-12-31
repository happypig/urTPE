# -*- coding: utf-8 -*-
"""The number of the licence stands below 建照核發日期 and 使照核發日期 in the graph, in one style (openspec change
licence-numbers-in-the-graph, board O28, form decided in O-D23 and by the user on 2026-12-31). The case and the 編號 that
stood there are in the tooltip: the 編號 changes with each gazette.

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


@pytest.mark.parametrize("label", ["建照核發日期", "開工日期"])
def test_without_a_number_only_the_tooltip_names_the_case(page, label):
    got = drawn(page)[label]
    assert got["below"] == "" and got["tip"].startswith("日期取自案11112063")


def used(page, permit=None, day="2026/03/02", made="2026-12-31T07:10:49+08:00") -> dict:
    doc = {**payload(**({"permit": permit} if permit else {})), "generated_at": made}
    links = next(p for p in doc["projects"] if p["project_id"] == FROM_FILE)["links"]
    links["milestones_taipei"]["使照核發日期"], links["milestones_source"]["使照核發日期"] = day, "11112063"
    return events(page.detail(FROM_FILE, projects=doc))["使照核發日期"]


@pytest.mark.parametrize("day, line", [("2026-03-02", "115使字第0009號"), ("2026-03-05", "115使字第0009號（2026/03/05）")])
def test_the_use_permit_has_the_same_style(page, day, line):
    got = used(page, {"permit_no": "115使字第0009號", "date": day, "permits": ["115使字第0009號"]})
    assert got["label"] == "使照核發日期：2026/03/02" and got["below"] == line
    assert "案11112063" in got["tip"] and f"使用執照摘要：115使字第0009號（{day.replace('-', '/')}）" in got["tip"]


def test_a_use_permit_that_nobody_can_choose_is_no_number(page):
    got = used(page, {"ambiguous": True, "permits": ["101使字第0158號", "103使字第0151號"]})
    assert got["below"] == "" and "尚未" not in got["tip"] and "無法確定：101使字第0158號、103使字第0151號" in got["tip"]


@pytest.mark.parametrize("day, line", [("2026/12/01", "執照尚未上傳"), ("2026/09/23", "執照尚未上傳"), ("2026/09/01", ""), ("2016/03/22", "")])
def test_a_missing_number_is_not_uploaded_yet_only_for_a_new_date(page, day, line):
    """The files of the building authority are some weeks behind. All 16 old dates without a number (2026-12-31) had their
    permit in these files, and our match had missed it: "not uploaded yet" would be false there."""
    got = used(page, day=day)
    assert got["below"] == line and got["tip"].endswith("尚未對應到建管處的使用執照" if not line else "建管處的使用執照摘要尚無此執照")


def test_a_new_building_date_without_a_number(page):
    doc = {**payload(), "generated_at": "2025-02-01T00:00:00+08:00"}
    got = events(page.detail(FROM_FILE, projects=doc))
    assert got["建照核發日期"]["below"] == "執照尚未上傳" and got["開工日期"]["below"] == ""


def test_a_licence_makes_no_date(page):
    """The badge and the filter do not know the licence yet (board step 35), so the graph must not either."""
    doc = payload((B, DAY))
    links = next(p for p in doc["projects"] if p["project_id"] == FROM_FILE)["links"]
    links["milestones_taipei"].pop("建照核發日期")
    assert list(events(page.detail(FROM_FILE, projects=doc))) == ["開工日期"]


def test_the_page_without_application_data_does_not_change(page):
    def alone(*licences):
        doc = payload(*licences, permit={"permit_no": "115使字第0009號", "date": "2026-03-02", "permits": ["115使字第0009號"]})
        next(p for p in doc["projects"] if p["project_id"] == FROM_FILE)["links"]["milestones_taipei"]["使照核發日期"] = "2026/03/02"
        doc.pop("applications_observed_at", None)
        return page(f"page.window.renderDetail(page.window.PROJECTS.projects.find(p => p.project_id === '{FROM_FILE}')); return page.byId.detail.innerHTML;", projects=doc, applications=None)
    assert alone((B, DAY)) == alone()
    got = events(alone())
    assert got["使照核發日期"]["label"] == "使照核發日期：2026/03/02　執照115使字第0009號（2026/03/02）" and got["開工日期"]["below"].startswith("案11112063")


def test_the_canvas_holds_the_longest_line(page):
    def width(*licences):
        return float(re.search(r'<svg viewBox="0 0 ([\d.]+) ', page.detail(FROM_FILE, projects=payload(*licences)))[1])
    assert width((B * 12, DAY)) > width((B, DAY))          # the canvas is never less than 960, so the number is made long


def test_the_number_is_escaped(page):
    assert "<b>" not in drawn(page, ("<b>1", DAY))["建照核發日期"]["body"]
