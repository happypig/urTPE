# -*- coding: utf-8 -*-
"""Which cases the case platform is asked about, and whose answer it is (openspec applications-publication, part A;
platform-answers-of-projects).

`fixtures/platform_answers.jsonl` holds real answers of 2026-12-25, in the form of the file that became the first store.
No count of live data is pinned (U-D12)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from urtpe import platform_answers as P

FROZEN = (Path(__file__).parent / "fixtures" / "platform_answers.jsonl").read_text(encoding="utf-8").splitlines()
DAY1, DAY2, DAY3 = (f"2026-12-{d}T03:01:00+08:00" for d in (26, 27, 28))


def line(case_id, what="top", at=DAY1, row=None, status="甲"):
    row = {"CASE_ID": case_id, "CASE_NAME": "某案", "NAME": status} if row is None and what == "top" else {} if row is None else row
    return json.dumps(P.record(case_id, what, row, at), ensure_ascii=False)


def asked(case_id, at=DAY1, status="甲"):
    return [line(case_id, w, at, status=status) for w in P.QUESTIONS]


def store(*lines):
    return P.Store([x for found in lines for x in ([found] if isinstance(found, str) else found)])


# ── what the city answered ───────────────────────────────────────────────────

def test_the_row_of_the_city_is_kept_as_it_is():
    body = '[{"CASE_ID": "11512009", "NAME": "業已提出申請審查", "x": 0.0, "empty": ""}]'
    assert P.answer_of(body, "top", "11512009")[0] == {"CASE_ID": "11512009", "NAME": "業已提出申請審查", "x": 0.0, "empty": ""}


@pytest.mark.parametrize("what", P.QUESTIONS)
def test_an_empty_list_is_an_answer(what):
    assert P.answer_of("[]", what, "11303011")[0] == []


def test_a_number_that_the_city_prints_without_its_zero_is_the_same():
    assert P.answer_of('[{"CASE_ID": "9908111"}]', "top", "09908111")[0]


@pytest.mark.parametrize("body", ["", "<html>Request Rejected</html>", '"text"', "7", "null", '["x"]', '[{"CASE_ID": "11512008"}]', '[{"NAME": "a"}]', "{}"])
def test_what_is_no_answer_about_this_case(body):
    with pytest.raises(P.NotAnAnswer):
        P.answer_of(body, "top", "11512009")


def test_the_other_questions_name_no_number():
    assert P.answer_of('[{"Base_Area": 1.0}]', "third", "11512009")[0] == {"Base_Area": 1.0}


def test_a_second_row_is_kept_beside_the_first():
    """The recorded file of 2026-12-25 kept the first row only."""
    row, more = P.answer_of('[{"CASE_ID": "11512009"}, {"CASE_ID": "11512009", "NAME": "乙"}]', "top", "11512009")
    kept = P.record("11512009", "top", row, DAY1, more)
    assert kept["row"] == {"CASE_ID": "11512009"} and kept["more"] == [{"CASE_ID": "11512009", "NAME": "乙"}]
    assert "more" not in P.record("11512009", "top", row, DAY1) and store(json.dumps(kept)).unreadable == 0


A, B, C = ({"uro_chk_date": d, "n": 0.0} for d in ("2026/01/05", "2026/02/06", ""))


@pytest.mark.parametrize("rows,more", [
    ([A, A, A], None), ([A, B, A, B, C, A], [B, C]), ([A, A, B, B], [B]), ([A, dict(reversed(A.items()))], None),
    ([A, {**A, "n": 0}], [{**A, "n": 0}]), ([{"n": 1}, {"n": True}, {"n": 1}], [{"n": True}]), ([[]], None)],
    ids=["one row again and again", "two others", "one other", "another order of the fields", "0.0 and 0", "1 and true", "nothing"])
def test_a_repeated_row_is_kept_once(rows, more):
    """On 2026-12-27 the city sent one `second` row up to 589 times, and one night added 1.3 MB to the store.
    Compared as text: for Python 0.0 == 0 and 1 == True."""
    kept = P.record("11512009", "second", rows[0], DAY1, rows[1:])
    assert json.dumps(kept["row"]) == json.dumps(rows[0]) and json.dumps(kept.get("more")) == json.dumps(more)


def test_an_old_line_with_repeated_rows_is_still_an_answer():
    """The lines that were written before the correction stay as they are."""
    old = json.dumps({**json.loads(line("11512009", "second", row=A)), "more": [A] * 5})
    s = store(line("11512009"), old)
    assert s.unreadable == 0 and s.newest("11512009", "second").row == A and s.follow_ups("11512009") == ("third", "fourth")


# ── the store ────────────────────────────────────────────────────────────────

def test_the_recorded_file_is_a_store_as_it_is():
    s = P.Store(FROZEN)
    assert s.unreadable == 0 and s.follow_ups("11408023") == ()
    top = s.newest("11408023", "top")
    assert top.row["CASE_NAME"].startswith("擬訂臺北市北投區開明段") and top.at.startswith("2026-12-25T01:") and top.at.endswith("+08:00")
    assert s.newest("11303011", "top").row == [] and s.newest("11408023", "fifth") is None and s.newest("99999999", "top") is None


def test_the_newest_answer_counts_also_when_a_file_was_joined_in_another_order():
    s = store(line("11512009", at=DAY2, status="乙"), line("11512009", at=DAY1))
    assert s.newest("11512009", "top").row["NAME"] == "乙" and s.changed_at("11512009") == DAY2


@pytest.mark.parametrize("bad", [
    '{"cut', "[]", "7", '{"id": "11512009", "what": "top", "row": {}}', line("11512009").replace(DAY1, "yesterday"),
    line("11512009").replace("+08:00", ""), line("11512009").replace('"top"', '"fifth"'), line("11512009").replace("11512009", "1151200"),
    line("11512009").replace('"CASE_ID": "11512009"', '"CASE_ID": "11512008"'), line("11512009", row="x"), line("11512009", row=["x"])])
def test_a_line_that_cannot_be_used_is_counted_and_hides_no_other(bad):
    s = store(line("11512008"), bad, line("11512007"))
    assert s.unreadable == 1 and s.newest("11512008", "top") and s.newest("11512007", "top") and s.newest("11512009", "top") is None


def test_an_empty_line_is_no_damage():
    assert store("", line("11512009"), "  ").unreadable == 0


# ── which question follows ───────────────────────────────────────────────────

def test_the_other_questions_follow_when_they_were_never_read():
    assert store(line("11512009")).follow_ups("11512009") == ("second", "third", "fourth")
    assert store(line("11512009"), line("11512009", "second")).follow_ups("11512009") == ("third", "fourth")


def test_nothing_follows_when_the_first_answer_did_not_change():
    s = store(asked("11512009"), line("11512009", at=DAY2))
    assert s.follow_ups("11512009") == () and s.changed_at("11512009") == DAY1 and s.newest("11512009", "top").at == DAY2


def test_a_changed_first_answer_asks_the_others_again():
    s = store(asked("11512009"), line("11512009", at=DAY2, status="乙"))
    assert s.follow_ups("11512009") == ("second", "third", "fourth")


def test_a_run_that_stopped_between_two_questions_loses_nothing():
    """The first answer changed on day 2 and the run ended. On day 3 it is the same as the kept one."""
    s = store(asked("11512009"), line("11512009", at=DAY2, status="乙"), line("11512009", "second", DAY2),
              line("11512009", at=DAY3, status="乙"))
    assert s.follow_ups("11512009") == ("third", "fourth")


def test_the_order_of_the_fields_is_no_change():
    s = store(asked("11512009"), line("11512009", at=DAY2, row={"NAME": "甲", "CASE_NAME": "某案", "CASE_ID": "11512009"}))
    assert s.follow_ups("11512009") == ()


def test_an_unknown_number_has_no_other_questions_until_the_city_knows_it():
    s = store(line("11303011", row=[]))
    assert s.follow_ups("11303011") == ()
    s.add(P.record("11303011", "top", {"CASE_ID": "11303011", "NAME": "甲"}, DAY2))
    assert s.follow_ups("11303011") == ("second", "third", "fourth")


# ── which cases are due ──────────────────────────────────────────────────────

IDS = [f"115120{i:02d}" for i in range(30, 9, -1)]          # 21 numbers, the newest first
WANTED = {i: {"a-" + i} for i in IDS}


def test_a_case_without_an_answer_comes_first():
    s = store(*(asked(i) for i in IDS if i not in ("11512015", "11512020")))
    assert P.due(WANTED, s, {})[:2] == ["11512020", "11512015"]


def test_an_unknown_number_is_not_first_again_on_the_next_day():
    s = store(line("11512015", at=DAY2, row=[]), *(asked(i) for i in IDS if i != "11512015"))
    assert "11512015" not in P.due(WANTED, s, {})


def test_a_case_whose_other_questions_are_open_comes_before_the_quota():
    s = store(*(asked(i) for i in IDS), line("11512030", at=DAY2, status="乙"))
    assert P.due(WANTED, s, {})[0] == "11512030"


def test_a_changed_row_comes_next_until_the_case_was_asked():
    s = store(*(asked(i) for i in IDS if i != "11512011"))
    changed = {"a-11512013": DAY2, "a-11512012": "2026-12-25T03:00:00+08:00", "a-other": DAY2}
    assert P.due(WANTED, s, changed)[:2] == ["11512011", "11512013"]
    # the run of day 2 did not reach it, and its row did not change again
    s.add(P.record("11512011", "top", {"CASE_ID": "11512011"}, DAY2))
    assert "11512013" in P.due(WANTED, s, changed)[:2]
    s.add(json.loads(line("11512013", at=DAY3)))
    assert P.due(WANTED, s, changed)[0] != "11512013"


def test_the_quota_is_one_seventh_and_the_oldest_answers_come_first():
    old = ["11512014", "11512016"]
    s = P.Store([x for i in IDS for x in asked(i, DAY1 if i in old else DAY2)])
    assert P.due(WANTED, s, {}) == ["11512016", "11512014", IDS[0]]            # 3 of 21


def test_answers_of_one_day_do_not_come_due_together():
    """The first store has one date. After any time, a day asks one seventh of it."""
    s = store(*(asked(i, "2026-01-01T03:00:00+08:00") for i in IDS))
    seen = []
    for day in range(1, 8):
        found = P.due(WANTED, s, {})
        assert len(found) == 3
        seen += found
        for i in found:
            s.add(json.loads(line(i, at=f"2026-12-0{day}T03:00:00+08:00")))
    assert sorted(seen) == sorted(IDS)


# ── the first round of the cases of the projects (platform-answers-of-projects, board step 26) ──

HELD = [f"114{m:02d}{i:03d}" for m in (12, 11) for i in range(29, 1, -1)]        # 56 numbers, the newest first
MANY = {**WANTED, **{i: {"a-" + i} for i in HELD}}
BARE = HELD[40:46]                                                              # the cache has no plan of these
IN_CACHE = {i: i not in BARE for i in HELD}


def test_a_night_asks_twenty_held_cases_and_first_the_ones_without_a_plan():
    s = store(*(asked(i) for i in IDS))
    found = P.due(MANY, s, {}, IN_CACHE)
    assert found[:6] == BARE and found[6:20] == HELD[:14] and P.FIRST_ROUND == 20
    assert found[20:] == IDS[:11] and len(MANY) == 77                            # and then one seventh of all


def test_a_case_that_nobody_holds_stands_before_the_first_round_and_outside_its_limit():
    s = store(*(asked(i) for i in IDS if i != "11512015"), line("11512020", at=DAY2, status="乙"))
    found = P.due(MANY, s, {}, IN_CACHE)
    assert found[:2] == ["11512020", "11512015"] and found[2:22] == [*BARE, *HELD[:14]]


def test_the_first_round_stands_before_the_changed_cases():
    s = store(*(asked(i) for i in IDS))
    found = P.due(MANY, s, {"a-11512011": DAY2, "a-" + HELD[50]: DAY2}, IN_CACHE)
    assert found[20] == "11512011" and HELD[50] not in found                     # a case that waits for its first turn is not "changed"


def test_a_case_of_the_first_round_that_was_cut_comes_first_on_the_next_night():
    s = store(*(asked(i) for i in IDS), line(BARE[0], at=DAY2))                  # one of its four questions
    found = P.due(MANY, s, {}, IN_CACHE)
    assert found[0] == BARE[0] and found[1:21] == [*BARE[1:], *HELD[:15]]


def test_the_first_round_ends_and_each_case_then_has_its_turn_once_in_seven_nights():
    s, nights = store(*(asked(i) for i in IDS)), []
    for day in range(1, 18):
        found = P.due(MANY, s, {}, IN_CACHE)
        nights.append((found, sum(4 if s.newest(i, "top") is None else 1 for i in found)))
        for i in found:
            for x in asked(i, at=f"2027-01-{day:02d}T03:00:00+08:00"):
                s.add(json.loads(x))
    new = [len([i for i in found if i in HELD and all(i not in n for n, _ in nights[:k])]) for k, (found, _) in enumerate(nights)]
    assert new[:4] == [20, 20, 16, 0] and max(q for _, q in nights) == 20 * 4 + 11
    assert sorted(i for found, _ in nights[3:10] for i in found) == sorted(MANY) and all(q == 11 for _, q in nights[3:])


def test_a_held_case_without_an_answer_is_new_when_the_cache_loses_it():
    s = store(*(asked(i) for i in IDS))
    assert P.due(MANY, s, {}, {i: v for i, v in IN_CACHE.items() if i != HELD[55]})[0] == HELD[55]


def test_a_day_asks_each_case_once_and_no_case_that_nobody_wants():
    s = store(asked("11512030"), asked("10000001"))
    found = P.due(WANTED, s, {"a-11512030": DAY2, "a-10000001": DAY2})
    assert len(found) == len(set(found)) == len(IDS) and "10000001" not in found
    assert P.due({}, s, {}) == []


def test_the_newest_change_of_each_application():
    batches = [{"to_observed_at": DAY1, "changes": [{"application_id": "a", "kind": "new"}, {"application_id": "b", "kind": "changed"}]},
               {"to_observed_at": DAY2, "changes": [{"application_id": "b", "kind": "changed"}, {"application_id": "c", "kind": "gone"}]},
               {"changes": [{"application_id": "a"}]}, {"to_observed_at": DAY3, "changes": None}, {"to_observed_at": DAY3, "changes": ["x"]}]
    assert P.last_changes(batches) == {"a": DAY1, "b": DAY2, "c": DAY2}


# ── which cases anybody wants ────────────────────────────────────────────────

def app(case_id, district="大同區", review=True, action="pending", project="", name="某案"):
    return {"application_id": f"a-{case_id}-{district}", "case_id": case_id, "district": district, "under_review": review, "case_name": name,
            "placement": {"action": action, "project_id": project}}


def dataset(*units, others=()):
    return {"applications": [*(a for u in units for a in u), *others], "pending_units": [{"members": [a["application_id"] for a in u]} for u in units]}


def test_a_unit_asks_about_its_newest_open_case():
    d = dataset([app("11410001"), app("11509001"), app("11512001", review=False)], [app("11303011", review=False)])
    assert P.wanted(d, []) == {"11509001": {"a-11509001-大同區"}}


def test_the_newest_case_is_not_the_largest_number():
    """20120612 is a printed number of another form."""
    assert list(P.wanted(dataset([app("20120612"), app("11509001"), app("09908111")]), [])) == ["11509001"]


def test_one_number_of_two_districts_is_one_question_for_both():
    d = dataset([app("11510016")], [app("11510016", "信義區")])
    assert P.wanted(d, []) == {"11510016": {"a-11510016-大同區", "a-11510016-信義區"}}


def test_a_case_for_a_person_is_asked_about():
    assert list(P.wanted(dataset(others=[app("11509014", action="person"), app("11509011", action="person", review=False)]), [])) == ["11509014"]


PROJECT = {"project_id": "大同區-甲", "nodes": [{"links": {"taipei": ["11301001"]}}, {"links": {}}, {}]}


def test_a_project_is_asked_about_its_newest_open_case():
    """Until step 26 a case that the link cache held was left out, and its status got as old as the last refresh."""
    mine = [app(i, action="unit", project="大同區-甲") for i in ("11301001", "11410001", "11509001")]
    assert P.wanted(dataset(others=mine), [PROJECT]) == {"11509001": {"a-11509001-大同區"}}


@pytest.mark.parametrize("word", [
    "事業計畫階段─業已提出申請審查", "業申請幹事會審查", "事業計畫及權利變換計畫階段─申請報府核定中", "業經審議會審議通過", "業已辨理聽證",
    "業已函請實施者第二次補正", "實施者已完成第一次補正", "審查中"])
def test_a_step_before_a_decision_is_open(word):
    """The platform has steps that the list of the city does not have (補正), so the ends are named and not the steps."""
    assert P.is_open(word)


@pytest.mark.parametrize("word", [
    "", "無", "其他", "事業計畫階段─實施者自行撤回", "申請人自行撤回", "業經本府駁回", "事業概要階段─事業概要業已失效", "業經本府撤銷核准", "業經本府核定",
    "事業概要階段─業經本府核准", "執行階段_更新案施工中", "執行階段_更新案已完工", "執行階段_更新案完成成果備查",
    "已核准", "已核定", "已完工", "完成成果備查", "施工中", "自行撤回", "已失效", "已駁回", "已撤銷"])
def test_an_end_or_no_word_is_not_open(word):
    """The last nine are the short words of the link cache."""
    assert not P.is_open(word)


def test_a_case_that_only_the_platform_calls_open():
    """11506010 of 延吉85: the list prints 其他, and the platform 業已提出申請審查."""
    other = app("11509001", action="unit", project="大同區-甲", review=False)
    older = app("11410001", action="unit", project="大同區-甲")
    unit = [app("11302001"), app("11402001", review=False)]
    person = app("11403001", action="person", review=False)
    d = dataset(unit, others=[other, older, person])
    assert set(P.wanted(d, [PROJECT])) == {"11410001", "11302001"}
    there = {a["application_id"] for a in (other, unit[1], person)}
    assert list(P.wanted(d, [PROJECT], there)) == ["11509001", "11403001", "11402001"]
    assert set(P.leads(d, [PROJECT], there)) == there


def test_a_case_that_a_gazette_row_holds_is_not_open_for_the_project():
    a = app("11301001", action="unit", project="大同區-甲")
    assert P.wanted(dataset(others=[a]), [PROJECT]) == P.wanted(dataset(others=[a]), [PROJECT], {a["application_id"]}) == {}


def test_a_second_number_of_an_application_is_asked_too():
    a = app("11509011", action="unit", project="大同區-甲")
    assert P.wanted(dataset([app("11509020")], others=[a]), [PROJECT], (), {a["application_id"]: "11510011", "a-other": "11512001"}) == {
        "11510011": {a["application_id"]}, "11509020": {"a-11509020-大同區"}, "11509011": {a["application_id"]}}


def test_an_application_of_the_ledger_without_one_project_is_left_out():
    assert P.wanted(dataset(others=[app("11301001", action="unit", project="")]), [PROJECT]) == {}


def test_the_numbers_come_with_the_newest_first():
    assert list(P.wanted(dataset([app("09908111")], [app("11512001")], [app("10405281")]), [])) == ["11512001", "10405281", "09908111"]


# ── whose answer it is ───────────────────────────────────────────────────────

NAMES = {json.loads(x)["id"]: json.loads(x)["row"]["CASE_NAME"] for x in FROZEN if json.loads(x)["what"] == "top" and json.loads(x)["row"]}


@pytest.mark.parametrize("case_id,printed", [
    ("11509014", "擬訂臺北市大同區圓環段一小段184地號等30筆土地都市更新事業計畫與權利變換計畫案"),                    # 與 and 及
    ("11509013", "擬定臺北市大同區雙連段一小段3地號等44筆土地都市更新事業計畫案"),                                # 擬定 and 擬訂
    ("11412046", "擬訂臺北市北投區振興段二小段60地號等22筆土地都市更新事業計畫及權利變換計畫案"),                      # 57地號等25筆(原60地號等22筆)
    ("11212211", "擬訂臺北市大同區大同段一小段404地號等9筆土地都市更新事業計畫案"),                               # 413(原404)地號
    ("11408023", "擬訂臺北市北投區開明段二小段242地號等 35 筆土地都市更新事業計畫及權利變換計畫案"),
    ("11408023", "擬訂台北市北投區開明段二小段242地號等30筆土地都市更新事業計畫及權利變換計畫案")])
def test_an_answer_for_the_same_land(case_id, printed):
    assert P.same_case(printed, NAMES[case_id])


@pytest.mark.parametrize("case_id,printed", [
    ("11510016", "擬訂臺北市信義區信義段二小段133地號等12筆及信義段三小段4地號1筆土地都市更新事業計畫及權利變換計畫案"),
    ("11509014", "變更(第三次)臺北市松山區寶清段二小段353-2地號等21筆土地都市更新事業計畫及權利變換計畫案(A基地)"),
    ("11509011", "變更臺北市松山區敦化段二小段449-12地號28筆(原25筆)土地都市更新事業計畫及變更(第二次)權利變換計畫案"),
    ("11412046", "擬訂臺北市北投區振興段四小段60地號等22筆土地都市更新事業計畫及權利變換計畫案"),                     # another section
    ("11412046", "擬訂臺北市北投區振興段二小段25地號等22筆土地都市更新事業計畫案"),                               # 25 is a count there
    ("11412046", "擬訂臺北市北投區振興段二小段7地號等25筆土地都市更新事業計畫案"),                                # 7 is a part of 57
    ("11212211", "擬訂臺北市大同區大同段一小段404-1地號等9筆土地都市更新事業計畫案"),
    ("11408023", "516次審議會"), ("11408023", "")])
def test_an_answer_for_another_case(case_id, printed):
    assert not P.same_case(printed, NAMES[case_id])


def test_a_name_without_a_parcel_is_the_same_case_only_when_it_is_equal():
    assert P.same_case("擬訂臺北市某整建住宅更新案", "擬訂臺北市 某整建住宅更新案") and not P.same_case("擬訂臺北市某整建住宅更新案", "變更臺北市某整建住宅更新案")


def test_no_name_of_the_list_fits_the_answer_of_another_number():
    """Real names of the pages of 2026-12-24 against each frozen answer: only its own land fits."""
    rows = json.loads((Path(__file__).parent / "fixtures" / "application_units.json").read_text(encoding="utf-8"))["rows"]
    found = {(r[1], cid) for r in rows for cid, name in NAMES.items() if r[1].zfill(8) != cid and P.same_case(r[2], name)}
    assert found == {("10105031", "11509013"), ("10105030", "11509013")}         # earlier cases of 雙連段一小段3
