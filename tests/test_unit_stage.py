# -*- coding: utf-8 -*-
"""One stage for each unit, calculated in the pipeline (board step 35, O25).

Decision O-D28 (2026-12-31): one stage, calculated once in the pipeline, read by
the graph and by the dashboard. These tests are written first and stay red until
step 40 (`building-dates-on-the-graph`) is on `main` and the rule is built
(the user's word, 2027-01-01). The shapes are named projects of the payload of
2027-01-01; no count of live data is pinned (U-D12).
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

import urtpe.links as L

ROOT = Path(__file__).resolve().parents[1]
APP_JS = ROOT / "viewer" / "app.js"
DASH_JS = ROOT / "viewer" / "dashboard.js"


def _p(**over):
    """A payload-shaped project. The dates are ISO or slash-western strings,
    exactly as the payload holds them."""
    base = {
        "project_id": "測試段-1地號等1筆",
        "links": {"case_milestones": {}, "case_schedules": {},
                  "milestones_taipei": {}, "milestones_national": {},
                  "licences": [], "permit": {}},
        "implementation": {},
        "implementation_by_area": [],
    }
    base.update(over)
    return base


# --- the rule of a single-area unit (design D2) -------------------------------

def test_a_completion_date_decides_the_stage():
    p = _p(links={"case_milestones": {"09901": {"使照核發日期": "2016/01/26"}},
                  "case_schedules": {}, "milestones_taipei": {},
                  "milestones_national": {}, "licences": [], "permit": {}})
    assert L.unit_stage(p) == "已完工"


def test_a_start_date_without_a_completion_date():
    p = _p(links={"case_milestones": {"09901": {"開工日期": "2020-10-05"}},
                  "case_schedules": {}, "milestones_taipei": {},
                  "milestones_national": {}, "licences": [], "permit": {}})
    assert L.unit_stage(p) == "施工中"


def test_the_agreed_portals_guard_keeps_the_witness_out():
    # the city and the national portal agree on 2016-01-26; a permit witness of
    # another day is not a completion date — but the agreed day is (policy-dashboard)
    links = {"case_milestones": {"09901": {"使照核發日期": "2016/01/26"}},
             "case_schedules": {}, "milestones_taipei": {},
             "milestones_national": {"使用核發日期": "105.01.26"},
             "licences": [{"no": "100建字第001號", "date": "2017-01-01"}],
             "permit": {"date": "2021-05-20", "permits": [{"no": "110使字第001號",
                     "date": "2021-05-20", "by": "parcels", "licence": "100建字第001號"}]}}
    assert L.unit_stage(_p(links=links)) == "已完工"


def test_a_licence_without_a_city_date_is_a_permit():
    # 敦化693: links.licences holds a licence matched by parcels, the city states no
    # 建照核發日期 — the stage must leave 已核定未領建照 (design D2.3)
    p = _p(links={"case_milestones": {}, "case_schedules": {}, "milestones_taipei": {},
                  "milestones_national": {},
                  "licences": [{"no": "115建字第0078號", "date": "2026-06-23",
                                "by": "parcels"}], "permit": {}})
    assert L.unit_stage(p) == "已領建照未開工"


def test_an_old_site_word_does_not_block_a_single_area_unit():
    # 長春764: one licence, its own use permit, an older case still reads 施工中.
    # The permit is the harder fact (design D2, the O24 review).
    p = _p(links={"case_milestones": {}, "case_schedules": {"10805131": "施工中"},
                  "milestones_taipei": {}, "milestones_national": {},
                  "licences": [{"no": "110建字第0170號", "date": "2022-01-01"}],
                  "permit": {"date": "2024-03-01",
                             "permits": [{"no": "112使字第001號", "date": "2024-03-01",
                                          "by": "licence", "licence": "110建字第0170號"}]}},
           implementation={})
    assert L.unit_stage(p) == "已完工"


def test_a_project_with_no_construction_fact_is_approved_only():
    assert L.unit_stage(_p()) == "已核定未領建照"


# --- the rule of a split unit (design D3) --------------------------------------

def _split(schedules, areas):
    return _p(links={"case_milestones": {}, "case_schedules": schedules,
                     "milestones_taipei": {}, "milestones_national": {},
                     "licences": [], "permit": {}},
              implementation_by_area=[{"area": a, "case_id": c} for a, c in areas])


def test_a_split_unit_with_a_site_word_is_under_construction():
    # 大龍265: the current areas read 已核定, an older case of the unit reads 施工中
    p = _split({"10908271": "施工中", "11411016": "已核定", "11411017": "已核定"},
               [("A區", "11411016"), ("B區", "11411017")])
    assert L.unit_stage(p) == "施工中"


def test_a_split_unit_with_every_area_finished_is_completed():
    p = _split({"11411016": "已完工", "11411017": "完成成果備查"},
               [("A區", "11411016"), ("B區", "11411017")])
    assert L.unit_stage(p) == "已完工"


def test_a_split_unit_stands_at_the_word_of_its_areas():
    # 懷生16: the areas read 已核定/已核准, the use permits name the old licences.
    # The permits do not decide the stage of a split unit (design D3.3).
    p = _split({"09503201": "完成成果備查", "11301131": "已核定", "11301151": "已核准"},
               [("A區", "11301131"), ("B區", "11301151")])
    p["links"]["licences"] = [{"no": "106建字第0120號", "date": "2017-01-01"}]
    p["links"]["permit"] = {"date": "2022-03-24",
                            "permits": [{"no": "111使字第0039號", "date": "2022-03-24",
                                         "by": "licence", "licence": "106建字第0120號"}]}
    assert L.unit_stage(p) == "已核定未領建照"


# --- the kept inversions (design D6) -------------------------------------------

def test_a_start_before_the_building_permit_is_kept_and_named():
    # 敦化1: one case 09308061, the city's own dates. Both stay; the note names them.
    p = _p(links={"case_milestones": {"09308061": {"建照核發日期": "2006-12-18",
                                                   "開工日期": "2006-09-22"}},
                  "case_schedules": {}, "milestones_taipei": {
                      "建照核發日期": "2006-12-18", "開工日期": "2006-09-22"},
                  "milestones_national": {}, "licences": [], "permit": {}})
    assert L.unit_stage(p) == "施工中"
    notes = L.stage_note(p)
    assert notes and "09308061" in notes[0] and "2006-09-22" in notes[0]


def test_no_note_for_an_ordered_pair():
    p = _p(links={"case_milestones": {"09901": {"建照核發日期": "2020-01-01",
                                               "開工日期": "2020-10-05"}},
                  "case_schedules": {}, "milestones_taipei": {}, "milestones_national": {},
                  "licences": [], "permit": {}})
    assert L.stage_note(p) == []


# --- the pages read the field (design D4) --------------------------------------

def test_the_dashboard_reads_the_payload_stage():
    text = DASH_JS.read_text(encoding="utf-8")
    assert re.search(r"(?:links\s*\|\|\s*\{\})\.stage|l\.stage", text), \
        "the dashboard must place each row by links.stage, not its own rule"
    assert '"已完工" ? ' not in text, \
        "the dashboard's own stage ternary must go"


def test_the_graph_badge_reads_the_payload_stage():
    text = APP_JS.read_text(encoding="utf-8")
    assert "已完工" in text and "施工中" in text and "已領建照未開工" in text, \
        "the list badge must show the four stage words of links.stage"


def test_the_filter_options_are_the_stage_words():
    text = APP_JS.read_text(encoding="utf-8")
    m = re.search(r'key:\s*"stage"[^]]*?\]', text)
    assert m and "已完工" in m.group(0) and "已領建照未開工" in m.group(0), \
        "the 計畫與執行 filter must take its construction options from links.stage"
