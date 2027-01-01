# -*- coding: utf-8 -*-
"""The graph of building-dates-on-the-graph (board steps 39 and 40): the three construction rows read the
dates of the rule from `links.buildings`, each building shows below each row (棟N for one zone, the zone word
for several, 使照尚未取得 for an open building), and a unit without the list keeps the city dates. The box of
a section whose case states the whole unit's 基地面積 shows both figures (O29)."""
from __future__ import annotations

import html
import re
import shutil

import pytest

from tests.test_viewer_applications import FROM_FILE, Page, _payload

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not available")


@pytest.fixture
def page(tmp_path) -> Page:
    return Page(tmp_path)

D = "2027-01-01T07:10:49+08:00"
A_LIC, B_LIC = "110建字第0388號", "111建字第0008號"
A_PER, B_PER = "115使字第0213號", "115使字第0063號"
C_LIC = ["106建字第0210號", "106建字第0215號", "106建字第0221號", "107建字第0091號"]
C_PER = ["111使字第0102號", "114使字第0008號", "111使字第0288號"]


def payload(**links) -> dict:
    doc = _payload()
    p = next(p for p in doc["projects"] if p["project_id"] == FROM_FILE)
    p["links"].update(links)
    p["links"].setdefault("milestones_taipei", {})["使照核發日期"] = "2010/01/01"   # a city date the rule must override
    p["links"].setdefault("milestones_source", {})["使照核發日期"] = "11112063"
    doc["generated_at"] = D
    return doc


def events(detail: str) -> dict[str, dict]:
    out = {}
    for body in re.findall(r'<g class="event-node"[^>]*>(.*?)</g>', detail, re.S):
        label = html.unescape(re.search(r'<text class="event-label[^>]*>([^<]*)<', body)[1])
        below = re.search(r'<text class="chain-prov"[^>]*>([^<]*)<', body)
        tip = re.search(r"<title>(.*?)</title>", body, re.S)
        out[label.split("：")[0]] = {
            "label": label,
            "below": html.unescape(below[1]) if below else "",
            "tip": html.unescape(tip[1]) if tip else "",
        }
    return out


def drawn(page, **links) -> dict[str, dict]:
    return events(page.detail(FROM_FILE, projects=payload(**links)))


DA_LIC, DB_LIC = "2021-12-20", "2022-01-04"
TWO_ZONES = {"buildings": [
    {"no": A_LIC, "date": DA_LIC, "zone": "A區", "start": "2022-04-27", "permit_no": A_PER, "permit_date": "2026-11-20"},
    {"no": B_LIC, "date": DB_LIC, "zone": "B區", "start": "2022-06-14", "permit_no": B_PER, "permit_date": "2026-04-24"},
]}


def test_the_rows_read_the_dates_of_the_rule(page):
    got = drawn(page, **TWO_ZONES)
    assert got["建照核發日期"]["label"] == "建照核發日期：2021/12/20"
    assert got["開工日期"]["label"] == "開工日期：2022/04/27"
    assert got["使照核發日期"]["label"] == "使照核發日期：2026/11/20"


def test_two_zones_show_one_entry_per_building(page):
    got = drawn(page, **TWO_ZONES)
    assert got["建照核發日期"]["below"] == f"A區 {A_LIC}、B區 {B_LIC}（2022/01/04）"
    assert got["使照核發日期"]["below"] == f"A區 {A_PER}、B區 {B_PER}（2026/04/24）"
    assert got["開工日期"]["below"] == "A區 2022/04/27、B區 2022/06/14"


def test_the_tooltip_names_the_files_and_each_building(page):
    got = drawn(page, **TWO_ZONES)["使照核發日期"]
    assert "使用執照摘要" in got["tip"] and f"A區 {A_PER}（2026/11/20）" in got["tip"]


def test_one_zone_names_the_buildings_dong_by_dong(page):
    buildings = {"buildings": [
        {"no": no, "date": d, "start": "2018-08-13", **({"permit_no": pno, "permit_date": pd} if pno else {})}
        for no, d, pno, pd in zip(C_LIC,
                                  ["2017-11-27", "2017-11-30", "2017-12-12", "2018-05-23"],
                                  C_PER + [None],
                                  ["2022-08-16", "2025-01-21", "2022-07-18", None])]}
    got = drawn(page, **buildings)
    assert got["建照核發日期"]["label"] == "建照核發日期：2017/11/27"
    assert got["建照核發日期"]["below"] == f"棟1 {C_LIC[0]} 等 4 棟"
    assert f"棟4 {C_LIC[3]}" in got["建照核發日期"]["tip"]
    assert got["使照核發日期"]["label"] == "使照核發日期："          # the row shows with no date
    assert got["使照核發日期"]["below"] == f"棟2 {C_PER[1]} 等 4 棟"
    assert "棟4 使照尚未取得" in got["使照核發日期"]["tip"]
    assert f"棟1 {C_PER[0]}（2022/08/16）" in got["使照核發日期"]["tip"]


def test_a_building_that_no_zone_pairs_with_shows_under_no_name(page):
    buildings = {"buildings": [
        {"no": A_LIC, "date": DA_LIC, "zone": "A區", "start": "2022-04-27", "permit_no": A_PER, "permit_date": "2026-11-20"},
        {"no": "110建字第0360號", "date": "2022-03-01", "start": "2022-05-01", "permit_no": "115使字第0001號", "permit_date": "2026-12-01"},
    ]}
    got = drawn(page, **buildings)
    assert got["建照核發日期"]["below"] == f"A區 {A_LIC}、110建字第0360號（2022/03/01）"


def test_a_unit_without_the_list_keeps_the_city_dates(page):
    got = drawn(page)
    assert got["使照核發日期"]["label"] == "使照核發日期：2010/01/01"


def test_the_box_of_a_whole_unit_figure_shows_both(page):
    """O29: the section whose case states the whole unit's 基地面積 shows both figures, and the tooltip
    names both cases with their approval dates."""
    doc = _payload()
    p = next(p for p in doc["projects"] if p["project_id"] == FROM_FILE)
    p["base_area"] = {"value": "21982.0", "of": ["A區", "B區"]}
    p["implementation_by_area"] = [
        {"area": "A區", "case_id": "10901211", "approved": "2021-08-03", "Base_Area": "15980.0"},
        {"area": "B區", "case_id": "10901212", "approved": "2021-08-03", "Base_Area": "6002.0"},
    ]
    n = p["nodes"][0]
    n["date"] = "2026-02-03"
    n["implementation"] = {"Base_Area": "21982.0", "case_id": "11412012"}
    n["implementation_by_case"] = {"11412012": {"Base_Area": "21982.0"}, "11412011": {"Base_Area": "21982.0"}}
    p["links"]["candidate_names"] = {
        "11412012": "變更(第二次)臺北市南港區玉成段二小段166地號等12筆土地都市更新事業計畫及變更權利變換計畫案-A區",
        "11412011": "變更(第二次)臺北市南港區玉成段二小段166地號等12筆土地都市更新事業計畫及變更權利變換計畫案-B區",
        "10901211": "變更臺北市南港區玉成段二小段166地號等12筆土地都市更新事業計畫及擬訂權利變換計畫案-A區",
        "10901212": "變更臺北市南港區玉成段二小段166地號等12筆土地都市更新事業計畫及擬訂權利變換計畫案-B區",
    }
    detail = page.detail(FROM_FILE, projects=doc)
    assert "21982.0（全區合計；A區 15980.0）" in detail
    assert "21982.0（全區合計；B區 6002.0）" in detail
    assert "案11412012" in detail and "案10901211" in detail


def test_the_box_of_an_own_figure_stays_as_it_is(page):
    doc = _payload()
    p = next(p for p in doc["projects"] if p["project_id"] == FROM_FILE)
    p["base_area"] = {"value": "5710.0", "of": ["A區"]}
    p["implementation_by_area"] = [{"area": "A區", "case_id": "11411016", "approved": "2026-11-10", "Base_Area": "5710.0"}]
    n = p["nodes"][0]
    n["implementation"] = {"Base_Area": "5710.0", "case_id": "11411016"}
    n["implementation_by_case"] = {"11411016": {"Base_Area": "5710.0"}}
    p["links"]["candidate_names"] = {"11411016": "變更(第二次)臺北市大同區大龍段一小段265地號等30筆(原27筆)土地都市更新事業計畫及變更權利變換計畫案-A區"}
    detail = page.detail(FROM_FILE, projects=doc)
    assert "全區合計" not in detail


def test_a_rule_date_that_the_city_value_backs_keeps_its_case(page):
    """O32 part 1: the 案 provenance of the city value stays when the rule date IS the city value.
    The comparison is normalised — the files give ISO, the page gives slash-western — so a string
    drift never drops the provenance (537 projects had it before step 40)."""
    got = drawn(page, **TWO_ZONES,
                milestones_taipei={"建照核發日期": "2021/12/20"},
                milestones_source={"建照核發日期": "11112063"})["建照核發日期"]
    assert "日期取自案11112063" in got["tip"]


def test_a_backed_rule_date_draws_its_edge_again(page):
    detail = page.detail(FROM_FILE, projects=payload(
        **TWO_ZONES,
        milestones_taipei={"建照核發日期": "2021/12/20"},
        milestones_source={"建照核發日期": "11112063"}))
    assert '<line class="event-edge taipei"' in detail


def test_a_moved_rule_date_names_no_case_and_draws_no_edge(page):
    """A rule date that moved away from the city value names no case: its provenance is the
    建管處 files (the buildings below the row), and part 2 names the building's own round."""
    detail = page.detail(FROM_FILE, projects=payload(
        **TWO_ZONES,
        milestones_taipei={"建照核發日期": "2024/11/08"},
        milestones_source={"建照核發日期": "11112063"}))
    got = events(detail)["建照核發日期"]
    assert "日期取自案" not in got["tip"]
    assert '<line class="event-edge' not in detail


MOVED_CASES = {"buildings": [
    {"no": A_LIC, "date": DA_LIC, "zone": "A區", "start": "2022-04-27",
     "permit_no": A_PER, "permit_date": "2026-11-20", "cases": ["11112063"]},
    {"no": B_LIC, "date": "2022-01-04", "zone": "B區", "start": "2022-06-14",
     "permit_no": B_PER, "permit_date": "2026-04-24", "cases": []},
]}


def test_the_moved_rule_date_names_the_supplying_building_s_cases(page):
    """O32 part 2: a moved rule date takes its provenance from the building the row leads with —
    the tooltip names every paired case with the 編號 of the first one's node."""
    got = drawn(page, **MOVED_CASES,
                milestones_taipei={"建照核發日期": "2024/11/08"},
                milestones_source={"建照核發日期": "11112063"})["建照核發日期"]
    assert "日期取自案11112063·編號211" in got["tip"]


def test_the_moved_rule_date_draws_the_edge_of_its_building(page):
    detail = page.detail(FROM_FILE, projects=payload(
        **MOVED_CASES,
        milestones_taipei={"建照核發日期": "2024/11/08"},
        milestones_source={"建照核發日期": "11112063"}))
    assert '<line class="event-edge taipei"' in detail


def test_the_city_backed_rule_date_keeps_the_city_s_case(page):
    """D3: when the city value backs the rule date, `milestones_source` names the case and `cases`
    is not consulted."""
    got = drawn(page, **MOVED_CASES,
                milestones_taipei={"建照核發日期": "2021/12/20"},
                milestones_source={"建照核發日期": "11112063"})["建照核發日期"]
    assert "日期取自案11112063" in got["tip"]
    assert "99999999" not in got["tip"]
