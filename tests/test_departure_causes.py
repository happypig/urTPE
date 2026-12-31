"""record-departure-causes: why families left the gazette, kept beside the report.

The cases come from the hand trace of 2026-12-16 on 2026-08-27 -> 2026-09-24
(25 families left): 16 expired 概要案, three 事業計畫 abolished by notice (#2, #5,
#10), one revoked by status only (#21), three with no stated cause (#13, #16,
#19), and two that were reading artefacts (#8 district correction, #9 truncated
cell). The names below are the real 案名 of those rows.

Pure logic only: no network, no PDF. The fetch adapter is not tested here.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")

from scripts import departure_causes as dc  # noqa: E402
from scripts.release_diff import ReleaseFamily, ReleaseRecord  # noqa: E402

LEFT = "2026-09-24"
OBSERVED = "2026-12-16"

N_PLAN_396 = "擬訂臺北市中正區臨沂段一小段396地號等3筆土地都市更新事業計畫案"
N_PLAN_315 = "擬訂臺北市中山區正義段二小段315地號等9筆土地都市更新事業計畫案"
N_SUMMARY_450 = "擬訂臺北市中山區中山段一小段450地號等12筆土地都市更新事業概要案"
N_PLAN_314 = "擬訂臺北市大同區延平段一小段314地號等36筆土地都市更新事業計畫及權利變換計畫案"
N_AMEND_314 = "變更臺北市大同區延平段一小段314地號等36筆土地都市更新事業計畫及權利變換計畫案"
N_AMEND_57 = "變更臺北市中山區中山段三小段57地號等7筆土地都市更新事業計畫及擬訂權利變換計畫案"
N_PLAN_55 = "擬訂臺北市北投區關渡段二小段55地號等4筆土地都市更新事業計畫及權利變換計畫案"


def latest(name, iso, implementer=""):
    return {"name": name, "iso": iso, "implementer": implementer}


def case(case_id, name, status, implementer="", url="https://uro.example/d"):
    return {"case_id": case_id, "name": name, "status": status,
            "implementer": implementer, "source_url": url}


def notice(date, title, url="https://uro.example/n"):
    return {"date": date, "title": title, "url": url}


# --- the key ------------------------------------------------------------------

def test_the_key_is_land_core_latest_approval_and_release_never_the_recno():
    a = ReleaseRecord(recno=483, iso_date="2022-03-22", land="x", name=N_SUMMARY_450,
                      district="中山區")
    b = ReleaseRecord(recno=99, iso_date="2022-03-22", land="y", name=N_SUMMARY_450,
                      district="中山區")
    assert dc.family_key(a, LEFT) == ("中山區|中山段一小段|450|12", "2022-03-22", LEFT)
    assert dc.family_key(a, LEFT) == dc.family_key(b, LEFT)


def test_the_latest_member_of_a_family_gives_the_key():
    old = ReleaseRecord(1, "2010-02-23", "l", "擬訂臺北市中山區中山段三小段57地號等7筆土地都市更新事業計畫案", "中山區")
    new = ReleaseRecord(2, "2019-03-19", "l", N_AMEND_57, "中山區")
    fam = ReleaseFamily(project_id="p", members=(old, new))
    assert dc.family_key(dc.latest_member(fam), LEFT)[1] == "2019-03-19"


# --- status classification ----------------------------------------------------

@pytest.mark.parametrize("text, cls", [
    ("事業概要階段─事業概要業已失效", "summary_expired"),
    ("業經本府撤銷核准", "revoked"),
    ("事業計畫階段─業經本府駁回", "rejected"),
    ("事業計畫階段─實施者自行撤回", "withdrawn"),
    ("事業概要階段─申請人自行撤回", "withdrawn"),
    ("事業計畫及權利變換計畫階段─業經幹事會審查", None),
    ("事業計畫階段─業經本府核定", None),
    ("執行階段_更新案已完工", None),
])
def test_status_classes(text, cls):
    assert dc.classify_status(text) == cls


# --- notices ------------------------------------------------------------------

def test_roc_dates_become_iso():
    assert dc.parse_roc_date("109-02-27") == "2020-02-27"
    assert dc.parse_roc_date("115-12-14") == "2026-12-14"
    assert dc.parse_roc_date("not a date") == ""


def test_an_abolition_notice_gives_kind_names_and_effective_date():
    n = dc.parse_notice("公告廢止富百世建設股份有限公司擔任實施者擬具之「擬定臺北市中山區中山段三小段57地號等7筆土地"
                        "都市更新事業計畫案」暨「" + N_AMEND_57 + "」，自民國109年6月9日零時起生效")
    assert n["kind"] == "abolished"
    assert len(n["names"]) == 2
    assert n["effective"] == "2020-06-09"


def test_a_revocation_notice_gives_kind_and_effective_date():
    n = dc.parse_notice("撤銷本府107年11月22日府都新字第10730472903號函核定實施之「擬訂臺北市大同區文昌段二小段595地號等41筆"
                        "土地都市更新事業計畫案」並自民國114年6月16日零時起生效")
    assert n["kind"] == "revoked" and n["effective"] == "2025-06-16"


def test_a_revocation_notice_without_an_effective_date_still_parses():
    n = dc.parse_notice("撤銷核定_「擬訂臺北市大安區瑞安段三小段224-1地號等18筆土地都市更新事業計畫案」")
    assert n["kind"] == "revoked" and n["effective"] is None


def test_an_approval_notice_parses_as_approval():
    n = dc.parse_notice("公告核定聖得福建設開發股份有限公司擔任實施者擬具之「" + N_PLAN_314
                        + "」計畫書圖，並自民國109年3月2日零時起生效")
    assert n["kind"] == "approval" and n["effective"] == "2020-03-02"


def test_a_title_that_is_not_an_action_notice_is_ignored():
    assert dc.parse_notice("臺北市都市更新處辦理說明會公告") is None


# --- building an entry --------------------------------------------------------

def test_an_expired_summary_is_recorded_with_its_verbatim_status():
    e = dc.build_entry(latest(N_SUMMARY_450, "2022-03-22"), LEFT,
                       [case("10809271", N_SUMMARY_450, "事業概要階段─事業概要業已失效")],
                       [], OBSERVED)
    assert e["cause"] == "summary_expired"
    assert e["status"] == {"text": "事業概要階段─事業概要業已失效", "case_id": "10809271",
                           "source_url": "https://uro.example/d"}
    assert (e["land_core"], e["latest_approval"], e["left_in"]) == \
        ("中山區|中山段一小段|450|12", "2022-03-22", LEFT)
    assert e["observed"] == OBSERVED and e["action"] is None


def test_an_abolition_notice_gives_the_action_date_apart_from_the_release():
    n = notice("2020-06-22", "公告廢止璞永建設股份有限公司擔任實施者擬具之「" + N_PLAN_315
               + "」，並自民國109年6月23日零時起生效")
    approval = notice("2018-09-13", "公告核定實施璞永建設股份有限公司擔任實施者擬具之「" + N_PLAN_315
                      + "」計畫書圖，並自民國107年9月17日零時起生效")
    e = dc.build_entry(latest(N_PLAN_315, "2018-09-13"), LEFT,
                       [case("10410211", N_PLAN_315, "業經本府撤銷核准")], [n, approval], OBSERVED)
    assert e["cause"] == "abolished"
    assert e["action"]["date"] == "2020-06-22" and e["action"]["effective"] == "2020-06-23"
    assert e["left_in"] == LEFT and e["action"]["date"] != e["left_in"]
    # the status is kept too, as evidence
    assert e["status"]["text"] == "業經本府撤銷核准"


def test_a_notice_for_another_count_or_stage_does_not_match():
    other_count = notice("2020-07-07", "公告廢止僑福建設擔任實施者擬具之「擬訂臺北市中正區臨沂段一小段396地號等5筆土地"
                         "都市更新事業計畫案」，並自民國109年7月8日零時起生效")
    summary_stage = notice("2020-07-07", "公告廢止僑福建設擔任實施者擬具之「擬訂臺北市中正區臨沂段一小段396地號等3筆土地"
                           "都市更新事業概要案」，並自民國109年7月8日零時起生效")
    e = dc.build_entry(latest(N_PLAN_396, "2019-02-19"), LEFT, [], [other_count, summary_stage], OBSERVED)
    assert e["cause"] == "none_found" and e["action"] is None


def test_a_status_only_revocation_is_revoked_without_an_action():
    name = "擬訂臺北市大安區辛亥段四小段277-1地號等23筆(原19筆)土地都市更新事業計畫及權利變換計畫案"
    e = dc.build_entry(latest(name, "2018-12-27"), LEFT,
                       [case("10010091", name, "業經本府撤銷核准")], [], OBSERVED)
    assert e["cause"] == "revoked" and e["action"] is None


def test_a_family_with_no_cause_is_an_explicit_entry_listing_its_candidates():
    """#16: its 擬訂 row is now a case under review, and a withdrawn 變更 case exists.
    The 變更 case is another approval; it must not explain the 擬訂 row."""
    e = dc.build_entry(latest(N_PLAN_314, "2020-02-27"), LEFT,
                       [case("11007201", N_AMEND_314, "事業計畫及權利變換計畫階段─實施者自行撤回"),
                        case("11407004", N_PLAN_314, "事業計畫及權利變換計畫階段─業經幹事會審查")],
                       [], OBSERVED)
    assert e["cause"] == "none_found"
    assert e["status"] is None
    assert [c["case_id"] for c in e["candidates"]] == ["11407004"]


def test_the_gazette_implementer_picks_between_same_name_cases():
    """#2: two 變更 cases share one 案名; one is revoked, one is another
    implementer's withdrawn filing."""
    cases = [case("9801094", N_AMEND_57, "業經本府撤銷核准", implementer="富百世建設股份有限公司"),
             case("9801093", N_AMEND_57, "事業計畫及權利變換計畫階段─實施者自行撤回", implementer="大陸建設股份有限公司")]
    e = dc.build_entry(latest(N_AMEND_57, "2019-03-19", "富百世建設股份有限公司"), LEFT, cases, [], OBSERVED)
    assert e["cause"] == "revoked" and e["status"]["case_id"] == "9801094"


def test_conflicting_terminal_classes_are_none_found_with_every_candidate():
    cases = [case("1", N_AMEND_57, "業經本府撤銷核准", implementer="甲"),
             case("2", N_AMEND_57, "事業計畫及權利變換計畫階段─實施者自行撤回", implementer="乙")]
    e = dc.build_entry(latest(N_AMEND_57, "2019-03-19", "丙"), LEFT, cases, [], OBSERVED)
    assert e["cause"] == "none_found"
    assert sorted(c["case_id"] for c in e["candidates"]) == ["1", "2"]


def test_two_cases_with_one_terminal_class_are_that_class():
    name = "擬訂臺北市萬華區福星段四小段319地號等35筆土地都市更新事業概要案"
    cases = [case("10805241", name, "事業概要階段─事業概要業已失效"),
             case("10205111", name, "事業概要階段─事業概要業已失效")]
    e = dc.build_entry(latest(name, "2020-09-29"), LEFT, cases, [], OBSERVED)
    assert e["cause"] == "summary_expired"


def test_a_declared_former_count_matches_the_case_filed_under_it():
    """#22: the gazette prints 等2筆(原1筆); the city's 概要 case is filed as 1筆."""
    gazette = "擬訂臺北市大安區通化段五小段518地號等2筆(原1筆)土地事業概要案"
    filed = "擬訂臺北市大安區通化段五小段518地號1筆土地事業概要案"
    e = dc.build_entry(latest(gazette, "2022-03-24"), LEFT,
                       [case("11004121", filed, "事業概要階段─事業概要業已失效")], [], OBSERVED)
    assert e["cause"] == "summary_expired" and e["status"]["case_id"] == "11004121"
    # the entry's own key keeps the count the gazette printed
    assert e["land_core"] == "大安區|通化段五小段|518|2"


def test_a_former_count_does_not_let_unrelated_counts_match():
    gazette = "擬訂臺北市大安區通化段五小段518地號等2筆(原1筆)土地事業概要案"
    other = "擬訂臺北市大安區通化段五小段518地號等5筆土地事業概要案"
    e = dc.build_entry(latest(gazette, "2022-03-24"), LEFT,
                       [case("9", other, "事業概要階段─事業概要業已失效")], [], OBSERVED)
    assert e["cause"] == "none_found"


# --- the approval notice ------------------------------------------------------

def test_an_approval_notice_on_the_same_date_is_found_and_recorded():
    n = notice("2020-02-27", "公告核定聖得福建設開發股份有限公司擔任實施者擬具之「" + N_PLAN_314
               + "」計畫書圖，並自民國109年3月2日零時起生效")
    e = dc.build_entry(latest(N_PLAN_314, "2020-02-27"), LEFT, [], [n], OBSERVED)
    assert e["approval_notice"]["found"] is True
    assert e["approval_notice"]["date"] == "2020-02-27"
    assert "公告核定" in e["approval_notice"]["title"]


def test_a_missing_approval_notice_is_recorded_as_not_found_not_as_never_approved():
    e = dc.build_entry(latest(N_PLAN_55, "2022-09-14"), LEFT, [], [], OBSERVED)
    assert e["approval_notice"] == {"found": False, "date": None, "title": None,
                                    "coverage": "complete"}


def test_notice_coverage_is_partial_before_2012():
    old = dc.build_entry(latest(N_PLAN_55, "2008-05-20"), LEFT, [], [], OBSERVED)
    new = dc.build_entry(latest(N_PLAN_55, "2012-01-01"), LEFT, [], [], OBSERVED)
    assert old["approval_notice"]["coverage"] == "partial"
    assert new["approval_notice"]["coverage"] == "complete"


# --- the skip rule ------------------------------------------------------------

def test_a_family_still_printed_in_the_later_pdf_is_a_reading_artefact():
    text = dc.squash("…大安區擬訂臺北市大安區懷生段三小段249、250、251、252、276-1…")
    assert dc.still_printed(text, "擬訂臺北市大安區懷生段三小段249地號等26筆土地都市更新事業計畫案")


def test_a_family_absent_from_the_later_pdf_is_not_still_printed():
    text = dc.squash("北投區擬訂臺北市北投區關渡段二小段303地號等5筆土地")
    assert not dc.still_printed(text, N_PLAN_55)


def test_a_parcel_that_only_starts_with_the_same_digits_is_not_a_hit():
    for other in ("關渡段二小段550地號", "關渡段二小段55-1、56"):
        assert not dc.still_printed(dc.squash(other), N_PLAN_55)


def test_spaces_and_line_breaks_in_the_pdf_text_do_not_hide_a_hit():
    assert dc.still_printed(dc.squash("關渡段二小段 55\n、55-1"), N_PLAN_55)


# --- the snapshot file --------------------------------------------------------

def _e(core, iso, left=LEFT, cause="summary_expired"):
    return {"land_core": core, "latest_approval": iso, "left_in": left, "cause": cause,
            "action": None, "status": {"text": "t", "case_id": "1", "source_url": "u"},
            "approval_notice": {"found": True, "date": iso, "title": "x", "coverage": "complete"},
            "candidates": [], "observed": OBSERVED}


def test_merge_adds_missing_entries_and_never_rewrites_an_existing_one():
    old = _e("B|b|2|1", "2020-01-01")
    changed = dict(_e("B|b|2|1", "2020-01-01"), cause="revoked",
                   status={"text": "different", "case_id": "1", "source_url": "u"})
    merged, diffs = dc.merge_entries([old], [changed, _e("A|a|1|1", "2021-01-01")])
    assert [e["land_core"] for e in merged] == ["A|a|1|1", "B|b|2|1"]  # sorted
    assert merged[1] == old                                           # untouched
    assert len(diffs) == 1 and "different" in diffs[0]


def test_a_rerun_with_nothing_new_is_byte_identical():
    entries = [_e("A|a|1|1", "2021-01-01"), _e("B|b|2|1", "2020-01-01")]
    first = dc.dumps(entries)
    merged, diffs = dc.merge_entries(json.loads(first)["entries"], entries)
    assert diffs == [] and dc.dumps(merged) == first


def test_the_snapshot_is_written_in_a_stable_shape():
    out = dc.dumps([_e("A|a|1|1", "2021-01-01")])
    data = json.loads(out)
    assert data["schema"] == 1 and len(data["entries"]) == 1
    assert out.endswith("\n") and "\\u" not in out  # 中文 is not ascii-escaped


def test_loading_is_tolerant_of_a_missing_or_broken_file():
    assert dc.load_snapshot(None) == {}
    assert dc.load_snapshot("") == {}
    assert dc.load_snapshot("{not json") == {}
    assert dc.load_snapshot('{"schema": 1}') == {}


def test_loading_indexes_entries_by_key():
    idx = dc.load_snapshot(dc.dumps([_e("A|a|1|1", "2021-01-01")]))
    assert ("A|a|1|1", "2021-01-01", LEFT) in idx


# --- how the report words it --------------------------------------------------

def test_cause_text_for_a_recorded_family_names_class_and_action_date():
    e = _e("A|a|1|1", "2021-01-01", cause="abolished")
    e["action"] = {"date": "2020-06-22", "effective": "2020-06-23", "title": "t", "url": "u"}
    text = dc.cause_text(e)
    assert "廢止" in text and "2020-06-22" in text


def test_an_unrecorded_family_reads_unrecorded_and_none_found_reads_differently():
    assert dc.cause_text(None) == "未記錄"
    none_found = dc.cause_text(_e("A|a|1|1", "2021-01-01", cause="none_found"))
    assert none_found != "未記錄" and "未找到" in none_found


# --- the printed cross-check --------------------------------------------------

def test_cache_status_texts_accept_strings_and_dicts():
    result = {"case_headers": {"1": "事業概要階段─事業概要業已失效",
                               "2": {"NAME": "執行階段_更新案已完工", "uro_chk_date": "x"}}}
    assert dc.cache_status_texts(result) == {"1": "事業概要階段─事業概要業已失效",
                                             "2": "執行階段_更新案已完工"}
    assert dc.cache_status_texts({}) == {}


def test_cross_check_lists_a_differing_status_and_a_case_the_cache_lacks():
    live = {"1": "業經本府撤銷核准", "2": "A", "3": "新案"}
    cache = {"1": "事業計畫階段─業經本府核定", "2": "A"}
    lines = dc.cross_check("fam", live, cache)
    assert len(lines) == 2
    assert any("1" in l and "撤銷核准" in l and "核定" in l for l in lines)
    assert any("3" in l and "cache" in l.lower() for l in lines)


def test_cross_check_ignores_leading_zeros_in_case_ids():
    """The cache writes 08610011, the live table 8610011: one case, not two."""
    assert dc.cross_check("fam", {"8610011": "A"}, {"08610011": "A"}) == []


def test_cross_check_is_silent_when_live_and_cache_agree():
    assert dc.cross_check("fam", {"1": "A"}, {"1": "A"}) == []


# --- the fetched pages --------------------------------------------------------

STATUS_HTML = """<table>
<tr><th>行政區</th><th>案號</th><th>案名</th><th>範圍</th><th>實施者</th><th>狀態</th></tr>
<tr><td>中山區</td><td>9801094</td><td>變更臺北市中山區中山段三小段57地號等7筆土地都市更新事業計畫及擬訂權利變換計畫案</td>
<td>錦州街</td><td>富百世建設股份有限公司</td><td>業經本府撤銷核准</td></tr>
<tr><td>中山區</td><td>x</td><td>not a case row</td><td></td><td></td><td></td></tr>
</table>"""

NOTICE_HTML = """<table><tbody>
<tr><td>1</td><td><span><a href="News_Content.aspx?n=1&amp;sms=2&amp;s=ABC" title="t">公告核定甲擔任實施者擬具之「擬訂臺北市大同區延平段一小段314地號等36筆土地都市更新事業計畫及權利變換計畫案」計畫書圖</a></span></td><td>109-02-27</td></tr>
</tbody></table>"""


def test_the_status_table_parses_to_case_rows_and_skips_junk():
    rows = dc.parse_status_table(STATUS_HTML, "https://uro.example/d")
    assert len(rows) == 1
    r = rows[0]
    assert r["case_id"] == "9801094" and r["implementer"] == "富百世建設股份有限公司"
    assert r["status"] == "業經本府撤銷核准" and r["source_url"] == "https://uro.example/d"


def test_the_notice_list_parses_to_iso_date_title_and_absolute_url():
    rows = dc.parse_notice_list(NOTICE_HTML, "https://uro.gov.taipei/News.aspx")
    assert len(rows) == 1
    assert rows[0]["date"] == "2020-02-27"
    assert rows[0]["title"].startswith("公告核定甲")
    assert rows[0]["url"] == "https://uro.gov.taipei/News_Content.aspx?n=1&sms=2&s=ABC"


def test_the_district_links_parse_by_name():
    html = ('<a href="/cp.aspx?n=E06DCE2A43AF2B4F&amp;s=C3AE00A5DEF20987">中山區</a>'
            '<a href="/cp.aspx?n=E06DCE2A43AF2B4F&amp;s=8433D11627F87AA5">中正區</a>'
            '<a href="/cp.aspx?n=OTHER">關於我們</a>')
    links = dc.parse_district_links(html, "https://uro.gov.taipei/cp.aspx")
    assert set(links) == {"中山區", "中正區"}
    assert links["中山區"].endswith("s=C3AE00A5DEF20987")


def test_a_page_that_parses_to_zero_rows_is_an_error_not_an_empty_result():
    with pytest.raises(ValueError):
        dc.require_rows([], "the status table")
    assert dc.require_rows([1], "x") == [1]


# --- the report ---------------------------------------------------------------

def _dead_diff():
    import release_diff_report as rdr
    from release_diff import ReleaseDiff
    rec = ReleaseRecord(483, "2022-03-22", "l", N_SUMMARY_450, "中山區")
    d = ReleaseDiff(previous_id="2026-08-27", current_id=LEFT)
    d.dead = [ReleaseFamily(project_id="中山區-中山段一小段-450地號等12筆", members=(rec,))]
    d.previous_projects, d.current_projects = 2, 1
    return rdr, d


def test_the_report_shows_the_cause_beside_a_recorded_family():
    rdr, d = _dead_diff()
    idx = dc.load_snapshot(dc.dumps([dc.build_entry(
        latest(N_SUMMARY_450, "2022-03-22"), LEFT,
        [case("10809271", N_SUMMARY_450, "事業概要階段─事業概要業已失效")], [], OBSERVED)]))
    html = rdr._render_transition(d, [], idx)
    assert "概要失效" in html and "未記錄" not in html


def test_the_report_reads_unrecorded_for_a_family_without_an_entry():
    rdr, d = _dead_diff()
    assert "未記錄" in rdr._render_transition(d, [], {})
    assert "未記錄" in rdr._render_transition(d, [], None)


def test_the_snapshot_never_changes_a_count_in_the_report():
    rdr, d = _dead_diff()
    idx = dc.load_snapshot(dc.dumps([dc.build_entry(
        latest(N_SUMMARY_450, "2022-03-22"), LEFT, [], [], OBSERVED)]))
    for html in (rdr._render_transition(d, [], idx), rdr._render_transition(d, [], None)):
        assert "核定單元數 2 → 1" in html and "消失 1" in html


# --- the wiring ---------------------------------------------------------------

def test_the_snapshot_is_not_gitignored():
    r = subprocess.run(["git", "check-ignore", "-q", "data/departure_causes.json"],
                       cwd=ROOT, capture_output=True)
    assert r.returncode == 1, "data/* ignores the snapshot; add the negation next to project_aliases"


def test_the_snapshot_is_a_generator_input_for_the_publisher():
    from scripts.publish_release_diff import GENERATOR_PATHS
    assert "data/departure_causes.json" in GENERATOR_PATHS
    assert "scripts/departure_causes.py" in GENERATOR_PATHS
