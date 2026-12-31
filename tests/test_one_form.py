# -*- coding: utf-8 -*-
"""One form for every row of the page (openspec one-form-for-every-row, board steps 29 and 27).

A section below the table speaks of one case, and each figure in it belongs to that case. Before, the cards below an approval
took dates, figures and rewards from a case that nobody had approved. The data is the frozen one of
`test_viewer_applications.py`; a state that it does not hold is made in the test."""
from __future__ import annotations

import html
import json
import re
import shutil

import pytest

from tests.test_viewer_applications import (APPROVED, CLOSED, FROM_FILE, LATE, NO_DATE, OTHER_CASE, PLATFORM, SHOW_ALL, SPLIT, UNIT, VIEWER, W519, W623, WITHDRAWN,
                                            Page, _circles, _own, _payload, _table, _text)

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not available")

ABSTRACT = "信義區-雅祥段一小段-227-4地號等10筆"          # its approval is a 事業概要
NOW, OLDER, OPEN = "10209292", "10209291", "11510011"      # the cases of SPLIT: current, older approval, under review
OLD_NAMES = re.compile("更新處列表|審議平台|公報|申請中|平台記載|列表記載|與列表")


@pytest.fixture
def page(tmp_path) -> Page:
    return Page(tmp_path)


def _sections(detail: str) -> list[dict]:
    out = []
    for cls, body in re.findall(r'<section class="case-section ([^"]*)">(.*?)</section>', detail, re.S):
        cards = []
        for card in re.findall(r'<details class="milestone-card" open>(.*?)</details>', body, re.S):
            rows = re.findall(r'<dt class="milestone-label">(.*?)</dt>\s*<dd class="milestone-date">(.*?)</dd>', card, re.S)
            of = re.search(r'<p class="card-of">(.*?)</p>', card, re.S)
            cards.append({"title": _text(re.search(r'<span class="milestone-title">(.*?)</span>', card, re.S)[1]), "of": _text(of[1]) if of else "",
                          "rows": {_text(k): _text(v) for k, v in rows}, "text": _text(card)})
        out.append({"cls": cls, "title": _text(re.search(r"<h3>(.*?)</h3>", body, re.S)[1]), "cards": cards, "html": body, "text": _text(body)})
    return out


def _project(doc: dict, title: str) -> dict:
    return next(p for p in doc["projects"] if p["project_id"] == title)


def _current(p: dict) -> dict:
    return next(n for n in p["nodes"] if n["is_current"])


def _split(cid: str = OPEN, **fields) -> dict:
    """The payload in which the open application of SPLIT has another number, and these fields."""
    doc = _payload()
    a = next(a for a in _project(doc, SPLIT)["links"]["applications"] if a["case_id"] == OPEN)
    a.update(case_id=cid, printed_as=None, conflict=None, **fields)
    return doc


def _titles_of(sections) -> list[str]:
    return [re.match(r"\S+", s["title"])[0] for s in sections]


# --- one form for every row ---------------------------------------------------------------------

def test_approvals_only_have_one_section_for_the_current_one(page):
    detail = page.detail(W623)
    (s,) = _sections(detail)
    assert s["cls"] == "approved" and s["title"].startswith("核定案件 10303243") and "核定 2023-06-15，見核定表" in s["title"]
    dates = _project(_payload(), W623)["links"]["case_milestones"]
    assert s["cards"][0]["title"] == "階段辦理過程" and list(s["cards"][0]["rows"]) == list(dates["10303243"])
    assert detail.index('<table class="recs"') < detail.index("case-section")
    assert "只列在上方的圖與表格" not in detail
    assert {"10303241", "10303242", "10303243"} <= {r["案件編號"][:8] for r in _table(detail)}, "the older approvals stay in the table"


def test_an_open_application_stands_before_the_approval_with_the_same_cards(page):
    doc = _payload()
    _current(_project(doc, SPLIT))["rewards_by_case"] = {NOW: {"F": "10", "case_id": NOW}}
    first, second = _sections(page.detail(SPLIT, projects=doc))
    assert first["title"].startswith(f"審議中案件 {OPEN}") and first["cls"] == "app"
    assert second["title"].startswith(f"核定案件 {NOW}") and second["cls"] == "approved"
    order = ["階段辦理過程", "推動歷程（國土署）", "執行階段", "獎勵資料"]
    for s in (first, second):
        titles = [c["title"] for c in s["cards"]]
        assert titles == [t for t in order if t in titles] and "階段辦理過程" in titles
    assert [c["title"] for c in second["cards"]] == order
    assert "推動歷程（國土署）" not in [c["title"] for c in first["cards"]], "the national page names no application"
    assert "核定時可能改變" in first["text"]


def test_the_old_cards_and_the_old_block_are_gone(page):
    for title in (SPLIT, W519, UNIT):
        detail = page.detail(title)
        outside = re.sub(r'<section class="case-section.*?</section>', "", detail, flags=re.S)
        assert "milestone-card" not in outside and "lead-app" not in detail, title


def test_a_section_says_who_and_where(page):
    (s,) = _sections(page.detail(UNIT))
    a = next(a for a in _own()["applications"] if a["case_id"] == "11408007")
    assert f"實施者：{a['applicant']}" in s["text"] and f"位置：{a['place']}" in s["text"]
    assert f"實施者：{_current(_project(_payload(), W519))['implementer']}" in _sections(page.detail(W519))[0]["text"]


def test_a_closed_unit_has_the_word_of_the_list_and_no_card(page):
    a = next(a for a in _own()["applications"] if a["case_id"] == "09901293")
    (s,) = _sections(page.detail(WITHDRAWN))
    assert s["title"].startswith("最新的申請 09901293") and "撤回" in s["title"] and s["cards"] == []
    assert f"目前辦理情形：{a['status']}(審議)" in s["text"]
    assert "只在「更新案件進度查詢」讀取審議中的案件" in s["text"], "the reader must know why there is no card"


def test_what_no_section_shows_is_said_once(page):
    detail = page.detail(SPLIT)
    assert _text(detail).count("只列在上方的圖與表格") == 1
    assert "其他已結束或未列核定表的申請 1 件" in _text(detail)
    assert "09909271" in {r["案件編號"][:8] for r in _table(detail)} and not any("09909271" in s["text"] for s in _sections(detail))


def test_every_row_has_a_section_and_each_card_belongs_to_it(page):
    seen = page(SHOW_ALL + "return page.items().map(i => { i.onclick({}); return page.byId.detail.innerHTML; });")
    current = {p["project_id"]: _current(p)["links"]["taipei"] for p in _payload()["projects"]}
    assert len(seen) == 19
    for detail in seen:
        sections = _sections(detail)
        assert sections, _text(detail)[:80]
        title = re.match(r"\S+?筆|\S+", _text(re.search(r"<h2>(.*?)</h2>", detail, re.S)[1]))[0]
        for s in sections:
            if s["cls"] == "approved":
                assert set(re.findall(r"case_id=(\d+)", s["html"])) == set(current[title]), title


# --- the section of an approval ------------------------------------------------------------------

def test_no_figure_of_another_case_stands_below_an_approval(page):
    """The project object holds what the payload found over all cases. 福和472-1 showed all rewards of a case under review."""
    doc = _payload()
    p = _project(doc, SPLIT)
    p["rewards"] = {"F": "987654", "case_id": OPEN}
    p["implementation"] = {"Old_Doors": "876543", "case_id": OPEN}
    _current(p).pop("implementation", None)
    approved = _sections(page.detail(SPLIT, projects=doc))[1]
    assert not re.search("987,?654|876,?543", approved["text"])
    assert "本站沒有這個案件的執行階段與獎勵資料" in approved["text"]
    _current(p)["rewards_by_case"] = {NOW: {"F": "4321", "F0": "0", "F3": "", "case_id": NOW}}
    approved = _sections(page.detail(SPLIT, projects=doc))[1]
    (card,) = [c for c in approved["cards"] if c["title"] == "獎勵資料"]
    assert list(card["rows"].values()) == ["4321"], "a value of 0 is not listed, and the number of the case stands in the title"
    assert "數值為 0 的欄位不列出" in approved["text"]


def test_a_date_of_an_older_approval_stays_in_the_graph_only(page):
    links = _project(_payload(), SPLIT)["links"]
    assert links["milestones_source"]["開工日期"] == OLDER
    detail = page.detail(SPLIT)
    dates = _sections(detail)[1]["cards"][0]["rows"]
    assert set(dates) == set(links["case_milestones"][NOW]) and "開工日期" not in dates
    assert "開工日期：" in _text(detail[:detail.index('<table class="recs"')])


def test_the_date_that_a_permit_gave_is_a_date_of_the_case(page):
    """43 projects: the permit file knows the 使照 date, and only the merged list holds it, under the number of the case."""
    for source, there in ((NOW, True), (OLDER, False)):
        doc = _payload()
        links = _project(doc, SPLIT)["links"]
        links["milestones_taipei"]["使照核發日期"], links["milestones_source"]["使照核發日期"] = "2025/11/12", source
        assert ("使照核發日期" in _sections(page.detail(SPLIT, projects=doc))[1]["cards"][0]["rows"]) is there


def _two_cases() -> dict:
    """The current row of FROM_FILE stands for two cases, as 18 rows of the gazette do."""
    doc = _payload()
    p = _project(doc, FROM_FILE)
    now, (cid,) = _current(p), _current(p)["links"]["taipei"]
    now["links"]["taipei"] = [cid, "11112065"]
    dates = p["links"]["case_milestones"][cid]
    p["links"]["case_milestones"]["11112065"] = {**dates, "申請計畫日期": "2023/03/04"}
    now["implementation"] = {"Old_Doors": "11", "case_id": cid}
    now["implementation_by_case"] = {cid: {"Old_Doors": "11", "case_id": cid}, "11112065": {"Old_Doors": "22", "case_id": "11112065"}}
    now["rewards_by_case"] = {cid: {"F": "33", "case_id": cid}, "11112065": {"F": "44", "case_id": "11112065"}}
    return doc


def test_one_row_of_the_gazette_for_two_cases(page):
    s = next(s for s in _sections(page.detail(FROM_FILE, projects=_two_cases())) if s["cls"] == "approved")
    assert s["title"].startswith("核定案件 11112065、11112063")
    assert [c["title"] for c in s["cards"] if "國土署" not in c["title"]] == ["階段辦理過程", "執行階段", "獎勵資料"], "one card with a column for each case"
    assert s["html"].count('<th scope="col">') == 6 and s["html"].count("核定 2024-12-04") == 7, "each column has its number and the date of the approval"
    dates = re.search(r'<th scope="row">申請計畫日期</th>(.*?)</tr>', s["html"], re.S)[1]
    assert "2023-03-04" in dates and dates.count("<td>") == 2, "two values are two facts"


def test_a_card_does_not_repeat_the_number_of_the_title(page):
    for title in (SPLIT, W519, UNIT, CLOSED):
        sections = _sections(page.detail(title))
        assert sections and not any(c["of"].startswith("案件") or "資料來源案件" in c["text"] for s in sections for c in s["cards"]), title


def test_a_split_unit_keeps_its_table(page):
    doc = _two_cases()
    _project(doc, FROM_FILE)["implementation_by_area"] = [
        {"area": "A區", "approved": "2024-12-04", "case_id": "11112065", "Old_Doors": "5", "Road_Cost": "0.0", "Welfare_Area": "0"},
        {"area": "B區", "approved": "2020-01-02", "case_id": "10801011", "Old_Doors": "6", "Road_Cost": "0", "Welfare_Area": "77"}]
    s = next(s for s in _sections(page.detail(FROM_FILE, projects=doc)) if s["cls"] == "approved")
    (card,) = [c for c in s["cards"] if c["title"] == "執行階段"]
    assert all(w in card["text"] for w in ("A區", "B區", "11112065", "10801011", "2020-01-02")), "each column names its case and its approval"
    table = next(t for t in re.findall(r"<details.*?</details>", s["html"], re.S) if '<span class="milestone-title">執行階段</span>' in t)
    assert len(re.findall(r'<th scope="row">', table)) == 2 and "77" in card["text"], "a field with 0 in every area is not listed, and one with a value in one area is"
    # In one of three columns the table had no room for its areas: a reader at 1280 pixels saw no value at all.
    assert re.search(r'<div class="wide">\s*<details class="milestone-card" open>(?:(?!</details>).)*area-table', s["html"], re.S)
    assert re.search(r"\.lead-cards > \.wide \{[^}]*grid-column: 1 / -1", (VIEWER / "app.css").read_text(encoding="utf-8"))


def test_a_current_case_without_dates_or_without_a_number_says_so(page):
    doc = _payload()
    p = _project(doc, W623)
    p["links"]["case_milestones"].pop("10303243")
    p["links"]["milestones_source"] = {}
    _current(p).pop("implementation", None)
    (s,) = _sections(page.detail(W623, projects=doc))
    assert "本站沒有這個案件的階段辦理過程、執行階段與獎勵資料" in s["text"]
    _current(p)["links"]["taipei"] = []
    assert "案件編號未記錄" in next(s for s in _sections(page.detail(W623, projects=doc)) if s["cls"] == "approved")["title"]


# --- which applications have a section -------------------------------------------------------------

@pytest.mark.parametrize("cid, applied, newer", [
    ("10209293", "2013-12-04", True),      # the same seven digits: 10705046 was filed three weeks after 10705045
    ("10209290", "", True),                # the last digit is not a safe order
    ("10208011", "2013-01-01", False),
    ("10208011", "", False),               # without a date the number decides
    ("10208011", "2024-06-01", True),      # a later date than the approval of 2024-05-03
    ("10208011", "2024-05-03", False),
    ("20120612", "", False),               # a number of another form is no order
    ("20120612", "2024-06-01", True)])
def test_newer_is_the_number_or_the_date(page, cid, applied, newer):
    detail = page.detail(SPLIT, projects=_split(cid, applied=applied))
    assert _titles_of(_sections(detail)) == (["審議中案件", "核定案件"] if newer else ["核定案件"])
    assert cid in {r["案件編號"][:8] for r in _table(detail)}, "the table keeps every application"
    rest = _text(detail.split("</section>")[-1])
    assert (f"仍列審議中（{cid}）" in rest) is not newer


def test_two_unknown_numbers_do_not_make_a_case_newer(page):
    """No approval has a case and the number has another form: 0 is not "the same or higher" than 0."""
    doc = _split("20120612", applied="")
    for n in _project(doc, SPLIT)["nodes"]:
        n["links"]["taipei"] = []
    assert _titles_of(_sections(page.detail(SPLIT, projects=doc))) == ["核定案件"]


def test_the_second_page_alone_can_have_a_case_open(page):
    word = {"state": "phrase", "text": "事業計畫階段─業已提出申請審查"}
    out = lambda **f: page.detail(SPLIT, projects=_split(applied="2026-08-31", **f))
    first, _ = _sections(out(group="none", status="其他", header=word))                 # 11506010 of 延吉85
    assert "審議中，見更新案件進度查詢" in first["title"]
    assert "目前辦理情形：其他(審議)/事業計畫階段─業已提出申請審查(進度)" in first["text"] and "與更新審議辦理情形不同" in first["text"]
    assert len(_sections(out(group="approved", status="事業計畫階段─業經本府核定", header=word))) == 1, "the first page calls it approved"
    assert len(_sections(out(group="withdrawn", status="事業計畫階段─實施者自行撤回", header={"state": "phrase", "text": "事業計畫階段─實施者自行撤回"}))) == 1
    assert len(_sections(out(group="none", status="其他", header={"state": "phrase", "text": "無"}))) == 1, "無 is no state of review"


def test_more_than_one_newer_case_names_the_others(page):
    doc = _payload()
    apps = _project(doc, SPLIT)["links"]["applications"]
    a = next(a for a in apps if a["case_id"] == OPEN)
    apps.append({**a, "id": "one-more", "case_id": "11511021", "printed_as": None, "conflict": None})
    first, second = _sections(page.detail(SPLIT, projects=doc))
    assert first["title"].startswith("審議中案件 11511021") and f"同時審議中：{OPEN}" in first["text"] and second["cls"] == "approved"


def test_a_date_of_the_platform_is_a_warning_with_and_without_a_section(page):
    said = "更新案件進度查詢已有 核定日期 2025-01-02"
    for cid, shown in (("11510019", True), ("10208011", False)):
        detail = page.detail(SPLIT, projects=_split(cid, applied="", platform_approval={"核定日期": "2025-01-02"}))
        assert _text(detail).count(said) == 1, "said once"
        assert any(said in s["text"] for s in _sections(detail)) is shown
        note = _text(detail[:detail.index('<p class="times">')])
        assert (said in note and cid in note) is not shown


# --- the table ---------------------------------------------------------------------------------------

COLUMNS = ["核定表編號", "案件編號", "現況", "階段", "事業種類", "案名", "申請日期", "核定日期", "目前辦理情形", "地號", "區段", "實施者", "更新規劃單位", "審查標記", "自動修正", "復原", "都市更新入口網",
           "地號清單", "地號別名", "地號數", "原地號數", "命名錨點", "行政區段"]


def _cells(detail: str) -> dict[str, dict[str, str]]:
    """The markup of the cells of each row, by case number and column."""
    head, body = re.search(r'<table class="recs"><thead>(.*?)</thead><tbody>(.*?)</tbody>', detail, re.S).groups()
    names = [_text(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", head, re.S)]
    rows = [dict(zip(names, re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S))) for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S)]
    return {_text(r["案件編號"])[:8]: r for r in rows}


def test_the_columns_stand_in_the_order_of_the_user(page):
    for title in (SPLIT, UNIT):
        head = re.search(r'<table class="recs"><thead>(.*?)</thead>', page.detail(title), re.S)[1]
        assert [_text(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", head, re.S)] == COLUMNS
        assert [t for t, _ in re.findall(r'<th data-tier="(\w+)">(.*?)</th>', head)] == ["essential"] * 17 + ["full"] * 6


JOINT = "事業計畫、權利變換"


def _short(cell: str) -> tuple[str, str]:
    """The label and the tooltip of a cell with a short label."""
    title, label = re.fullmatch(r'<abbr title="([^"]*)">([^<]*)</abbr>', cell).groups()
    return label, title


@pytest.mark.parametrize("stage, second, label, title", [
    ("變更(第三次)", "變更", "變三/變更", "事業計畫：變更(第三次)；權利變換：變更"),
    ("變更(第二次)", "擬訂", "變二/擬訂", "事業計畫：變更(第二次)；權利變換：擬訂"),
    ("變更(第二次)", "變更(第一次)", "變二/變一", "事業計畫：變更(第二次)；權利變換：變更(第一次)"),
    ("變更(第二次)", "變更(第二次)", "變二", "事業計畫、權利變換：變更(第二次)")])
def test_the_table_and_the_graph_name_the_stage_of_both_plans(page, stage, second, label, title):
    """One case can be the third change of 事業計畫 and the first of 權利變換 (the user, 2026-12-31)."""
    doc = _payload()
    n = next(n for n in _project(doc, SPLIT)["nodes"] if n["is_current"])
    n.update(stage=stage, track=JOINT, stage_事業計畫=stage, stage_權利變換=second)
    detail = page.detail(SPLIT, projects=doc)
    row = _cells(detail)[n["links"]["taipei"][0]]
    assert _short(row["階段"]) == (label, title) and _short(row["事業種類"]) == ("事計、權變", JOINT)
    assert (f"{stage}/{second}" if second != stage else stage) in next(c["title"] for c in _circles(detail) if c["title"].startswith(f"{n['recno']} ·"))


@pytest.mark.parametrize("words, stage, circle, label", [
    ("事業計畫及擬訂權利變換計畫案", "變更(第二次)", "變更(第二次)/擬訂 ·", "變二/擬訂"),
    ("事業計畫案及變更（第一次）權利變換計畫案", "變更(第二次)", "變更(第二次)/變更(第一次) ·", "變二/變一"),
    ("事業計畫及擬訂都市更新權利變換計畫案(乙區段)", "變更", "變更/擬訂 ·", "變更/擬訂"),
    ("事業計畫及變更權利變換計畫案", "變更", "變更 ·", "變更"),
    ("事業計畫及權利變換計畫案", "變更(第二次)", "變更(第二次) ·", "變二")])
def test_an_application_names_both_stages_from_its_name(page, words, stage, circle, label):
    """The record holds the first stage only, and the name of the case holds both."""
    own = _own()
    a = next(a for a in own["applications"] if a["case_id"] == "11309191")
    a.update(case_name=f"{stage}臺北市士林區百齡段二小段354地號等14筆土地都市更新{words}", stage=stage, track=JOINT)
    a.pop("platform_name", None)
    detail = page(SHOW_ALL + """let h = ""; for (const x of page.items()) { x.onclick({}); if (page.byId.detail.innerHTML.includes("case_id=11309191")) h = page.byId.detail.innerHTML; } return h;""", applications=own)
    assert _short(_cells(detail)["11309191"]["階段"])[0] == label
    assert any(c["dashed"] and c["title"].startswith(circle) for c in _circles(detail))


def test_the_short_labels_of_the_other_kinds(page):
    doc = _payload()
    n = next(n for n in _project(doc, SPLIT)["nodes"] if n["is_current"])
    for track, short in (("事業概要", "概要"), ("事業計畫", "事計"), ("權利變換", "權變")):
        n.update(stage="變更(第四次)", track=track, stage_事業計畫=None, stage_權利變換=None)
        row = _cells(page.detail(SPLIT, projects=doc))[n["links"]["taipei"][0]]
        assert _short(row["階段"]) == ("變四", f"{track}：變更(第四次)") and _short(row["事業種類"]) == (short, track)


def test_the_page_of_the_approvals_keeps_the_long_words(page):
    doc = _payload()
    del doc["applications_observed_at"]
    detail = page.detail(SPLIT, projects=doc, applications=None)
    assert "<abbr" not in detail and re.search(r'<td data-tier="essential">事業計畫(、權利變換)?</td>', detail)


def test_one_column_for_the_word_of_both_pages(page):
    own = _own()
    a = next(a for a in own["applications"] if a["case_id"] == "11309191")
    a.update(status="事業計畫階段─業已辦理公開展覽")
    cell = lambda **h: _cells(page.detail(CLOSED, applications={**own, "applications": [{**x, "header": h} if x is a else x for x in own["applications"]]}))["11309191"]["目前辦理情形"]
    both = cell(state="phrase", text="事業計畫階段─實施者自行撤回", differs=True)
    assert _text(both) == "事業計畫階段─業已辦理公開展覽(審議)/事業計畫階段─實施者自行撤回(進度)與更新審議辦理情形不同"
    assert re.search(r'title="更新審議辦理情形">\(審議\)<', both) and re.search(r'title="更新案件進度查詢">\(進度\)<', both)
    assert _text(cell(state="phrase", text="權利變換計畫階段─實施者自行撤回", differs=True)).split("/")[1].startswith("權利變換計畫階段─實施者自行撤回(進度)")
    assert _text(cell(state="phrase", text="事業計畫階段─業已辦理公開展覽")) == "事業計畫階段─業已辦理公開展覽"
    assert _text(cell(state="phrase", text="事事業計畫階段─ 業已辦理公開展覽")) == "事業計畫階段─業已辦理公開展覽", "a slip of the platform is no other word"
    for state in ({"state": "not_held"}, {"state": "none"}):
        assert _text(cell(**state)) == "事業計畫階段─業已辦理公開展覽(審議)", state
    assert _text(cell(state="phrase", text="無")) == "事業計畫階段─業已辦理公開展覽(審議)/無(進度)"


def test_a_word_of_the_platform_is_never_hidden(page):
    """The list says 無 for 11505015 and the platform says 業經本府核定. The data does not call that a difference."""
    a = next(a for a in _project(_payload(), PLATFORM)["links"]["applications"] if a["case_id"] == "11505015")
    assert a["status"] == "無" and not a["header"].get("differs")
    assert _text(_cells(page.detail(PLATFORM))["11505015"]["目前辦理情形"]).startswith(f"無(審議)/{a['header']['text']}(進度)")


def test_the_national_column_holds_only_the_national_badge(page):
    doc = _payload()
    p = _project(doc, SPLIT)
    for n in p["nodes"]:
        n["national_badges"] = n["is_current"]
    cells = {cid: r["都市更新入口網"] for cid, r in _cells(page.detail(SPLIT, projects=doc)).items()}
    assert _text(cells[NOW]) == "國" and f'href="{p["links"]["twur"]}"' in cells[NOW]
    assert {_text(v) for cid, v in cells.items() if cid != NOW} == {"—"}


# --- the header, the title and the legend ---------------------------------------------------------------

HEADER = "return [page.byId.meta.innerHTML, page.window.document.title, (page.byId.title || {}).textContent, (page.byId.stale || {}).textContent, page.rows().length];"
STAMP = {"confirmed_at": "2026-12-29T03:00:04+08:00"}


def _alone():
    """The state of the public page: the payload holds no application, and the file holds all."""
    doc, own = _payload(), _own()
    doc.pop("applications_observed_at")
    for p in doc["projects"]:
        own["applications"] += [{**a, "project_id": p["project_id"]} for a in p["links"].pop("applications")]
    return dict(projects=doc, applications=own)


def _without_block(markup):
    """The two lines alone. 「怎麼算的？」 stands at the end of the second one, and `test_count_block.py` reads it."""
    return re.sub(r" <details class=\"count-block\">.*?</details>", "", markup, flags=re.S)


def test_the_header_has_two_lines_with_links(page):
    data = _alone()
    whole, title, h1, _, _ = page(HEADER, **data, stamp=STAMP)
    markup = _without_block(whole)
    assert whole.endswith("</details></div>") and whole.count("<details") == 1, "the block closes the second line"
    lines = re.findall(r"<div>(.*?)</div>", markup, re.S)
    every = data["applications"]["applications"]
    review = [a for a in every if a["group"] == "review"]
    assert _text(lines[0]) == f"事業計畫核定一覽表：7 個單元、{data['projects']['counts']['records']} 筆核定，統計至 2026-12-17"
    assert _text(lines[1]) == f"更新審議辦理情形：{len(every)} 案件，審議中 {len(review)} 件（1 件已有核定案件）。2026-12-29 03:00 確認"
    assert len(lines) == 2
    assert re.findall(r'<a href="([^"]+)" target="_blank" rel="noopener">(.*?)</a>', markup) == [
        ("https://uro.gov.taipei/cp.aspx?n=963B15B39CADB94E", "事業計畫核定一覽表"), ("https://uro.gov.taipei/cp.aspx?n=E06DCE2A43AF2B4F", "更新審議辦理情形")]
    assert title == h1 == "臺北市都市更新核定(審議)案件 · 專案歷史圖"


def test_the_header_with_a_part_of_the_data(page):
    """A missing time, a missing file and a payload with applications of its own must not stop the page."""
    markup, *_, stale, rows = page(HEADER, **_alone())
    assert "確認" not in _without_block(markup) and "無法確認" in stale and rows > 0
    markup, *_, stale, rows = page(HEADER, applications=None)
    assert "只含核定單元內的案件" in markup and "未載入" in stale and rows == 7
    markup, *_ = page(HEADER, stamp=STAMP)
    assert "2026-12-29 03:00 確認" in markup and "2026-12-24 07:33 讀取" in markup, "two readings have two times"


def test_the_legend_names_the_current_circle_and_the_dashed_one(page):
    legend = lambda title: re.findall(r'<span class="dot([^"]*)">(.*?)</span>', page.detail(title))
    assert legend(SPLIT) == [("", "核定（見事業計畫核定一覽表）"), (" now", "現況"), (" app", "審議案件（見更新審議辦理情形）")]
    assert legend(UNIT) == [(" app", "審議案件（見更新審議辦理情形）")]


def test_an_approved_outline_has_a_solid_circle(page):
    circles = re.findall(r'<g class="(node[^"]*)"', page.detail(ABSTRACT))
    assert any("current" in c for c in circles) and not any("ghost" in c for c in circles)


# --- the names of the sources -------------------------------------------------------------------------------

def _all_texts(page, **data) -> list[str]:
    out = page(SHOW_ALL + """const links = new Set(), all = [page.byId.meta.innerHTML, page.byId.stale.textContent];
      const walk = e => { for (const c of e.children || []) { all.push(c.textContent, c.innerHTML, c.title, ...Object.values(c.attrs || {})); walk(c); } };
      walk(page.byId.filters); page.items().forEach(i => { all.push(i.innerHTML); i.onclick({}); all.push(page.byId.detail.innerHTML); });
      all.push(page.byId.rcount.innerHTML); return all.map(String);""", **data)
    return [html.unescape(t) for t in out]


def test_no_text_of_the_page_has_an_old_name(page):
    doc = _payload()
    for p in doc["projects"]:
        for n in p["nodes"]:
            n["review_flags"] = []                       # the pipeline wrote these into the payload
    for data in ({"projects": doc, "stamp": STAMP}, {"projects": doc}, {"projects": doc, "applications": None}, {"projects": doc, "stamp": {"confirmed_at": "2026-12-01T03:00:00+08:00"}}):
        for text in _all_texts(page, **data):
            assert not OLD_NAMES.search(text), OLD_NAMES.search(text)[0] + " in " + text[max(0, OLD_NAMES.search(text).start() - 40):][:120]


def test_no_text_in_the_code_has_an_old_name():
    """A text for a rare state shows on no row of the fixture."""
    for name in ("applications.js", "app.js"):
        code = re.sub(r"(?:^|\s)//.*", "", (VIEWER / name).read_text(encoding="utf-8"), flags=re.M)
        assert "function" in code and "核定日期" in code, "the comments are gone and the code is there"
        assert OLD_NAMES.findall(code) == [], name


# --- the list of links (step 27) -------------------------------------------------------------------------------

def test_the_list_of_links_names_the_source_of_a_status(page):
    status = lambda **d: re.findall(r'<span class="link-schedule">([^<]*)</span>', page.detail(SPLIT, **d))
    assert status() == ["更新案件進度查詢：審查中"]
    doc = _payload()
    del doc["applications_observed_at"]
    assert status(projects=doc, applications=None) == ["[審查中]"]


# --- the page without application data ----------------------------------------------------------------------------

def test_without_application_data_the_old_form_stays(page):
    doc = _payload()
    del doc["applications_observed_at"]
    without = dict(projects=doc, applications=None)
    markup, title, h1, _, _ = page(HEADER, **without)
    assert markup == "" and not title and not h1, "the header is a text, and nobody writes the title"
    assert "臺北市都市更新核定案件 · 專案歷史圖" in (VIEWER / "index.html").read_text(encoding="utf-8")
    detail = page.detail(SPLIT, **without)
    cards = [_text(c) for c in re.findall(r'<span class="milestone-title">(.*?)</span>', detail)]
    assert cards == ["推動歷程 (國土署)", "階段辦理過程 (台北市)", "執行階段", "獎勵資料"] and "case-section" not in detail
    head = [_text(h) for h in re.findall(r"<th data-tier[^>]*>(.*?)</th>", detail)]
    assert head[:6] == ["編號", "核定日期", "階段", "事業種類", "現況", "案名"] and "里程碑" in head and "都市更新入口網" not in head
    assert "現況</span>" not in re.search(r'<div class="legend">(.*?)</div>', detail, re.S)[1]
    assert re.search(r'<g class="node ghost', page.detail(ABSTRACT, **without))


def test_a_text_of_the_payload_is_never_markup(page):
    evil, doc = "<img src=x onerror=1>", _two_cases()
    p = _project(doc, FROM_FILE)
    now = _current(p)
    doc["published_date"] = evil
    now.update(case_name=evil, implementer=evil, date=evil)
    p["links"]["case_milestones"]["11112065"] = {"申請計畫日期": evil, evil: "2023/03/04"}
    now["rewards_by_case"]["11112065"] = {"F": evil, evil: "1"}
    p["links"]["twur"] = '"' + evil
    out = page("page.items()[0]; window = page.window; return [page.byId.meta.innerHTML, page.rows().length, page.open(%s)];" % json.dumps(FROM_FILE), projects=doc)
    assert out[1] > 0 and len(out[2]) > 500 and not any("<img" in str(part) for part in out)
