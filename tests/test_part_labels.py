"""match-part-labelled-cases (board step 7f): one gazette row, one case for each building or 區段.

Measured 2026-12-23 over all 1,457 rows: exactly two had no matched case, 編號 2 (成功段三小段3) and
編號 10 (木柵段三小段623). Each project held three approved cases of the row's date, and the area
rule did not see that their names state three different parts.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from urtpe import links as L

N623 = "變更(第二次)臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫及權利變換計畫案"
ROW10 = SimpleNamespace(date="2026-11-12", recno=10, stage="變更(第二次)", track="權利變換", parcels=["623"], review_flags=[],
                        name="變更(第二次)臺北市文山區木柵段三小段623地號等39筆土地都市更新權利變換計畫案(甲區段)")
N3 = ("擬訂臺北市中正區成功段三小段3地號等46筆土地及臨沂段一小段487-2地號等43筆土地"
      "都市更新事業計畫及權利變換計畫案")
ROW2 = SimpleNamespace(date="2026-12-15", recno=2, stage="擬訂", track="事業計畫、權利變換", parcels=["3"],
                       review_flags=[], name=N3)


def _disc(cases: dict, dates: dict | None = None):
    return SimpleNamespace(
        project_id="p", city_case_ids=list(cases), candidate_names=dict(cases), case_schedules={}, case_headers={},
        case_milestones={c: ({"核定日期": d.replace("-", "/")} if d else {}) for c, d in (dates or {}).items()})


@pytest.mark.parametrize("tail, label", [
    ("", ""), ("-A區", "-A區"), ("-北區", "-北區"), ("(A區段)", "(A區段)"), ("-B區(B基地)", "-B區(B基地)"),
    ("(甲區段)(A1基地)", "(甲區段)(A1基地)"), ("(甲區段)A2基地", "(甲區段)A2基地"), ("(甲區段)B基地", "(甲區段)B基地"),
    ("-甲區段(A1基地、B基地)", "-甲區段(A1基地、B基地)"), ("(A基地及道路用地)", "(A基地及道路用地)"),
    ("(成功段區域住宅棟)", "(成功段區域住宅棟)"), ("(臨沂段區域)", "(臨沂段區域)"),
    ("(含釐正圖冊)-A區", "-A區"), ("(含釐正圖冊)(B區段)", "(B區段)"), ("-東區(原861地號等14筆土地)", "-東區"),
    ("(含釐正圖冊)", ""), ("(釐正圖冊)", ""), ("(釐正權利變換結果圖冊)", ""), ("(原468地號等58筆)", ""),
    ("核定公告_", ""), ("_核定公告", ""), ("核_定公告", ""),
])
def test_the_label_is_the_part_text_after_the_name(tail, label):
    assert L._node_area_suffix("擬訂臺北市某區某段一小段1地號等3筆土地都市更新事業計畫案" + tail) == label


def test_a_part_inside_the_name_is_still_read():
    assert L._node_area_suffix("擬訂臺北市中山區吉林段四小段705-1地號等47筆-A區(段)土地都市更新事業計畫案").startswith("-A區")


def test_the_cases_of_three_buildings_bind_to_their_row():
    cases = {"11505036": N3 + "(成功段區域住宅棟)", "11505037": N3 + "(臨沂段區域)", "11505038": N3 + "(成功段區域辦公棟)"}
    assert L.resolve_node_cases(ROW2, _disc(cases, dict.fromkeys(cases, "2026-12-15"))) == sorted(cases)


SITES = {"11509002": N623 + "(甲區段)(A1基地)", "11509003": N623 + "(甲區段)A2基地", "11509004": N623 + "(甲區段)B基地"}


def test_the_cases_of_three_sites_in_one_section_bind_to_their_row():
    assert L.resolve_node_cases(ROW10, _disc(SITES, dict.fromkeys(SITES, "2026-11-12"))) == sorted(SITES)


@pytest.mark.parametrize("other", [None, "2027-02-01"])
def test_a_part_that_was_not_approved_on_the_row_s_date_stays_out(other):
    cases = {**SITES, "11602001": N623 + "(乙區段)"}
    dates = {**dict.fromkeys(SITES, "2026-11-12"), "11602001": other}
    assert L.resolve_node_cases(ROW10, _disc(cases, dates)) == sorted(SITES)


def test_the_header_s_approval_date_counts_as_well():
    disc = _disc({**SITES, "11602001": N623 + "(乙區段)"})
    disc.case_headers = {c: {"NAME": "核定", "uro_chk_date2": "2026-11-12T00:00:00"} for c in SITES}
    assert L.resolve_node_cases(ROW10, disc) == sorted(SITES)


def test_a_split_with_no_date_binds_as_before():
    assert L.resolve_node_cases(ROW10, _disc(SITES)) == sorted(SITES)


@pytest.mark.parametrize("tails", [("(甲區段)", "(甲區段)"), ("(甲區段)", ""), ("(含釐正圖冊)", "(甲區段)")])
def test_two_equal_labels_or_a_missing_one_bind_nothing(tails):
    cases = {f"1150900{i}": N623 + t for i, t in enumerate(tails)}
    assert L.resolve_node_cases(ROW10, _disc(cases)) == []
