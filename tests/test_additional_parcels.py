# -*- coding: utf-8 -*-
"""refresh-searches-every-parcel: the search of a unit's additional parcels.

The city lists a case under some parcels of a unit and not under others, so a search of
the first parcel alone missed one zone of three approvals (懷生16's 09503209 and 11301131,
萬隆463's 09210152; docs/portals/urotpe_api.md 10.13). These tests pin the order of the
additional parcels, the rule that admits what they return, the record of what was asked and
the limits that keep a stalling platform from stopping the daily cycle.

The platform's answers are the ones recorded on 2026-12-23
(tests/fixtures/parcel_search_answers.json). Nothing here touches the network or `data/`.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import links as L  # noqa: E402

UNITS = json.loads((ROOT / "tests" / "fixtures" / "parcel_search_answers.json")
                   .read_text(encoding="utf-8"))["units"]
HUAISHENG = "大安區-懷生段二小段-16地號等6筆"
WANLONG = "文山區-萬隆段二小段-463地號等5筆"
ZHONGZHENG = "中正區-中正段一小段-446-1地號等1筆"
LANYA = "士林區-蘭雅段一小段-52地號等23筆"


def _disc(pid, **extra):
    u = UNITS[pid]
    return L.DiscoveryResult(project_id=pid, land_core=u["land_core"],
                             own_parcels=list(u["own_parcels"]),
                             own_counts=list(u["own_counts"]),
                             city_case_ids=list(u["held"]), **extra)


def _platform(pid, calls=None, fail=()):
    """The recorded platform: search(section, parcel) -> rows."""
    def search(section, parcel):
        if calls is not None:
            calls.append(parcel)
        if parcel in fail:
            raise TimeoutError("stalled")
        return [dict(r) for r in UNITS[pid]["answers"].get(parcel, [])]
    return search


def _budget(**kw):
    return L.ParcelSearchBudget(**{"per_project": 2, **kw})


def _search(pid, ask, *, disc=None, calls=None, fail=(), budget=None, **kw):
    return L.search_additional_parcels(
        disc or _disc(pid), UNITS[pid]["section"], ask, budget=budget or _budget(),
        search=_platform(pid, calls, fail), **kw)


def _ids(report):
    return [f["case_id"] for f in report["found"]]


# ── 1.1 the order ────────────────────────────────────────────────────────────

FIVE = ["463", "466", "471", "499", "500"]


def test_the_order_is_first_last_then_the_middle_of_the_widest_gap():
    assert L.spread_order(FIVE) == ["463", "500", "471", "466", "499"]


@pytest.mark.parametrize("parcels, want", [
    ([], []), (["1"], ["1"]), (["1", "2"], ["1", "2"]), (["1", "2", "3"], ["1", "3", "2"]),
])
def test_the_order_of_a_short_list(parcels, want):
    assert L.spread_order(parcels) == want


def test_the_order_loses_and_repeats_no_parcel():
    parcels = [str(i) for i in range(138)]                # the largest unit has 138
    assert sorted(L.spread_order(parcels), key=int) == parcels


def test_a_duplicated_parcel_is_asked_once():
    assert L.spread_order(["1", "2", "2", "3"]) == ["1", "3", "2"]


def _ask(parcels, answered=None, **kw):
    record = {"answered": {f"甲段 {p}": d for p, d in (answered or {}).items()}, "refused": {}}
    return L.additional_parcels_to_ask(parcels, record, "甲段", **kw)


def test_the_first_run_asks_the_last_parcel_and_the_middle_one():
    assert _ask(FIVE, limit=2) == ["500", "471"]


def test_the_next_run_continues_where_the_last_one_stopped():
    assert _ask(FIVE, {"500": "2026-12-23", "471": "2026-12-23"}, limit=2) == ["466", "499"]


def test_a_unit_with_one_parcel_has_no_additional_parcel():
    assert _ask(["1"], limit=2) == []


def test_when_all_are_answered_the_oldest_answers_are_asked_again():
    done = {"500": "2026-12-20", "471": "2026-12-01", "466": "2026-12-22", "499": "2026-12-03"}
    assert _ask(FIVE, done, limit=2) == ["471", "499"]
    assert _ask(FIVE, done, limit=2, repeat_answered=False) == []


def test_a_parcel_new_to_the_unit_comes_first():
    done = {p: "2026-12-01" for p in FIVE[1:]}
    assert _ask([*FIVE[:3], "480", *FIVE[3:]], done, limit=2)[0] == "480"


def test_no_limit_asks_every_parcel_and_a_skipped_one_is_left_out():
    assert sorted(_ask(FIVE, limit=None)) == ["466", "471", "499", "500"]
    assert _ask(FIVE, limit=2, skip={"500"}) == ["471", "466"]


def test_an_answer_under_another_section_does_not_count():
    record = {"answered": {"乙段 500": "2026-12-23"}, "refused": {}}
    assert L.additional_parcels_to_ask(FIVE, record, "甲段", limit=1) == ["500"]


# ── 1.2 the decision ─────────────────────────────────────────────────────────

def test_the_zone_listed_only_under_other_parcels_is_found():
    rep = _search(HUAISHENG, ["45-2"])
    assert set(_ids(rep)) == {"09503209", "11301131"}
    assert {f["parcel"] for f in rep["found"]} == {"45-2"}
    assert _ids(_search(WANLONG, ["500"])) == ["09210152"]


def test_the_first_parcel_does_not_return_the_three_cases():
    """The fixture must show the fault: else the tests above prove nothing."""
    first = {r["case_id"] for pid in (HUAISHENG, WANLONG)
             for r in UNITS[pid]["answers"][UNITS[pid]["own_parcels"][0]]}
    assert not first & {"09503209", "11301131", "09210152"}


@pytest.mark.parametrize("pid, parcel, foreign, guard", [
    (ZHONGZHENG, "21-1", "09703171", "other_section"), (ZHONGZHENG, "21-1", "10002011", "other_section"),
    (LANYA, "170-2", "09701111", "stem"),
])
def test_another_application_on_part_of_the_land_is_refused(pid, parcel, foreign, guard):
    # Each name carries the searched parcel's stem. The search guard admitted all three by it until
    # 2026-12-25; two stand in 中正段三小段 and not in 一小段 (guard-compares-section). The unit rule refuses all.
    name = next(r["case_name"] for r in UNITS[pid]["answers"][parcel] if r["case_id"] == foreign)
    d = _disc(pid)
    assert L._parcel_rule(name, parcel) == "stem"
    assert L.membership_verdict(name, L.Unit(d.land_core, tuple(d.own_parcels), tuple(d.own_counts)),
                                "search_guard", searched_parcel=parcel).reason == guard
    rep = _search(pid, [parcel], disc=d)
    assert foreign not in _ids(rep)
    assert rep["refused"][foreign] == {"name": name, "parcel": parcel}
    assert d.search_rejected == {}, "search_rejected is shown and feeds review flags"


class _Held:
    def __init__(self, **owners):
        self.owners = owners

    def others(self, cid, pid):
        return [p for p in self.owners.get(cid, []) if p != pid]


def test_a_case_another_project_holds_is_named_and_not_taken():
    rep = _search(WANLONG, ["500"], held=_Held(**{"09210152": ["乙"]}))
    assert rep["found"] == []
    assert rep["held_elsewhere"]["09210152"]["holders"] == ["乙"]


def test_a_case_only_this_project_holds_is_not_held_elsewhere():
    assert _ids(_search(WANLONG, ["500"], held=_Held(**{"09210152": [WANLONG]}))) == ["09210152"]


def test_a_case_the_view_gate_rejected_is_not_taken():
    d = _disc(WANLONG, view_rejected={"09210152": {"shape": "A"}})
    assert _search(WANLONG, ["500"], disc=d)["found"] == []


def test_a_case_the_first_search_returned_keeps_that_verdict():
    dropped = _search(WANLONG, ["500"], ignore={"09210152"})
    assert dropped["found"] == [] and "09210152" not in dropped["refused"]
    assert _search(WANLONG, ["500"], known={"09210152"})["found"] == []


def test_two_parcels_that_return_one_case_find_it_once():
    assert sorted(_ids(_search(HUAISHENG, ["45-2", "44"]))) == ["09503209", "11301131"]


def test_the_search_changes_no_field_of_the_cache():
    d = _disc(HUAISHENG)
    before = json.dumps(vars(d), ensure_ascii=False, sort_keys=True)
    _search(HUAISHENG, ["45-2", "17-5"], disc=d)
    assert json.dumps(vars(d), ensure_ascii=False, sort_keys=True) == before


def test_refused_cases_under_one_section_form_do_not_end_the_search():
    """萬大519-2: the 案名's section returns five foreign cases, the cell's the unit's own."""
    own = {"case_id": "09210152", "case_name": UNITS[WANLONG]["answers"]["500"][-1]["case_name"],
           "schedule": "已核准"}
    own["case_name"] = next(r["case_name"] for r in UNITS[WANLONG]["answers"]["500"]
                            if r["case_id"] == "09210152")
    foreign = {"case_id": "09999991", "schedule": "",
               "case_name": "擬訂臺北市萬華區萬華段一小段7地號等9筆土地都市更新事業計畫案"}
    asked = []

    def search(section, parcel):
        asked.append(section)
        return [foreign] if section == "甲段" else [own]
    rep = L.search_additional_parcels(_disc(WANLONG), "甲段", ["500"], extra_sections=["乙段"],
                                      budget=_budget(), search=search)
    assert asked == ["甲段", "乙段"]
    assert _ids(rep) == ["09210152"] and rep["answered"] == ["500"]


def test_an_accepted_case_ends_the_walk_over_section_forms():
    asked = []

    def search(section, parcel):
        asked.append(section)
        return UNITS[WANLONG]["answers"]["500"]
    L.search_additional_parcels(_disc(WANLONG), "甲段", ["500"], extra_sections=["乙段"],
                                budget=_budget(), search=search)
    assert asked == ["甲段"]


# ── 1.4 the record ───────────────────────────────────────────────────────────

def _cache(root: Path, pid: str, **extra) -> Path:
    d = root / pid
    d.mkdir(parents=True)
    u = UNITS[pid]
    (d / "result.json").write_text(json.dumps(
        {"project_id": pid, "land_core": u["land_core"], "own_parcels": u["own_parcels"],
         "own_counts": u["own_counts"], "city_case_ids": u["held"], **extra},
        ensure_ascii=False), encoding="utf-8")
    return d


def test_answered_and_empty_answers_are_recorded_and_a_failure_is_not():
    rep = L.search_additional_parcels(
        _disc(WANLONG), "萬隆段二小段", ["500", "471", "466"], budget=_budget(),
        search=lambda s, p: (_ for _ in ()).throw(TimeoutError()) if p == "471"
        else ([] if p == "466" else UNITS[WANLONG]["answers"]["500"]))
    record = L.note_parcel_answers({"answered": {}, "refused": {}}, "萬隆段二小段", rep, "2026-12-23")
    assert record["answered"] == {"萬隆段二小段 500": "2026-12-23", "萬隆段二小段 466": "2026-12-23"}
    assert [u["parcel"] for u in rep["unanswered"]] == ["471"]


def test_the_record_round_trips_beside_the_cache_and_leaves_its_mtime(tmp_path):
    d = _cache(tmp_path, WANLONG)
    old = (d / "result.json").stat().st_mtime - 90 * 86400
    os.utime(d / "result.json", (old, old))
    record = {"answered": {"萬隆段二小段 500": "2026-12-23"},
              "refused": {"09703171": {"name": "x", "parcel": "500"}}}
    L.save_parcel_record(tmp_path, WANLONG, record)
    assert L.load_parcel_record(tmp_path, WANLONG) == record
    assert (d / "result.json").stat().st_mtime == pytest.approx(old)
    assert L.cache_is_stale_for(tmp_path, WANLONG, "2026-12-17")


def test_a_missing_or_unreadable_record_reads_as_never_asked(tmp_path):
    empty = {"answered": {}, "refused": {}}
    assert L.load_parcel_record(tmp_path, WANLONG) == empty
    d = _cache(tmp_path, WANLONG)
    for text in ("{broken", "[]", '{"answered": 3}'):
        (d / L.PARCEL_RECORD).write_text(text, encoding="utf-8")
        assert L.load_parcel_record(tmp_path, WANLONG) == empty


def test_the_record_never_creates_a_cache_directory(tmp_path):
    """A directory without result.json would shadow the aliased one (D9c-2a)."""
    L.save_parcel_record(tmp_path, WANLONG, {"answered": {"a 1": "2026-12-23"}, "refused": {}})
    assert not (tmp_path / WANLONG).exists()


def test_the_record_follows_an_aliased_directory(tmp_path, monkeypatch):
    d = _cache(tmp_path, WANLONG)
    monkeypatch.setattr(L, "load_alias_table", lambda cache_dir: {"新-1": (WANLONG,)})
    record = {"answered": {"a 1": "2026-12-23"}, "refused": {}}
    L.save_parcel_record(tmp_path, "新-1", record)
    assert (d / L.PARCEL_RECORD).is_file()
    assert L.load_parcel_record(tmp_path, "新-1") == record


def test_a_refused_case_that_is_later_accepted_leaves_the_refused_list():
    record = {"answered": {}, "refused": {"09210152": {"name": "x", "parcel": "499"}}}
    L.note_parcel_answers(record, "萬隆段二小段", _search(WANLONG, ["500"]), "2026-12-23")
    assert "09210152" not in record["refused"]


# ── the strict reading of the platform's body ────────────────────────────────

def test_an_empty_body_is_an_empty_answer(monkeypatch):
    # measured 2026-12-23: the platform answers "no case" with status 200 and no body
    monkeypatch.setattr(L, "_post_taipei_api", lambda *a, **k: "")
    assert L.search_taipei_cases_for_node("木柵段三小段", "9999", strict=True) == []


@pytest.mark.parametrize("body", ["<html>Request Rejected</html>", '{"error": "busy"}'])
def test_a_block_page_is_a_failed_search(monkeypatch, body):
    monkeypatch.setattr(L, "_post_taipei_api", lambda *a, **k: body)
    with pytest.raises(ValueError):
        L.search_taipei_cases_for_node("木柵段三小段", "9999", strict=True)
    rep = L.search_additional_parcels(_disc(WANLONG), "萬隆段二小段", ["500"], budget=_budget())
    assert rep["answered"] == [] and [u["parcel"] for u in rep["unanswered"]] == ["500"]


def test_the_first_parcel_search_keeps_its_reading_of_a_block_page(monkeypatch):
    monkeypatch.setattr(L, "_post_taipei_api", lambda *a, **k: "<html>Request Rejected</html>")
    assert L.search_taipei_cases_api("木柵段三小段", "623") == []


# ── 1.5 the budget ───────────────────────────────────────────────────────────

class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_the_third_failure_closes_the_budget_even_when_not_in_a_row():
    b, calls = _budget(), []
    rep = _search(HUAISHENG, ["45-2", "17-1", "44", "17-5", "45"], budget=b, calls=calls,
                  fail={"45-2", "44", "17-5"})
    assert calls == ["45-2", "17-1", "44", "17-5"]
    assert rep["not_asked"] == ["45"]
    assert not b.is_open() and b.closed_by == "failures" and b.failed == 3


def test_a_closed_budget_asks_nothing_for_the_next_project_and_counts_it():
    b = _budget()
    _search(HUAISHENG, ["45-2", "44", "45"], budget=b, fail={"45-2", "44", "45"})
    calls = []
    rep = _search(WANLONG, ["500", "471"], budget=b, calls=calls)
    assert calls == [] and rep["not_asked"] == ["500", "471"]
    assert b.projects_without == 1


def test_slow_answers_close_the_budget_without_one_failure():
    clock = Clock()
    b = _budget(max_seconds=300, clock=clock)

    def slow(section, parcel):
        clock.now += 97                     # answered at the fourth attempt
        return []
    rep = L.search_additional_parcels(_disc(HUAISHENG), "懷生段二小段",
                                      ["17-1", "17-5", "44", "45", "45-2"], budget=b, search=slow)
    assert rep["answered"] == ["17-1", "17-5", "44", "45"]      # 388 s: one search past 300
    assert b.failed == 0 and b.closed_by == "time"


def test_a_parcel_cut_between_two_section_forms_is_not_answered():
    clock = Clock()
    b = _budget(max_seconds=60, clock=clock)

    def slow(section, parcel):
        clock.now += 97
        return []
    rep = L.search_additional_parcels(_disc(WANLONG), "甲段", ["500"], extra_sections=["乙段"],
                                      budget=b, search=slow)
    assert rep["answered"] == [] and rep["not_asked"] == ["500"]


def test_only_the_time_of_additional_searches_counts():
    clock = Clock()
    b = _budget(max_seconds=300, clock=clock)
    clock.now += 5000                       # the per-case requests of the refresh
    assert b.is_open()


def test_the_total_limit_counts_parcels():
    b, calls = _budget(max_searches=2), []
    _search(HUAISHENG, ["17-1", "17-5", "44"], budget=b, calls=calls)
    assert calls == ["17-1", "17-5"] and b.closed_by == "searches"


# ── the map of held cases ────────────────────────────────────────────────────

def test_the_holders_are_the_payload_projects_only(tmp_path):
    _cache(tmp_path, WANLONG)
    _cache(tmp_path, HUAISHENG)                       # not in the payload: stranded
    held = L.HeldCases(tmp_path, [WANLONG, "無快取"])
    assert held.others("09205140", "甲") == [WANLONG]
    assert held.others("09205140", WANLONG) == []
    assert held.others("09503200", "甲") == []
    held.add("09503200", "乙")
    assert held.others("09503200", "甲") == ["乙"]


def test_the_map_reads_no_cache_until_it_is_asked(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "resolve_cache_dir",
                        lambda *a: pytest.fail("read a cache before it was asked"))
    L.HeldCases(tmp_path, [WANLONG])                  # a rebuild asks nothing and pays nothing


# ── the search key ───────────────────────────────────────────────────────────

def test_the_key_names_every_parcel_first_parcel_first():
    project = {"project_id": "甲", "anchor_recno": 7, "nodes": [
        {"recno": 3, "section": "乙段", "first_parcel": "9"},
        {"recno": 7, "section": "河堤五小段", "first_parcel": "399", "parcels": ["398", "399", "400"],
         "land": "臺北市中正區河堤段五小段398、399、400地號等3筆土地", "case_name": "案"}]}
    assert L.anchor_search_key(project) == (
        "河堤五小段", "399", "案", ["399", "398", "400"], "河堤段五小段")


def test_a_node_without_parcels_or_cell_still_gives_a_key():
    project = {"project_id": "甲", "anchor_recno": 1,
               "nodes": [{"recno": 1, "section": "甲段", "first_parcel": "1", "case_name": "案"}]}
    assert L.anchor_search_key(project) == ("甲段", "1", "案", ["1"], "")
    assert L.anchor_search_key({"project_id": "乙", "nodes": []}) is None
