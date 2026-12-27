# -*- coding: utf-8 -*-
"""refresh-searches-every-parcel: the callers of the additional-parcel search.

`refresh_project`, the two standing drivers and first discovery. The rule they share is in
tests/test_additional_parcels.py; here is what each caller must do with it. The one that
matters most: a failed or slow *additional* search must never change the exit code of
`refresh_awaiting_caches.py`, because the daily cycle stops at the first non-zero exit.

Every adapter is a double. Nothing touches the network or the real `data/`.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import links as L  # noqa: E402

UNITS = json.loads((ROOT / "tests" / "fixtures" / "parcel_search_answers.json")
                   .read_text(encoding="utf-8"))["units"]
WANLONG = "文山區-萬隆段二小段-463地號等5筆"
HUAISHENG = "大安區-懷生段二小段-16地號等6筆"
NEW = "09210152"


def _script(name):
    spec = importlib.util.spec_from_file_location(f"{name}_extra", ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _names(pid):
    return {r["case_id"]: r["case_name"] for rows in UNITS[pid]["answers"].values() for r in rows}


def _cache(root: Path, pid=WANLONG, ids=None) -> Path:
    u, d = UNITS[pid], root / pid
    d.mkdir(parents=True)
    ids = list(u["held"]) if ids is None else ids
    (d / "result.json").write_text(json.dumps(
        {"project_id": pid, "land_core": u["land_core"], "own_parcels": u["own_parcels"],
         "own_counts": u["own_counts"], "city_case_ids": ids,
         "case_milestones": {c: {} for c in ids}}, ensure_ascii=False), encoding="utf-8")
    return d


def _saved(root, pid=WANLONG):
    return json.loads((root / pid / "result.json").read_text(encoding="utf-8"))


def _key(pid=WANLONG):
    u = UNITS[pid]
    return (u["section"], u["own_parcels"][0], "案", list(u["own_parcels"]), "")


class City:
    """The recorded platform with a log of what was asked."""

    def __init__(self, pid=WANLONG, fail=(), first_fails=False, detail_fails=(), no_header=()):
        self.pid, self.fail, self.first_fails = pid, set(fail), first_fails
        self.detail_fails, self.no_header = set(detail_fails), set(no_header)
        self.first, self.extra = [], []

    def search(self, section, parcel, dropped_out=None, anchor_name="", extra_sections=None,
               own_parcels=None, own_counts=None, land_core=""):
        self.first.append(parcel)
        if self.first_fails:
            raise TimeoutError("stalled")
        return [dict(r) for r in UNITS[self.pid]["answers"][parcel]
                if r["case_id"] in UNITS[self.pid]["held"]]

    def search_extra(self, section, parcel):
        self.extra.append(parcel)
        if parcel in self.fail:
            raise TimeoutError("stalled")
        return [dict(r) for r in UNITS[self.pid]["answers"].get(parcel, [])]

    def milestones(self, cid):
        if cid in self.detail_fails:
            raise TimeoutError("stalled")
        return {"核定日期": "2005/03/22"}

    def header(self, cid):
        if cid in self.no_header:
            return {}                       # what the adapter makes of a block page
        return {"CASE_NAME": _names(self.pid).get(cid, "案"), "NAME": "事業計畫階段─業經本府核定"}


def _refresh(root, city, *, key=None, budget="default", **kw):
    if budget == "default":
        budget = L.ParcelSearchBudget(per_project=2)
    return L.refresh_project(
        root, city.pid, fetch=city.milestones, fetch_status=city.header, search=city.search,
        search_extra=city.search_extra, search_key=key or _key(city.pid), parcel_budget=budget, **kw)


# ── refresh_project ──────────────────────────────────────────────────────────

def test_the_refresh_asks_the_first_parcel_and_two_more_and_joins_the_case(tmp_path):
    _cache(tmp_path)
    city = City()
    before = _saved(tmp_path)["city_case_ids"]
    rep = _refresh(tmp_path, city)
    assert city.first == ["463"] and city.extra == ["500", "471"]
    saved = _saved(tmp_path)
    assert saved["city_case_ids"] == before + [NEW], "appended, never inserted"
    assert saved["case_milestones"][NEW] == {"核定日期": "2005/03/22"}
    assert saved["case_case_names"][NEW] == _names(WANLONG)[NEW]
    added = [a for a in rep["added"] if a["case_id"] == NEW]
    assert added and added[0]["parcel"] == "500"
    assert L.load_parcel_record(tmp_path, WANLONG)["answered"].keys() == {
        "萬隆段二小段 500", "萬隆段二小段 471"}


def test_a_second_refresh_continues_with_the_parcels_not_yet_asked(tmp_path):
    _cache(tmp_path)
    _refresh(tmp_path, City())
    again = City()
    _refresh(tmp_path, again)
    assert again.extra == ["466", "499"]


def test_a_failed_additional_search_does_not_fail_the_project(tmp_path):
    _cache(tmp_path)
    rep = _refresh(tmp_path, City(fail={"500"}))
    assert rep["error"] == ""
    assert [u["parcel"] for u in rep["parcel_search"]["unanswered"]] == ["500"]
    assert NEW in _saved(tmp_path)["city_case_ids"], "471 lists the case too"
    assert "萬隆段二小段 500" not in L.load_parcel_record(tmp_path, WANLONG)["answered"]


def test_a_failed_first_parcel_search_still_fails_the_project(tmp_path):
    d = _cache(tmp_path)
    before = (d / "result.json").read_bytes()
    city = City(first_fails=True)
    rep = _refresh(tmp_path, city)
    assert rep["error"].startswith("search:") and city.extra == []
    assert (d / "result.json").read_bytes() == before


def _nowhere(saved, cid):
    return not any(cid in v for v in saved.values() if isinstance(v, (list, dict)))


@pytest.mark.parametrize("how", ["milestones", "header", "implementation", "rewards"])
def test_a_found_case_that_cannot_be_read_does_not_fail_the_project(tmp_path, how):
    """The reads of a found case follow the search, and a stall there would stop the daily
    cycle just as well. The case leaves without a trace, and its parcel is asked again: a
    noted answer would hide the case until every other parcel had been asked twice."""
    def stall(cid):
        if cid == NEW:
            raise TimeoutError("stalled")
        return {}
    _cache(tmp_path)
    city = City(detail_fails={NEW} if how == "milestones" else (),
                no_header={NEW} if how == "header" else ())
    budget = L.ParcelSearchBudget(per_project=2)
    rep = _refresh(tmp_path, city, budget=budget,
                   fetch_implementation=stall if how == "implementation" else lambda cid: {},
                   fetch_rewards=stall if how == "rewards" else lambda cid: {})
    assert rep["error"] == ""
    saved = _saved(tmp_path)
    assert _nowhere(saved, NEW)
    held = UNITS[WANLONG]["held"]
    assert saved["city_case_ids"] == held
    assert all(saved["case_milestones"][c] == {"核定日期": "2005/03/22"} for c in held)
    for kind in ("added", "updated", "status_changes"):
        assert not [x for x in rep[kind] if x["case_id"] == NEW], kind
    unanswered = rep["parcel_search"]["unanswered"]
    assert [u["parcel"] for u in unanswered] == ["500"] and NEW in unanswered[0]["error"]
    assert "萬隆段二小段 500" not in L.load_parcel_record(tmp_path, WANLONG)["answered"]
    assert (budget.failed, budget.unanswered, budget.found) == (1, 1, 0)


def test_a_held_case_that_cannot_be_read_still_fails_the_project(tmp_path):
    d = _cache(tmp_path)
    before = (d / "result.json").read_bytes()
    rep = _refresh(tmp_path, City(detail_fails={UNITS[WANLONG]["held"][0]}))
    assert rep["error"] and (d / "result.json").read_bytes() == before
    assert L.load_parcel_record(tmp_path, WANLONG)["answered"] == {}


def test_without_a_budget_the_refresh_asks_the_first_parcel_only(tmp_path):
    _cache(tmp_path)
    city = City()
    _refresh(tmp_path, city, budget=None)
    assert city.first == ["463"] and city.extra == []


def test_a_budget_of_zero_per_project_switches_the_additional_searches_off(tmp_path):
    _cache(tmp_path)
    city = City()
    rep = _refresh(tmp_path, city, budget=L.ParcelSearchBudget(per_project=0))
    assert city.extra == [] and rep["error"] == ""


def test_an_offline_caller_stays_offline(tmp_path, monkeypatch):
    """A caller that injects `fetch` alone gets no live adapter (refresh-case-status D4)."""
    _cache(tmp_path)
    monkeypatch.setattr(L, "_post_taipei_api", lambda *a, **k: pytest.fail("a live request"))
    L.refresh_project(tmp_path, WANLONG, fetch=lambda cid: {}, search_key=_key(),
                      parcel_budget=L.ParcelSearchBudget(per_project=2))


def test_a_case_the_guard_dropped_under_the_first_parcel_is_not_taken(tmp_path):
    _cache(tmp_path)
    city = City()

    def search(section, parcel, dropped_out=None, **kw):
        dropped_out[NEW] = _names(WANLONG)[NEW]
        return []
    city.search = search
    _refresh(tmp_path, city)
    assert NEW not in _saved(tmp_path)["city_case_ids"]


def test_two_projects_of_one_run_cannot_take_the_same_case(tmp_path):
    _cache(tmp_path)
    held = L.HeldCases(tmp_path, [WANLONG, "乙"])
    _refresh(tmp_path, City(), held=held)
    assert held.others(NEW, "乙") == [WANLONG]


# ── load_search_keys and the targeted refresh ────────────────────────────────

def _payload(path: Path, pids=(WANLONG,)):
    nodes = {p: {"recno": 1, "section": UNITS[p]["section"],
                 "first_parcel": UNITS[p]["own_parcels"][0], "parcels": UNITS[p]["own_parcels"],
                 "land": "", "case_name": "案"} for p in pids}
    path.write_text("window.PROJECTS = " + json.dumps(
        {"projects": [{"project_id": p, "anchor_recno": 1, "nodes": [n]}
                      for p, n in nodes.items()]}, ensure_ascii=False) + ";", encoding="utf-8")
    return path


def test_the_drivers_key_names_every_parcel(tmp_path):
    mod = _script("refresh_awaiting_caches")
    assert mod.load_search_keys(_payload(tmp_path / "p.js"))[WANLONG] == _key()


@pytest.fixture
def awaiting(tmp_path, monkeypatch):
    """The targeted refresh over real caches with the network replaced at the adapters."""
    mod = _script("refresh_awaiting_caches")
    cache = tmp_path / "data" / ".link_cache"
    cache.mkdir(parents=True)
    city = City()
    for name, fn in (("search_taipei_cases_api", city.search),
                     ("fetch_taipei_milestones_api", city.milestones),
                     ("fetch_taipei_case_header_api", city.header),
                     ("fetch_taipei_implementation_api", lambda cid: {}),
                     ("fetch_taipei_rewards_api", lambda cid: {}),
                     ("fetch_taipei_168_list_api", lambda: [])):
        monkeypatch.setattr(L, name, fn)
    monkeypatch.setattr(L, "search_taipei_cases_for_node",
                        lambda section, parcel, extra_sections=None, strict=False:
                            city.search_extra(section, parcel))
    monkeypatch.setattr(mod, "select_candidates", lambda cache_dir, payload_keys=None: [WANLONG])
    _cache(cache)
    payload = _payload(tmp_path / "p.js")
    return SimpleNamespace(city=city, cache=cache, mod=mod,
                           run=lambda *f: mod.main(["--cache", str(cache), "--payload",
                                                    str(payload), *f]))


def test_the_targeted_refresh_finds_the_case_and_names_its_parcel(awaiting, capsys):
    assert awaiting.run("--extra-parcels", "2") == 0
    out = capsys.readouterr().out
    assert NEW in out and "parcel 500" in out
    assert "additional parcels: 2 asked, 0 not answered, 1 case(s) found" in out
    assert NEW in _saved(awaiting.cache)["city_case_ids"]


def test_failed_additional_searches_leave_the_exit_code_at_zero(awaiting, capsys):
    awaiting.city.fail = {"500", "471"}
    assert awaiting.run("--extra-parcels", "2") == 0
    out = capsys.readouterr().out
    assert "2 asked, 2 not answered" in out and "500" in out


def test_a_found_case_that_cannot_be_read_leaves_the_exit_code_at_zero(awaiting, capsys):
    awaiting.city.detail_fails = {NEW}
    assert awaiting.run("--extra-parcels", "2") == 0
    assert "2 asked, 1 not answered, 0 case(s) found" in capsys.readouterr().out


def test_a_failed_first_parcel_search_still_exits_one(awaiting):
    awaiting.city.first_fails = True
    assert awaiting.run("--extra-parcels", "2") == 1


def test_the_summary_names_the_limit_that_ended_the_searches(awaiting, capsys, monkeypatch):
    awaiting.city.fail = {"500", "471"}
    monkeypatch.setattr(awaiting.mod, "MAX_FAILURES", 1)
    assert awaiting.run("--extra-parcels", "2") == 0
    out = capsys.readouterr().out
    assert "stopped" in out and "1 failed" in out


def test_the_unattended_refresh_asks_for_the_first_parcel_only(awaiting, capsys):
    """The 04:00 cycle publishes what it joins with no person looking, and it selects few of the
    projects that miss a case (1 of 8, 2026-12-23). 0 until the user raises it (board step 5f)."""
    from urtpe.cycle import build_steps
    step = next(s for s in build_steps() if s.name == "refresh")
    assert not [a for a in step.argv if "extra-parcels" in a]      # the cycle takes the default
    assert awaiting.run() == 0
    assert awaiting.city.extra == []
    assert not list(awaiting.cache.rglob(L.PARCEL_RECORD))
    out = capsys.readouterr().out
    assert "additional parcels: off" in out and "0 not answered" not in out


def test_the_step_has_time_for_the_limits():
    """The time limit must leave room in the cycle's step for the refresh itself."""
    from urtpe.cycle import build_steps
    step = next(s for s in build_steps() if s.name == "refresh")
    assert _script("refresh_awaiting_caches").MAX_SECONDS <= step.timeout / 4


# ── the whole-corpus refresh ─────────────────────────────────────────────────

def test_each_slice_of_the_whole_corpus_refresh_gets_its_own_budget(tmp_path, monkeypatch):
    rwc = _script("refresh_whole_corpus")
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    cache = tmp_path / "data" / ".link_cache"
    cache.mkdir(parents=True)
    seen = []

    def fake_refresh(cache_dir, pid, search_key=None, parcel_budget=None, held=None, **kw):
        seen.append((pid, search_key, parcel_budget, held))
        return {"error": ""}
    monkeypatch.setattr(rwc, "refresh_project", fake_refresh)
    payload = _payload(tmp_path / "p.js", (WANLONG, HUAISHENG))
    assert rwc.main(["--cache", str(cache), "--payload", str(payload), "--slices-size", "1"]) == 0
    assert {pid: key for pid, key, _, _ in seen} == {p: _key(p) for p in (WANLONG, HUAISHENG)}
    budgets = [b for _, _, b, _ in seen]
    assert all(b.per_project == 2 and b.max_seconds == 300 for b in budgets)
    assert budgets[0] is not budgets[1]
    assert all(h is not None for *_, h in seen)


# ── refresh_unplaced_by_cell_section keeps asking every parcel ───────────────

def test_the_unplaced_driver_still_asks_every_parcel(monkeypatch, tmp_path):
    mod = _script("refresh_unplaced_by_cell_section")
    seen = []

    def fake_refresh(cache_dir, pid, search_key=None, fetch_portal=None, parcel_budget=None,
                     held=None):
        seen.append(parcel_budget)
        return {"error": ""}
    monkeypatch.setattr(mod, "refresh_project", fake_refresh)
    root = tmp_path / "root"
    cache = root / "data" / ".link_cache"
    _cache(cache)
    (root / "data" / "projects.json").write_text(json.dumps({"projects": [
        {"project_id": WANLONG, "anchor_recno": 122,
         "nodes": [{"recno": 122, "section": "甲段", "first_parcel": "1", "parcels": ["1", "2"]}]}]}),
        encoding="utf-8")
    monkeypatch.setattr(mod, "ROOT", root)
    monkeypatch.setattr(mod, "CACHE_DIR", cache)
    mod.main([])
    assert len(seen) == 1 and seen[0].per_project is None


# ── first discovery ──────────────────────────────────────────────────────────

def _project(pid=WANLONG):
    from urtpe.cleanse import cleanse
    from urtpe.models import Project, RawRecord
    u = UNITS[pid]
    name = _names(pid)[NEW]
    rec = cleanse(RawRecord(1, "115/8/11", pid.split("-")[0], name,
                            f"{u['section']}463、466、471、499、500地號等5筆土地", "某建設", "某規劃"))
    return Project(project_id=pid, anchor_recno=1, members=[rec], borderline=())


@pytest.fixture
def discovery(monkeypatch):
    city = City()
    monkeypatch.setattr(L, "search_taipei_cases_api", city.search)
    monkeypatch.setattr(L, "search_taipei_cases_for_node",
                        lambda section, parcel, extra_sections=None, strict=False:
                            city.search_extra(section, parcel))
    monkeypatch.setattr(L, "fetch_taipei_milestones_api", city.milestones)
    monkeypatch.setattr(L, "fetch_taipei_implementation_api", lambda cid: {})
    monkeypatch.setattr(L, "fetch_taipei_rewards_api", lambda cid: {})
    monkeypatch.setattr(L, "build_portal_index", lambda *a, **k: [])
    monkeypatch.setattr(L, "load_fallback_mapping", lambda *a, **k: {})
    monkeypatch.setattr(L, "_OVERRIDE_CACHE", {})
    return city


def test_first_discovery_asks_two_more_parcels(tmp_path, discovery):
    # The project's 地號 cell prints no district, so its own land core lacks one; the unit
    # rule must read the core the project id spells, or it refuses every case.
    res = L.LinksDiscovery(str(tmp_path), delay=0).run([_project()])[WANLONG]
    assert discovery.first == ["463"] and discovery.extra == ["500", "471"]
    assert res.city_case_ids[-1] == NEW and res.error == ""
    assert res.candidate_names[NEW] == _names(WANLONG)[NEW]
    assert res.case_milestones[NEW]
    assert len(L.load_parcel_record(tmp_path, WANLONG)["answered"]) == 2


def test_an_older_case_found_last_moves_no_date_back_in_first_discovery(tmp_path, discovery, monkeypatch):
    """keep-latest-case-date: a found case is read last, and it is mostly an old one."""
    held = UNITS[WANLONG]["held"][0]
    dates = {held: {"核定日期": "2010/05/06"}, NEW: {"核定日期": "2005/03/22", "申請計畫日期": "2004/01/02"}}
    monkeypatch.setattr(L, "fetch_taipei_milestones_api", lambda cid: dict(dates.get(cid, {})))
    res = L.LinksDiscovery(str(tmp_path), delay=0).run([_project()])[WANLONG]
    assert res.city_case_ids[-1] == NEW
    assert res.taipei_milestones == {"核定日期": "2010/05/06", "申請計畫日期": "2004/01/02"}
    assert res.milestones_source == {"核定日期": held, "申請計畫日期": NEW}


def test_a_failed_additional_search_is_no_error_of_the_discovery(tmp_path, discovery, capsys):
    discovery.fail = {"500", "471"}
    res = L.LinksDiscovery(str(tmp_path), delay=0).run([_project()])[WANLONG]
    assert res.error == ""
    assert "2 not answered" in capsys.readouterr().out


def test_discovery_drops_a_found_case_it_cannot_read(tmp_path, discovery):
    discovery.detail_fails = {NEW}
    res = L.LinksDiscovery(str(tmp_path), delay=0).run([_project()])[WANLONG]
    assert res.error == "" and _nowhere(vars(res), NEW)
    assert "萬隆段二小段 500" not in L.load_parcel_record(tmp_path, WANLONG)["answered"]


def test_a_failed_first_search_asks_nothing_more(tmp_path, discovery):
    discovery.first_fails = True
    res = L.LinksDiscovery(str(tmp_path), delay=0).run([_project()])[WANLONG]
    assert "Taipei search failed" in res.error and discovery.extra == []


def test_a_rebuild_over_cached_projects_asks_nothing(tmp_path, discovery, capsys):
    L.LinksDiscovery(str(tmp_path), delay=0).run([_project()])
    discovery.first.clear(), discovery.extra.clear(), capsys.readouterr()
    L.LinksDiscovery(str(tmp_path), delay=0).run([_project()])
    assert discovery.first == [] and discovery.extra == []
    assert "additional parcels" not in capsys.readouterr().out


def test_discovery_of_one_project_without_a_budget_is_unchanged(tmp_path, discovery):
    L.discover_project_links(_project(), tmp_path, delay=0)
    assert discovery.extra == []


def test_first_discovery_leaves_time_in_the_ingest_step():
    from urtpe.cycle import build_steps
    step = next(s for s in build_steps() if s.name == "ingest")
    assert L.DISCOVERY_MAX_SECONDS <= step.timeout / 4


# ── the node resolver is not limited ─────────────────────────────────────────

def test_the_resolver_still_asks_every_parcel_of_the_node():
    from urtpe.models import RawRecord
    from urtpe.cleanse import cleanse
    asked = []
    member = cleanse(RawRecord(
        1, "2025/7/22", "中正區", "擬訂臺北市中正區臨沂段三小段412地號等6筆土地都市更新事業計畫案",
        "臨沂段三小段412、413、414、415、418、419地號等6筆土地", "某", "某"))
    L.resolve_node_cases(member, L.DiscoveryResult(project_id="x", land_core="x"),
                         fetch_header=lambda cid: {}, fetch_milestones=lambda cid: {},
                         search=lambda s, p, **kw: asked.append(p) or [], sleep=lambda s: None)
    assert set(asked) == {"412", "413", "414", "415", "418", "419"}


# ── an aliased cache carries the project's former id ─────────────────────────

def test_an_aliased_cache_is_searched_under_the_current_id(tmp_path, monkeypatch):
    """After an identity churn the cache lies in the former id's directory and names it. The
    unit rule, the holders and the record must all use the id the payload uses."""
    former = "文山區-萬隆段二小段-499地號等2筆"
    d = _cache(tmp_path)
    data = json.loads((d / "result.json").read_text(encoding="utf-8"))
    (d / "result.json").write_text(json.dumps({**data, "project_id": former}, ensure_ascii=False),
                                   encoding="utf-8")
    d.rename(tmp_path / former)
    monkeypatch.setattr(L, "load_alias_table", lambda cache_dir: {WANLONG: (former,)})
    held = L.HeldCases(tmp_path, [WANLONG])
    rep = _refresh(tmp_path, City(), held=held)
    assert [f["case_id"] for f in rep["parcel_search"]["found"]] == [NEW]
    assert held.others(NEW, WANLONG) == []
    # the refresh writes the current id's directory; the next run must read the record there
    again = City()
    _refresh(tmp_path, again, held=held)
    assert again.extra == ["466", "499"]
    third = City()
    _refresh(tmp_path, third, held=held)
    assert sorted(third.extra) == ["471", "500"], "the oldest answers, by the current record"
