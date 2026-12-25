# -*- coding: utf-8 -*-
"""split-unit-figures (board steps 8j and 8k): a unit whose areas are cases of their own.

The card took the payload with the most fields, so 懷生段二小段16 showed the 3,914 m² of its A區 as the unit. The
figures below are the city's own of 2026-12-25, cut to the fields that decide.
"""
import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from urtpe import cli
from urtpe import links as L
from urtpe.graph import build_project_graph

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "tests" / "fixtures" / "viewer" / "_render_probe.js"
FIX = json.loads((ROOT / "tests" / "fixtures" / "foreign_cases.json").read_text(encoding="utf-8"))
PID = FIX["names"]["玉成253"]
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node not available")

UNIT = "臺北市大安區懷生段二小段16地號等6筆土地都市更新"
AREA_OF = {
    f"擬訂{UNIT}事業計畫案-A區": "A區",
    f"擬訂{UNIT}事業計畫案(B區)": "B區",
    f"擬訂{UNIT}權利變換計畫案(含釐正圖冊)-B區": "B區",
    f"變更(第三次){UNIT}事業計畫案-北區": "北區",
    f"擬訂{UNIT}事業計畫案-A區(A1基地)": "A1基地",
    f"擬訂{UNIT}事業計畫案(甲區段)A2基地": "A2基地",
    f"擬訂{UNIT}權利變換計畫案-甲區段(A1基地、B基地)": "A1、B基地",
    f"擬訂{UNIT}權利變換計畫案(甲區段)": "甲區段",
    f"變更{UNIT}權利變換計畫案(成功段區域住宅棟)": "成功段住宅棟",
    f"擬訂{UNIT}事業概要案": "",
    f"擬訂{UNIT}事業計畫案(原懷生段二小段16地號等14筆土地)": "",
    f"擬訂{UNIT}權利變換計畫案(含釐正圖冊)": "",
    "": "",
}


def case(area, base=None, fields=0, approved="2020/01/01", **known):
    """One case of the unit: its name, its approval and its execution fields."""
    known = {k: str(v) for k, v in known.items()} | ({"Base_Area": str(base)} if base is not None else {})
    known |= {f"k{i}": "1" for i in range(fields - len(known))}
    tail = "" if area == "" else f"({area})" if "基地" in area else f"-{area}"
    return {"name": f"擬訂{UNIT}事業計畫案{tail}", "approved": approved, "payload": known}


def figures(cases, excluded=()):
    return L.unit_figures({c: v["payload"] for c, v in cases.items()}, {c: v["name"] for c, v in cases.items()},
                          {c: {"核定日期": v["approved"]} for c, v in cases.items()}, excluded=set(excluded))


HUAISHENG = {
    "09503200": case("", 5041.0, 14, "2006/08/02", State_Area=4909.62, Muni_Area=31.67),
    "09503201": case("A區", 3914.0, 34, "2007/12/06", Old_Doors=123.0),
    "09503203": case("B區", 1127.0, 33, "2007/12/06", Old_Doors=165.0),
    "11301131": case("A區", 3914.0, 25, "2024/02/29", Old_Doors=130.0),
    "11301151": case("B區", 1127.0, 28, "2024/02/29", Old_Doors=35.0),
}
MUZHA = {
    "09907222": case("B基地", 2425.0, 29, "2019/01/31", Old_Doors=8.0),
    "10804122": case("B基地", 7174.86, 28, "2021/04/15", Old_Doors=9.0),
    "11502011": case("A1基地、B基地", 7174.86, 23, "2026/07/29", Old_Doors=63.0),
    "11509002": case("A1基地", 4749.86, 23, "2026/11/12", Old_Doors=54.0),
    "11509003": case("A2基地", 1000.0, 17, "2026/11/12"),
    "11509004": case("B基地", 2425.0, 22, "2026/11/12", Old_Doors=9.0),
}
SHUANGYUAN = {
    "09610231": case("", 3758.12, 37, "2013/04/26"),
    "09610232": case("A區", 1446.12, 39, "2015/02/03"),
    "09610233": case("A區", 1097.12, 30, "2017/12/12"),
    "09610237": case("B區", 2312.0, 30, "2017/12/12"),
}


# --- 1.1 the area of a case name ---------------------------------------------

@pytest.mark.parametrize("name,area", AREA_OF.items())
def test_the_area_of_a_case_name(name, area):
    assert L.area_of_case(name) == area


@needs_node
def test_the_viewer_reads_the_same_area(tmp_path):
    """The badge of a node and the column of the card must have one name for one area."""
    corpus = {n["case_name"] for p in FIX["projects"] for n in p["nodes"]} | set(AREA_OF)
    corpus |= {n for c in FIX["caches"].values() for n in (c.get("candidate_names") or {}).values()}
    names = sorted(corpus)
    (tmp_path / "names.json").write_text(json.dumps(names, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "p.js").write_text('window.PROJECTS = {"projects": [], "counts": {}};', encoding="utf-8")
    js = ('const {load} = require(process.argv[1]); const fs = require("fs");'
          'const w = load({projects: process.argv[2]}).window;'
          'process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(process.argv[3], "utf8"))'
          '.map(n => w.casePartKey(n).replace(/[\\[\\]]/g, ""))));')
    r = subprocess.run(["node", "-e", js, str(PROBE), str(tmp_path / "p.js"), str(tmp_path / "names.json")],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    assert dict(zip(names, json.loads(r.stdout))) == {n: L.area_of_case(n) for n in names}


# --- 1.2 the record of the whole unit ----------------------------------------

def test_the_whole_unit_is_the_record_that_the_areas_add_up_to():
    assert figures(HUAISHENG)["whole"] == "09503200"


def test_the_newest_of_two_whole_records_wins():
    assert figures(MUZHA)["whole"] == "11502011"


def test_the_name_of_the_record_decides_nothing():
    """玉成166: the whole figures stand under A區 and B區, with the same date and the same number of fields."""
    unit = {"10901211": case("A區", 15980.0, 26, "2021/08/03"), "10901212": case("B區", 6002.0, 26, "2021/08/03"),
            "11412012": case("A區", 21982.0, 19, "2026/02/03"), "11412011": case("B區", 21982.0, 19, "2026/02/03")}
    assert figures(unit)["whole"] == "11412012"
    assert figures(dict(reversed(unit.items())))["whole"] == "11412012"


def test_the_fields_decide_before_the_number():
    unit = {"10906101": case("A區", 4392.0, 29, "2021/11/12"), "10906102": case("B區", 4392.0, 28, "2021/11/12"),
            "10906103": case("A區", 3884.0, 26, "2025/03/07"), "10906104": case("B區", 508.0, 27, "2025/03/07")}
    assert figures(unit)["whole"] == "10906101"


def test_an_older_figure_of_an_area_proves_the_whole():
    assert figures(SHUANGYUAN)["whole"] == "09610231"


def test_two_values_of_one_area_are_no_split():
    unit = {"1": case("", 2500.0), "2": case("A區", 1000.0), "3": case("A區", 1500.0)}
    assert figures(unit) == {}
    assert figures(unit | {"4": case("B區", 700.0)})["whole"] == ""


def test_an_excluded_case_is_neither_the_whole_nor_an_area():
    assert figures(HUAISHENG, excluded=["09503200"])["whole"] == ""
    got = figures(HUAISHENG, excluded=["11301131"])
    assert [a["case_id"] for a in got["areas"]] == ["09503201", "11301151"]


def test_no_areas_no_figures():
    assert figures({"1": case("", 900.0, 30), "2": case("", 900.0, 9)}) == {}
    assert figures({}) == {}


# --- 1.3 the areas and the base area of the list -----------------------------

def test_each_area_has_its_newest_record():
    got = figures(HUAISHENG)
    assert got["areas"] == [{"area": "A區", "case_id": "11301131", "approved": "2024-02-29"},
                            {"area": "B區", "case_id": "11301151", "approved": "2024-02-29"}]
    assert got["base_area"] == {"value": "5041.0", "of": ["A區", "B區"]}


def test_a_record_of_the_whole_is_no_record_of_an_area_and_a_joint_name_is_no_area():
    got = figures(MUZHA)
    assert [(a["area"], a["case_id"]) for a in got["areas"]] == [
        ("A1基地", "11509002"), ("A2基地", "11509003"), ("B基地", "11509004")]
    assert got["base_area"] == {"value": "7174.86", "of": ["A1基地", "B基地"]}


def test_an_area_that_became_smaller_gives_no_plus():
    assert figures(SHUANGYUAN)["base_area"] == {"value": "3758.12", "of": ["整個單元"]}


def test_the_land_of_the_owners_confirms_a_sum():
    unit = {"11011241": case("A區", 1557.0, 30, Private_Area=3157.0), "11011242": case("B區", 1600.0, 28, Private_Area=3157.0)}
    got = figures(unit)
    assert got["whole"] == "" and got["base_area"] == {"value": "3157.0", "of": ["A區", "B區"]}


def test_a_sum_that_nothing_confirms_is_not_shown():
    """中正446-1: every record states 13,578 m² of public land, which is also the base area of A區."""
    unit = {f"1101101{i}": case(a, b, f, State_Area=13578.0) for i, (a, b, f) in enumerate(
        [("A區", 13578.0, 20), ("B區", 662.0, 21), ("C區", 1079.0, 22), ("D區", 6640.12, 23), ("E區", 588.0, 24)], 1)}
    assert figures(unit)["base_area"] == {"value": "588.0", "of": ["E區"]}


def test_areas_that_all_state_one_figure_state_the_unit():
    unit = {"10210081": case("北區", 4008.0, 30), "10210082": case("南區", 4008.0, 28)}
    assert figures(unit)["base_area"] == {"value": "4008.0", "of": ["整個單元"]}


def test_a_nameless_record_with_the_figure_of_an_area_is_not_the_unit():
    """寶清353-2: `10001253` names no area and states the 2,059 m² of A區."""
    unit = {"10001251": case("A區", 2059.0, 30, "2019/01/01"), "10001253": case("", 2059.0, 20, "2021/09/23"),
            "10001255": case("B區", 535.0, 20, "2025/05/15")}
    assert figures(unit)["base_area"] == {"value": "2059.0", "of": ["A區"]}


def test_an_old_whole_figure_under_the_name_of_an_area_reads_as_the_unit():
    """懷生931: 東區 stated the 9,244.79 m² of the unit in 2010 and its own 1,462.12 m² in 2015."""
    unit = {"09403240": case("東區", 9244.79, 34, "2010/03/11"), "09403246": case("", 9244.79, 30, "2012/02/02"),
            "09403245": case("東區", 1462.12, 20, "2015/07/21"), "10211111": case("西區", 7376.69, 25, "2016/01/21")}
    assert figures(unit)["base_area"] == {"value": "9244.79", "of": ["整個單元"]}


def test_the_list_and_the_table_show_one_figure_for_an_area():
    """萬慶6: the payload with the most fields is of 2017, the current record of A區 of 2020."""
    unit = {"10103091": case("A區", 2598.0, 30, "2017/01/01"), "10103092": case("B區", 882.0, 28, "2017/01/01"),
            "10712251": case("A區", 2595.6, 25, "2020/09/09"), "10712252": case("B區", 880.04, 25, "2020/09/09")}
    assert figures(unit)["base_area"] == {"value": "2595.6", "of": ["A區"]}


# --- 1.4 the payload ---------------------------------------------------------

def _load(tmp_path, project):
    js = tmp_path / "in.js"
    js.write_text("window.PROJECTS = " + json.dumps({"schema_version": 2, "projects": [project]}, ensure_ascii=False) + ";",
                  encoding="utf-8")
    (p,), _ = cli._load_projects_from_js(str(js))
    return p


def _graph(p):
    return build_project_graph(p, p.members[0].implementer, p.members[0].name)


def _emit(tmp_path, cases, project=None, **schedules):
    p = _load(tmp_path, project or next(p for p in FIX["projects"] if p["project_id"] == PID))
    data = copy.deepcopy(FIX["caches"][PID])
    data |= {"implementation": {c: dict(v["payload"]) for c, v in cases.items()}, "rewards": {},
             "candidate_names": {c: v["name"] for c, v in cases.items()},
             "case_milestones": {c: {"核定日期": v["approved"]} for c, v in cases.items()},
             "case_schedules": schedules}
    L.attach_links_to_projects([p], {PID: L.DiscoveryResult(**data)})
    return p


def test_the_payload_holds_the_whole_and_the_areas(tmp_path):
    cases = copy.deepcopy(HUAISHENG)
    cases["09503201"]["payload"]["Eng_Start_Date"] = "2017/07/28"
    p = _emit(tmp_path, cases)
    assert p.implementation["case_id"] == "09503200" and "Old_Doors" not in p.implementation
    assert [(a["area"], a["case_id"], a["approved"], a["Old_Doors"]) for a in p.implementation_by_area] == [
        ("A區", "11301131", "2024-02-29", "130.0"), ("B區", "11301151", "2024-02-29", "35.0")]
    assert p.links["milestones_taipei"]["開工日期"] == "2017/07/28"
    assert p.links["milestones_source"]["開工日期"] == "09503201"


def test_the_fallback_of_a_date_keeps_its_case(tmp_path):
    """No plan case holds the date, so it comes from the payload with the most fields, not from the whole unit."""
    cases = copy.deepcopy(HUAISHENG)
    for c in cases.values():
        c["name"] = c["name"].replace("擬訂", "變更")
    cases["09503201"]["payload"]["Ulic_Date"] = "2022/03/24"
    cases["09503200"]["payload"]["Ulic_Date"] = "1999/01/01"
    p = _emit(tmp_path, cases)
    assert p.implementation["case_id"] == "09503200"
    assert (p.links["milestones_taipei"]["使照核發日期"], p.links["milestones_source"]["使照核發日期"]) == ("2022/03/24", "09503201")


def test_the_flags_of_a_whole_record_compare_with_that_record(tmp_path):
    flags = _emit(tmp_path, HUAISHENG).implementation["review_flags"]
    assert any(f.startswith("payload Base_Area conflicts across cases: 09503200=5041.0 vs ") for f in flags)
    assert not any("across cases: 09503201=" in f for f in flags)


def test_a_reload_keeps_the_areas_and_a_link_run_removes_old_ones(tmp_path):
    p = _emit(tmp_path, HUAISHENG)
    doc = _graph(p)
    assert doc["base_area"] == {"value": "5041.0", "of": ["A區", "B區"]} and len(doc["implementation_by_area"]) == 2
    again = _graph(_load(tmp_path, doc))
    assert again["implementation_by_area"] == doc["implementation_by_area"] and again["base_area"] == doc["base_area"]
    single = _emit(tmp_path, {"1": case("", 900.0, 5)}, project=doc)
    assert not {"implementation_by_area", "base_area"} & set(_graph(single))
    empty = _emit(tmp_path, {}, project=doc)
    assert not {"implementation_by_area", "base_area"} & set(_graph(empty))


# --- 1.5 the viewer ----------------------------------------------------------

@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    """The page and the list row of one project, with and without areas."""
    if not shutil.which("node"):
        pytest.skip("node not available")
    d = tmp_path_factory.mktemp("page")
    base = next(p for p in FIX["projects"] if p["project_id"] == PID)
    areas = [{"area": "A區", "case_id": "11301131", "approved": "2024-02-29", "Old_Doors": "130.0", "Base_Area": "3914.0",
              "Welfare_Area": "0.0", "ODD_KEY": "7"},
             {"area": "B區", "case_id": "11301151", "approved": "2024-02-29", "Old_Doors": "35.0", "Base_Area": "1127.0",
              "Eng_Start_Date": "2017/07/28", "Road_Area": ""}]
    whole = {"case_id": "09503200", "Base_Area": "5041.0", "Exe_Way": "權利變換", "review_flags": ["payload X conflicts"]}
    out = {}
    for name, extra in {"split": {"implementation_by_area": areas, "base_area": {"value": "5041.0", "of": ["A區", "B區"]}},
                        "one": {"base_area": {"value": "5710.0", "of": ["<A>區"]}}, "plain": {}}.items():
        f = d / f"{name}.js"
        f.write_text("window.PROJECTS = " + json.dumps({"counts": {}, "projects": [base | {"implementation": whole} | extra]},
                                                       ensure_ascii=False) + ";", encoding="utf-8")
        js = ('const {load} = require(process.argv[1]); const g = load({projects: process.argv[2]});'
              'g.window.renderDetail(g.window.PROJECTS.projects[0]);'
              'process.stdout.write(JSON.stringify({row: g.rows()[0], html: g.byId.detail.innerHTML}));')
        r = subprocess.run(["node", "-e", js, str(PROBE), str(f)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0, r.stderr
        out[name] = json.loads(r.stdout)
    return out


def _card(html):
    return next(c for c in re.findall(r'<details class="milestone-card.*?</details>', html, re.S) if "執行階段" in c)


def _rows(card):
    text = lambda s: re.sub(r"<[^>]*>", "", s).strip()
    return [[text(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S)] for tr in re.findall(r"<tr.*?</tr>", card, re.S)]


def test_the_card_has_one_column_for_each_area(drawn):
    rows = _rows(_card(drawn["split"]["html"]))
    assert rows[0][1:] == ["A區", "B區"]
    assert rows[1] == ["資料來源案件", "11301131", "11301151"]
    assert rows[2] == ["核定日期", "2024-02-29", "2024-02-29"]
    by = {r[0]: r[1:] for r in rows}
    assert by["基地面積"] == ["3914.0", "1127.0"] and by["原戶數"] == ["130.0", "35.0"]
    assert by["公益設施面積"] == ["0.0", "—"] and by["開工日期"][0] == "—" and by["ODD_KEY"] == ["7", "—"]
    assert "開闢道路面積" not in by and "審查標記" not in by and "實施方式" not in by
    assert "整個單元" not in _card(drawn["split"]["html"]) and "5041" not in _card(drawn["split"]["html"])


def test_a_project_without_areas_keeps_its_card(drawn):
    card = _card(drawn["plain"]["html"])
    assert "<table" not in card and "審查標記" in card and "09503200" in card
    assert _card(drawn["one"]["html"]) == card


def test_the_list_names_what_the_figure_belongs_to(drawn):
    assert "基地面積 5041.0 (A區+B區)" in drawn["split"]["row"]["text"]
    assert re.search(r'基地面積 <span style="color:#ef4444;font-weight:\w+">5041\.0</span> \(A區\+B區\)', drawn["split"]["row"]["html"])
    assert "5710.0</span> (&lt;A&gt;區)" in drawn["one"]["row"]["html"]
    assert re.search(r"基地面積 <span[^>]*>5041\.0</span>(?! \()", drawn["plain"]["row"]["html"])
