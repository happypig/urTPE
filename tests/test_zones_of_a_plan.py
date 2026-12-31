# -*- coding: utf-8 -*-
"""The zones of one plan stand as one, and each difference between the pages of the city is marked
(openspec one-form-for-every-row, part 1 of the user's points of 2026-12-30; O-D20, O-D22).

The city gives a case number to each zone, so 中正區成功段三小段3 had three circles, three rows and one section for one plan.
The rows of the tests are made from the frozen ones of `test_viewer_applications.py`."""
from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from tests.test_one_form import NOW, OPEN, _cells, _current, _project, _sections, _two_cases
from tests.test_viewer_applications import FROM_FILE, SPLIT, UNIT, VIEWER, Page, _circles, _own, _payload, _table, _text
from urtpe import links

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not available")

PLAN = "擬訂臺北市大同區玉泉段二小段376地號等2筆土地都市更新事業計畫案"
WORD, OTHER_WORD = "事業計畫階段─業已辦理公開展覽", "事業計畫階段─業經幹事會審查"
PHRASE = {"state": "phrase", "text": WORD, "at": "2026-12-30T03:01:00+08:00"}
UNREAD = {"header": {"state": "not_held"}, "applied": "", "detail": None}


@pytest.fixture
def page(tmp_path) -> Page:
    return Page(tmp_path)


def _app(cid: str, tail: str = "", **fields) -> dict:
    """An open application of UNIT. A field that is None is not there."""
    detail = {"at": "2026-12-30T03:01:00+08:00", "dates": {"申請計畫日期": "2025-12-30"}, "plan": {"Old_Doors": cid[-2:], "Road_Area": "0"}, "rewards": {"F": "1" + cid[-2:]}}
    a = {"id": "a-" + cid, "case_id": cid, "case_name": PLAN + tail, "district": "大同區", "place": "某街廓", "applicant": "甲建設股份有限公司", "applied": "2025-12-30",
         "status": WORD, "group": "review", "step": "", "stage": "擬訂", "track": "事業計畫", "header": PHRASE, "detail": detail, **fields}
    return {k: v for k, v in a.items() if v is not None}


def _unit(*apps: dict) -> dict:
    own = _own()
    unit = next(u for u in own["units"] if u["name"] == UNIT)
    own["applications"] = [a for a in own["applications"] if a["id"] not in unit["members"]] + list(apps)
    unit.update(members=[a["id"] for a in apps], possible_same=[], applicant_changes=[])
    return own


THREE = [_app("11310201", "-成功段辦公"), _app("11310202", "-成功段住宅"), _app("11310203", "-臨沂段")]
UNREAD_ZONE = [_app("11502006", "-北區", **UNREAD), _app("11502007", "-南區")]


def _dashed(detail: str) -> list[dict]:
    return [c for c in _circles(detail) if c["dashed"]]


def _badges(circle: dict) -> list[str]:
    return [_text(b) for b in re.findall(r'<span class="badge-area">(.*?)</span>', circle["body"])]


def _columns(section: dict, title: str) -> tuple[list[str], dict[str, list[str]]]:
    """(the heads of the columns, {label: the cells}) of a card with columns."""
    (card,) = [c for c in re.findall(r'<details class="milestone-card" open>.*?</details>', section["html"], re.S) if f'<span class="milestone-title">{title}</span>' in c]
    heads = [_text(h) for h in re.findall(r'<th scope="col">(.*?)</th>', card, re.S)]
    rows = {_text(r[0]): [_text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r[1], re.S)] for r in re.findall(r'<tr><th scope="row">(.*?)</th>(.*?)</tr>', card, re.S)}
    return heads, rows


# --- the graph ----------------------------------------------------------------------------------

def test_three_zones_of_one_plan_are_one_dashed_circle(page):
    (circle,) = _dashed(page.detail(UNIT, applications=_unit(*THREE)))
    assert circle["title"] == "擬訂 · 業已辦理公開展覽" and circle["sub"] == "事業計畫", "no case number: the badges have them"
    assert sorted(_badges(circle)) == ["[成功段住宅]", "[成功段辦公]", "[臨沂段]"]
    assert {"11310201", "11310202", "11310203"} == set(re.findall(r"case_id=(\d+)", circle["body"])), "each badge opens its own case"
    tip = _text(re.search(r"<title>(.*?)</title>", circle["body"], re.S)[1])
    assert all(x in tip for x in ("11310201", "成功段辦公", "11310203", "臨沂段"))


def test_two_zones_with_another_step_say_both(page):
    (circle,) = _dashed(page.detail(UNIT, applications=_unit(_app("11506011", "-A區", status=OTHER_WORD), _app("11506012", "-B區"))))
    assert "業經幹事會審查" in circle["title"] and "業已辦理公開展覽" in circle["title"] and "A區" in circle["title"] and "B區" in circle["title"]


@pytest.mark.parametrize("apps, groups", [
    ([_app("10310281", ""), _app("10503042", "-A區"), _app("10503043", "-B區")], [["10310281"], ["10503042", "10503043"]]),             # no zone, 敦化363-1
    ([_app("11506011", "-A區"), _app("11506012", "-A區")], [["11506011"], ["11506012"]]),                                                  # one zone twice
    ([_app("11506011", "-A區"), _app("11506012", "-B區"), _app("11406011", "-A區")], [["11406011"], ["11506011", "11506012"]]),           # the newer one joins
    ([_app("11506011", "-A區"), _app("11506012", "-B區", status="事業計畫階段─實施者自行撤回", group="withdrawn", header={"state": "not_held"})], [["11506011"], ["11506012"]]),
    ([_app("11506011", "-A區", stage="變更"), _app("11506012", "-B區")], [["11506011"], ["11506012"]]),
    ([_app("11506011", "-A區", track="權利變換"), _app("11506012", "-B區")], [["11506011"], ["11506012"]]),
    ([_app("11506011", "-A區"), _app("11506012", "-B區", case_name=PLAN.replace("376", "377") + "-B區")], [["11506011"], ["11506012"]]),
    ([_app("11506011", "(含釐正圖冊)-A區"), _app("11506012", "（含釐正圖冊）(B區段)")], [["11506011", "11506012"]]),
    ([_app("11506011", "(含釐正圖冊)-A區"), _app("11506012", "-B區")], [["11506011"], ["11506012"]])])                                     # another document
def test_which_cases_stand_as_one(page, apps, groups):
    found = page.detail(UNIT, applications=_unit(*apps))
    assert sorted(sorted(set(re.findall(r"case_id=(\d+)", c["body"]))) for c in _dashed(found)) == sorted(groups)
    assert len(_table(found)) == len(groups), "one row for each circle"


def _drawn_zones(second: dict | None = None) -> dict:
    """The payload draws the open case of SPLIT as A區, and the list holds B區 beside it."""
    doc = _payload()
    ls = _project(doc, SPLIT)["links"]
    a = next(a for a in ls["applications"] if a["case_id"] == OPEN)
    drawn = next(o for o in ls["orphan_nodes"] if o["case_id"] == OPEN)
    whole = drawn["case_name"]
    for x in (a, drawn):
        x["case_name"] = whole + "-A區"
    ls["candidate_names"][OPEN] = whole + "-A區"
    for k in ("printed_as", "conflict", "platform_name"):
        a.pop(k, None)
    ls["applications"].append({**a, "id": "a-second", "case_id": "11510012", "case_name": whole + "-B區", **(second or {})})
    return doc


def test_a_drawn_case_and_one_of_the_list_join(page):
    detail = page.detail(SPLIT, projects=_drawn_zones())
    (group,) = [c for c in _dashed(detail) if "11510012" in c["body"]]
    assert sorted(set(re.findall(r"case_id=(\d+)", group["body"]))) == [OPEN, "11510012"]


def test_an_execution_date_of_each_zone_leads_to_the_circle(page):
    doc = _drawn_zones()
    ls = _project(doc, SPLIT)["links"]
    drawn = []
    for cid in (OPEN, "11510012"):
        ls["milestones_taipei"]["建照核發日期"], ls["milestones_source"]["建照核發日期"] = "2026/10/10", cid
        detail = page.detail(SPLIT, projects=doc)
        x, y = re.search(r'<g class="node virtual[^"]*" transform="translate\(([-\d.]+),([-\d.]+)\)">(?:(?!</g>).)*case_id=11510012', detail, re.S).groups()
        assert f'<line class="event-edge taipei" x1="{x}" y1="{y}"' in detail, f"{cid}: the line starts at the circle, also beside a change box"
        drawn.append(re.findall(r'<line class="event-edge[^>]*>', detail))
    assert drawn[0] == drawn[1], "the number of either zone finds the one circle"


def test_a_drawn_case_that_the_list_does_not_print_stays_alone(page):
    doc = _drawn_zones()
    ls = _project(doc, SPLIT)["links"]
    ls["orphan_nodes"].append({**next(o for o in ls["orphan_nodes"] if o["case_id"] == OPEN), "case_id": "11510013", "case_name": ls["candidate_names"][OPEN].replace("-A區", "-C區")})
    ids = [set(re.findall(r"case_id=(\d+)", c["body"])) for c in _dashed(page.detail(SPLIT, projects=doc))]
    assert {"11510013"} in ids and {OPEN, "11510012"} in ids


def test_without_application_data_each_drawn_case_has_its_circle(page):
    doc = _drawn_zones()
    ls = _project(doc, SPLIT)["links"]
    ls["orphan_nodes"].append({**next(o for o in ls["orphan_nodes"] if o["case_id"] == OPEN), "case_id": "11510012", "case_name": ls["candidate_names"][OPEN].replace("-A區", "-B區")})
    del doc["applications_observed_at"]
    out = _dashed(page.detail(SPLIT, projects=doc, applications=None))
    assert [set(re.findall(r"case_id=(\d+)", c["body"])) for c in out if "1151001" in c["body"]] == [{OPEN}, {"11510012"}]


# --- the table ----------------------------------------------------------------------------------

def _row(page, *apps) -> dict[str, str]:
    (row,) = _cells(page.detail(UNIT, applications=_unit(*apps))).values()
    return row


def test_one_row_with_every_number_and_its_zone(page):
    row = _row(page, *THREE)
    assert [_text(x) for x in row["案件編號"].split("<br>")] == ["11310202 成功段住宅", "11310201 成功段辦公", "11310203 臨沂段"]
    assert _text(row["案名"]) == PLAN and _text(row["實施者"]) == "甲建設股份有限公司", "an equal value stands once, and the name has no zone"
    assert _text(row["目前辦理情形"]) == WORD and _text(row["申請日期"]) == "2025-12-30申請計畫日期"
    assert _text(row["核定表編號"]) == _text(row["核定日期"]) == "—"


def test_different_values_have_their_zone(page):
    row = _row(page, _app("11506011", "-A區", header={**PHRASE, "text": OTHER_WORD}, applicant="乙建設股份有限公司"), _app("11506012", "-B區", applied="2026-01-05"))
    assert [_text(x) for x in row["目前辦理情形"].split("<br>")] == [f"{WORD}(審議)/{OTHER_WORD}(進度)與更新審議辦理情形不同 A區", f"{WORD} B區"]
    assert "2025-12-30" in row["申請日期"] and "2026-01-05" in row["申請日期"] and _text(row["申請日期"]).count("區") == 2
    assert [_text(x) for x in row["實施者"].split("<br>")] == ["乙建設股份有限公司 A區", "甲建設股份有限公司 B區"]


def test_an_unread_zone_says_so_and_takes_nothing_away(page):
    row = _row(page, *UNREAD_ZONE)
    assert _text(row["申請日期"]) == "2025-12-30申請計畫日期未讀取：北區"
    assert _text(row["目前辦理情形"]) == f"{WORD}進度查詢未讀取：北區", "the word stands once"
    row = _row(page, _app("11502006", "-北區", **{**UNREAD, "status": OTHER_WORD}), _app("11502007", "-南區"))
    assert [_text(x) for x in row["目前辦理情形"].split("<br>")] == [f"{OTHER_WORD}(審議) 北區", f"{WORD} 南區"], "another word of the list is another value"
    row = _row(page, _app("11502006", "-北區", **UNREAD, platform_note="other_case"), _app("11502007", "-南區"))
    assert "未讀取" not in _text(row["申請日期"]) and "另一件案件：北區" in _text(row["申請日期"])


def test_a_gazette_row_for_two_zones(page):
    doc = _two_cases()
    p = _project(doc, FROM_FILE)
    old, whole = "11112063", p["links"]["candidate_names"]["11112063"]
    p["links"]["candidate_names"].update({old: whole + "-A區", "11112065": whole + "-B區"})
    a = {**next(a for a in p["links"]["applications"] if a["case_id"] == old), "case_name": whole + "-A區", "applicant": _current(p)["implementer"]}
    p["links"]["applications"] = [x for x in p["links"]["applications"] if x["case_id"] != old] + [a, {**a, "id": "a-b", "case_id": "11112065", "case_name": whole + "-B區"}]
    row = _cells(page.detail(FROM_FILE, projects=doc))[old]
    assert [_text(x) for x in row["案件編號"].split("<br>")] == ["11112063 A區", "11112065 B區"]
    assert _text(row["目前辦理情形"]) == a["status"] and "⚠" not in row["案名"], "the zone in the name of the platform is no difference"


def test_the_national_page_and_the_word_of_the_platform_in_full(page):
    assert _text(_row(page, _app("11310203", "-臨沂段", header={"state": "phrase", "text": "無"}))["目前辦理情形"]) == f"{WORD}(審議)/無(進度)", "無 is a word of the page"
    assert _text(_row(page, _app("11310203", "", header={"state": "none"}))["目前辦理情形"]) == f"{WORD}(審議)", "the city holds nothing"
    assert _text(_row(page, _app("11310203", "", status="無", group="none"))["目前辦理情形"]) .startswith(f"無(審議)/{WORD}(進度)")


# --- the section --------------------------------------------------------------------------------

def test_one_section_for_the_zones_with_a_column_for_each(page):
    detail = page.detail(UNIT, applications=_unit(*THREE))
    (s,) = _sections(detail)
    assert s["title"].startswith("審議中案件 11310202 成功段住宅、11310201 成功段辦公、11310203 臨沂段") and "同時審議中" not in s["text"]
    assert re.search(r"</h3>\s*<p>" + PLAN + "</p>", s["html"])
    for title, label in (("階段辦理過程", "申請計畫日期"), ("執行階段", "原住戶數"), ("獎勵資料", None)):
        heads, rows = _columns(s, title)
        assert heads == ["成功段住宅11310202", "成功段辦公11310201", "臨沂段11310203"], title
        if title == "執行階段":
            assert list(rows.values()) == [["02", "01", "03"]], "0 in every zone is not listed"
        if title == "階段辦理過程":
            assert rows == {label: ["2025-12-30"] * 3}
    assert s["html"].count('<div class="wide">') == 3


def test_an_unread_zone_in_a_card_and_in_every_card(page):
    (s,) = _sections(page.detail(UNIT, applications=_unit(*UNREAD_ZONE)))
    for title in ("階段辦理過程", "執行階段", "獎勵資料"):
        heads, rows = _columns(s, title)
        assert heads == ["北區11502006", "南區11502007"]
        assert next(iter(rows.values()))[0] == "未讀取" and [len(r) for r in rows.values()] == [2] + [1] * (len(rows) - 1), title
    other = _unit(_app("11502006", "-北區", **UNREAD, platform_note="other_case"), _app("11502007", "-南區"))
    (s,) = _sections(page.detail(UNIT, applications=other))
    assert "另一件案件" in next(iter(_columns(s, "執行階段")[1].values()))[0]


def test_a_part_that_the_city_does_not_have_is_not_unread(page):
    a = _app("11502006", "-北區")
    a["detail"] = {**a["detail"], "rewards": {}, "plan": None}
    (s,) = _sections(page.detail(UNIT, applications=_unit(a, _app("11502007", "-南區"))))
    assert next(iter(_columns(s, "獎勵資料")[1].values()))[0] == "尚無資料" and next(iter(_columns(s, "執行階段")[1].values()))[0] == "未讀取"


def test_nobody_asked_about_any_zone(page):
    (s,) = _sections(page.detail(UNIT, applications=_unit(_app("11502006", "-北區", **UNREAD), _app("11502007", "-南區", **UNREAD))))
    assert s["cards"] == [] and "未讀取" in s["text"]


def test_another_plan_is_still_named_beside_the_zones(page):
    apps = [_app("11506011", "-A區"), _app("11506012", "-B區"), _app("11406001", "", track="權利變換", case_name=PLAN.replace("事業計畫", "權利變換計畫"))]
    (s,) = _sections(page.detail(UNIT, applications=_unit(*apps)))
    assert "同時審議中：11406001" in s["text"] and s["title"].startswith("審議中案件 11506011 A區、11506012 B區")


def test_the_line_below_the_sections_does_not_count_a_zone(page):
    detail = page.detail(SPLIT, projects=_drawn_zones())
    first = _sections(detail)[0]
    assert first["title"].startswith(f"審議中案件 {OPEN} A區、11510012 B區")
    assert "其他已結束或未列核定表的申請 1 件" in _text(detail.split("</section>")[-1])


def test_the_zones_of_a_closed_plan(page):
    gone = dict(status="事業計畫階段─實施者自行撤回", group="withdrawn", detail=None, header={"state": "phrase", "text": "事業計畫階段─實施者自行撤回"})
    (s,) = _sections(page.detail(UNIT, applications=_unit(_app("10503042", "-A區", **gone), _app("10503043", "-B區", **gone))))
    assert s["title"].startswith("最新的申請 10503042 A區、10503043 B區") and "目前辦理情形：事業計畫階段─實施者自行撤回" in s["text"]


def _area_project(areas) -> dict:
    doc = _two_cases()
    p = _project(doc, FROM_FILE)
    p["implementation_by_area"] = areas
    p["links"]["case_milestones"]["10801011"] = {"建照核發日期": "2021/02/03"}
    _current(p)["rewards_by_case"]["10801011"] = {"F": "55", "case_id": "10801011"}
    return doc


def test_the_columns_of_a_split_unit_are_the_same_in_every_card(page):
    """逸仙151, 玉成166, 懷生931, 萬隆463: the newest case of an area stands on an older row."""
    doc = _area_project([{"area": "A區", "approved": "2020-01-02", "case_id": "10801011", "Old_Doors": "6"}, {"area": "B區", "approved": "2024-12-04", "case_id": "11112065", "Old_Doors": "5"}])
    s = next(s for s in _sections(page.detail(FROM_FILE, projects=doc)) if s["cls"] == "approved")
    for title in ("階段辦理過程", "執行階段", "獎勵資料"):
        assert _columns(s, title)[0] == ["A區10801011核定 2020-01-02", "B區11112065核定 2024-12-04"], title
    assert _columns(s, "階段辦理過程")[1]["建照核發日期"][0] == "2021-02-03" and list(_columns(s, "獎勵資料")[1].values()) == [["55", "44"]]
    assert "A區（10801011）不是現況案件" in s["text"] and "B區（11112065）" not in s["text"]


def test_a_split_unit_whose_current_cases_have_no_figures_of_an_area(page):
    """玉成166: both cases of 2026 state the figures of the whole unit, so both columns are cases of 2021."""
    doc = _area_project([{"area": "A區", "approved": "2020-01-02", "case_id": "10801011", "Old_Doors": "6"}, {"area": "B區", "approved": "2020-01-02", "case_id": "10801012", "Old_Doors": "5"}])
    s = next(s for s in _sections(page.detail(FROM_FILE, projects=doc)) if s["cls"] == "approved")
    # the user, 2026-12-30: the dates are those of the current cases, and only the figures come from the older ones
    day = _current(_project(doc, FROM_FILE))["date"]
    heads, rows = _columns(s, "階段辦理過程")
    assert heads == [f"11112065核定 {day}", f"11112063核定 {day}"] and rows["申請計畫日期"] == ["2023-03-04", "2023-02-18"]
    for title in ("執行階段", "獎勵資料"):
        assert _columns(s, title)[0] == ["A區10801011核定 2020-01-02", "B區10801012核定 2020-01-02"], title
    assert "只列現況案件的資料" not in s["text"]
    assert "現況案件沒有分區的數據。階段辦理過程是現況案件的日期；其他各欄是該區最近一次有分區數據的核定，見欄首的日期" in s["text"]


def test_one_current_case_for_the_whole_unit_has_a_plain_card_of_dates(page):
    doc = _area_project([{"area": "A區", "approved": "2020-01-02", "case_id": "10801011", "Old_Doors": "6"}, {"area": "B區", "approved": "2020-01-02", "case_id": "10801012", "Old_Doors": "5"}])
    _current(_project(doc, FROM_FILE))["links"]["taipei"] = ["11112063"]
    s = next(s for s in _sections(page.detail(FROM_FILE, projects=doc)) if s["cls"] == "approved")
    assert s["html"].count('<div class="wide">') == 2 and s["cards"][0]["title"] == "階段辦理過程" and "2023-02-18" in s["cards"][0]["text"]


def test_the_zones_stand_in_one_order_everywhere(page):
    """玉成166: the row of 2026 had the chips B區, A區 and the row of 2021 A區, B區, because the payload has them so."""
    doc = _two_cases()
    p = _project(doc, FROM_FILE)
    now, whole = _current(p), p["links"]["candidate_names"]["11112063"]
    p["links"]["candidate_names"].update({"11112063": whole + "-B區", "11112065": whole + "-A區"})
    assert now["links"]["taipei"] == ["11112063", "11112065"] == list(now["implementation_by_case"]), "the payload has B區 first"
    now["implementation_by_case"]["11112063"]["Base_Area"], now["implementation_by_case"]["11112065"]["Base_Area"] = "222", "111"
    detail = page.detail(FROM_FILE, projects=doc)
    circle = next(c for c in _circles(detail) if "11112065" in c["body"])
    assert _badges(circle) == ["[A區]", "[B區]"] and re.findall(r"case_id=(\d+)", circle["body"]) == ["11112065", "11112063"]
    (box,) = [b for b in re.findall(r'class="impl-callout".*?</foreignObject>', detail, re.S) if "222" in b]
    assert box.index("[A區]") < box.index("[B區]") and box.index("111") < box.index("222")
    heads, _ = _columns(next(s for s in _sections(detail) if s["cls"] == "approved"), "執行階段")
    assert [h[:2] for h in heads] == ["A區", "B區"]
    del doc["applications_observed_at"]
    before = next(c for c in _circles(page.detail(FROM_FILE, projects=doc, applications=None)) if "11112065" in c["body"])
    assert _badges(before) == ["[B區]", "[A區]"], "the page without application data does not change"


def test_two_dates_of_one_field_stand_in_two_columns(page):
    s = next(s for s in _sections(page.detail(FROM_FILE, projects=_two_cases())) if s["cls"] == "approved")
    heads, rows = _columns(s, "階段辦理過程")
    assert [h[:8] for h in heads] == ["11112065", "11112063"] and rows["申請計畫日期"] == ["2023-03-04", "2023-02-18"], "without a zone the newer case is first"
    doc = _two_cases()
    del _current(_project(doc, FROM_FILE))["rewards_by_case"]["11112065"]
    s = next(s for s in _sections(page.detail(FROM_FILE, projects=doc)) if s["cls"] == "approved")
    assert next(iter(_columns(s, "獎勵資料")[1].values()))[0] == "本站沒有資料"


# --- the list and the notices (the user, 2026-12-30: a plan counts once) ---------------------------

def _list_row(page, *apps) -> str:
    return next(r["text"] for r in page.rows(applications=_unit(*apps)) if r["text"].startswith(UNIT))


def test_the_list_counts_a_plan_once(page):
    row = _list_row(page, *THREE)
    assert "申請 1 件" in row and "審議中" in row and not re.search(r"審議中 \d", row)
    row = _list_row(page, *THREE, _app("11406001", "", track="權利變換", case_name=PLAN.replace("事業計畫", "權利變換計畫")))
    assert "申請 2 件" in row and "審議中 2" in row, "another plan is another one"
    row = _list_row(page, _app("11506011", "-A區"), _app("11506012", "-A區"))
    assert "申請 2 件" in row and "審議中 2" in row, "one zone twice is two applications"
    detail = _text(page.detail(UNIT, applications=_unit(*THREE)))
    assert "更新審議辦理情形 3 個案件編號" in detail and "件申請" not in detail.split("核定表編號")[0], "the head counts what the city prints"


def test_the_list_counts_the_plans_beside_an_approval(page):
    row = next(r["text"] for r in page.rows(projects=_drawn_zones()) if r["text"].startswith(SPLIT))
    assert "另有申請 2 件" in row and not re.search(r"審議中 \d", row), "the two zones and one closed outline"


NEAR = {"date": "2026-12-15", "cases": ["11505036"]}
STATED = {"核定日期": "2026-12-16"}


def _notices(detail: str) -> list[str]:
    return [_text(x) for x in re.findall(r'<p class="flag(?: flag-app)?">(.*?)</p>', detail, re.S)]


def _late_zones(**second) -> dict:
    """Three zones that the gazette approved already, beside the approval of SPLIT: two have the date at the platform."""
    doc = _drawn_zones(second)
    ls = _project(doc, SPLIT)["links"]
    for a in ls["applications"]:
        if a["case_id"] in (OPEN, "11510012"):
            a.update({"platform_approval": STATED, "gazette_near": NEAR, **(second if a["case_id"] == "11510012" else {})})
    b = next(a for a in ls["applications"] if a["case_id"] == "11510012")
    whole = b["case_name"].replace("-B區", "")
    ls["applications"].append({**{k: v for k, v in b.items() if k not in ("platform_approval", "gazette_near")}, "id": "a-third", "case_id": "11510013", "case_name": whole + "-C區"})
    return doc


def test_one_notice_for_the_plan_names_its_numbers(page):
    (note,) = [n for n in _notices(page.detail(SPLIT, projects=_late_zones())) if "更新案件進度查詢已有" in n]
    assert note.startswith(f"⚠ {OPEN} A區、11510012 B區：更新案件進度查詢已有 核定日期 2026-12-16") and note.count("未自動合併") == 1
    assert note.endswith("11510013 C區：更新案件進度查詢沒有核定日期。"), "a zone without the date is named and not counted as equal"


def test_one_notice_with_two_dates_says_which_zone(page):
    (note,) = [n for n in _notices(page.detail(SPLIT, projects=_late_zones(platform_approval={"核定日期": "2026-12-18"}))) if "更新案件進度查詢已有" in n]
    assert f"{OPEN} A區：更新案件進度查詢已有 核定日期 2026-12-16" in note and "11510012 B區：更新案件進度查詢已有 核定日期 2026-12-18" in note


def test_the_notice_above_the_table_is_one_too(page):
    """An open plan that is older than the approval has no section, so its notice stands above the table."""
    doc = _payload()
    ls = _project(doc, SPLIT)["links"]
    a = next(a for a in ls["applications"] if a["case_id"] == OPEN)
    old = {**{k: v for k, v in a.items() if k not in ("printed_as", "conflict", "platform_name")}, "applied": "", "platform_approval": STATED, "gazette_near": NEAR}
    ls["applications"] += [{**old, "id": f"a-{c}", "case_id": c, "case_name": a["case_name"] + z} for c, z in (("10109011", "-A區"), ("10109012", "-B區"))]
    notes = re.findall(r'<p class="flag flag-app">(.*?)</p>', page.detail(SPLIT, projects=doc), re.S)
    (note,) = [_text(n) for n in notes if "更新案件進度查詢已有" in n]
    assert note.startswith("⚠ 10109011 A區、10109012 B區：更新案件進度查詢已有 核定日期 2026-12-16")


def test_an_open_plan_beside_the_section_keeps_its_notice(page):
    """The section speaks about the newest plan only, so the notice of another open plan must stand above the table."""
    other = _app("11303001", "", case_name=PLAN.replace("事業計畫", "權利變換計畫"), track="權利變換", platform_approval=STATED)
    detail = page.detail(UNIT, applications=_unit(*THREE, other))
    assert "同時審議中" in detail
    (note,) = [n for n in _notices(detail) if "更新案件進度查詢已有" in n]
    assert note.startswith("⚠ 11303001：更新案件進度查詢已有 核定日期 2026-12-16")


def test_a_date_at_the_platform_alone_does_not_claim_the_gazette(page):
    row = next(r["text"] for r in page.rows(applications=_unit(*[{**a, "platform_approval": STATED} for a in THREE])) if r["text"].startswith(UNIT))
    assert "仍列審議中" not in row and "審議中" in row


def test_a_plan_that_the_gazette_holds_already_has_one_mark(page):
    """中正區成功段三小段3 had 審議中 and 仍列審議中 for one plan, because the platform has no date for one of its zones."""
    row = next(r["html"] for r in page.rows(projects=_late_zones()) if r["text"].startswith(SPLIT))
    assert ">仍列審議中</span>" in row and "mark review" not in row


def test_a_number_that_stands_twice_is_one_notice_for_the_plan(page):
    """寶清353-2: each of its two numbers is printed for another case too."""
    notes = _notices(page.detail(UNIT, applications=_unit(_app("11509014", "-A區", conflict=["甲案"]), _app("11509015", "-B區", conflict=["乙案"]))))
    assert len(notes) == 1 and "11509014 A區" in notes[0] and "11509015 B區" in notes[0] and "「甲案」" in notes[0] and "「乙案」" in notes[0]


# --- the marks ----------------------------------------------------------------------------------

LONG = "擬訂臺北市士林區百齡段三小段212-1地號等8筆(原7筆)土地都市更新事業計畫案"


def _approval(page, node=None, app=None, platform=None, dates=None) -> tuple[dict[str, str], dict]:
    """(the row, the section) of the approval of FROM_FILE with these statements of the three pages."""
    doc = _payload()
    p = _project(doc, FROM_FILE)
    now, cid = _current(p), "11112063"
    now.update({"case_name": LONG, **(node or {})})
    p["links"]["candidate_names"][cid] = platform or LONG
    p["links"]["case_milestones"][cid] = {"核定日期": now["date"].replace("-", "/"), **(dates or {})}
    own = _own()
    a = next(a for a in [*p["links"]["applications"], *own["applications"]] if a["case_id"] == cid)
    a.update({"case_name": LONG, "applicant": now["implementer"], **(app or {})})
    detail = page.detail(FROM_FILE, projects=doc, applications=own)
    return _cells(detail)[cid], next(s for s in _sections(detail) if s["cls"] == "approved")


def test_three_pages_that_agree_have_no_mark(page):
    row, s = _approval(page)
    assert not any("⚠" in row[c] for c in ("案名", "實施者", "核定日期")) and "不同" not in s["text"]


def test_another_applicant_beside_an_approval(page):
    row, s = _approval(page, {"implementer": "國防部政治作戰局"}, {"applicant": "國防部政治作戰局、冠德建設股份有限公司"})
    assert _text(row["實施者"]) == "國防部政治作戰局⚠ 國防部政治作戰局、冠德建設股份有限公司(審議)"
    assert "實施者：國防部政治作戰局" in s["text"] and "實施者不同：國防部政治作戰局、冠德建設股份有限公司(審議)" in s["text"]


def test_a_value_that_lacks_a_part_names_the_part(page):
    """13 names of the city lack one word, as 都市, and nothing in them could be bold."""
    row, s = _approval(page, {"implementer": "國防部政治作戰局、冠德建設股份有限公司"}, {"applicant": "國防部政治作戰局"})
    assert _text(row["實施者"]) == "國防部政治作戰局、冠德建設股份有限公司⚠ 國防部政治作戰局(審議)，少「、冠德建設股份有限公司」"
    row, _ = _approval(page, platform=LONG.replace("都市更新", "更新"))
    assert _text(row["案名"]).endswith("(進度)，少「都市」")


def test_another_name_beside_an_approval(page):
    other = LONG.replace("事業計畫案", "權利變換計畫案")
    row, s = _approval(page, app={"case_name": other}, platform=other)
    assert _text(row["案名"]) == f"{LONG}⚠ {other}(審議)(進度)" and "<b>權利變換</b>" in row["案名"], "the part that differs is bold"
    assert f"案名不同：{other}(審議)(進度)" in s["text"]
    row, _ = _approval(page, platform=other)
    assert _text(row["案名"]) == f"{LONG}⚠ {other}(進度)", "a page that agrees is not named"


@pytest.mark.parametrize("said", [LONG.replace("地號等", "地號"), LONG[:-1], LONG.replace("(", "（").replace(")", " ）"), LONG.replace("臺", "台"), LONG + "。", LONG + "-A區", LONG + "(甲區段)(A1基地)"])
def test_what_is_no_difference(page, said):
    row, s = _approval(page, app={"case_name": said}, platform=said)
    assert "⚠" not in row["案名"] and "案名不同" not in s["text"]


@pytest.mark.parametrize("ours, theirs", [(LONG, LONG.replace("212-1", "2121")), (LONG, LONG.replace("擬訂", "擬定")), (LONG, LONG.replace("8筆", "9筆")), (LONG + "-A區", LONG + "-B區"), (LONG, LONG + "(含釐正圖冊)")])
def test_what_is_a_difference(page, ours, theirs):
    row, _ = _approval(page, {"case_name": ours}, {"case_name": theirs}, theirs)
    assert "⚠" in row["案名"]


def test_and_or_in_a_name_is_no_difference(page):
    two = LONG.replace("事業計畫案", "事業計畫及權利變換計畫案")
    row, _ = _approval(page, {"case_name": two}, {"case_name": two.replace("及", "與")}, two.replace("及", "與"))
    assert "⚠" not in row["案名"]


def test_the_approval_date_of_the_platform(page):
    row, s = _approval(page, dates={"核定日期": "2024/12/05"})
    assert _text(row["核定日期"]) == "2024-12-04⚠ 2024-12-05(進度)" and "核定日期不同：2024-12-05(進度)" in s["text"]
    row, _ = _approval(page, {"track": "事業計畫、權利變換"}, dates={"核定日期": "2020/01/01", "權變核定日期": "2024/12/04"})
    assert "⚠" not in row["核定日期"], "one of the two dates of this kind is the date of the row"
    row, _ = _approval(page, {"track": "權利變換"}, dates={"核定日期": "2020/01/01"})
    assert "⚠" not in row["核定日期"], "the date of another kind of plan says nothing about this row"


def test_the_base_of_an_application_is_the_platform(page):
    a = _app("11408007", "", platform_name=PLAN.replace("2筆", "3筆"), platform_applicant="乙建設股份有限公司", platform_place="另一街廓")
    detail = page.detail(UNIT, applications=_unit(a))
    (row,), (s,) = _cells(detail).values(), _sections(detail)
    assert _text(row["案名"]) == f"{a['platform_name']}⚠ {PLAN}(審議)" and _text(row["實施者"]) == "乙建設股份有限公司⚠ 甲建設股份有限公司(審議)"
    assert "實施者：乙建設股份有限公司　·　位置：另一街廓".replace("　", " ") in s["text"]
    assert all(x in s["text"] for x in (f"案名不同：{PLAN}(審議)", "實施者不同：甲建設股份有限公司(審議)", "位置不同：某街廓(審議)"))
    (row,) = _cells(page.detail(UNIT, applications=_unit(_app("11408007", "", applicant="", platform_applicant="乙建設股份有限公司")))).values()
    assert _text(row["實施者"]) == "乙建設股份有限公司", "a page that states nothing has no mark"
    (row,) = _cells(page.detail(UNIT, applications=_unit(_app("11408007", "", platform_name=PLAN.replace("地號等", "地號"))))).values()
    assert "⚠" not in row["案名"]


def test_a_name_that_the_payload_does_not_hold_is_not_called_the_one_of_the_platform(page):
    doc, own = _payload(), _own()
    p = _project(doc, FROM_FILE)
    del p["links"]["candidate_names"]["11112063"]
    a = next(a for a in [*p["links"]["applications"], *own["applications"]] if a["case_id"] == "11112063")
    a["case_name"] = LONG.replace("8筆", "9筆")
    cell = _text(_cells(page.detail(FROM_FILE, projects=doc, applications=own))["11112063"]["案名"])
    assert "(審議)" in cell and "(進度)" not in cell


def test_no_value_of_the_city_is_markup(page):
    evil = "<img src=x onerror=1>"
    zones = [_app("11506011", f"-A區", applicant=evil, place=evil, platform_applicant=evil + "1", platform_place=evil + "2", platform_name=evil, header={"state": "phrase", "text": evil}),
             _app("11506012", f"-B區", applicant=evil + "3", status=evil, applied=evil)]
    for a in zones:
        a["detail"] = {"at": evil, "dates": {evil: evil}, "plan": {evil: evil, "Old_Doors": evil}, "rewards": {"F": evil}}
    odd = [_app("11506013", f"-{evil}", status=evil), _app("11506014", f"-{evil}2", status=evil + "4")]
    for apps in (zones, odd):
        assert "<img" not in page.detail(UNIT, applications=_unit(*apps))
    row, s = _approval(page, {"implementer": evil, "case_name": evil}, {"applicant": evil + "1", "case_name": evil + "2"}, evil + "3", {"核定日期": evil})
    assert "<img" not in "".join(row.values()) + s["html"]


# --- one rule in two languages ----------------------------------------------------------------------

NAMES = [PLAN, PLAN + "-A區", PLAN + "(甲區段)(A1基地)", PLAN + "-東區(原9地號等9筆土地)", PLAN + "(含釐正圖冊)-B區", PLAN + "（含釐正圖冊）(B區段)", PLAN + "-C區、D區", PLAN + "-B區(B9-9)", PLAN + "(甲區段)A9基地",
         PLAN + "-成功段辦公", PLAN + "(原468地號等58筆)", PLAN + "(含釐正圖冊)", "公館地區都市更新", "臺北市某案(含釐正圖冊)案-A區", ""]


def test_an_open_word_of_the_platform_is_the_same_in_both_languages():
    """The lane asks about a case that only the platform calls open, and the page opens its section. Both must read one word alike (step 26)."""
    from urtpe import platform_answers
    words = ["", "無", "其他", WORD, OTHER_WORD, "事業計畫階段─業經本府核定", "事業概要階段─業經本府核准", "事業計畫階段─實施者自行撤回", "事業計畫階段─業經本府駁回", "執行階段_更新案施工中", "施工中", "已完工", "完成成果備查",
             "已核定", "已核准", "已失效", "事業計畫階段─業經本府撤銷核准", "更新審議階段─原核准已廢止", "審查中", "事業計畫及權利變換計畫階段─申請報府核定中"]
    code = (VIEWER / "applications.js").read_text(encoding="utf-8").replace("\r\n", "\n")
    parts = [re.search(p, code)[0] for p in (r"const platformText = [\s\S]*?;\n", r"const platformWord = .*\n", r"const PLATFORM_SHUT = .*\n", r"const stillOpenThere = .*\n")]
    prog = "\n".join([*parts, f"console.log(JSON.stringify({json.dumps(words)}.map(text => stillOpenThere({{ header: {{ state: 'phrase', text }} }}))));"])
    theirs = json.loads(subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60, check=True).stdout)
    assert theirs == [platform_answers.is_open(w) for w in words]


def test_a_name_without_its_zone_reads_the_same_in_both_languages():
    code = (VIEWER / "app.js").read_text(encoding="utf-8")
    parts = [re.search(p, code)[0] for p in (r"function nodeAreaLabel[\s\S]*?\n\}\n", r"function caseTail[\s\S]*?\n\}\n", r"function caseSites[\s\S]*?\n\}\n", r"function casePartKey[\s\S]*?\n\}\n")]
    own = re.search(r"const partLabel[\s\S]*?function withoutPart[\s\S]*?\n\}\n", (VIEWER / "applications.js").read_text(encoding="utf-8"))[0]
    prog = "\n".join([*parts, own, f"console.log(JSON.stringify({json.dumps(NAMES)}.map(withoutPart)));"])
    theirs = json.loads(subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60, check=True).stdout)
    assert theirs == [links.name_without_area(n) for n in NAMES]
    assert theirs[1] == theirs[2] == theirs[9] == PLAN and theirs[4] == PLAN + "(含釐正圖冊)" and theirs[3] == PLAN + "(原9地號等9筆土地)" and theirs[10] == NAMES[10]
