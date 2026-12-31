# -*- coding: utf-8 -*-
"""The published record of an application, and each application once (openspec applications-publication, part B1).

The rows are real names of the district pages (`fixtures/application_units.json`) or made here; the answers of the case
platform are the frozen ones of part A. No count of live data is pinned, and no test reads the two published files of
the live tree: the gazette cycle runs this suite, and those files then belong to the payload of the day before."""
from __future__ import annotations

import copy
import json
import re
import shutil
from pathlib import Path

import pytest

from tests.test_pending_dataset import PROJECTS
from tests.test_platform_answers import FROZEN
from tests.test_viewer_applications import Page
from urtpe import application_records as R
from urtpe import applications as A
from urtpe import identity, links, pending
from urtpe import pending_dataset as D
from urtpe import platform_answers as P

READ_AT = "2026-12-25T03:00:12+08:00"
CACHE_AT = {"dates": "2026-12-20T14:00:00+08:00", "headers": "2026-12-20T14:00:00+08:00", "permits": "2026-12-19T09:00:00+08:00"}
REVIEW, APPROVED = "事業計畫及權利變換計畫階段─業已提出申請審查", "事業計畫及權利變換計畫階段─業經本府核定"
LAND = "臺北市中山區甲段一小段{}地號等{}筆土地都市更新{}案"
BOTH, PLAN, RIGHTS, OUTLINE = "事業計畫及權利變換計畫", "事業計畫", "權利變換計畫", "事業概要"


def name(parcel=1, count=5, plan=BOTH, verb="擬訂"):
    return verb + LAND.format(parcel, count, plan)


def row(cid, case_name, status=REVIEW, district="中山區", applicant="甲建設股份有限公司"):
    return A.DistrictRow(district, cid, case_name, "某街廓", applicant, status)


def project(parcel=1, count=5, on_row=(), orphans=(), held=None, date="2020-05-01"):
    """One gazette row for the land. `held` is {number: name} of the cases that the project has."""
    pid = f"中山區-甲段一小段-{parcel}地號等{count}筆"
    node = {"recno": parcel, "section": "甲段一小段", "first_parcel": str(parcel), "date": date, "case_name": name(parcel, count),
            "land": f"臺北市中山區甲段一小段{parcel}地號等{count}筆土地", "parcels": [str(parcel)], "land_count": count, "orig_count": None,
            "implementer": "甲建設股份有限公司", "links": {"taipei": list(on_row)}}
    return {"project_id": pid, "anchor_recno": parcel, "member_recnos": [parcel], "nodes": [node],
            "links": {"candidate_names": dict(held or {}), "orphan_nodes": [
                {"case_id": c, "case_name": name(parcel, count), "stage": "新訂", "track": "事業計畫"} for c in orphans]}}


def make(rows, projects=(), held=None, answers=()):
    data = D.build(list(rows), list(projects), identity.replay([]), observed_at=READ_AT, source={"reading": "x.json", "payload_commit": "abc"})
    store = P.Store(answers if isinstance(answers, (list, tuple)) and answers and isinstance(answers[0], str) else
                    [json.dumps(a, ensure_ascii=False) for a in answers])
    return data, R.records(data, list(projects), held or {}, store), store


def one(*args, **kw):
    _, (found,), _ = make(*args, **kw)
    return found


def top(cid, case_name, status=REVIEW, at="2026-12-25T03:01:00+08:00", **dates):
    return P.record(cid, "top", {"CASE_ID": cid, "CASE_NAME": case_name, "NAME": status, **dates}, at)


def frozen(cid):
    return [json.loads(x) for x in FROZEN if json.loads(x)["id"] == cid]


# ── the date of the kind in the name ─────────────────────────────────────────

DATES = {"plan_app_date": "2025/01/02", "plan_app_date2": "2025/06/07", "outline_app_date": "2024/03/04"}


@pytest.mark.parametrize("plan,date", [(PLAN, "2025-01-02"), (BOTH, "2025-01-02"), (RIGHTS, "2025-06-07"), (OUTLINE, "2024-03-04")])
def test_the_plan_kind_selects_the_date(plan, date):
    assert one([row("11412001", name(plan=plan))], answers=[top("11412001", name(plan=plan), **DATES)])["applied"] == date


def test_another_kind_never_gives_its_date():
    n = name(plan=RIGHTS)
    assert one([row("11412001", n)], answers=[top("11412001", n, plan_app_date="2025/01/02")])["applied"] == ""


def test_no_date_comes_from_the_number():
    assert one([row("11412001", name())])["applied"] == ""


def test_a_held_case_has_the_date_of_the_cache_and_not_the_earliest_one():
    n = name(plan=RIGHTS, verb="變更")
    p = project(held={"11412001": n})
    held = {p["project_id"]: {"case_milestones": {"11412001": {"申請計畫日期": "2019/01/01", "申請權變日期": "2021/02/03"}}}}
    data, (found,), _ = make([row("11412001", n)], [p], held)
    assert found["applied"] == "2021-02-03" and found["project_id"] == p["project_id"]


def test_a_closed_case_keeps_the_date_that_was_read_before():
    """Only the newest open case of a unit is asked about, so a withdrawn one has an old answer."""
    old = top("11410001", name(), at="2026-01-05T03:00:00+08:00", **DATES)
    data, recs, _ = make([row("11410001", name(), "自行撤回"), row("11412001", name())], answers=[old])
    closed = next(r for r in recs if r["case_id"] == "11410001")
    assert closed["applied"] == "2025-01-02" and closed["header"] == {"state": "phrase", "text": REVIEW, "at": old["at"]}
    assert "detail" not in closed                       # and "differs" would compare an old answer with a new list


# ── the two observations ─────────────────────────────────────────────────────

def test_the_list_and_the_platform_are_two_statements():
    r = one([row("11412001", name())], answers=[top("11412001", name(), "事業計畫及權利變換計畫階段─自行撤回")])
    assert r["status"] == REVIEW and r["group"] == "review" and r["step"] == "業已提出申請審查"
    assert r["header"] == {"state": "phrase", "text": "事業計畫及權利變換計畫階段─自行撤回", "at": "2026-12-25T03:01:00+08:00", "differs": True}


@pytest.mark.parametrize("theirs", [REVIEW, "事事業計畫及權利變換計畫階段─業已 提出申請審查", "無", "其他"])
def test_the_same_words_do_not_differ(theirs):
    assert "differs" not in one([row("11412001", name())], answers=[top("11412001", name(), theirs)])["header"]


@pytest.mark.parametrize("status,group", [
    (REVIEW, "review"), (APPROVED, "approved"), ("事業概要階段─業經本府核准", "approved"), ("執行階段─施工中", "execution"), ("自行撤回", "withdrawn"),
    ("業經本府駁回", "rejected"), ("已失效", "expired"), ("業經本府撤銷核定", "revoked"), ("", "none"), ("其他", "none")])
def test_the_group_of_a_status(status, group):
    r = one([row("11412001", name(), status)])
    assert r["group"] == group and (r["step"] != "") == (group == "review")


def test_the_header_of_a_held_case_states_the_time_of_the_cache():
    p = project(held={"10901001": name()}, on_row=("10901001",))
    held = {p["project_id"]: {"case_headers": {"10901001": {"NAME": APPROVED}}, "last_answered": CACHE_AT}}
    assert one([row("10901001", name(), APPROVED)], [p], held)["header"] == {"state": "phrase", "text": APPROVED, "at": CACHE_AT["headers"]}
    held[p["project_id"]] = {"case_headers": {"10901001": APPROVED}}                      # an older form, and no record of a time
    assert one([row("10901001", name(), APPROVED)], [p], held)["header"] == {"state": "phrase", "text": APPROVED}
    held[p["project_id"]] = {"case_schedules": {"10901001": "施工中"}, "last_answered": CACHE_AT}
    assert one([row("10901001", name(), APPROVED)], [p], held)["header"]["state"] == "word_only"
    assert one([row("10901001", name(), APPROVED)], [p], {})["header"] == {"state": "none"}


def test_nobody_asked_is_not_the_same_as_nothing_there():
    assert one([row("11412001", name())])["header"] == {"state": "not_held"}


# ── the newest case under review ─────────────────────────────────────────────

def test_the_data_of_the_newest_open_case():
    cid = "11408023"
    printed = "擬訂臺北市北投區開明段二小段242地號等35筆土地都市更新事業計畫及權利變換計畫案"
    r = one([row(cid, printed, district="北投區")], answers=frozen(cid))
    at = {a["what"]: a["at"] for a in frozen(cid)}
    assert r["header"]["at"] == at["top"] and r["detail"]["at"] == min(at[w] for w in ("second", "third", "fourth"))
    assert r["applied"] == "2025-08-18" == r["detail"]["dates"]["申請計畫日期"] and "公告公展日期" in r["detail"]["dates"]
    assert r["detail"]["plan"]["Base_Area"] == 2745.0 and "Eng_Start_Date" not in r["detail"]["plan"] and "Road_Length" not in r["detail"]["plan"]
    assert r["detail"]["rewards"]["TIME_REWARD"] == 486.62 and "platform_name" not in r


def test_each_part_states_its_time_when_the_times_differ():
    n, cid = name(), "11412001"
    answers = [top(cid, n, **DATES), P.record(cid, "second", {"Show_Bull_Date": "2026/01/01"}, "2026-12-25T03:01:02+08:00"),
               P.record(cid, "third", {"Base_Area": 5.0}, "2026-12-26T03:01:02+08:00")]
    d = one([row(cid, n)], answers=answers)["detail"]
    assert d["at"] == "2026-12-25T03:01:02+08:00" and d["read"] == {"dates": "2026-12-25T03:01:02+08:00", "plan": "2026-12-26T03:01:02+08:00"}
    assert d["rewards"] is None and d["plan"] == {"Base_Area": 5.0} and d["dates"]["申請計畫日期"] == "2025-01-02"


def test_only_the_first_answer_is_there():
    d = one([row("11412001", name())], answers=[top("11412001", name(), **DATES)])["detail"]
    assert d["plan"] is d["rewards"] is None and d["dates"]["申請權變日期"] == "2025-06-07" and d["at"] == "2026-12-25T03:01:00+08:00"


def test_an_answer_for_another_case_shows_nothing():
    printed = "擬訂臺北市信義區信義段二小段133地號等12筆及信義段三小段4地號1筆土地都市更新事業計畫及權利變換計畫案"
    r = one([row("11510016", printed, district="信義區")], answers=frozen("11510016"))
    assert r["platform_note"] == "other_case" and r["applied"] == "" and r["header"] == {"state": "not_held"} and "detail" not in r


def test_a_number_that_the_platform_does_not_know():
    r = one([row("11303011", name())], answers=frozen("11303011"))
    assert r["platform_note"] == "unknown" and r["header"] == {"state": "none", "at": frozen("11303011")[0]["at"]} and "detail" not in r


def test_a_renumbered_parcel_keeps_both_names():
    printed = "擬訂臺北市大同區大同段一小段404地號等9筆土地都市更新事業計畫案"
    r = one([row("11212211", printed, district="大同區")], answers=frozen("11212211"))
    assert "413(原404)" in r["platform_name"] and r["case_name"] == printed and r["applied"] == "2023-12-15"


def test_an_approval_that_only_the_platform_states():
    n, cid = name(), "11412001"
    second = P.record(cid, "second", {"Uro_Chk_Date": "2026/12/20", "Uro_Chk_Date2": "2026/12/20"}, READ_AT)
    r = one([row(cid, n)], answers=[top(cid, n), second])
    assert r["platform_approval"] == {"核定日期": "2026-12-20", "權變核定日期": "2026-12-20"} and "gazette_near" not in r
    p = project(on_row=("11501001",), date="2026-12-24")
    r = one([row(cid, name(verb="變更"))], [p], answers=[top(cid, name(verb="變更")), second])
    assert r["gazette_near"] == {"date": "2026-12-24", "cases": ["11501001"]}


CID, CHANGE = "11412001", name(verb="變更")
MON, WED, THU = "2026-12-21T03:01:00+08:00", "2026-12-23T01:00:00+08:00", "2026-12-24T03:01:00+08:00"


def held_case(at=WED, status=REVIEW, dates=None, **more):
    """A project whose link cache holds the case CID, read at `at`. (project, cache)"""
    p = project(held={CID: CHANGE}, orphans=(CID,))
    return p, {p["project_id"]: {
        "case_headers": {CID: status}, "case_milestones": {CID: dates or {"申請計畫日期": "2025/12/01", "公告公展日期": "2026/02/02"}},
        "implementation": {CID: {"Base_Area": "12.0", "Old_Doors": "0.0"}}, "rewards": {CID: {"TIME_REWARD": "3.0"}},
        "last_answered": dict.fromkeys(("headers", "dates", "permits"), at) if at else {}, **more}}


def answered(at, status=REVIEW, case_name=CHANGE, **parts):
    """The four answers of the lane for CID, all read at `at`."""
    return [top(CID, case_name, status, at, plan_app_date="2025/12/03"), *(P.record(CID, w, row, at) for w, row in {
        "second": {"Plan_App_Date": "2025/12/03", "Show_Bull_Date": "2026/03/03"}, "third": {"Base_Area": 15.0}, "fourth": {"TIME_REWARD": 4.0}, **parts}.items())]


def test_a_held_case_that_the_lane_never_asked_about():
    """The time `permits` says nothing about the plan of an open case: a refresh passes over it and still notes the time."""
    p, cache = held_case()
    r = one([row(CID, CHANGE)], [p], cache)
    assert r["applied"] == "2025-12-01" and r["header"] == {"state": "phrase", "text": REVIEW, "at": WED}
    assert r["detail"] == {"at": WED, "dates": {"申請計畫日期": "2025-12-01", "公告公展日期": "2026-02-02"}, "plan": {"Base_Area": "12.0"},
                           "rewards": {"TIME_REWARD": "3.0"}}


def test_the_plan_of_a_case_that_a_refresh_reads_again_has_its_time():
    p, cache = held_case(dates={"核定日期": "2026/12/20"}, case_schedules={CID: "已核准"})
    cache[p["project_id"]]["last_answered"]["permits"] = MON
    assert one([row(CID, CHANGE)], [p], cache)["detail"]["read"] == {"dates": WED, "plan": MON}
    r = one([row(CID, CHANGE)], [p], cache, answered("2026-12-20T03:01:00+08:00"))["detail"]
    assert r["plan"] == {"Base_Area": "12.0"} and r["rewards"] == {"TIME_REWARD": 4.0}


def test_the_platform_changed_after_the_last_refresh():
    p, cache = held_case()
    later = REVIEW.replace("業已提出申請審查", "業已辦理公開展覽")
    r = one([row(CID, CHANGE)], [p], cache, answered(THU, later))
    assert r["header"] == {"state": "phrase", "text": later, "at": THU, "differs": True} and r["applied"] == "2025-12-03" and r["group"] == "review"
    assert r["detail"] == {"at": THU, "dates": {"申請計畫日期": "2025-12-03", "公告公展日期": "2026-03-03"}, "plan": {"Base_Area": 15.0}, "rewards": {"TIME_REWARD": 4.0}}


def test_the_project_was_refreshed_after_the_last_answer():
    """The dates and the step are from the refresh. It did not read the plan and the rewards, so the lane's stay."""
    p, cache = held_case()
    r = one([row(CID, CHANGE)], [p], cache, answered(MON, "事業計畫階段─自行撤回"))
    assert r["header"] == {"state": "phrase", "text": REVIEW, "at": WED} and r["applied"] == "2025-12-01"
    assert r["detail"] == {"at": MON, "dates": {"申請計畫日期": "2025-12-01", "公告公展日期": "2026-02-02"}, "plan": {"Base_Area": 15.0}, "rewards": {"TIME_REWARD": 4.0},
                           "read": {"dates": WED, "plan": MON, "rewards": MON}}


def test_two_times_with_another_offset_are_compared_as_times():
    p, cache = held_case(at="2026-12-23T01:00:00+08:00")
    r = one([row(CID, CHANGE)], [p], cache, answered("2026-12-22T18:00:00+00:00"))          # one hour later, and its text is smaller
    assert r["applied"] == "2025-12-03" and r["header"]["at"] == "2026-12-22T18:00:00+00:00"


@pytest.mark.parametrize("without", [(), ("headers",), ("dates",)])
def test_a_reading_without_a_time_is_the_older_one(without):
    p, cache = held_case(at=THU if without else "")
    for source in without:
        del cache[p["project_id"]]["last_answered"][source]
    r = one([row(CID, CHANGE)], [p], cache, answered(MON))
    assert r["header"].get("at") == (THU if without == ("dates",) else MON) and r["applied"] == ("2025-12-01" if without == ("headers",) else "2025-12-03")


def test_only_the_first_answer_is_newer_than_the_refresh():
    """A run can stop after the first question. The application date is in it, and the other dates stay."""
    p, cache = held_case()
    r = one([row(CID, CHANGE)], [p], cache, answered(THU, "事業計畫階段─自行撤回")[:1])
    assert r["applied"] == "2025-12-03" and r["header"]["at"] == THU and r["header"]["differs"]
    assert r["detail"] == {"at": WED, "dates": {"申請計畫日期": "2025-12-03", "公告公展日期": "2026-02-02"}, "plan": {"Base_Area": "12.0"}, "rewards": {"TIME_REWARD": "3.0"}}


def test_a_quiet_night_after_a_refresh_keeps_the_dates_of_the_refresh():
    """Four answers of Monday, a refresh on Wednesday, and on Thursday only the first question, because nothing had changed."""
    p, cache = held_case()
    r = one([row(CID, CHANGE)], [p], cache, [*answered(MON), *answered(THU)[:1]])
    assert r["header"]["at"] == THU and r["detail"]["dates"] == {"申請計畫日期": "2025-12-03", "公告公展日期": "2026-02-02"}
    assert r["detail"]["read"] == {"dates": WED, "plan": MON, "rewards": MON}


def test_a_newer_answer_that_holds_nothing_is_the_newer_reading():
    p, cache = held_case()
    assert one([row(CID, CHANGE)], [p], cache, answered(THU, third=[], fourth={"TIME_REWARD": ""}))["detail"]["plan"] == {}


@pytest.mark.parametrize("wrong", [
    [P.record(CID, "top", [], THU)], answered(THU, "自行撤回", name(9)), answered(THU, "自行撤回", "")], ids=["unknown number", "another case", "no name"])
def test_an_answer_that_does_not_name_this_case_takes_nothing_away(wrong):
    p, cache = held_case()
    assert one([row(CID, CHANGE)], [p], cache, wrong) == one([row(CID, CHANGE)], [p], cache)


def test_an_answer_for_a_held_case_gives_the_name_of_the_platform():
    p, cache = held_case()
    theirs = name(1, 6, verb="變更")
    assert one([row(CID, CHANGE)], [p], cache, answered(THU, case_name=theirs))["platform_name"] == theirs
    assert "platform_name" not in one([row(CID, CHANGE)], [p], cache, answered(THU))


def test_a_corrected_number_has_the_cache_under_the_old_one_and_the_answers_under_the_new_one():
    p, cache = held_case()
    new = "11512009"
    answers = [{**a, "id": new, "row": {**a["row"], **({"CASE_ID": new} if a["what"] == "top" else {})}} for a in answered(THU)]
    for given, at, area in ((answers, THU, 15.0), ([], WED, "12.0")):
        r = one([row(new, CHANGE)], [p], cache, given)
        assert (r["case_id"], r["printed_as"]) == (CID, new) and r["header"]["at"] == r["detail"]["at"] == at and r["detail"]["plan"]["Base_Area"] == area
    data, (r,), store = make([row(new, CHANGE)], [p], cache)
    assert R.to_ask(data, [p], cache, store) == ({new: {r["id"]}}, {new: True})              # the question has the number that the list prints


def numbered(answers, cid):
    return [{**a, "id": cid, "row": {**a["row"], **({"CASE_ID": cid} if a["what"] == "top" else {})}} for a in answers]


def test_a_case_that_the_list_prints_under_the_number_of_another_case():
    """The list prints 敦化449-12 under 11509011. The platform has a case of 大同區 there, and 敦化449-12 under 11510011, as the project does.
    So the question about the printed number never helps, and its plan would stay unread for ever."""
    p, cache = held_case()
    del cache[p["project_id"]]["rewards"][CID]
    printed, rows = "11509011", [row("11509011", CHANGE)]
    of_another = numbered(answered(MON, case_name=name(9)), printed)
    data, (r,), store = make(rows, [p], cache, of_another)
    assert R.to_ask(data, [p], cache, store) == ({printed: {r["id"]}, CID: {r["id"]}}, {printed: False, CID: False})
    assert r["detail"]["rewards"] is None and (r["case_id"], r["printed_as"]) == (CID, printed) and "platform_note" not in r
    data, (r,), store = make(rows, [p], cache, [*of_another, *answered(THU)])
    assert r["detail"]["rewards"] == {"TIME_REWARD": 4.0} and r["header"]["at"] == THU and list(R.to_ask(data, [p], cache, store)[0]) == [printed, CID]


def test_the_number_of_the_project_is_asked_only_when_the_printed_one_does_not_help():
    p, cache = held_case()
    rows, new = [row("11512009", CHANGE)], "11512009"
    for answers, numbers in (([], [new]), (numbered(answered(MON), new), [new]), ([P.record(new, "top", [], MON)], [new, CID])):
        data, _, store = make(rows, [p], cache, answers)
        assert list(R.to_ask(data, [p], cache, store)[0]) == numbers
    both = [*numbered(answered(MON), new), *answered(THU, "無")]                             # the city emptied the old number
    assert one(rows, [p], cache, both)["detail"]["plan"] == {"Base_Area": 15.0} and one(rows, [p], cache, both)["header"]["text"] == REVIEW


def test_a_held_case_that_is_closed_uses_the_newer_word_too():
    """Its old answer is not compared with the list of today, as for a unit."""
    p, cache = held_case(status="事業計畫階段─自行撤回")
    r = one([row(CID, CHANGE, "業經本府駁回")], [p], cache, answered(MON))
    assert r["header"] == {"state": "phrase", "text": "事業計畫階段─自行撤回", "at": WED, "differs": True} and "detail" not in r
    p, cache = held_case(at=MON)
    r = one([row(CID, CHANGE, "業經本府駁回")], [p], cache, answered(THU, "事業計畫階段─自行撤回"))
    assert r["header"] == {"state": "phrase", "text": "事業計畫階段─自行撤回", "at": THU}


# ── open is what one of the two pages calls open ─────────────────────────────

def test_a_case_that_only_the_platform_calls_open_has_its_data_and_keeps_its_group():
    p, cache = held_case()                                  # 11506010 of 延吉85: the list prints 其他
    r = one([row(CID, CHANGE, "其他")], [p], cache)
    assert r["group"] == "none" and r["status"] == "其他" and r["step"] == "" and r["detail"]["plan"] == {"Base_Area": "12.0"} and "differs" not in r["header"]


@pytest.mark.parametrize("listed", ["事業計畫階段─業經本府核定", "事業概要階段─業經本府核准", "執行階段_更新案施工中"])
def test_a_case_that_the_list_calls_approved_is_not_open(listed):
    p, cache = held_case()
    assert "detail" not in one([row(CID, CHANGE, listed)], [p], cache, answered(THU))


def test_the_newer_word_of_the_platform_decides():
    rows, (p, cache) = [row(CID, CHANGE, "其他")], held_case()
    assert "detail" not in one(rows, [p], cache, answered(THU, "事業計畫階段─自行撤回"))
    assert "detail" in one(rows, [p], cache, answered(MON, "事業計畫階段─自行撤回"))
    p, cache = held_case(status="事業計畫階段─自行撤回")
    assert "detail" in one(rows, [p], cache, answered(THU)) and "detail" not in one(rows, [p], cache, answered(MON))


def test_the_newest_open_case_is_the_one_that_the_platform_calls_open():
    p, cache = held_case()
    _, recs, _ = make([row("11401001", CHANGE), row(CID, CHANGE, "其他")], [p], cache)
    assert [("detail" in r) for r in recs] == [False, True]
    _, recs, _ = make([row("11401001", CHANGE), row(CID, CHANGE, "其他")], [p], {})
    assert [("detail" in r) for r in recs] == [False, False]                                # nobody asked about either


def test_the_lane_and_the_records_mean_the_same_cases():
    """`to_ask` names the numbers. Of the held ones it says if the cache has the plan and the rewards."""
    p, cache = held_case()
    data, recs, store = make([row(CID, CHANGE, "其他"), row("11409009", name(7)), row("11301001", CHANGE)], [p], cache)
    wanted, held = R.to_ask(data, [p], cache, store)
    assert list(wanted) == [CID, "11409009"] and held == {CID: True} and wanted[CID] == {r["id"] for r in recs if r["case_id"] == CID}
    del cache[p["project_id"]]["rewards"][CID]
    assert R.to_ask(data, [p], cache, store)[1] == {CID: False}
    del cache[p["project_id"]]["case_headers"][CID]
    wanted, held = R.to_ask(data, [p], cache, store)
    assert held == {} and list(wanted) == ["11409009", "11301001"]                          # without a word of the platform 其他 is not open
    assert R.to_ask(data, [p], {}, store) == (wanted, {})


def test_a_unit_whose_closed_case_was_last_seen_open_is_asked_again():
    """Without this, the old answer would call it open for ever."""
    rows = [row(CID, CHANGE, "事業計畫階段─自行撤回")]
    data, _, store = make(rows, answers=answered(MON))
    assert list(R.to_ask(data, [], {}, store)[0]) == [CID]
    data, _, store = make(rows, answers=[*answered(MON), top(CID, CHANGE, "事業計畫階段─自行撤回", THU)])
    assert R.to_ask(data, [], {}, store) == ({}, {})


def test_an_answer_about_another_case_does_not_open_a_case():
    data, _, store = make([row(CID, CHANGE, "其他")], answers=answered(MON, case_name=name(9)))
    assert R.to_ask(data, [], {}, store) == ({}, {})


def test_one_number_of_two_districts_is_held_only_when_the_cache_has_both():
    p, cache = held_case()
    other = row(CID, "擬訂臺北市大同區乙段一小段8地號等3筆土地都市更新事業計畫案", district="大同區")
    data, _, store = make([row(CID, CHANGE), other], [p], cache)
    wanted, held = R.to_ask(data, [p], cache, store)
    assert len(wanted[CID]) == 2 and held == {}


def test_a_part_that_the_cache_lacks_comes_from_the_store():
    """The refresh of a project reads header and dates of an open case, and not always its plan. When the platform was
    asked about it anyway (11510016 of 大安區, 2026-12-25), the page must not say 未讀取."""
    cid = "11510016"
    n = "變更(第二次)臺北市大安區仁愛段五小段480地號等2筆(原1筆)土地都市更新權利變換計畫案"
    p = next(p for p in copy.deepcopy(PROJECTS) if p["project_id"] == "大安區-仁愛段五小段-480地號等2筆")
    refreshed = dict.fromkeys(CACHE_AT, "2026-12-30T00:30:00+08:00")
    entry = {"case_headers": {cid: {"NAME": "權利變換計畫階段─業已提出申請審查"}}, "case_milestones": {cid: {"申請權變日期": "2026/10/13"}},
             "last_answered": refreshed}
    at = {a["what"]: a["at"] for a in frozen(cid)}
    dataset, _, _ = make([row(cid, n, district="大安區")], [p])
    dataset["applications"][0]["placement"].update(action="unit", project_id=p["project_id"])
    store = P.Store([json.dumps(a, ensure_ascii=False) for a in frozen(cid)])
    (r,) = R.records(dataset, [p], {p["project_id"]: entry}, store)
    assert r["header"]["at"] == refreshed["headers"] and r["detail"]["dates"] == {"申請權變日期": "2026-10-13"}
    assert r["detail"]["plan"]["Base_Area"] == 1800.0 and r["detail"]["rewards"]["TIME_REWARD"] == 630.95
    assert r["detail"]["read"] == {"dates": refreshed["dates"], "plan": at["third"], "rewards": at["fourth"]} and r["detail"]["at"] == at["third"]
    other = P.Store([json.dumps(a, ensure_ascii=False).replace("仁愛段五小段480", "仁愛段六小段48") for a in frozen(cid)])
    (r,) = R.records(dataset, [p], {p["project_id"]: entry}, other)
    assert r["detail"]["plan"] is None and r["detail"]["rewards"] is None and "platform_note" not in r


# ── where it stands ──────────────────────────────────────────────────────────

# ── part 1 of the user's points of 2026-12-30 (one-form-for-every-row) ──────

def test_the_record_names_what_the_platform_states_otherwise():
    said = lambda **kw: one([row("11409001", name())], answers=[top("11409001", name(), **kw)])
    r = said(EXE_NAME="乙建設股份有限公司", PLACE="另一街廓", app_name="王小明")
    assert (r["applicant"], r["platform_applicant"], r["place"], r["platform_place"]) == ("甲建設股份有限公司", "乙建設股份有限公司", "某街廓", "另一街廓")
    assert "王小明" not in json.dumps(r, ensure_ascii=False), "the applicant of an outline is often a private person"
    for same in ({"EXE_NAME": "甲建設股份有限公司", "PLACE": "某街廓"}, {"EXE_NAME": " 甲建設股份有限公司", "PLACE": "某 街廓"}, {"EXE_NAME": "", "PLACE": None}, {}):
        assert not {"platform_applicant", "platform_place"} & set(said(**same)), same


def test_an_answer_about_another_case_states_nothing_about_this_one():
    r = one([row("11409001", name())], answers=[top("11409001", name(parcel=99), EXE_NAME="乙建設股份有限公司", PLACE="另一街廓")])
    assert r["platform_note"] == "other_case" and not {"platform_applicant", "platform_place"} & set(r)


def zone(cid, tail, status=REVIEW, **kw):
    return row(cid, name(verb="變更") + tail, status, **kw)


def answers_of(cid, tail):
    return [top(cid, name(verb="變更") + tail), P.record(cid, "third", {"Base_Area": 15.0}, THU)]


def test_each_open_zone_that_somebody_read_has_its_data():
    """11508022 and 11508023: only the newest one had `detail`, and the page said that nobody had read the other one."""
    rows = [zone("11508022", "-A區"), zone("11508023", "-B區"), zone("11508024", "-C區")]
    data, recs, store = make(rows, answers=[*answers_of("11508022", "-A區"), *answers_of("11508024", "-C區")])
    assert {r["case_id"]: "detail" in r for r in recs} == {"11508022": True, "11508023": False, "11508024": True}
    assert next(r for r in recs if r["case_id"] == "11508022")["detail"]["plan"] == {"Base_Area": 15.0}
    assert list(R.to_ask(data, [], {}, store)[0]) == ["11508024"], "the lane asks no question more"


def test_a_zone_that_the_link_cache_holds():
    p, cache = held_case()
    p["links"]["candidate_names"] = {CID: CHANGE + "-A區"}
    _, recs, _ = make([zone(CID, "-A區"), zone("11412002", "-B區")], [p], cache)
    assert {r["case_id"]: "detail" in r for r in recs} == {CID: True, "11412002": False}


@pytest.mark.parametrize("older", [row("11412001", name(verb="變更")), row("11412001", name(verb="變更", plan=PLAN) + "-A區"), row("11412001", name(verb="變更", count=6) + "-A區"),
                                   zone("11412001", "-B區"), zone("11412001", "-A區", "事業計畫及權利變換計畫階段─實施者自行撤回")])
def test_what_is_no_other_zone_of_the_newest_open_case(older):
    """No zone, another kind of plan, other land, the same zone, and a closed case."""
    _, recs, _ = make([older, zone("11412002", "-B區")], answers=[top("11412001", older.case_name, older.status), *answers_of("11412002", "-B區")])
    assert {r["case_id"]: "detail" in r for r in recs} == {"11412001": False, "11412002": True}


def test_the_record_does_not_say_which_circle_draws_it():
    p = project(on_row=("10901001",), held={"10901001": name()})
    data, recs, _ = make([row("10901001", name(), APPROVED), row("11412001", name(verb="變更"))], [p])
    assert all(r["project_id"] == p["project_id"] for r in recs)
    assert not {"on", "late", "project_uid"} & {k for r in recs for k in r}


def test_a_corrected_number_is_one_application_with_both_numbers():
    n = name(verb="變更")
    p = project(held={"11410001": n}, orphans=("11410001",))
    data, (r,), _ = make([row("11410009", n)], [p])
    assert (r["case_id"], r["printed_as"], r["project_id"]) == ("11410001", "11410009", p["project_id"]) and "known_as" not in r


def test_two_numbers_with_one_name_that_the_list_prints_both():
    n = name(verb="變更")
    p = project(held={"11410001": n}, orphans=("11410001",))
    data, recs, _ = make([row("11410001", n), row("11410009", n)], [p])
    by = {r["case_id"]: r for r in recs}
    assert set(by) == {"11410001", "11410009"} and by["11410009"]["known_as"] == ["11410001"] and "printed_as" not in by["11410009"]


def test_two_new_numbers_never_take_the_same_old_one():
    n = name(verb="變更")
    p = project(held={"11410001": n}, orphans=("11410001",))
    data, recs, _ = make([row("11410008", n), row("11410009", n)], [p])
    assert {r["case_id"] for r in recs} == {"11410008", "11410009"} and not any("printed_as" in r for r in recs)


def test_the_old_number_that_names_another_case_of_the_district_is_not_taken():
    n = name(verb="變更")
    p = project(held={"11410001": n}, orphans=("11410001",))
    data, recs, _ = make([row("11410001", name(parcel=77)), row("11410009", n)], [p])
    assert R.problems(data, [p], recs, R.document(data, [p], recs)) == [] and {r["case_id"] for r in recs} == {"11410001", "11410009"}


def test_one_number_of_two_districts():
    other = "擬訂臺北市信義區乙段二小段7地號等3筆土地都市更新事業計畫案"
    data, recs, _ = make([row("11410001", name()), row("11410001", other, district="信義區")])
    assert [r["conflict"] for r in recs] == [[other], [name()]] and len({r["id"] for r in recs}) == 2


def test_a_case_for_a_person():
    """The land fits two projects. Both hold the number and none draws it, so it has a row of its own."""
    n = name(1, 5, verb="變更")
    twins = [project(1, 5, held={"11410001": n}), {**project(1, 5, held={"11410001": n}), "project_id": "中山區-甲段一小段-1地號等6筆"}]
    data, (r,), _ = make([row("11410001", n)], twins)
    assert r["why"] == "地號同時符合 2 個單元" and r["fits"] == r["held_by"] == [p["project_id"] for p in twins] and "project_id" not in r
    twins[0]["nodes"][0]["links"]["taipei"] = ["11410001"]                               # one of them draws it on a gazette row
    data, (r,), _ = make([row("11410001", n)], twins)
    assert r["project_id"] == twins[0]["project_id"] and "why" in r and "held_by" not in r


def test_every_reason_for_a_person_has_words_for_the_reader():
    source = "".join(Path(m.__file__).read_text(encoding="utf-8") for m in (D, pending))
    found = re.findall(r'Placement\("person", f?"([^"]+)"', source) + re.findall(r'else "(the identity ledger holds[^"]+)"', source)
    assert len(found) >= 6
    for reason in found:
        said = R.why(re.sub(r"\{len\(fits\)\}", "3", re.sub(r"\{[a-z._]+\}", "x", reason)))
        assert said != R.WHY_OTHER and not re.search(r"[A-Za-z]{2}", said), reason
    assert R.why("a new reason of the code") == R.WHY_OTHER


# ── the file: each application once ──────────────────────────────────────────

ROWS = [A.DistrictRow(*r) for r in json.loads((Path(__file__).parent / "fixtures" / "application_units.json").read_text(encoding="utf-8"))["rows"]]


def fixture_file(projects=PROJECTS, rows=ROWS):
    data, recs, _ = make(rows, projects)
    return data, recs, R.document(data, projects, recs)


def keys(records):
    return {(r["case_id"], r["district"]) for r in records}


def test_without_applications_in_the_payload_the_file_holds_all():
    data, recs, doc = fixture_file()
    assert len(doc["applications"]) == len(data["applications"]) == len(keys(doc["applications"])) and R.problems(data, PROJECTS, recs, doc) == []
    members = [i for u in doc["units"] for i in u["members"]]
    assert len(members) == len(set(members)) and set(members) == {r["id"] for r in recs if "project_id" not in r}
    assert doc["observed_at"] == READ_AT and doc["counts"] == data["counts"] and doc["steps"] == list(A.UNDER_REVIEW)


def test_what_the_payload_holds_is_not_in_the_file():
    data, recs, _ = fixture_file()
    projects = copy.deepcopy(PROJECTS)
    mine = [r for r in recs if r.get("project_id") == projects[0]["project_id"]] or [r for r in recs if "project_id" in r]
    p = next(p for p in projects if p["project_id"] == mine[0]["project_id"])
    p["links"]["applications"] = [mine[0]]
    doc = R.document(data, projects, recs)
    assert keys(doc["applications"]) == keys(recs) - keys([mine[0]]) and R.problems(data, projects, recs, doc) == []


def test_a_corrected_number_that_the_payload_holds_already_is_not_missing():
    n = name(verb="變更")
    p = project(held={"11410001": n}, orphans=("11410001",))
    p["links"]["applications"] = [{"id": "a-old", "case_id": "11410001", "district": "中山區"}]
    data, recs, _ = make([row("11410009", n)], [p])
    doc = R.document(data, [p], recs)
    assert doc["applications"] == [] and R.problems(data, [p], recs, doc) == []


@pytest.mark.parametrize("break_it,word", [
    (lambda d: d["applications"].pop(), "missing"), (lambda d: d["applications"].append(d["applications"][0]), "twice"),
    (lambda d: next(u for u in d["units"])["members"].append("a-ghost"), "a-ghost"), (lambda d: d["units"].pop(), "unit"),
    (lambda d: d["units"].append(d["units"][0]), "unit"), (lambda d: d["applications"][0].update(case_id="00000000"), "missing")])
def test_a_wrong_file_is_named(break_it, word):
    data, recs, doc = fixture_file()
    doc = copy.deepcopy(doc)
    break_it(doc)
    found = R.problems(data, PROJECTS, recs, doc)
    assert found and any(word in x for x in found)


def test_a_record_that_was_never_made_is_named():
    data, recs, _ = fixture_file()
    assert R.problems(data, PROJECTS, recs[1:], R.document(data, PROJECTS, recs[1:]))


def test_one_line_for_each_application_in_an_order_that_the_pages_do_not_change():
    data, _, doc = fixture_file()
    text = R.data_file(doc)
    assert R.parse(text) == doc and text.isascii() is False and "\r" not in text and text.endswith("]};\n")
    lines = text.splitlines()
    for a in doc["applications"]:
        assert sum(f'"id":"{a["id"]}"' in line and line.startswith('{"id"') for line in lines) == 1
    _, _, other = fixture_file(rows=ROWS[::-1])
    assert R.data_file({**other, "units": []}) == R.data_file({**doc, "units": []})
    assert {json.dumps(u, sort_keys=True) for u in other["units"]} == {json.dumps(u, sort_keys=True) for u in doc["units"]}


def test_the_stamp_names_the_file():
    import hashlib
    text = R.data_file(fixture_file()[2])
    stamp = R.stamp_file(text, observed_at=READ_AT, confirmed_at="2026-12-26T03:00:40+08:00")
    assert stamp.startswith("window.APPLICATIONS_STAMP = ") and json.loads(stamp[len("window.APPLICATIONS_STAMP = "):].rstrip().rstrip(";")) == {
        "schema_version": R.SCHEMA_VERSION, "confirmed_at": "2026-12-26T03:00:40+08:00", "observed_at": READ_AT,
        "data_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}


def test_the_same_inputs_give_the_same_records():
    data, recs, store = make(ROWS, PROJECTS)
    before = copy.deepcopy((data, PROJECTS))
    assert R.records(data, PROJECTS, {}, store) == recs and (data, PROJECTS) == before


# ── the page reads it ────────────────────────────────────────────────────────

@pytest.mark.skipif(not shutil.which("node"), reason="node not available")
def test_the_page_shows_each_application_once(tmp_path):
    """The real code of the viewer, with a file of this module and a payload that holds no application."""
    p, q = project(1, held={"11410001": name(verb="變更")}, orphans=("11410001",)), project(2, on_row=("10901001",), held={"10901001": name(2)})
    for x in (p, q):
        n = x["nodes"][0]
        n.update(stage="新訂", track="事業計畫", is_current=True, area="", section="甲段一小段")
        x.update(name=n["case_name"], district="中山區", section="甲段一小段", implementer="甲建設股份有限公司", edges=[])
        x["links"]["taipei"] = n["links"]["taipei"]
    payload = {"schema_version": 2, "generated_at": READ_AT, "published_date": "2026-12-17", "counts": {"projects": 2, "records": 2}, "projects": [p, q]}
    rows = [row("11410009", name(verb="變更")), row("10901001", name(2), REVIEW), row("11412001", name(3)), row("11411001", name(3), "自行撤回"),
            row("11412002", name(2, verb="變更"))]
    data, recs, _ = make(rows, [p, q], answers=[top("11412001", name(3), **DATES)])
    doc = R.document(data, [p, q], recs)
    assert links.derive_track_from_case_name(name()) == "事業計畫、權利變換"
    page = Page(tmp_path)
    stamp = {"schema_version": 1, "confirmed_at": READ_AT, "observed_at": READ_AT, "data_sha256": "x"}
    shown = page("""return page.rows();""", projects=payload, applications=doc, stamp=stamp)
    text = json.dumps(shown, ensure_ascii=False)
    assert "中山區甲段一小段3地號等5筆" in text and "申請計畫日期 2025-01-02" in text
    detail = page.detail(p["project_id"], projects=payload, applications=doc, stamp=stamp)
    assert "更新審議辦理情形印為 11410009" in json.dumps(detail, ensure_ascii=False)
    late = page.detail(q["project_id"], projects=payload, applications=doc, stamp=stamp)
    assert "核定表已列" in json.dumps(late, ensure_ascii=False) and "11412002" in json.dumps(late, ensure_ascii=False)
