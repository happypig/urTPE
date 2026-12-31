# -*- coding: utf-8 -*-
"""remove-foreign-cases (board step 5j, F8 option C): a neighbour's case leaves its wrong holder.

The city's parcel search answers for a piece of land. 大龍265-7 was split from 265, so the search
guard let six cases of 265地號等30筆 in, and the project's card showed 核定日期 2026/11/10 for a unit
approved on 2012/04/26. All dates of 玉成253-1 came from two neighbours. The fixture is frozen from
the caches of 2026-12-23; no test pins a count of the live payload (board U-D12).
"""
import copy
import json
import os
import sys
from pathlib import Path

import pytest

from urtpe import cli
from urtpe import links as L

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
FIX = json.loads((ROOT / "tests" / "fixtures" / "foreign_cases.json").read_text(encoding="utf-8"))
N = FIX["names"]
SPLIT, LARGE, YC253_1, YC253, YC166 = (N[k] for k in ("大龍265-7", "大龍265", "玉成253-1", "玉成253", "玉成166"))
WL623, WL519 = N["萬隆623"], N["萬隆519"]
SIX = {"10908271", "10908272", "10908273", "10908274", "11411016", "11411017"}
FIVE = {"09603210", "09603211", "09603212", "09603213", "09603214"}
NINE = {(SPLIT, c) for c in SIX} | {(YC253_1, c) for c in ("10203261", "10203262", "10405043")}
OLD = 1_700_000_000


def _disc(pid, **change):
    return L.DiscoveryResult(**(copy.deepcopy(FIX["caches"][pid]) | change))


def _selected(discs):
    return {(f["holder"], f["case_id"]) for f in L.foreign_holdings(discs)}


@pytest.fixture
def cache(tmp_path):
    root = tmp_path / ".link_cache"
    for pid, data in FIX["caches"].items():
        f = root / pid / "result.json"
        f.parent.mkdir(parents=True)
        f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.utime(f, (OLD, OLD))
    return root


def _saved(root, pid):
    return json.loads((root / pid / "result.json").read_text(encoding="utf-8"))


# ── the rule ─────────────────────────────────────────────────────────────────

def test_the_rule_selects_the_nine_and_names_each_owner():
    found = L.foreign_holdings({pid: _disc(pid) for pid in FIX["caches"]})
    assert {(f["holder"], f["case_id"]) for f in found} == NINE
    owner = {f["case_id"]: f["owner"] for f in found}
    assert owner["11411016"] == LARGE and owner["10203261"] == YC166 and owner["10405043"] == YC253
    assert all("地號" in f["name"] for f in found)


def test_a_case_that_the_national_page_names_stays():
    pair = {pid: _disc(pid) for pid in (WL623, WL519)}
    assert _selected(pair) == set()
    pair[WL623].view_verified_case_ids = []
    assert _selected(pair) == {(WL623, c) for c in ("09611281", "10303241", "10303242")}


def test_a_case_without_a_fitting_owner_stays():
    assert _selected({SPLIT: _disc(SPLIT)}) == set(), "no other project holds it"
    assert _selected({SPLIT: _disc(SPLIT), LARGE: _disc(LARGE, own_parcels=["1"], own_counts=[1],
                                                       land_core="大同區大龍段一小段1地號等1筆")}) == set()


def test_missing_evidence_decides_nothing():
    pair = {SPLIT: _disc(SPLIT, own_parcels=[]), LARGE: _disc(LARGE)}
    assert _selected(pair) == set(), "a holder without a parcel list"
    blank = dict(candidate_names={}, search_rejected={}, case_case_names={})
    assert _selected({SPLIT: _disc(SPLIT, **blank), LARGE: _disc(LARGE, **blank)}) == set()


def test_a_name_in_the_case_header_only_is_a_name():
    assert "10203261" not in FIX["caches"][YC253_1]["candidate_names"]
    assert (YC253_1, "10203261") in _selected({YC253_1: _disc(YC253_1), YC166: _disc(YC166)})


# ── the removal ──────────────────────────────────────────────────────────────

LAYERS = ("case_milestones", "candidate_names", "case_schedules", "case_headers",
          "case_case_names", "implementation", "rewards")


def test_a_removed_case_leaves_every_layer_and_a_record(cache):
    owners = {pid: (cache / pid / "result.json").read_bytes() for pid in (LARGE, YC166, YC253, WL623, WL519)}
    rep = L.remove_foreign_cases(cache, FIX["caches"], today="2026-12-23")
    assert {(f["holder"], f["case_id"]) for f in rep["removed"]} == NINE
    saved = _saved(cache, SPLIT)
    assert set(saved["city_case_ids"]) == FIVE
    for layer in LAYERS:
        assert not SIX & set(saved[layer]), layer
    assert set(saved["foreign_cases"]) == SIX
    assert saved["foreign_cases"]["11411016"] == {
        "name": FIX["caches"][SPLIT]["candidate_names"]["11411016"], "owner": LARGE, "removed": "2026-12-23"}
    assert saved["taipei_milestones"]["核定日期"] == "2012/04/26"
    assert not SIX & set(saved["milestones_source"].values())
    for pid, before in owners.items():
        assert (cache / pid / "result.json").read_bytes() == before, pid


def test_a_removal_reads_no_case_so_the_file_keeps_its_time(cache):
    L.remove_foreign_cases(cache, FIX["caches"])
    assert (cache / SPLIT / "result.json").stat().st_mtime == OLD


def test_a_second_pass_finds_nothing(cache):
    L.remove_foreign_cases(cache, FIX["caches"])
    before = (cache / SPLIT / "result.json").read_bytes()
    assert L.remove_foreign_cases(cache, FIX["caches"])["removed"] == []
    assert (cache / SPLIT / "result.json").read_bytes() == before


def test_a_dry_run_and_a_limit_write_nothing(cache):
    before = (cache / SPLIT / "result.json").read_bytes()
    rep = L.remove_foreign_cases(cache, FIX["caches"], apply=False)
    assert len(rep["selected"]) == 9 and rep["removed"] == []
    rep = L.remove_foreign_cases(cache, FIX["caches"], limit=8)
    assert len(rep["selected"]) == 9 and rep["removed"] == [] and rep["over_limit"]
    assert (cache / SPLIT / "result.json").read_bytes() == before
    assert len(L.remove_foreign_cases(cache, FIX["caches"], limit=9)["removed"]) == 9


def test_the_backup_holds_the_state_before(cache, tmp_path):
    before = (cache / SPLIT / "result.json").read_bytes()
    L.remove_foreign_cases(cache, FIX["caches"], backup_dir=tmp_path / "bak")
    assert (tmp_path / "bak" / SPLIT / "result.json").read_bytes() == before
    assert not (tmp_path / "bak" / LARGE).exists()


def test_only_payload_projects_count_as_owners(cache):
    """A stranded directory of an older identity must not take a case from its unit."""
    rep = L.remove_foreign_cases(cache, [p for p in FIX["caches"] if p != LARGE])
    assert {f["holder"] for f in rep["removed"]} == {YC253_1}


# ── the record holds at every join site ──────────────────────────────────────

SPLIT_KEY = ("大龍段一小段", "265-7", "", ("265-7", "265-39"), "")


def _city_rows(*ids):
    names = FIX["caches"][SPLIT]["candidate_names"]
    return [{"case_id": c, "case_name": names[c], "schedule": "已核准"} for c in ids]


def _refresh(cache, pid=SPLIT, key=SPLIT_KEY, rows=(), listed=()):
    held = FIX["caches"][pid]
    rep = L.refresh_project(
        cache, pid, search_key=key, fetch=lambda c: dict(held["case_milestones"].get(c) or {}),
        fetch_status=lambda c: {"CASE_NAME": held["case_case_names"].get(c) or "x", "NAME": "業經本府核定"},
        search=lambda *a, **k: list(rows), fetch_list=lambda: list(listed),
        fetch_implementation=lambda c: {}, fetch_rewards=lambda c: {})
    assert not rep["error"]
    return rep


def test_the_next_search_does_not_bring_them_back(cache):
    L.remove_foreign_cases(cache, FIX["caches"])
    rep = _refresh(cache, rows=_city_rows(*sorted(FIVE | SIX)))
    saved = _saved(cache, SPLIT)
    assert set(saved["city_case_ids"]) == FIVE == set(saved["case_milestones"])
    assert rep["added"] == [] and set(rep["foreign_skipped"]) == SIX
    assert set(saved["foreign_cases"]) == SIX


def test_the_fast_track_list_does_not_bring_it_back(cache):
    f = cache / SPLIT / "result.json"
    data = _saved(cache, SPLIT) | {"foreign_cases": {"11999991": {"name": "n", "owner": LARGE, "removed": "d"}}}
    f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    _refresh(cache, listed=[{"case_id": "11999991", "T_name": "大龍段一小段265-7地號等30筆"}])
    assert "11999991" not in _saved(cache, SPLIT)["city_case_ids"]


def test_a_renamed_case_returns_and_the_record_goes(cache):
    L.remove_foreign_cases(cache, FIX["caches"])
    row = _city_rows("11411016")[0] | {"case_name": "變更臺北市大同區大龍段一小段265-7地號等2筆土地都市更新事業計畫案"}
    rep = _refresh(cache, rows=[row, *_city_rows(*SIX - {"11411016"})])
    saved = _saved(cache, SPLIT)
    assert "11411016" in saved["city_case_ids"] and "11411016" not in saved["foreign_cases"]
    assert [a["case_id"] for a in rep["added"]] == ["11411016"]


def test_a_national_page_does_not_bring_it_back(monkeypatch):
    disc = _disc(SPLIT, city_case_ids=sorted(FIVE), foreign_cases={"11411016": {"name": "n", "owner": LARGE, "removed": "d"}})
    asked = []
    monkeypatch.setattr(L, "fetch_taipei_milestones_api", lambda c: asked.append(c) or {})
    html = '<a href="https://gis.uro.taipei/r_progress_detail.aspx?case_id=11411016">x</a>'
    L._absorb_view_case_ids(None, disc, html, 0.0, {}, {})
    assert "11411016" not in disc.city_case_ids and asked == []


def test_the_sibling_walk_does_not_ask_for_it():
    disc = _disc(SPLIT, city_case_ids=["11411015", "11411018"], view_verified_case_ids=[],
                 foreign_cases={"11411016": {}, "11411017": {}})
    assert L.sibling_candidates(disc) == []


def test_an_offer_does_not_bring_it_back(cache, monkeypatch):
    monkeypatch.setattr(L, "fetch_taipei_milestones_api", lambda c: {})
    data = _saved(cache, SPLIT) | {"city_case_ids": sorted(FIVE), "foreign_cases": {"1": {"name": "n", "owner": LARGE, "removed": "d"}}}
    (cache / SPLIT / "result.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    name = "擬訂臺北市大同區大龍段一小段265-7地號等2筆土地都市更新事業計畫案"
    assert L.offer_rejected_ids(cache, {YC166: {"1": name}}, FIX["caches"]) == []
    assert "1" not in _saved(cache, SPLIT)["city_case_ids"]


def test_an_older_cache_directory_does_not_bring_it_back(cache, monkeypatch):
    former = "大同區-大龍段一小段-265-7地號等8筆"
    (cache / former).mkdir()
    (cache / former / "result.json").write_text(
        json.dumps(FIX["caches"][SPLIT] | {"project_id": former}, ensure_ascii=False), encoding="utf-8")
    L.remove_foreign_cases(cache, FIX["caches"])
    monkeypatch.setattr(L, "load_alias_table", lambda cache_dir: {SPLIT: (former,)})
    disc = L.load_project_cache(cache, SPLIT)
    assert set(disc.city_case_ids) == FIVE and not SIX & set(disc.case_milestones)


def test_a_fresh_discovery_keeps_the_record(cache, monkeypatch):
    L.remove_foreign_cases(cache, FIX["caches"])
    monkeypatch.setattr(L, "search_taipei_cases_api", lambda *a, **k: _city_rows(*sorted(FIVE | SIX)))
    for name in ("fetch_taipei_milestones_api", "fetch_taipei_implementation_api", "fetch_taipei_rewards_api"):
        monkeypatch.setattr(L, name, lambda c: {})
    js = cache.parent / "one.js"
    js.write_text("window.PROJECTS = " + json.dumps(
        {"schema_version": 2, "projects": [p for p in FIX["projects"] if p["project_id"] == SPLIT]},
        ensure_ascii=False) + ";", encoding="utf-8")
    (project,), _ = cli._load_projects_from_js(str(js))
    monkeypatch.setattr(L, "fetch_url", lambda *a, **k: "")
    disc = L.discover_project_links(project, cache_dir=cache, fresh=True, delay=0)
    assert set(disc.city_case_ids) == FIVE and set(disc.foreign_cases) == SIX

    # a case that the ownership check rejected does not come back by a new discovery either (step 8y)
    data = _saved(cache, SPLIT) | {"foreign_cases": {}, "view_rejected": {c: {"shape": "A"} for c in SIX}}
    (cache / SPLIT / "result.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    disc = L.discover_project_links(project, cache_dir=cache, fresh=True, delay=0)
    assert set(disc.city_case_ids) == FIVE and set(disc.view_rejected) == SIX and not SIX & set(disc.case_milestones)


# ── the refresh command ──────────────────────────────────────────────────────

@pytest.fixture
def nightly(cache, monkeypatch):
    import refresh_awaiting_caches as mod
    monkeypatch.setattr(mod, "refresh_project", lambda *a, **k: {
        "updated": [], "still_awaiting": [], "error": ""})
    keys = {pid: ("s", "p", "", (), "") for pid in FIX["caches"]}
    return lambda: mod._refresh(cache, keys, [SPLIT])


def test_the_daily_refresh_removes_what_it_let_in(nightly, cache, capsys):
    assert nightly() == 0
    out = capsys.readouterr().out
    assert set(_saved(cache, SPLIT)["city_case_ids"]) == FIVE
    assert "11411016" in out and LARGE in out and "9 foreign case(s) removed" in out


def test_too_many_at_once_is_reported_and_left(nightly, cache, capsys, monkeypatch):
    import refresh_awaiting_caches as mod
    monkeypatch.setattr(mod, "MAX_FOREIGN", 8)
    before = (cache / SPLIT / "result.json").read_bytes()
    assert nightly() == 0, "a finding for a person does not stop the cycle"
    out = capsys.readouterr().out
    assert "9 foreign case(s) selected, more than 8" in out and "remove_foreign_cases.py" in out
    assert (cache / SPLIT / "result.json").read_bytes() == before


# ── the admission of a named case ────────────────────────────────────────────

def _adapters(**change):
    c = {cid: dict(v) for cid, v in FIX["city"].items()}
    base = {k: (lambda cid, k=k: dict(c[cid][k])) for k in ("header", "milestones", "implementation", "rewards")}
    return base | change


def _admit(cache, cid, pid=YC253_1, fetch=None):
    disc = L.DiscoveryResult(**_saved(cache, pid))
    why = L.admit_named_case(disc, cid, held=L.HeldCases(cache, FIX["caches"]), fetch=fetch or _adapters())
    return why, disc


def test_a_named_case_joins_with_every_layer(cache):
    L.remove_foreign_cases(cache, FIX["caches"])
    why, disc = _admit(cache, "10405042")
    assert why == "" and disc.city_case_ids == ["10405042"]
    assert disc.case_schedules["10405042"] == "施工中"
    assert disc.taipei_milestones["核定日期"] == "2022/01/04"
    assert disc.implementation["10405042"] and disc.rewards["10405042"]
    assert "253-1地號等16筆" in disc.candidate_names["10405042"]


@pytest.mark.parametrize("cid, change, reason", [
    ("10405042", {"header": lambda c: {}}, "names no case"),
    ("10405042", {"header": lambda c: {"CASE_NAME": "擬訂臺北市南港區玉成段二小段166地號等12筆土地都市更新事業計畫案"}}, "another unit"),
    ("10901211", {}, "held by"),
    ("10203261", {}, "recorded as foreign"),
])
def test_a_named_case_that_is_not_the_units_is_refused(cache, cid, change, reason):
    L.remove_foreign_cases(cache, FIX["caches"])
    before = L.DiscoveryResult(**_saved(cache, YC253_1))
    why, disc = _admit(cache, cid, fetch=_adapters(**change))
    assert reason in why and disc == before


def test_a_failed_read_joins_nothing(cache):
    def stall(cid):
        raise TimeoutError("stall")
    before = L.DiscoveryResult(**_saved(cache, YC253_1))
    why, disc = _admit(cache, "10405042", fetch=_adapters(rewards=stall))
    assert "TimeoutError" in why and disc == before


def test_the_admission_command_joins_the_two_and_backs_up(cache, tmp_path):
    import admit_unit_cases as ac
    L.remove_foreign_cases(cache, FIX["caches"])
    before = (cache / YC253_1 / "result.json").read_bytes()
    plan = ac.run_named(cache, FIX["caches"], YC253_1, ["10405042", "10405044"], tmp_path / "bak", apply=False)
    assert plan["plan"] == ["10405042", "10405044"] and (cache / YC253_1 / "result.json").read_bytes() == before
    rep = ac.run_named(cache, FIX["caches"], YC253_1, ["10405042", "10405044", "10901211"], tmp_path / "bak",
                       apply=True, fetch=_adapters(), sleep=lambda s: None)
    assert rep["admitted"] == ["10405042", "10405044"] and "held by" in rep["refused"]["10901211"]
    assert _saved(cache, YC253_1)["city_case_ids"] == ["10405042", "10405044"]
    assert (tmp_path / "bak" / YC253_1 / "result.json").read_bytes() == before


# ── the emission ─────────────────────────────────────────────────────────────

@pytest.fixture
def emit(tmp_path):
    def run(discovered, payload_projects=None):
        js = tmp_path / "in.js"
        js.write_text("window.PROJECTS = " + json.dumps(
            {"schema_version": 2, "projects": payload_projects or FIX["projects"]}, ensure_ascii=False) + ";",
            encoding="utf-8")
        projects, _ = cli._load_projects_from_js(str(js))
        L.attach_links_to_projects(projects, discovered)
        return {p.project_id: p for p in projects}
    return run


@pytest.fixture
def corrected(cache, emit):
    L.remove_foreign_cases(cache, FIX["caches"], today="2026-12-23")
    discs = {pid: L.DiscoveryResult(**_saved(cache, pid)) for pid in FIX["caches"]}
    for cid in ("10405042", "10405044"):
        assert L.admit_named_case(discs[YC253_1], cid, held=None, fetch=_adapters()) == ""
    return emit(discs)


def test_the_split_unit_shows_its_own_approval(corrected):
    p = corrected[SPLIT]
    assert set(p.links["taipei"]) == FIVE
    assert p.links["milestones_taipei"]["核定日期"] == "2012/04/26"
    assert set(p.links["milestones_source"].values()) <= FIVE
    assert p.implementation["case_id"] in FIVE and p.rewards["case_id"] in FIVE
    assert not SIX & {o["case_id"] for o in p.links.get("orphan_nodes") or []}


def test_the_neighbours_flags_go_and_the_own_case_is_on_its_row(corrected):
    p = corrected[YC253_1]
    node, = p.members
    assert node.links["taipei"] == ["10405042"]
    assert not [f for f in node.review_flags if f.startswith(("孤兒案件", "節點未能對應"))], node.review_flags
    assert p.links["milestones_taipei"]["核定日期"] == "2022/01/04"
    assert set(p.links["milestones_source"].values()) <= {"10405042", "10405044"}


def test_a_flag_of_a_case_that_is_still_refused_stays(emit):
    """253-1 before the removal: its flag about 10405043 is derived again, once, in its place."""
    node, = emit({YC253_1: _disc(YC253_1)})[YC253_1].members
    assert len([f for f in node.review_flags if "10405043" in f]) == 1


def test_the_payload_carries_the_record_through_a_second_emission(corrected, emit):
    from urtpe.graph import build_project_graph
    first = json.loads(json.dumps([build_project_graph(p, implementer="", name="") for p in corrected.values()],
                                  ensure_ascii=False))
    split = next(p for p in first if p["project_id"] == SPLIT)
    assert set(split["links"]["foreign_cases"]) == SIX
    assert split["links"]["foreign_cases"]["11411016"]["owner"] == LARGE
    again = emit({p["project_id"]: p["links"] for p in first}, first)
    assert again[SPLIT].links["foreign_cases"] == split["links"]["foreign_cases"]
    assert "foreign_cases" not in again[LARGE].links
