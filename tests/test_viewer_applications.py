# -*- coding: utf-8 -*-
"""Applications in the viewer (openspec `applications-in-the-viewer`, board item O8, step 16).

An application is a case that the city prints on a district page. The gazette is the only source of an approval, so the
page must never let the one read as the other. The data comes with step 14b; until then nothing of this may show.

The fixtures are seven projects and twelve units of the reading of 2026-12-24, with companies as the only applicants.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / "viewer"
FIXTURES = ROOT / "tests" / "fixtures" / "viewer"
PROJECTS = FIXTURES / "applications_projects_fixture.data.js"
APPLICATIONS = FIXTURES / "applications_fixture.data.js"
PROBE = FIXTURES / "_render_probe.js"

LATE = "南港區-玉成段一小段-374地號等2筆"            # the gazette approved 11202222, the list still says 審議中
SPLIT = "松山區-敦化段二小段-449-12地號等28筆"       # 11510011 without a date; the page prints it as 11509011
W519 = "文山區-萬隆段二小段-519地號等56筆"
W623 = "文山區-萬隆段二小段-623地號等1筆"
FROM_FILE = "士林區-百齡段三小段-212-1地號等8筆"     # two applications come from the application file
PLATFORM = "松山區-西松段二小段-54地號等9筆"         # the platform has a 核定日期 for a case under review
UNIT = "大同區玉泉段二小段376地號等2筆"              # one withdrawn, one under review, another applicant
CLOSED = "大同區大同段一小段396地號等8筆"            # the platform says 自行撤回
NO_DATE = "中正區永昌段四小段42地號等2筆"
OTHER_CASE = "信義區信義段二小段133地號等12筆"
FOR_A_PERSON = "文山區萬隆段二小段519地號等23筆"
WITHDRAWN = "松山區民生段42地號等26筆"
APPROVED = "南港區南港段四小段12地號等87筆"          # the list says 核定, no gazette row

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not available")


def _read(path: Path, name: str) -> dict:
    return json.loads(path.read_text(encoding="utf-8")[len(f"window.{name} = "):].rstrip().rstrip(";"))


def _payload() -> dict:
    return _read(PROJECTS, "PROJECTS")


def _own() -> dict:
    return _read(APPLICATIONS, "APPLICATIONS")


class Page:
    """Load the page with these data and give what a snippet returns. `None` stands for a file that is not there."""

    def __init__(self, tmp: Path):
        self.tmp = tmp

    def __call__(self, js: str, projects=PROJECTS, applications=APPLICATIONS, stamp=None, link: str = ""):
        files = {}
        for key, name, data in (("projects", "PROJECTS", projects), ("applications", "APPLICATIONS", applications)):
            if isinstance(data, dict):
                path = self.tmp / f"{key}.data.js"
                path.write_text(f"window.{name} = " + json.dumps(data, ensure_ascii=False) + ";", encoding="utf-8")
                data = path
            files[key] = str(data) if data else None
        prog = (f"const {{ load }} = require({json.dumps(str(PROBE))});\nconst page = load({json.dumps({**files, 'stamp': stamp, 'hash': link})});\n"
                "console.log(JSON.stringify((() => {" + js + "})()));")
        r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0, r.stderr[-2000:]
        return json.loads(r.stdout)

    def detail(self, title: str, **data) -> str:
        """The detail of a row, with every kind of row switched on."""
        return self(SHOW_ALL + f"return page.open({json.dumps(title)});", **data)

    def rows(self, js: str = "", **data) -> list[dict]:
        return self(js + "return page.rows();", **data)


#: Switch on 其他單元, which is off at the start.
SHOW_ALL = """const kind = label => page.byId.filters.children.flatMap(g => g.children[1].children).find(b => String(b.textContent).startsWith(label));
if (page.classes.length && kind("其他單元")) kind("其他單元").onclick({ stopPropagation() {} });
"""
#: Check options of a drop-down by its label.
PICK = """const pick = (label, ...options) => { const dd = page.byId.filters.children.flatMap(g => g.children[1].children).find(d => d.children[0] && String(d.children[0].textContent).startsWith(label));
  dd.children[0].onclick({ stopPropagation() {} });
  for (const lab of dd.children[1].children.slice(1)) if (options.includes(lab.children[1].textContent)) { lab.children[0].checked = true; lab.children[0].onchange(); } };
"""


@pytest.fixture
def page(tmp_path) -> Page:
    return Page(tmp_path)


def _text(markup: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]*>", "", markup))).strip()


def _circles(detail: str) -> list[dict]:
    """The circles of the graph from top to bottom."""
    out = []
    for cls, y, body in re.findall(r'<g class="(node[^"]*)" transform="translate\([-\d.]+,([-\d.]+)\)">(.*?)</g>', detail, re.S):
        texts = [html.unescape(t) for t in re.findall(r"<text[^>]*>([^<]*)</text>", body)]
        out.append({"dashed": "virtual" in cls, "y": float(y), "title": texts[0], "sub": texts[1], "body": body})
    return sorted(out, key=lambda c: c["y"])


def _table(detail: str) -> list[dict]:
    head, body = re.search(r'<table class="recs"><thead>(.*?)</thead><tbody>(.*?)</tbody>', detail, re.S).groups()
    names = [_text(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", head, re.S)]
    return [{"cls": cls, **dict(zip(names, (_text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", cells, re.S))))}
            for cls, cells in re.findall(r'<tr class="([^"]*)">(.*?)</tr>', body, re.S)]


def _titles(rows: list[dict]) -> list[str]:
    return [re.match(r"\S+?筆|\S+", r["text"]).group(0) for r in rows]


# --- the page without application data -----------------------------------------

NEW_WORDS = ("更新審議辦理情形", "更新案件進度查詢", "核定表", "申請單元", "審議中", "待人工確認", "辦理情形記載", "目前辦理情形", "案件編號")


@pytest.mark.parametrize("fixture", ["boxes_fixture", "chip_fixture", "supersede_fixture", "applications_projects_fixture"])
def test_without_application_data_nothing_of_it_shows(page, fixture):
    doc = _read(FIXTURES / f"{fixture}.data.js", "PROJECTS")
    doc.pop("applications_observed_at", None)          # the fields may already be there; the time is what says so
    out = page("""return { cls: page.classes, meta: page.byId.meta.textContent, count: page.byId.rcount.textContent, filters: page.byId.filters.children.map(d => [d.className, d.children[0].textContent, d.children[0].className]),
      rows: page.rows(), details: page.window.PROJECTS.projects.map(p => { page.window.renderDetail(p); return page.byId.detail.innerHTML; }) };""", projects=doc, applications=None)
    assert out["cls"] == []
    assert re.fullmatch(r"\d+ 個專案 / \d+ 筆記錄 · 統計至 \S+", out["meta"])
    assert out["count"] == f"顯示 {len(doc['projects'])} / {len(doc['projects'])}"
    assert out["filters"] == [["dd", f"{t} ▾", "dd-btn"] for t in ("地區", "年度", "事業種類", "計畫與執行")]
    current = {p["project_id"]: next(n["recno"] for n in p["nodes"] if n["is_current"]) for p in doc["projects"]}
    assert _titles(out["rows"]) == sorted(current, key=current.get)
    for p in doc["projects"]:
        orphans = len((p.get("links") or {}).get("orphan_nodes") or [])
        text = next(r["text"] for r in out["rows"] if r["text"].startswith(p["project_id"]))
        assert f"{len(p['member_recnos'])}{f'(+{orphans})' if orphans else ''} 筆" in text
    seen = " ".join([out["meta"], *(r["text"] for r in out["rows"]), *(_text(d) for d in out["details"])])
    assert [w for w in NEW_WORDS if w in seen] == []


def test_the_styles_of_the_old_parts_are_behind_the_class():
    """`app.css` must not move a pixel of the page of today. A new part has a class of its own."""
    css = (VIEWER / "app.css").read_text(encoding="utf-8").replace("\r\n", "\n")
    new = css.split("/* ═══ applications", 1)
    assert len(new) == 2, "the styles of the applications stand in one block at the end"
    own = r"\.(?:mark|unit|hollow|fgroup|kind|linkish|sort|times|stale|flag-app|case-section|lead-cards|zone|other|lead-line|dot|rest|from|app|count-block)\b"
    for selectors in re.findall(r"([^{}]+)\{", re.sub(r"/\*.*?\*/|@media[^{]*\{", "", "/*" + new[1], flags=re.S)):
        for s in selectors.split(","):
            assert ".with-applications" in s or re.search(own, s), s.strip()


def test_the_public_page_asks_for_no_file_that_does_not_exist():
    """Pages serves `viewer/`. The data files and their tags come with step 14b."""
    index = (VIEWER / "index.html").read_text(encoding="utf-8")
    for name in re.findall(r'(?:src|href)="([\w./-]+)(?:\?[^"]*)?"', index):
        assert (VIEWER / name).exists(), name


# --- an application never reads as an approval ------------------------------------

def test_a_solid_circle_is_a_gazette_row_and_every_application_is_dashed(page):
    projects = {p["project_id"]: p for p in _payload()["projects"]}
    units = _own()["units"]
    for title in [*projects, *(u["name"] for u in units)]:
        circles = _circles(page.detail(title))
        solid = [c for c in circles if not c["dashed"]]
        assert len(solid) == len(projects.get(title, {}).get("nodes", [])), title
        assert all(re.match(r"\d+ · \d{4}-\d\d-\d\d", c["title"]) for c in solid), title
        for c in circles:
            if c["dashed"]:
                assert not re.search(r"\d{4}-\d\d-\d\d", c["title"]), (title, c["title"])
                assert not re.search(r"核定|核准|執行階段", re.sub(r"辦理情形(?:記載|狀態)「[^」]*」|\(未核定\)", "", c["title"])), (title, c["title"])


def test_the_label_is_the_word_of_the_city(page):
    circles = _circles(page.detail(UNIT))          # the platform is at another step: 業申請幹事會審查
    assert [c["title"] for c in circles] == ["擬訂 · 實施者自行撤回", "擬訂 · 業經幹事會審查"]
    assert "11408007" in circles[1]["sub"]
    (circle,) = _circles(page.detail(APPROVED))
    assert re.fullmatch(r"擬訂 · 辦理情形記載「[^」]*核[定准][^」]*」", circle["title"])


def test_a_drawn_case_without_an_application_keeps_the_old_tag(page):
    """The payload draws it and the city's page does not print it."""
    doc = _payload()
    p = next(p for p in doc["projects"] if p["project_id"] == SPLIT)
    p["links"]["applications"] = [a for a in p["links"]["applications"] if a["case_id"] != "11510011"]
    detail = page.detail(SPLIT, projects=doc)
    assert [c["title"] for c in _circles(detail) if c["title"].startswith("(未核定)")]
    row = next(r for r in _table(detail) if r["案件編號"].startswith("11510011"))
    assert row["目前辦理情形"] == "更新審議辦理情形未刊載"


def test_the_file_alone_holds_every_application(page):
    """The first state after step 14b: no payload has the applications yet, so all of them are in the file."""
    doc, own = _payload(), _own()
    observed = doc.pop("applications_observed_at")
    for p in doc["projects"]:
        own["applications"] += [{**a, "project_id": p["project_id"]} for a in p["links"].pop("applications")]
    state = dict(projects=doc, applications=own, stamp={"confirmed_at": observed})
    show = "return [page.byId.meta.innerHTML, page.rows().map(r => r.text)];"
    both, alone = page(show, stamp={"confirmed_at": observed}), page(show, **state)
    (head, block), (head_alone, block_alone) = (d[0].split("<details", 1) for d in (both, alone))
    assert block == block_alone
    assert alone[1] == both[1] and _text(head_alone) == re.sub("；核定單元內的申請.*", "", _text(head)).replace("申請單元 2", "2")
    for title in (LATE, SPLIT, FROM_FILE, W519, W623):
        assert _table(page.detail(title, **state)) == _table(page.detail(title)), title
        assert [c["title"] for c in _circles(page.detail(title, **state))] == [c["title"] for c in _circles(page.detail(title))]
    row = next(p for p in own["applications"] if p["case_id"] == "11510011")
    own["applications"].remove(row)
    cell = next(r for r in _table(page.detail(SPLIT, **state)) if r["案件編號"].startswith("11510011"))
    assert cell["目前辦理情形"] == "更新審議辦理情形未刊載", "the whole list is loaded"


def test_not_printed_needs_the_application_file(page):
    """Without the application file the page cannot know what the city prints."""
    detail = page.detail(FROM_FILE, applications=None)
    assert "更新審議辦理情形未刊載" not in detail
    doc = _payload()
    next(p for p in doc["projects"] if p["project_id"] == SPLIT)["links"]["applications"] = []
    row = next(r for r in _table(page.detail(SPLIT, projects=doc, applications=None)) if r["案件編號"].startswith("11510011"))
    assert row["目前辦理情形"] == "未載入"


def test_the_gazette_columns_of_an_application_are_empty(page):
    for title in (UNIT, APPROVED, FROM_FILE, SPLIT, W623):
        for row in _table(page.detail(title)):
            assert ("app" in row["cls"].split()) == (row["核定表編號"] == "—"), (title, row)
            if row["核定表編號"] == "—":
                assert row["核定日期"] == "—" and row["現況"] == "—" and row["地號"] == "—", (title, row)


def test_an_approval_that_the_list_does_not_know_yet(page):
    """11202222: approved in the gazette of 2026-12-08, and still 審議中 on the city's page."""
    row = next(r for r in page.rows() if r["text"].startswith(LATE))
    # The long mark pushed the name of the project out of the row at 1280 pixels: the list has the short one, and the tooltip names the page.
    assert "仍列審議中" in row["text"] and "更新審議辦理情形仍列審議中" not in row["text"] and not re.search(r"mark review", row["html"])
    assert re.search(r'<span class="mark quiet" title="更新審議辦理情形仍列審議中，但核定表已有核定">仍列審議中</span>', row["html"])
    detail = page.detail(LATE)
    solid = [c for c in _circles(detail) if not c["dashed"]]
    assert len(solid) == 1 and "更新審議辦理情形仍列審議中" in solid[0]["sub"]
    assert "核定表已列" in next(r for r in _table(detail) if "11202222" == r["案件編號"][:8])["目前辦理情形"]
    assert detail.count("case-section") == 1 and 'class="case-section approved"' in detail, "nothing of this project is under review any more"


def test_an_approval_that_only_the_list_states(page):
    (row,) = _table(page.detail(APPROVED))
    assert "未列核定表" in row["目前辦理情形"]
    assert "未列核定表" in _text(page.detail(APPROVED))


# --- the key: case number and district ---------------------------------------------

def test_one_number_in_two_districts_is_two_applications(page):
    """11510011 stands in 松山區 (drawn by the project) and is moved here also to 大同區, into the same project."""
    doc = _payload()
    p = next(p for p in doc["projects"] if p["project_id"] == SPLIT)
    a = next(a for a in p["links"]["applications"] if a["case_id"] == "11510011")
    p["links"]["applications"].append({**a, "id": "other", "district": "大同區", "case_name": "擬訂臺北市大同區大同段一小段393地號等19筆土地都市更新事業計畫案",
                                       "status": "事業計畫階段─業申請聽證", "step": "業申請聽證"})
    circles = [c for c in _circles(page.detail(SPLIT, projects=doc)) if "11510011" in c["body"]]
    assert len(circles) == 2
    assert sorted(c["title"].split(" · ")[1] for c in circles) == sorted([a["status"].split("─")[-1], "業申請聽證"])


def test_the_payload_wins_and_a_corrected_name_does_not_make_two(page):
    own = _own()
    a = next(a for p in _payload()["projects"] for a in p["links"]["applications"] if a["case_id"] == "11202222")
    own["applications"].append({**a, "id": "another-id", "case_name": a["case_name"] + "（更正）", "status": "事業計畫階段─業申請聽證", "project_id": LATE})
    own["units"].append({"name": "a unit of its own", "district": a["district"], "members": ["another-id"]})
    detail = page.detail(LATE, applications=own)
    rows = [r for r in _table(detail) if r["案件編號"].startswith("11202222")]
    assert len(rows) == 1 and a["status"] in rows[0]["目前辦理情形"]
    assert not any("a unit of its own" in r["text"] for r in page.rows(SHOW_ALL, applications=own))


def test_an_application_of_the_file_comes_into_its_project(page):
    detail = page.detail(FROM_FILE)
    assert {"11112061", "11112062"} <= {r["案件編號"][:8] for r in _table(detail)}
    times = re.search(r'<p class="times">(.*?)</p>', detail).group(1)
    assert times.count("2026-12-24 07:33 讀取") == 2, "the payload and the file have a time each"


def test_an_application_of_a_project_that_the_payload_lost_keeps_a_row(page):
    doc = _payload()
    doc["projects"] = [p for p in doc["projects"] if p["project_id"] != FROM_FILE]
    rows = [r for r in page.rows(SHOW_ALL, projects=doc) if "unit" in r["cls"].split() and "百齡" in r["text"]]
    assert len(rows) == 2


def test_each_application_shows_once(page):
    seen = page(SHOW_ALL + """return page.items().map(i => { i.onclick({}); return page.byId.detail.innerHTML; });""")
    ids = [r["案件編號"][:8] for d in seen for r in _table(d) if r["目前辦理情形"] and not re.search(r"見 |未刊載|歸屬待人工確認", r["目前辦理情形"])]
    every = [a["case_id"] for a in _own()["applications"]] + [a["case_id"] for p in _payload()["projects"] for a in p["links"]["applications"]]
    assert sorted(ids) == sorted(every)


# --- the list -------------------------------------------------------------------------

def test_the_first_view_is_the_newest_date_over_both_kinds(page):
    rows = page.rows()
    assert _titles(rows) == [LATE, OTHER_CASE, PLATFORM, NO_DATE, UNIT, FROM_FILE, CLOSED, "內湖區康寧段三小段547-4地號1筆", SPLIT, W623,
                             "信義區-雅祥段一小段-227-4地號等10筆", W519]
    text = {t: r["text"] for t, r in zip(_titles(rows), rows)}
    assert text[LATE].endswith("最近核定 2026-12-08") and text[UNIT].endswith("申請計畫日期 2024-12-12")
    assert text[NO_DATE].endswith("編號 11409034，申請計畫日期未記錄")
    assert "2025-09" not in json.dumps(rows, ensure_ascii=False), "the month of a case number is no date"
    assert [("unit" in r["cls"].split(), "hollow" in r["html"]) for r in rows] == [(not re.match(r"\S+區-", t),) * 2 for t in _titles(rows)]


def test_a_newer_application_does_not_move_a_project(page):
    row = next(r for r in page.rows() if r["text"].startswith(SPLIT))
    assert "核定 2 筆，另有申請 2 件" in row["text"] and "最近核定 2024-05-03" in row["text"] and "審議中" in row["text"]


def test_the_kind_of_the_case_selects_the_date(page):
    own = _own()
    unit = next(u for u in own["units"] if u["name"] == UNIT)
    a = next(a for a in own["applications"] if a["id"] in unit["members"] and a["case_id"] == "11408007")
    for track, field in (("事業計畫", "申請計畫日期"), ("事業計畫、權利變換", "申請計畫日期"), ("權利變換", "申請權變日期"), ("事業概要", "申請概要日期")):
        a["track"] = track
        row = next(r for r in page.rows(applications=own) if r["text"].startswith(UNIT))
        assert row["text"].endswith(f"{field} 2024-12-12")


def test_a_long_name_gives_way_and_never_a_mark(page):
    """A row of the mock cut its marks off: 15 warnings at a width of 1280 pixels. A hidden warning is none."""
    row = next(r for r in page.rows() if r["text"].startswith(CLOSED))
    assert f'<span class="name" title="{CLOSED}">{CLOSED}</span>' in row["html"]
    css = (VIEWER / "app.css").read_text(encoding="utf-8")
    assert re.search(r"\.with-applications #list \.item \.pid \{[^}]*display: flex", css)
    assert re.search(r"\.with-applications #list \.item \.pid > \* \{[^}]*flex: none", css)
    assert re.search(r"\.with-applications #list \.item \.pid > \.name \{[^}]*flex: 0 1 auto[^}]*text-overflow: ellipsis", css)


def test_the_other_orders(page):
    order = lambda v: _titles(page.rows("""const s = page.byId.filters.children.flatMap(g => g.children[1].children).find(c => c.className === "sort"); s.value = "%s"; s.onchange();""" % v))
    projects = _payload()["projects"]
    recno = {p["project_id"]: next(n["recno"] for n in p["nodes"] if n["is_current"]) for p in projects}
    assert order("recno")[:7] == sorted(recno, key=recno.get)
    assert order("case")[:4] == [OTHER_CASE, SPLIT, "信義區-雅祥段一小段-227-4地號等10筆", PLATFORM]


def test_one_word_for_a_unit_with_and_without_an_approval(page):
    """The three kinds are units of land, and one UID names each of them (the user, 2026-12-31): the page says 單元 for all.
    專案代碼 is the name of the project_id, 專案歷史圖 stands in the title, and 168專案 is a list of the city."""
    out = page(SHOW_ALL + """const box = page.byId.filters.children[0].children[1].children, first = page.byId.detail.innerHTML;
      const said = page.window.PROJECTS.projects.map(p => { page.window.renderDetail(p); return page.byId.detail.innerHTML; });
      said.push(first, page.byId.meta.innerHTML, page.byId.rcount.innerHTML, page.byId.filter.placeholder, ...page.rows().map(r => r.html), ...box.map(b => b.textContent + b.title));
      return { said, first, placeholder: page.byId.filter.placeholder, review: box[1].title };""")
    left = [t for t in out["said"] if "專案" in re.sub("專案代碼|專案歷史圖|168 ?專案", "", t)]
    assert left == []
    assert "從左側選擇一個單元" in out["first"] and out["placeholder"].startswith("搜尋單元")
    assert "核定單元的審議中案件不計入此數" in out["review"], "473 is not the number of all units with a case under review"


def test_the_kinds_and_a_match_that_is_hidden(page):
    out = page(SHOW_ALL.replace("if (page.classes", "if (0 && page.classes") + """const seen = [page.byId.filters.children[0].children[1].children.map(b => [b.textContent, b.attrs["aria-pressed"]]), page.byId.rcount.innerHTML];
      page.byId.filter.value = "09901293"; page.byId.filter.listeners.input(); seen.push(page.rows().length, page.byId.rcount.innerHTML);
      page.byId["show-hidden"].onclick(); seen.push(page.rows().map(r => r.text)); return seen;""")
    assert out[0] == [["核定單元 7", "true"], ["審議中單元 5", "true"], ["其他單元 7", "false"]]
    assert out[1].startswith("顯示 12 / 19") and out[2] == 0 and "另有 1 個符合，但類型未勾選" in out[3]
    assert len(out[4]) == 1 and out[4][0].startswith(WITHDRAWN)


def test_one_application_must_pass_all_filters_of_its_group(page):
    own = _own()
    unit = next(u for u in own["units"] if u["name"] == UNIT)
    withdrawn = next(a for a in own["applications"] if a["id"] in unit["members"] and a["case_id"] == "11307081")
    withdrawn["conflict"] = ["another case"]
    rows = _titles(page.rows(PICK + 'pick("目前辦理情形", "審議中"); pick("標記", "案件編號重複");', applications=own))
    assert rows == [OTHER_CASE, SPLIT], "the case under review and the double number of 玉泉段 are two applications"
    assert UNIT in _titles(page.rows(PICK + 'pick("標記", "案件編號重複");', applications=own))


def test_the_filters_ask_the_rows_that_they_name(page):
    years = page(PICK + 'pick("核定年度", "2024"); return [page.rows(), page.byId.rcount.innerHTML];')
    assert _titles(years[0]) == [FROM_FILE, SPLIT] and "核定條件只適用於核定單元" in years[1]
    assert UNIT in _titles(page.rows(PICK + 'pick("事業種類", "事業計畫");'))
    assert _titles(page.rows(PICK + 'pick("目前辦理情形", "撤回");')) != [], "a status that only hidden units have shows them"
    assert WITHDRAWN in _titles(page.rows(PICK + 'pick("目前辦理情形", "撤回");'))


@pytest.mark.parametrize("query, title", [("11408007", UNIT), ("秝新", UNIT), ("新潤興業", UNIT), ("11509011", SPLIT), ("玉泉段二小段376", UNIT)])
def test_the_search_reads_the_applications(page, query, title):
    assert title in _titles(page.rows(f"page.byId.filter.value = {json.dumps(query)}; page.byId.filter.listeners.input();"))


# --- the graph, the table and the newest case --------------------------------------------

def _split_with(cid: str, applied: str = "", milestones: dict | None = None) -> dict:
    """The payload in which one drawn application of SPLIT has these dates and no other."""
    doc = _payload()
    links = next(p for p in doc["projects"] if p["project_id"] == SPLIT)["links"]
    next(g for g in links["orphan_nodes"] if g["case_id"] == cid).update(node_date="", milestones_taipei_case=milestones or {}, milestones_national={})
    next(a for a in links["applications"] if a["case_id"] == cid)["applied"] = applied
    return doc


def test_a_circle_without_a_date_stands_after_the_last_lower_number(page):
    """Before, a circle without any date stood above every approval."""
    order = lambda doc: [r["案件編號"][:8] for r in _table(page.detail(SPLIT, projects=doc))]
    assert order(_split_with("11510011")) == ["09909271", "10209291", "10209292", "11510011"]
    assert order(_split_with("09909271")) == ["09909271", "10209291", "10209292", "11510011"], "no lower number: above all rows"


@pytest.mark.parametrize("dates", [{"applied": "2023-06-01"}, {"milestones": {"申請計畫日期": "2023/06/01"}}])
def test_a_circle_stands_at_its_date_also_among_the_execution_dates(page, dates):
    """The key that orders the rows also places the execution dates between them, and both are ISO dates."""
    detail = page.detail(SPLIT, projects=_split_with("11510011", **dates))
    y = {c["body"].split("case_id=")[1][:8]: c["y"] for c in _circles(detail)}
    events = {label: float(v) for v, label in re.findall(r'<g class="event-node" transform="translate\([-\d.]+,([-\d.]+)\)">.*?>(\S+?)：', detail, re.S)}
    assert y["10209291"] < events["建照核發日期"] < y["11510011"] < events["開工日期"] < y["10209292"], (y, events)


@pytest.mark.parametrize("day, before, after", [("2023/06/01", "建照核發日期", "開工日期"), ("2024/02/01", "開工日期", "10209292")])
def test_without_application_data_a_platform_date_is_a_date_too(page, day, before, after):
    """2023/06/01 is a later text than 2023-09-20, and 2024/02/01 than 2024-05-03. 13 pairs of the payload of
    2026-12-17 stood the wrong way round on the public page."""
    doc = _split_with("11510011", milestones={"申請計畫日期": day})
    del doc["applications_observed_at"]
    detail = page.detail(SPLIT, projects=doc, applications=None)
    y = {c["body"].split("case_id=")[1][:8]: c["y"] for c in _circles(detail)}
    y |= {label: float(v) for v, label in re.findall(r'<g class="event-node" transform="translate\([-\d.]+,([-\d.]+)\)">.*?>(\S+?)：', detail, re.S)}
    assert y[before] < y["11510011"] < y[after], y


def test_one_table_row_for_each_circle_in_the_same_order(page):
    for title in [*(p["project_id"] for p in _payload()["projects"]), *(u["name"] for u in _own()["units"])]:
        detail = page.detail(title)
        circles, rows = _circles(detail), _table(detail)
        assert len(circles) == len(rows) and [c["dashed"] for c in circles] == ["app" in r["cls"].split() for r in rows], title


def test_two_parts_of_one_unit_have_no_line_of_succession(page):
    own = _own()
    unit = next(u for u in own["units"] if u["name"] == UNIT)
    a, b = (next(a for a in own["applications"] if a["id"] == i) for i in unit["members"])
    for x in (a, b):
        x.update(group="review", status="事業計畫階段─業申請聽證", stage="擬訂", track="事業計畫")
    line = '<line class="edge virtual"'
    assert line in page.detail(UNIT, applications=own)
    a["case_name"], b["case_name"] = a["case_name"] + "(A基地)", b["case_name"] + "(B基地)"
    assert line not in page.detail(UNIT, applications=own)


def test_the_newest_case_under_review_is_open_with_its_source(page):
    detail = page.detail(UNIT)
    lead = re.search(r'<section class="case-section app".*?</section>', detail, re.S).group(0)
    text = _text(lead)
    assert "11408007" in text and "審議中，見更新審議辦理情形" in text and "資料來源：更新案件進度查詢" in text and "申請計畫日期" in text
    assert "執行階段" in text and "核定時可能改變" in text, "the cards have the names of the city's tabs (the user, 2026-12-29); step 16 had forbidden this one"
    assert detail.index('<table class="recs"') < detail.index('class="case-section app"')


def test_nobody_asked_and_nothing_held_are_two_texts(page):
    own = _own()
    a = next(a for a in own["applications"] if a["case_id"] == "11408007")
    a["detail"].update(plan={}, rewards=None)
    text = _text(page.detail(UNIT, applications=own))
    assert "更新案件進度查詢還沒有這個案件的執行階段" in text and "獎勵資料未讀取" in text
    del a["detail"]
    assert "更新案件進度查詢的資料未讀取" in _text(page.detail(UNIT, applications=own))


# --- what is not certain --------------------------------------------------------------------

def test_the_two_sources_differ(page):
    row = next(r for r in page.rows() if r["text"].startswith(CLOSED))
    assert "審議中" in row["text"] and "⚠ 進度查詢記載撤回" in row["text"]
    detail = page.detail(CLOSED)
    (cells,) = _table(detail)
    status = next(a["status"] for a in _own()["applications"] if a["case_id"] == "11309191")
    assert cells["目前辦理情形"] == f"{status}(審議)/事業計畫階段─實施者自行撤回(進度)與更新審議辦理情形不同"
    assert f"目前辦理情形：{status}(審議)/事業計畫階段─實施者自行撤回(進度)與更新審議辦理情形不同" in _text(detail), "the section says it in the form of the table"


def test_the_platform_has_a_date_that_the_list_does_not_know(page):
    detail = _text(page.detail(PLATFORM))
    assert "更新案件進度查詢已有 核定日期 2026-09-29" in detail and "核定表在 2026-09-24 有這個單元的核定，編號是 11505015" in detail and "未自動合併" in detail
    row = next(r for r in page.rows() if r["text"].startswith(PLATFORM))
    assert ">仍列審議中</span>" in row["html"] and "mark review" not in row["html"]


def test_the_platform_opens_another_case_or_knows_nothing(page):
    assert "更新案件進度查詢的這個編號是另一件案件，所以不顯示它的資料" in _text(page.detail(OTHER_CASE))
    assert "更新案件進度查詢查無這個編號" in _text(page.detail(NO_DATE))


def test_a_double_number_a_wrong_number_and_a_second_number(page):
    detail = _text(page.detail(SPLIT))
    assert "更新審議辦理情形印為 11509011" in detail and "編號重複" in detail
    assert "同名案件在本單元另有編號 11202222" in _text(page.detail(LATE))
    doc = _payload()
    next(a for p in doc["projects"] for a in p["links"]["applications"] if a["case_id"] == "11510011")["maybe"] = "10209292"
    assert "11510011 可能就是本圖的 10209292" in _text(page.detail(SPLIT, projects=doc))


def test_a_case_for_a_person_names_both_projects(page):
    detail = page.detail(FOR_A_PERSON)
    assert "10303242 待人工確認：地號同時符合 2 個單元" in _text(detail)
    assert "歸屬待人工確認" in _text(detail)
    from urllib.parse import quote
    assert all(f'href="#project={quote(pid, safe="")}"' in detail for pid in (W519, W623))
    row = next(r for r in page.rows(SHOW_ALL) if r["text"].startswith(FOR_A_PERSON))
    assert "待人工確認" in row["text"]
    for pid in (W519, W623):
        cell = next(r for r in _table(page.detail(pid)) if r["案件編號"].startswith("10303242"))
        assert cell["目前辦理情形"] == "歸屬待人工確認"


def test_a_case_that_two_projects_draw_links_to_the_other_row(page):
    cell = next(r for r in _table(page.detail(W623)) if r["案件編號"].startswith("09611281"))
    assert cell["目前辦理情形"] == f"見 {W519}"


def test_units_that_may_be_one_and_a_changed_applicant(page):
    text = _text(page.detail(UNIT))
    assert "實施者曾變更：新潤興業股份有限公司 → 秝新股份有限公司" in text
    detail = page.detail("內湖區康寧段三小段547-4地號1筆")
    assert "可能為同一單元（未合併）：內湖區康寧段三小段632-1地號等45筆" in _text(detail)


def test_what_the_city_does_not_print_is_not_filled(page):
    own = _own()
    u = next(u for u in own["units"] if u["name"] == UNIT)
    for a in own["applications"]:
        if a["id"] in u["members"]:
            a.update(applicant="", place="", applied="", status="", header={"state": "none"})
    detail = page.detail(UNIT, applications=own)
    assert all(r["申請日期"] == "—" and r["目前辦理情形"].startswith("（空白）(審議)") for r in _table(detail))
    assert "實施者未載明" in _text(detail)


def test_a_text_of_the_city_is_never_markup(page):
    own = _own()
    evil = "<img src=x onerror=1>"
    u = next(u for u in own["units"] if u["name"] == UNIT)
    u["name"], u["applicant_changes"] = "玉泉" + evil, [{"from": evil, "to": evil}]
    u["possible_same"] = [{"id": '"' + evil, "name": evil, "place": evil}]
    for a in own["applications"]:
        if a["id"] in u["members"]:
            a.update(case_name=evil, applicant=evil, place=evil, status=evil, platform_name=evil, printed_as=evil, conflict=[evil], known_as=[evil], maybe=evil, why=evil,
                     fits=[evil], held_by=[evil], platform_approval={evil: evil}, gazette_near={"date": evil, "cases": [evil]}, header={"state": "phrase", "text": evil, "at": evil, "differs": True})
    out = page(SHOW_ALL + 'const i = page.items().find(i => i.innerHTML.includes("玉泉") && /unit/.test(i.className)); i.onclick({}); return [i.innerHTML, page.byId.detail.innerHTML, page.byId.stale.innerHTML];',
               applications=own)
    assert "玉泉" in out[0] and len(out[1]) > 500
    assert not any("<img" in part for part in out)


# --- links and ages ----------------------------------------------------------------------------

def test_a_unit_link_names_its_newest_application_and_opens_it(page):
    urls = page(SHOW_ALL + f'page.open({json.dumps(UNIT)}); page.open({json.dumps(LATE)}); return page.urls;')
    from urllib.parse import quote
    a = next(a for a in _own()["applications"] if a["case_id"] == "11408007")
    assert urls == [f"#application={quote(a['id'], safe='')}", f"#project={quote(LATE, safe='')}"]
    out = page("return [page.byId.detail.innerHTML, page.rows().filter(r => /active/.test(r.cls)).map(r => r.text)];", link=urls[0])
    assert UNIT in out[0] and len(out[1]) == 1 and out[1][0].startswith(UNIT)


def test_the_link_opens_the_project_after_the_approval_and_a_hidden_kind(page):
    inside = next(a for p in _payload()["projects"] if p["project_id"] == LATE for a in p["links"]["applications"])
    assert LATE in page("return page.byId.detail.innerHTML;", link=f"#application={inside['id']}")
    hidden = next(a for a in _own()["applications"] if a["case_id"] == "09901293")
    out = page("return [page.byId.detail.innerHTML, page.byId.rcount.innerHTML];", link=f"#application={hidden['id']}")
    assert f"</span>{WITHDRAWN}</h2>" in out[0] and out[1] == "顯示 19 / 19"


def test_a_link_that_finds_nothing_says_so(page):
    out = page("return [page.byId.detail.innerHTML, page.rows().filter(r => /active/.test(r.cls)).length];", link="#application=nothing")
    assert "找不到連結指定的申請案" in out[0] and out[1] == 0
    assert "找不到連結指定的單元" in page("return page.byId.detail.innerHTML;", link="#project=nothing")


def test_the_header_names_two_readings(page):
    stamp = {"confirmed_at": "2026-12-25T03:04:05+08:00"}
    meta = _text(page("return page.byId.meta.innerHTML;", stamp=stamp))
    own, inside = _own()["applications"], [a for p in _payload()["projects"] for a in p["links"]["applications"]]
    review = [a for a in own + inside if a["group"] == "review"]
    assert f"事業計畫核定一覽表：7 個單元、{_payload()['counts']['records']} 筆核定，統計至 2026-12-17" in meta
    assert f"更新審議辦理情形：{len(own) + len(inside)} 案件，審議中 {len(review)} 件（1 件已有核定案件）。" in meta
    assert "申請單元 2026-12-25 03:04 確認；核定單元內的申請 2026-12-24 07:33 讀取" in meta


def test_the_warning_about_the_age(page):
    hours = lambda n: {"confirmed_at": subprocess.run(["node", "-p", f"new Date(Date.now() - {n} * 36e5).toISOString()"], capture_output=True, text=True).stdout.strip()}
    show = "return [page.byId.stale.hidden, page.byId.stale.textContent];"
    assert page(show, stamp=hours(30))[0] is True
    hidden, text = page(show, stamp=hours(40))
    assert hidden is False and "距今 40 小時" in text and "核定單元不受影響" in text
    hidden, text = page(show)
    assert hidden is False and "無法確認申請資料的時間" in text
    out = page("return [page.byId.stale.hidden, page.byId.stale.textContent, page.byId.meta.innerHTML, page.rows().length];", applications=None)
    assert out[0] is False and "未載入申請資料" in out[1] and out[3] == 7
    assert "案件（只含核定單元內的案件）" in out[2] and "申請單元" not in out[2], "the number is no total of the city"


# --- the step of the gazette cycle ---------------------------------------------------------------

def test_the_smoke_check_passes_on_a_payload_with_applications():
    """After step 14b the cycle runs this check on such a payload, and a failure stops the publication."""
    r = subprocess.run(["node", str(ROOT / "scripts" / "viewer_smoke.js"), str(PROJECTS)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stdout[-3000:]
