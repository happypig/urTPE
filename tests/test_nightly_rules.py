# -*- coding: utf-8 -*-
"""The rules of the nightly city refresh, without I/O: whom to ask tonight, and what the answers may change.

openspec nightly-city-refresh (board step 8), capabilities `nightly-city-refresh` and `asked-payload-publication`. The job
publishes by itself six nights a week, so the rule must refuse whatever a question to the city cannot cause.
"""
from __future__ import annotations

import ast
import copy
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import nightly as N  # noqa: E402

PAIRS = json.loads((ROOT / "tests" / "fixtures" / "asked_payload_pairs.json").read_text(encoding="utf-8"))
MONDAY = date(2027, 1, 11)
WEDNESDAY = MONDAY + timedelta(2)


def at(day, hour=3, minute=30):
    return datetime(day.year, day.month, day.day, hour, minute).astimezone()


def iso(day, **kw):
    return at(day, **kw).isoformat(timespec="seconds")


# --- 1.1 when a project was last asked ------------------------------------------------------------------

LIVE = {"case_milestones": {"11000001": {"核定日期": "2021/01/05"}}}                      # its permit can still change
FINISHED = {**LIVE, "case_schedules": {"11000001": "已完工"}}
OLD, NEW = "2026-12-01T03:00:00+08:00", "2026-12-20T03:00:00+08:00"


@pytest.mark.parametrize("record,result,want", [
    ({"dates": NEW, "headers": OLD, "permits": NEW}, LIVE, OLD),
    ({"dates": NEW, "headers": NEW, "permits": OLD}, LIVE, OLD),
    ({"dates": NEW, "headers": NEW, "permits": OLD}, FINISHED, NEW),                      # nothing in it can still change
    ({"dates": NEW, "headers": NEW}, FINISHED, NEW),
    ({"dates": NEW, "headers": NEW, "permits": NEW, "search": OLD, "national_page": OLD}, LIVE, NEW),
    ({"dates": NEW, "headers": NEW}, LIVE, None),                                         # its permits were never answered
    ({}, LIVE, None),
    ({"search": NEW}, LIVE, None),
], ids=["headers oldest", "permits oldest", "a finished project", "finished without permits", "a search does not count",
        "one source never", "no record", "only a search"])
def test_the_oldest_answer_that_applies_counts(record, result, want):
    assert N.last_asked(record, result) == (datetime.fromisoformat(want) if want else None)


def test_a_time_without_a_zone_is_the_local_time():
    got = N.last_asked({"dates": "2026-12-20T03:00:00", "headers": NEW}, FINISHED)
    assert got == min(datetime(2026, 12, 20, 3).astimezone(), datetime.fromisoformat(NEW))


# --- 1.2 how many projects one night asks ---------------------------------------------------------------

def simulate(times, start, nights, lost=()):
    """Night after night, the longest unasked first. (the numbers, the greatest age in days that a night met)"""
    numbers, worst, day = [], 0, start
    for _ in range(nights):
        while day.weekday() == 2:
            day += timedelta(1)
        times.sort()
        worst = max(worst, (day - times[0].date()).days)
        n = N.number_of_a_night(times, day)
        if day not in lost:
            times[:n] = [at(day)] * n
            numbers.append(n)
        day += timedelta(1)
    return numbers, worst


def spread(count, before):
    """The state after a month of normal nights: `count` projects over the last 24 of them."""
    nights = [before - timedelta(i) for i in range(1, 29) if (before - timedelta(i)).weekday() != 2]
    return [at(nights[i % len(nights)]) for i in range(count)]


def test_a_normal_night_asks_29_of_681():
    numbers, worst = simulate(spread(681, MONDAY), MONDAY, 60)
    assert set(numbers) <= {28, 29} and worst <= 28


@pytest.mark.parametrize("lost", [1, 5])
def test_after_lost_nights_the_number_rises_and_comes_back(lost):
    gone = {MONDAY + timedelta(3 + i) for i in range(lost)}                               # Thursday on, no Wednesday in it
    numbers, _ = simulate(spread(681, MONDAY), MONDAY, 60, lost=gone)
    assert max(numbers[2:]) > 29 and set(numbers[-20:]) <= {28, 29, 30}


def test_projects_that_were_all_asked_on_one_day_do_not_wait_for_the_last_day():
    numbers, worst = simulate([at(date(2026, 12, 25))] * 681, MONDAY, 60)
    assert 60 <= numbers[0] <= 75 and worst <= 28 and max(numbers) <= 75


def test_wednesday_is_no_night():
    """28 days after a Tuesday answer: the last night before it is late is the Tuesday, and no Wednesday counts."""
    asked = MONDAY + timedelta(1) - timedelta(28)                                         # due tomorrow, a Tuesday
    assert N.number_of_a_night([at(asked)] * 10, MONDAY) == 5                             # two nights left
    asked = WEDNESDAY - timedelta(28)                                                     # due on a Wednesday
    assert N.number_of_a_night([at(asked)] * 10, MONDAY) == 5                             # the same two nights


@pytest.mark.parametrize("times,want", [([], 0), ([at(MONDAY)], 1), ([at(MONDAY - timedelta(40))] * 3, 3), ([None] * 4, 4),
                                        ([None, at(MONDAY)], 1)],
                         ids=["none", "one", "late already", "never asked", "one never asked"])
def test_the_edges_of_the_number(times, want):
    assert N.number_of_a_night(times, MONDAY) == want


# --- 1.3 the projects that changed on the district pages ------------------------------------------------

A, B, C = "大安區-測試段一小段-1地號等3筆", "大安區-測試段一小段-2地號等3筆", "松山區-測試段一小段-3地號等3筆"


def project(pid, *cases, district=None):
    return {"project_id": pid, "district": district or pid.split("-")[0], "links": {"taipei": list(cases)},
            "nodes": [{"recno": 1, "district": district or pid.split("-")[0]}]}


def batch(day, *changes):
    return {"to_observed_at": iso(day, hour=3, minute=0), "changes": [
        {"kind": kind, "case_id": case, "district": district, "application_id": case + district} for kind, case, district in changes]}


def test_a_change_after_the_last_answer_comes_first_and_an_older_one_does_not():
    ps = [project(A, "11000001"), project(B, "11000002")]
    batches = [batch(MONDAY, ("changed", "11000001", "大安區"), ("changed", "11000002", "大安區"))]
    asked = {A: at(MONDAY - timedelta(1)), B: at(MONDAY, hour=4)}
    assert N.changed_projects(batches, ps, asked) == [A]


def test_the_line_that_the_pending_lane_writes_names_the_project():
    """The batches of the other tests are written by hand. This one comes from the real writer, so that its form and this reader
    cannot part: the live log did not exist yet when the job was written (2026-12-29)."""
    from urtpe import applications, pending_daily
    rows = [applications.DistrictRow("大安區", number, "擬訂臺北市大安區復興段一小段%d地號等3筆土地都市更新事業計畫案" % land, "", "甲公司", "審議中")
            for number, land in (("11000001", 10), ("11000002", 20))]
    later = [rows[0]._replace(status="已核定"), rows[1]]
    line = json.dumps(pending_daily.batch({"file": "a.json", "observed_at": iso(MONDAY - timedelta(1))}, {"file": "b.json", "observed_at": iso(MONDAY, hour=3)},
                                          pending_daily.compare(rows, later)), ensure_ascii=False)
    batches, problem = N.read_changes(line + "\n")
    ps = [project(A, "11000001"), project(B, "11000002")]
    assert problem == "" and N.changed_projects(batches, ps, {A: at(MONDAY - timedelta(2)), B: at(MONDAY - timedelta(2))}) == [A]


def test_a_project_that_was_never_asked_counts_as_asked_before_the_change():
    assert N.changed_projects([batch(MONDAY, ("gone", "11000001", "大安區"))], [project(A, "11000001")], {A: None}) == [A]


def test_the_number_and_the_district_name_a_case():
    ps = [project(A, "11000001"), project(C, "11000001")]
    asked = {A: at(MONDAY - timedelta(9)), C: at(MONDAY - timedelta(9))}
    assert N.changed_projects([batch(MONDAY, ("changed", "11000001", "大安區"))], ps, asked) == [A]


def test_a_number_without_its_leading_zero_is_the_same_case():
    ps = [project(A, "09810123")]
    assert N.changed_projects([batch(MONDAY, ("changed", "9810123", "大安區"))], ps, {A: None}) == [A]


def test_each_holder_comes_and_a_case_that_nobody_holds_does_not():
    ps = [project(A, "11000001"), project(B, "11000001")]
    batches = [batch(MONDAY, ("new", "11599999", "大安區"), ("changed", "11000001", "大安區"))]
    assert N.changed_projects(batches, ps, {A: None, B: None}) == [A, B]


def test_a_case_that_only_the_case_dates_hold_counts_too():
    p = {**project(A), "links": {"taipei": [], "case_milestones": {"11000001": {}}}}
    assert N.changed_projects([batch(MONDAY, ("changed", "11000001", "大安區"))], [p], {A: None}) == [A]


def test_the_oldest_change_comes_first():
    ps = [project(A, "11000001"), project(B, "11000002")]
    batches = [batch(MONDAY - timedelta(2), ("changed", "11000002", "大安區")), batch(MONDAY, ("changed", "11000001", "大安區"),
                                                                                    ("changed", "11000002", "大安區"))]
    assert N.changed_projects(batches, ps, {A: None, B: None}) == [B, A]


LINE = json.dumps(batch(MONDAY, ("changed", "11000001", "大安區")), ensure_ascii=False)


@pytest.mark.parametrize("text,count,word", [
    (None, 0, "missing"), ("", 0, ""), (LINE + "\n", 1, ""), (LINE + "\n" + LINE[:40], 1, "1 line not read"),
    ("[]\n" + LINE + "\n" + '{"to_observed_at": 5}\n{"changes": "x", "to_observed_at": "2027"}\n', 1, "3 lines not read"),
], ids=["no file", "empty", "good", "a cut line", "other forms"])
def test_the_change_log_is_read_line_by_line(text, count, word):
    batches, said = N.read_changes(text)
    assert (len(batches), said) == (count, word)


def test_an_entry_of_another_form_is_skipped():
    bad = {"to_observed_at": iso(MONDAY), "changes": [7, {"case_id": None, "district": "大安區"}, {"case_id": "11000001"}]}
    assert N.changed_projects([bad], [project(A, "11000001")], {A: None}) == []


# --- the choice, and 1.4 a project that never answers ---------------------------------------------------

def many(n, first=1):
    return [project("大安區-測試段一小段-%d地號等3筆" % i, "11%06d" % i) for i in range(first, first + n)]


def names(choice, why=None):
    return [c.project_id for c in choice if why in (None, c.why)]


def run(day, *failed, **kw):
    return {"started_at": iso(day), "result": "published", "failed": {p: "no answer" for p in failed}, **kw}


def test_changed_projects_come_first_and_the_oldest_ones_come_in_addition():
    ps = many(100)
    asked = {p["project_id"]: at(MONDAY - timedelta(20)) for p in ps}
    asked[ps[50]["project_id"]] = at(MONDAY - timedelta(3))
    batches = [batch(MONDAY, ("changed", ps[50]["links"]["taipei"][0], "大安區"))]
    choice = N.choose(ps, asked, batches, [], MONDAY)
    assert names(choice)[0] == ps[50]["project_id"] and names(choice, "changed") == [ps[50]["project_id"]]
    others = [t for p, t in asked.items() if p != ps[50]["project_id"]]
    assert len(names(choice, "due")) == N.number_of_a_night(others, MONDAY) > 0
    assert len(set(names(choice))) == len(choice)


def test_at_most_30_changed_projects_in_one_night_and_the_others_stay_due():
    ps = many(300)
    asked = {p["project_id"]: at(MONDAY - timedelta(5)) for p in ps}
    batches = [batch(MONDAY - timedelta(1), *(("changed", p["links"]["taipei"][0], "大安區") for p in ps[:45]))]
    choice = N.choose(ps, asked, batches, [], MONDAY)
    first = names(choice, "changed")
    assert len(first) == N.MAX_CHANGED == 30 and len(names(choice, "due")) > 0
    for pid in first:
        asked[pid] = at(MONDAY)
    tomorrow = names(N.choose(ps, asked, batches, [], MONDAY + timedelta(1)), "changed")
    assert set(tomorrow) == {p["project_id"] for p in ps[:45]} - set(first)


def test_the_projects_asked_longest_ago_are_chosen():
    ps = many(48)
    asked = {p["project_id"]: at(MONDAY - timedelta(27 - i // 2)) for i, p in enumerate(ps)}
    due = names(N.choose(ps, asked, [], [], MONDAY), "due")
    assert due == [p["project_id"] for p in ps[:len(due)]]


def test_a_project_without_an_answer_on_three_nights_stands_behind_the_others():
    ps = many(30)
    pid = ps[0]["project_id"]
    asked = {p["project_id"]: at(MONDAY - timedelta(20)) for p in ps}
    asked[pid] = at(MONDAY - timedelta(28))
    nights = [MONDAY - timedelta(i) for i in (4, 3, 2)]
    for records, first in ((nights[:2], True), (nights, False)):
        choice = N.choose(ps, asked, [], [run(d, pid) for d in records], MONDAY)
        assert (names(choice)[0] == pid) is first
        assert pid in names(choice)                               # still asked, or it could never come back
    assert names(choice, "silent") == [pid] and names(choice)[-1] == pid


def test_two_runs_in_one_night_are_one_night():
    ps = many(2)
    pid = ps[0]["project_id"]
    records = [run(MONDAY - timedelta(1), pid), run(MONDAY - timedelta(1), pid), run(MONDAY - timedelta(2), pid)]
    assert N.silent_projects(records, {pid: at(MONDAY - timedelta(28))}) == []


def test_after_an_answer_a_project_is_back_in_its_place():
    pid = A
    records = [run(MONDAY - timedelta(i), pid) for i in (6, 5, 4)]
    assert N.silent_projects(records, {pid: at(MONDAY - timedelta(28))}) == [pid]
    assert N.silent_projects(records, {pid: at(MONDAY - timedelta(3))}) == []             # the gazette night asked it


def test_a_changed_project_that_never_answers_stands_behind_too():
    ps = many(5)
    pid = ps[0]["project_id"]
    asked = {p["project_id"]: at(MONDAY - timedelta(20)) for p in ps}
    batches = [batch(MONDAY, ("changed", ps[0]["links"]["taipei"][0], "大安區"))]
    choice = N.choose(ps, asked, batches, [run(MONDAY - timedelta(i), pid) for i in (1, 3, 4)], MONDAY)
    assert names(choice, "changed") == [] and names(choice)[-1] == pid


def test_a_limit_keeps_the_order():
    ps = many(60)
    asked = {p["project_id"]: at(MONDAY - timedelta(27)) for p in ps}
    assert names(N.choose(ps, asked, [], [], MONDAY, limit=3)) == names(N.choose(ps, asked, [], [], MONDAY))[:3]


# --- the end of the questions ---------------------------------------------------------------------------

@pytest.mark.parametrize("deadline,minutes,want", [
    (None, 25, datetime(2027, 1, 11, 4, 25)), ("00:15", 25, datetime(2027, 1, 11, 4, 25)),
    ("04:10", 25, datetime(2027, 1, 11, 4, 10)), ("03:00", 60 * 30, datetime(2027, 1, 12, 3, 0))],
    ids=["minutes", "a clock time after midnight", "the earlier one", "already past means tomorrow"])
def test_the_questions_end_at_the_earlier_limit(deadline, minutes, want):
    started, locked = datetime(2027, 1, 11, 3, 30), datetime(2027, 1, 11, 4, 0)
    assert N.stop_time(started, locked, deadline, minutes) == want


@pytest.mark.parametrize("text", ["25:00", "3", "", "0:61", "ab:cd"])
def test_a_wrong_clock_time_is_refused(text):
    with pytest.raises(ValueError):
        N.stop_time(datetime(2027, 1, 11, 3, 30), datetime(2027, 1, 11, 3, 31), text, 25)


# --- 1.5 what the answers may change --------------------------------------------------------------------

CITY, PAGE = {"city"}, {"city", "page"}


def payload(*projects, **top):
    return {"schema_version": 2, "generated_at": "g", "source": "s", "published_date": "2026-12-17",
            "counts": {"projects": len(projects), "records": len(projects)}, "projects": list(projects), **top}


def full(pid=A):
    return {"project_id": pid, "anchor_recno": 1, "district": "大安區", "member_recnos": [2, 1], "edges": [],
            "implementation": {"case_id": "11000001", "Doors": "5"}, "rewards": {},
            "links": {"twur": "https://x/view/7", "taipei": ["11000001", "11000002"], "milestones_national": {"a": "1"},
                      "case_milestones": {"11000001": {"核定日期": "2021/01/05", "公展日期": "2020/01/01"}, "11000002": {}},
                      "case_schedules": {"11000001": "施工中", "11000002": "審議中"}, "twur_name": "n"},
            "nodes": [{"recno": 2, "land": "l", "parcels": ["1"], "links": {"taipei": ["11000001"]}},
                      {"recno": 1, "land": "l", "parcels": ["1"], "links": {"taipei": ["11000001"]}}]}


def change(mutate, scopes=CITY, pid=A, asked=None):
    old = payload(full(A), full(B))
    new = copy.deepcopy(old)
    mutate(new if pid is None else next(p for p in new["projects"] if p["project_id"] == pid))
    return N.explain(old, new, {A: scopes} if asked is None else asked)


def put(*path):
    *way, key, value = path

    def mutate(p):
        for k in way:
            p = p[k]
        p[key] = value
    return mutate


def drop(*path):
    *way, key = path

    def mutate(p):
        for k in way:
            p = p[k]
        p.remove(key) if isinstance(p, list) else p.pop(key)
    return mutate


def both(*steps):
    return lambda p: [s(p) for s in steps]


ALLOWED = {
    "a new use permit": put("links", "case_milestones", "11000001", "使照核發日期", "2026/12/01"),
    "a new status": put("links", "case_schedules", "11000002", "已核准"),
    "a new permit figure": put("implementation", {"case_id": "11000002", "Doors": "6"}),
    "the figures of an area": put("implementation_by_area", [{"area": "A"}]),
    "the area of the land": put("base_area", {"area": "9"}),
    "rewards": put("rewards", {"x": "1"}),
    "the building permit": put("links", "permit", {"permit_no": "115使字第0001號"}),
    "the licence of a building": put("links", "licences", [{"licence_no": "113建字第0001號", "issued": "2024-01-02"}]),
    "the rewards of the current approval": put("nodes", 0, "rewards_by_case", {"11000001": {"case_id": "11000001", "x": "1"}}),
    "a successor": put("links", "superseded_by", {"11000002": "11000009"}),
    "a case that joined": put("links", "taipei", ["11000001", "11000002", "11000003"]),
    "a case name of the city's header": put("links", "candidate_names", {"11000001": "擬訂案"}),
    "a node finds its right case": put("nodes", 0, "links", {"taipei": ["11000002"]}),
    "a flag of a node": put("nodes", 0, "review_flags", ["x"]),
    "a badge": put("nodes", 0, "national_badges", True),
    "a date that the city withdrew": drop("links", "case_milestones", "11000001", "公展日期"),
}


@pytest.mark.parametrize("name", ALLOWED)
def test_what_a_question_to_the_city_can_change_is_accepted(name):
    assert change(ALLOWED[name]) == []


REFUSED = {
    "a parcel list of a node": (put("nodes", 0, "parcels", ["1", "2"]), ["node 2", "parcels"]),
    "a name": (put("name", "other"), ["name"]),
    "the dates of the national page": (put("links", "milestones_national", {"a": "2"}), ["links.milestones_national"]),
    "the name of the national page": (put("links", "twur_name", "m"), ["links.twur_name"]),
    "a field that nobody knows": (put("links", "brand_new", 1), ["links.brand_new"]),
    "a field of a project that nobody knows": (put("brand_new", 1), ["brand_new"]),
    "a case is gone": (both(drop("links", "taipei", "11000002"), drop("links", "case_milestones", "11000002")), ["11000002"]),
    "a case newly reads 無": (put("links", "case_schedules", "11000002", "無"), ["11000002", "無"]),
    "the link is gone": (put("links", "twur", ""), ["links.twur"]),
    "the link names another page": (put("links", "twur", "https://x/view/8"), ["links.twur"]),
    "a node is gone": (lambda p: p["nodes"].pop(), ["nodes"]),
    "the nodes changed places": (lambda p: p["nodes"].reverse(), ["nodes"]),
    "an edge": (put("edges", [{"from": 1, "to": 2}]), ["edges"]),
}


@pytest.mark.parametrize("name", REFUSED)
def test_what_a_question_to_the_city_cannot_change_is_refused_and_named(name):
    mutate, words = REFUSED[name]
    found = change(mutate)
    assert found and all(pid == A for pid, _ in found)
    assert all(any(w in text for _, text in found) for w in words), found


def test_a_case_that_reads_無_already_is_no_loss():
    old = payload(full(A))
    old["projects"][0]["links"]["case_schedules"]["11000002"] = "無"
    new = copy.deepcopy(old)
    new["projects"][0]["links"]["case_schedules"]["11000001"] = "已完工"
    assert N.explain(old, new, {A: CITY}) == []


@pytest.mark.parametrize("name", ["the dates of the national page", "the name of the national page"])
def test_the_scope_of_the_page_allows_the_page(name):
    assert change(REFUSED[name][0], PAGE) == []
    assert change(REFUSED["a case is gone"][0], PAGE) and change(REFUSED["the link names another page"][0], PAGE)


@pytest.mark.parametrize("asked", [{}, {A: CITY}, {B: set()}, {B: {"other"}}], ids=["empty", "another", "no scope", "an unknown scope"])
def test_a_project_that_nobody_asked_is_refused(asked):
    (pid, text), = change(ALLOWED["a new status"], pid=B, asked=asked)
    assert pid == B and "not asked" in text


@pytest.mark.parametrize("name", ["the licence of a building", "the rewards of the current approval"])
def test_a_field_that_a_question_can_fill_is_refused_for_a_project_that_nobody_asked(name):
    """building-licence-numbers 3.3: a newer licence file changes projects that no question of the night explains."""
    (pid, text), = change(ALLOWED[name], pid=B, asked={A: CITY})
    assert pid == B and "not asked" in text


@pytest.mark.parametrize("mutate", [put("generated_at", "h"), put("counts", {"projects": 2, "records": 9}), put("extra", 1),
                                    lambda d: d["projects"].reverse(), lambda d: d["projects"].pop()],
                         ids=["the stamp", "the counts", "a new field", "the order", "a project is gone"])
def test_a_change_of_the_whole_payload_belongs_to_no_project(mutate):
    (pid, text), = change(mutate, pid=None, asked={A: PAGE, B: PAGE})
    assert pid == "" and text


def emitted_fields():
    """(project, links, node): each field that the code writes into the payload, from its source. A field of the live
    payload would not do: a gazette can bring a rare one, and this test runs in the gazette night."""
    graph = ast.parse((ROOT / "urtpe" / "graph.py").read_text(encoding="utf-8"))
    links = ast.parse((ROOT / "urtpe" / "links.py").read_text(encoding="utf-8"))
    out = {"project": set(), "links": set(), "node": set()}

    def name_of(target):
        return target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", "")

    for tree in (graph, links):
        for x in ast.walk(tree):
            if isinstance(x, ast.Dict):
                keys = {k.value for k in x.keys if isinstance(k, ast.Constant)}
                if tree is graph and {"recno", "parcels"} <= keys:
                    out["node"] |= keys
                elif tree is graph and {"project_id", "nodes"} <= keys:
                    out["project"] |= keys
                elif {"twur", "taipei"} <= keys:
                    out["links"] |= keys
            if isinstance(x, ast.Assign):
                for t in x.targets:
                    if isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant) and isinstance(t.slice.value, str):
                        where = {"links": "links", "project_links": "links", "node": "node", "graph": "project", "out": "project"}
                        owner = name_of(t.value)
                        if owner in where and (tree is graph or owner == "links"):
                            out[where[owner]].add(t.slice.value)
            if isinstance(x, ast.For) and isinstance(x.iter, ast.Tuple) and name_of(x.target) == "_f":
                out["links"] |= {e.value for e in x.iter.elts if isinstance(e, ast.Constant)}
    return out


#: The fields that no question to a portal can change. Sorted by a person: a new field of the payload stands in one of the
#: scopes of `urtpe/nightly.py` or here.
NEVER = {
    "project": {"project_id", "anchor_recno", "district", "section", "implementer", "name", "member_recnos", "nodes", "edges",
                "links", "published_date"},
    "links": {"twur", "search_rejected", "adopted_from_view", "foreign_cases"},
    "node": {"recno", "date", "stage", "track", "area", "stage_index", "is_current", "case_name", "name_raw", "land", "section",
             "first_parcel", "parcels", "aliases", "land_count", "orig_count", "named_anchor", "area_section", "implementer",
             "planner", "auto_fixes", "recovery", "district", "district_land", "stage_事業計畫", "stage_權利變換"},
}


def test_each_field_of_the_payload_is_in_a_scope_or_refused_by_a_person():
    found = emitted_fields()
    allowed = {"project": N.CITY_PROJECT, "links": N.CITY_LINKS | N.PAGE_LINKS, "node": N.ASKED_NODE}
    for part, fields in found.items():
        assert len(fields) >= 10, (part, fields)                                          # the reader of the source still works
        assert fields - NEVER[part] - allowed[part] == set(), "sort the new field of the %s" % part
        assert not NEVER[part] & allowed[part]


# --- 1.7 real pairs of payloads -------------------------------------------------------------------------

def pair(name):
    p = copy.deepcopy(PAIRS[name])
    return p["old"], p["new"], N.changed_ids(p["old"], p["new"])


def test_the_full_refresh_of_8c_passes_and_no_part_of_it_passes_unasked():
    old, new, changed = pair("full refresh of 8c")
    assert len(changed) == 115 and len(new["projects"]) == 125
    everybody = {p["project_id"]: PAGE for p in new["projects"]}
    assert N.explain(old, new, everybody) == []
    for pid in changed:
        assert {q for q, _ in N.explain(old, new, {k: v for k, v in everybody.items() if k != pid})} == {pid}
    assert {q for q, _ in N.explain(old, new, {})} == set(changed)


def test_the_scope_of_the_city_refuses_the_pages_of_8c():
    old, new, _ = pair("full refresh of 8c")
    found = N.explain(old, new, {p["project_id"]: CITY for p in new["projects"]})
    assert found and all("links.milestones_national" in text or "links.twur_name" in text for _, text in found)


@pytest.mark.parametrize("name,word", [("cases taken out by a person", "gone"), ("a sweep", "links.twur")])
def test_the_change_of_another_job_is_refused_for_asked_projects_too(name, word):
    old, new, changed = pair(name)
    found = N.explain(old, new, {p["project_id"]: PAGE for p in new["projects"]})
    assert found and {q for q, _ in found} <= set(changed) and any(word in text for _, text in found)


# --- the list of asked projects, and the cards that moved -----------------------------------------------

@pytest.mark.parametrize("text", [None, "", "{", "[]", '{"projects": 5}', "7"], ids=["missing", "empty", "cut", "a list", "another form", "a number"])
def test_a_list_that_cannot_be_read_allows_nothing(text):
    asked = N.scopes(N.read_note(text))
    assert asked == {} or not any(asked.values())
    assert change(ALLOWED["a new status"], asked=asked)


def test_the_list_gives_the_scopes_of_each_project():
    note = {A: {"scopes": ["city"], "at": NEW}, B: {"scopes": ["city", "page"], "at": NEW}}
    assert N.scopes(N.read_note(json.dumps(note, ensure_ascii=False))) == {A: CITY, B: PAGE}


def test_a_card_that_takes_its_figures_from_another_case_is_named():
    old = payload(full(A), full(B))
    new = copy.deepcopy(old)
    new["projects"][0]["implementation"] = {"case_id": "11000002", "Doors": "6"}
    new["projects"][1]["implementation"] = {"case_id": "11000001", "Doors": "6"}
    assert N.moved_cards(old, new) == [{"project_id": A, "from": "11000001", "to": "11000002"}]
    assert N.changed_ids(old, new) == [A, B]


# --- the words of a run ---------------------------------------------------------------------------------

def test_each_result_has_its_exit_code():
    assert N.EXIT == {"published": 0, "unchanged": 0, "not_published": 0, "foreign_change": 1, "unpushed_work": 1, "refused": 1,
                      "rebuild_failed": 1, "publish_failed": 1, "lock_held": 5, "dirty_tree": 6, "city_unavailable": 7}
    assert N.GOOD == ("published", "unchanged")


def test_a_project_stays_held_back_until_a_later_run_settles_it():
    held = {"started_at": iso(MONDAY), "result": "published", "answered": [A, B],
            "held_back": [{"project_id": A, "reason": "the case 11000002 is gone"}]}
    other = {"started_at": iso(MONDAY + timedelta(1)), "result": "unchanged", "answered": [B], "held_back": []}
    refused = {"started_at": iso(MONDAY + timedelta(3)), "result": "refused", "answered": [A], "held_back": [{"project_id": B, "reason": "x"}]}
    settled = {"started_at": iso(MONDAY + timedelta(4)), "result": "unchanged", "answered": [A], "held_back": []}
    want = {A: "the case 11000002 is gone"}
    assert N.held_back([held]) == N.held_back([other, held]) == N.held_back([held, other, refused]) == want
    assert N.held_back([held, other, refused, settled]) == {}
