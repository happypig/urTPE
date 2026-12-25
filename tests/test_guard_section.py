# -*- coding: utf-8 -*-
"""guard-compares-section (board step 7g): a parcel number names a place only together with its section.

The city answered the search for 文林段四小段176 with 16 cases of a wide area. The guard dropped 12 and kept
11106281 and 11501007, which are 振興段四小段176: the same number in another section. The page of a project that was
finished on 2024-08-01 then showed a review meeting on 2027/01/07. No other project holds the two, so the standing
removal, which needs a second holder, left them. The fixture is frozen; no test pins a count of the live payload.
"""
import copy
import json
import os
import sys
from pathlib import Path

import pytest

from urtpe import links as L

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
FIX = json.loads((ROOT / "tests" / "fixtures" / "foreign_section.json").read_text(encoding="utf-8"))
WL176, KEY, NAMES = FIX["cache"]["project_id"], tuple(FIX["key"]), FIX["cache"]["candidate_names"]
OWN, FOREIGN = {"10601041", "10601042"}, {"11106281", "11501007"}
OLD = 1_700_000_000


def _name(place, count, stage="擬訂"):
    return f"{stage}臺北市{place}地號等{count}筆土地都市更新事業計畫案"


def _guard(name, core, parcels, sections=(), counts=(), anchor="", parcel=None):
    unit = L.Unit(core, tuple(parcels), tuple(counts), anchor, tuple(sections))
    return L.membership_verdict(name, unit, "search_guard", searched_parcel=parcel or parcels[0])


# ── the guard ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("cid", sorted(OWN | FOREIGN))
def test_the_guard_keeps_the_own_cases_and_refuses_the_other_section(cid):
    v = _guard(NAMES[cid], FIX["cache"]["land_core"], FIX["cache"]["own_parcels"], ["文林段四小段"], [13])
    assert (v.accept, v.reason) == ((True, "exact") if cid in OWN else (False, "other_section"))


def test_the_stem_and_an_own_parcel_need_the_section_too():
    core, own = "中山區吉林段四小段63-1地號等25筆", ["63-1", "70"]
    for section, stem, parcel in (("吉林段四小段", "stem", "own_parcel"), ("長安段二小段", "other_section", "other_section")):
        got = [_guard(_name(f"中山區{section}{p}", n), core, own, ["吉林段四小段"], [25]).reason for p, n in (("63", 14), ("70", 25))]
        assert got == [stem, parcel], section


def test_the_section_of_the_parcel_cell_is_the_units_too():
    """玉成733: the 案名 says 二小段 and the 地號 cell says 一小段. Twelve projects have two section texts."""
    core, name = "南港區玉成段二小段733地號等1筆", _name("南港區玉成段一小段733", 1)
    assert _guard(name, core, ["733"], ["玉成段二小段", "玉成段一小段"]).accept
    assert _guard(name, core, ["733"], ["玉成段二小段"]).reason == "other_section"


def test_two_spellings_of_one_section_are_one():
    assert _guard(_name("信義區吳興段一小段330", 43), "信義區吳興一小段330地號等43筆", ["330"], ["吳興一小段"]).accept


def test_one_of_two_sections_in_a_name_is_enough():
    name = "擬訂臺北市中正區中正段一小段44地號1筆(原5筆)及臨沂段二小段227地號等3筆土地都市更新事業計畫案"
    for section, parcel in (("中正段一小段", "44"), ("臨沂段二小段", "227")):
        assert _guard(name, f"中正區{section}{parcel}地號等4筆", [parcel], [section]).accept


def test_a_road_is_no_section():
    """實踐641 holds 09009032 by its place name; 木新路三段 stands before a house number."""
    name = "擬訂臺北市文山區木新路三段95巷南側地區(原國泰攬翠天廈基地)都市更新事業計畫案"
    v = _guard(name, "文山區實踐段二小段641地號等1筆", ["641"], ["實踐段二小段"], anchor=name.replace("擬訂", "變更"))
    assert v.accept and v.reason == "corroborated_area"


def test_without_forms_the_section_of_the_land_core_counts():
    name = _name("北投區振興段四小段176", 22)
    assert _guard(name, "北投區文林段四小段176地號等13筆", ["176"]).reason == "other_section"
    assert _guard(name, "", ["176"]).accept, "no land core and no form: nothing to compare with"


# ── the search ───────────────────────────────────────────────────────────────

@pytest.fixture
def city(monkeypatch):
    answers, asked = {"文林段四小段": FIX["answer"]}, []

    def post(url, fields):
        asked.append(fields["sectstr"])
        return json.dumps(answers.get(fields["sectstr"], []), ensure_ascii=False)
    monkeypatch.setattr(L, "_post_taipei_api", post)
    return answers, asked


def test_the_citys_answer_keeps_the_two_own_cases_and_names_the_others(city):
    dropped = {}
    got = L.search_taipei_cases_api(KEY[0], KEY[1], dropped_out=dropped, anchor_name=KEY[2], own_parcels=list(KEY[3]),
                                    own_counts=[13], land_core=FIX["cache"]["land_core"])
    assert {e["case_id"] for e in got} == OWN
    assert len(FIX["answer"]) == 16 and len(dropped) == 14 and FOREIGN < set(dropped)


def test_an_answer_of_another_section_only_does_not_end_the_walk(city):
    answers, asked = city
    row = {"details": "r_progress_detail.aspx?case_id=1", "schedule": "", "case_name": _name("南港區新光段二小段733", 9)}
    answers |= {"玉成段二小段": [row], "玉成段一小段": [row | {"details": "r_progress_detail.aspx?case_id=2",
                                                             "case_name": _name("南港區玉成段一小段733", 1)}]}
    got = L.search_taipei_cases_api("玉成段二小段", "733", extra_sections=["玉成段一小段"], own_parcels=["733"], own_counts=[1],
                                    land_core="南港區玉成段二小段733地號等1筆")
    assert [e["case_id"] for e in got] == ["2"] and asked == ["玉成段二小段", "玉成段一小段"]


# ── the removal ──────────────────────────────────────────────────────────────

def _disc(**change):
    return L.DiscoveryResult(**(copy.deepcopy(FIX["cache"]) | change))


def _selected(disc, key=KEY):
    return {f["case_id"] for f in L.foreign_holdings({WL176: disc}, {WL176: key})}


@pytest.fixture
def cache(tmp_path):
    f = tmp_path / "data" / ".link_cache" / WL176 / "result.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps(FIX["cache"], ensure_ascii=False), encoding="utf-8")
    os.utime(f, (OLD, OLD))
    return f.parents[1]


def _saved(cache):
    return json.loads((cache / WL176 / "result.json").read_text(encoding="utf-8"))


def test_the_two_cases_leave_every_layer_without_a_second_holder(cache):
    rep = L.remove_foreign_cases(cache, [WL176], search_keys={WL176: KEY}, today="2026-12-25")
    assert {(f["holder"], f["case_id"], f["owner"]) for f in rep["removed"]} == {(WL176, c, "") for c in FOREIGN}
    saved = _saved(cache)
    assert set(saved["city_case_ids"]) == OWN
    for layer in ("case_milestones", "candidate_names", "case_schedules", "case_headers", "case_case_names",
                  "implementation", "rewards"):
        assert not FOREIGN & set(saved[layer]), layer
    assert saved["foreign_cases"] == {c: {"name": NAMES[c], "owner": "", "removed": "2026-12-25"} for c in FOREIGN}
    assert set(saved["milestones_source"].values()) <= OWN
    assert not [d for d in saved["taipei_milestones"].values() if d > "2024/08/01"]
    assert (cache / WL176 / "result.json").stat().st_mtime == OLD, "a removal reads no case"


def test_the_next_search_does_not_bring_them_back(cache, monkeypatch):
    monkeypatch.setattr(L, "fetch_view_page", lambda *a, **k: '<a href="https://gis.uro.taipei/r_progress_detail.aspx?case_id=10601041">')
    L.remove_foreign_cases(cache, [WL176], search_keys={WL176: KEY})
    rows = [{"case_id": c, "case_name": NAMES[c], "schedule": "審查中"} for c in sorted(OWN | FOREIGN)]
    held = FIX["cache"]
    rep = L.refresh_project(
        cache, WL176, search_key=KEY, fetch=lambda c: dict(held["case_milestones"].get(c) or {}),
        fetch_status=lambda c: {"CASE_NAME": NAMES[c], "NAME": "業經本府核定"}, search=lambda *a, **k: list(rows),
        fetch_list=lambda: [], fetch_implementation=lambda c: {}, fetch_rewards=lambda c: {})
    assert not rep["error"] and rep["added"] == [] and set(rep["foreign_skipped"]) == FOREIGN
    assert set(_saved(cache)["city_case_ids"]) == OWN


def test_what_the_section_does_not_prove_stays():
    assert _selected(_disc()) == FOREIGN
    assert _selected(_disc(view_verified_case_ids=["10601041", "11501007"])) == {"11106281"}, "the national page names it"
    assert _selected(_disc(), KEY[:4] + ("振興段四小段",)) == set(), "the 地號 cell's section is the unit's too"
    assert _selected(_disc(), None) == set(), "no section forms: nothing to compare with"
    assert _selected(_disc(own_parcels=[])) == set(), "a project without a parcel list"
    same = {c: _name("北投區文林段四小段209", 3) for c in FOREIGN}
    assert _selected(_disc(candidate_names=NAMES | same, case_case_names=NAMES | same)) == set(), "the unit's own section"
    blank = dict(candidate_names={}, search_rejected={}, case_case_names={})
    assert _selected(_disc(**blank)) == set(), "a missing name is no evidence"


def test_another_holder_that_fits_is_the_owner():
    other = "北投區-振興段四小段-176地號等22筆"
    owner = L.DiscoveryResult(project_id=other, land_core="北投區振興段四小段176地號等22筆", own_parcels=["176"], own_counts=[22],
                              city_case_ids=["11501007"], candidate_names={"11501007": NAMES["11501007"]})
    found = L.foreign_holdings({WL176: _disc(), other: owner}, {WL176: KEY, other: ("振興段四小段", "176", "", ["176"], "")})
    assert {(f["holder"], f["case_id"], f["owner"]) for f in found} == {
        (WL176, "11106281", ""), (WL176, "11501007", other)}


def test_the_limit_counts_both_proofs(cache):
    before = (cache / WL176 / "result.json").read_bytes()
    rep = L.remove_foreign_cases(cache, [WL176], search_keys={WL176: KEY}, limit=1)
    assert rep["over_limit"] and rep["removed"] == [] and (cache / WL176 / "result.json").read_bytes() == before


# ── the three callers ────────────────────────────────────────────────────────

def test_the_daily_refresh_gives_the_sections(cache, monkeypatch, capsys):
    import refresh_awaiting_caches as mod
    monkeypatch.setattr(mod, "refresh_project", lambda *a, **k: {"updated": [], "still_awaiting": [], "error": ""})
    assert mod._refresh(cache, {WL176: KEY}, [WL176]) == 0
    out = capsys.readouterr().out
    assert set(_saved(cache)["city_case_ids"]) == OWN
    assert "2 foreign case(s) removed" in out and "11501007 stands in another section" in out and "case of ;" not in out


def test_the_search_for_new_cases_gives_the_sections(cache, tmp_path):
    import find_new_cases as mod

    def no_page(url):
        raise OSError("no page in this test")
    rec = mod.run(cache, {WL176: {"key": KEY, "latest": "2022-06-21"}}, apply=True, now="2026-12-25T04:00:00+08:00",
                  backup_dir=tmp_path / "bak", fetch_page=no_page, search=lambda key: [], fetch={}, sleep=lambda s: None)
    assert set(rec["foreign_removed"]) == FOREIGN and set(_saved(cache)["city_case_ids"]) == OWN


def test_the_command_gives_the_sections_and_a_dry_run_writes_nothing(cache, capsys):
    import remove_foreign_cases as mod
    payload = cache.parent / "projects.json"
    payload.write_text(json.dumps({"projects": [FIX["project"]]}, ensure_ascii=False), encoding="utf-8")
    argv = ["--cache", str(cache), "--payload", str(payload)]
    before = (cache / WL176 / "result.json").read_bytes()
    assert mod.main(argv) == 0
    out = capsys.readouterr().out
    assert "2 foreign case(s); nothing written" in out and out.count("stands in another section") == 2
    assert (cache / WL176 / "result.json").read_bytes() == before
    assert mod.main([*argv, "--apply"]) == 0
    assert set(_saved(cache)["city_case_ids"]) == OWN


def test_a_named_case_that_left_for_its_section_is_refused_with_that_reason():
    disc = _disc(city_case_ids=sorted(OWN), foreign_cases={"11501007": {"name": NAMES["11501007"], "owner": "", "removed": "d"}})
    assert L.admit_named_case(disc, "11501007", held=None, fetch={}) == "recorded as foreign: it stands in another section"
