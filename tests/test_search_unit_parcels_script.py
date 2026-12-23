# -*- coding: utf-8 -*-
"""scripts/search_unit_parcels.py (refresh-searches-every-parcel 1.9).

The catch-up command searches the additional parcels of every payload project, also of the
projects whose cases are all approved and which no refresh selects. The adapters are doubles
over the platform's recorded answers; nothing touches the network or the real `data/`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import search_unit_parcels as sup  # noqa: E402
from urtpe import links as L  # noqa: E402
from urtpe.lock import LOCK_NAME, SingleWriterLock  # noqa: E402

UNITS = json.loads((ROOT / "tests" / "fixtures" / "parcel_search_answers.json")
                   .read_text(encoding="utf-8"))["units"]
WANLONG = "文山區-萬隆段二小段-463地號等5筆"
HUAISHENG = "大安區-懷生段二小段-16地號等6筆"
NEW = "09210152"


def _project(pid):
    u = UNITS[pid]
    return {"project_id": pid, "anchor_recno": 1, "nodes": [
        {"recno": 1, "section": u["section"], "first_parcel": u["own_parcels"][0],
         "parcels": u["own_parcels"], "land": "", "case_name": "案"}]}


PROJECTS = {p: _project(p) for p in (HUAISHENG, WANLONG)}


def _cache(root: Path, pid, **extra) -> Path:
    u, d = UNITS[pid], root / pid
    d.mkdir(parents=True)
    held = u["held"]
    (d / "result.json").write_text(json.dumps(
        {"project_id": pid, "land_core": u["land_core"], "own_parcels": u["own_parcels"],
         "own_counts": u["own_counts"], "city_case_ids": held,
         "case_milestones": {c: {"核定日期": "2006/01/01"} for c in held},
         "case_schedules": {c: "已完工" for c in held}, **extra}, ensure_ascii=False),
        encoding="utf-8")
    return d


class City:
    def __init__(self, fail=(), detail_fails=(), blank=None):
        self.asked, self.details, self.slept = [], [], []
        self.fail, self.detail_fails = set(fail), set(detail_fails)
        self.blank = blank or {}            # {layer: case ids it answers with nothing}

    def adapters(self):
        def detail(kind, value):
            def fetch(cid):
                self.details.append((kind, cid))
                if cid in self.detail_fails:
                    raise TimeoutError("stalled")
                return {} if cid in self.blank.get(kind, ()) else dict(value)
            return fetch
        return {"search": self.search, "sleep": self.slept.append,
                "fetch_header": detail("header", {"CASE_NAME": "案", "uro_chk_date": "2005-03-22",
                                                  "NAME": "事業計畫階段─業經本府核定"}),
                "fetch_milestones": detail("milestones", {"核定日期": "2005/03/22"}),
                "fetch_implementation": detail("implementation", {"開工日期": "2006/01/01"}),
                "fetch_rewards": detail("rewards", {"獎勵": "1"})}

    def search(self, section, parcel):
        pid = next(p for p, u in UNITS.items() if u["section"] == section)
        self.asked.append((pid, parcel))
        if parcel in self.fail:
            raise TimeoutError("stalled")
        return [dict(r) for r in UNITS[pid]["answers"].get(parcel, [])]


@pytest.fixture
def tree(tmp_path):
    cache = tmp_path / "data" / ".link_cache"
    for pid in PROJECTS:
        _cache(cache, pid)
    return cache


def _run(cache, city, **kw):
    return sup.run(cache, PROJECTS, cache.parent / "bak", apply=True, delay=1.0,
                   today="2026-12-23", **{**city.adapters(), **kw})


def _saved(cache, pid):
    return json.loads((cache / pid / "result.json").read_text(encoding="utf-8"))


def _tree_bytes(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_the_dry_run_is_offline_and_writes_nothing(tree):
    before, city = _tree_bytes(tree.parent), City()
    rep = sup.run(tree, PROJECTS, tree.parent / "bak", apply=False, **city.adapters())
    assert (rep["projects"], rep["parcels"]) == (2, 9)          # 5 + 4 additional parcels
    assert city.asked == [] and city.details == []
    assert _tree_bytes(tree.parent) == before


def test_a_round_covers_every_project_before_a_second_parcel(tree):
    city = City()
    _run(tree, city, max_searches=4)
    assert [p for p, _ in city.asked] == [HUAISHENG, WANLONG, HUAISHENG, WANLONG]
    assert city.asked[:2] == [(HUAISHENG, "45-2"), (WANLONG, "500")]


def test_the_next_run_finishes_the_round_before_it_starts_another(tree):
    """The live round of 2026-12-23 stopped at its time limit after 417 of 600 projects. The
    next run would have asked those for a second parcel before the other 183 got one."""
    _run(tree, City(), max_searches=1)
    city = City()
    _run(tree, city, max_searches=3)
    assert [p for p, _ in city.asked] == [WANLONG, HUAISHENG, WANLONG]


def test_a_parcel_without_an_answer_is_first_in_the_next_run(tree):
    _run(tree, City(fail={"45-2"}), max_searches=2)          # 懷生16 got no answer, 萬隆463 did
    city = City()
    _run(tree, city, max_searches=1)
    assert city.asked == [(HUAISHENG, "45-2")]


def test_the_first_round_reaches_a_resolved_project(tree):
    rep = _run(tree, City(), max_searches=2)
    assert rep["added"][WANLONG] == [NEW]
    assert sorted(rep["added"][HUAISHENG]) == ["09503209", "11301131"]


def test_a_joined_case_carries_every_layer(tree):
    _run(tree, City(), max_searches=2)
    s = _saved(tree, WANLONG)
    assert s["city_case_ids"] == UNITS[WANLONG]["held"] + [NEW]
    assert "463地號等5筆" in s["candidate_names"][NEW]
    assert s["case_schedules"][NEW] and s["case_headers"][NEW]["uro_chk_date"] == "2005-03-22"
    assert s["case_milestones"][NEW] == {"核定日期": "2005/03/22"}
    assert s["implementation"][NEW] and s["rewards"][NEW]


def test_the_held_cases_keep_place_dates_and_status(tree):
    before = _saved(tree, WANLONG)
    city = City()
    _run(tree, city, max_searches=2)
    after = _saved(tree, WANLONG)
    for cid in UNITS[WANLONG]["held"]:
        for field in ("case_milestones", "case_schedules"):
            assert after[field][cid] == before[field][cid]
    assert {cid for _, cid in city.details} == {NEW, "09503209", "11301131"}


def test_a_changed_cache_is_backed_up_before_it_is_written(tree):
    before = (tree / WANLONG / "result.json").read_bytes()
    rep = _run(tree, City(), max_searches=2)
    assert sorted(rep["written"]) == sorted(PROJECTS)
    assert (tree.parent / "bak" / WANLONG / "result.json").read_bytes() == before


def test_the_backup_keeps_the_first_state_when_a_later_round_adds_more(tree):
    before = (tree / HUAISHENG / "result.json").read_bytes()
    city, real = City(), City.search

    def one_at_a_time(self, section, parcel):
        rows = real(self, section, parcel)
        want = {"45-2": "09503209", "44": "11301131", "45": "11301131"}.get(parcel)
        return [r for r in rows if r["case_id"] == want] if want else rows
    city.search = one_at_a_time.__get__(city)
    _run(tree, city)
    assert len(_saved(tree, HUAISHENG)["city_case_ids"]) == len(UNITS[HUAISHENG]["held"]) + 2
    assert (tree.parent / "bak" / HUAISHENG / "result.json").read_bytes() == before


def test_a_search_that_finds_nothing_leaves_the_cache_file_alone(tree):
    (tree / WANLONG / "result.json").write_text(json.dumps(
        {**_saved(tree, WANLONG), "city_case_ids": UNITS[WANLONG]["held"] + [NEW]},
        ensure_ascii=False), encoding="utf-8")
    before = (tree / WANLONG / "result.json").stat().st_mtime_ns
    rep = _run(tree, City(), max_searches=2)
    assert (tree / WANLONG / "result.json").stat().st_mtime_ns == before
    assert WANLONG not in rep["written"]
    assert L.load_parcel_record(tree, WANLONG)["answered"] == {"萬隆段二小段 500": "2026-12-23"}


def test_a_second_run_repeats_nothing(tree):
    _run(tree, City())
    city = City()
    rep = _run(tree, city)
    assert city.asked == [] and city.details == [] and rep["written"] == []


def test_the_third_failure_stops_the_run_and_keeps_what_it_found(tree):
    city = City(fail={"45-2", "471", "17-5"})
    rep = _run(tree, city)
    assert rep["stopped"] == "failures"
    assert len([p for _, p in city.asked if p in city.fail]) == 3
    assert city.asked[-1][1] in city.fail, "nothing is asked after the third failure"
    assert NEW in _saved(tree, WANLONG)["city_case_ids"]
    assert "懷生段二小段 45-2" not in L.load_parcel_record(tree, HUAISHENG)["answered"]


def test_a_failed_parcel_is_not_asked_again_in_the_same_run(tree):
    city = City(fail={"45-2"})
    _run(tree, city)
    assert [p for _, p in city.asked].count("45-2") == 1


def test_a_case_whose_details_fail_is_not_joined_and_its_parcel_is_asked_again(tree):
    rep = _run(tree, City(detail_fails={NEW}), max_searches=2)
    assert NEW not in _saved(tree, WANLONG)["city_case_ids"]
    assert WANLONG in rep["errors"]
    assert L.load_parcel_record(tree, WANLONG)["answered"] == {}
    assert _run(tree, City(), max_searches=2)["added"][WANLONG] == [NEW]


def test_a_case_whose_header_names_nothing_is_not_joined(tree):
    """The header adapter reads a block page as {}. Joining on that would keep an empty case
    for good: no refresh selects these projects, so nothing would repair it."""
    rep = _run(tree, City(blank={"header": {NEW}}), max_searches=2)
    assert NEW not in _saved(tree, WANLONG)["city_case_ids"]
    assert NEW in rep["errors"][WANLONG][0]
    assert L.load_parcel_record(tree, WANLONG)["answered"] == {}


def test_a_joined_case_without_dates_is_named(tree, capsys):
    rep = _run(tree, City(blank={"milestones": {NEW}}), max_searches=2)
    assert NEW in _saved(tree, WANLONG)["city_case_ids"]
    assert rep["no_dates"] == {WANLONG: [NEW]}
    sup._print(rep, tree)
    assert "no dates" in capsys.readouterr().out


def test_the_limits_stop_the_run_and_are_named(tree):
    assert _run(tree, City(), max_searches=1)["stopped"] == "searches"
    now = [0.0]
    city = City()
    city.slept = type("S", (), {"append": lambda self, s: now.__setitem__(0, now[0] + 40)})()
    assert _run(tree, city, max_seconds=60, clock=lambda: now[0])["stopped"] == "time"


def test_requests_are_paced(tree):
    city = City()
    _run(tree, city, max_searches=2)
    assert len(city.slept) >= len(city.asked) + len(city.details) and set(city.slept) == {1.0}


def test_a_case_another_project_holds_is_reported_only(tree):
    s = _saved(tree, HUAISHENG)
    s["city_case_ids"].append(NEW)
    (tree / HUAISHENG / "result.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    rep = _run(tree, City(), max_searches=2)
    assert WANLONG not in rep["added"]
    assert rep["held_elsewhere"][WANLONG][NEW]["holders"] == [HUAISHENG]


def test_a_project_without_a_cache_is_named_and_gets_none(tree):
    import shutil
    shutil.rmtree(tree / WANLONG)
    rep = _run(tree, City())
    assert rep["no_cache"] == [WANLONG] and not (tree / WANLONG).exists()


# ── the command line ─────────────────────────────────────────────────────────

def _main(tree, *flags):
    payload = tree.parent / "projects.json"
    payload.write_text(json.dumps({"projects": list(PROJECTS.values())}, ensure_ascii=False),
                       encoding="utf-8")
    return sup.main(["--cache", str(tree), "--payload", str(payload), *flags])


def test_the_default_is_a_dry_run(tree, capsys, monkeypatch):
    monkeypatch.setattr(L, "_post_taipei_api", lambda *a, **k: pytest.fail("a live request"))
    assert _main(tree) == 0
    out = capsys.readouterr().out
    assert "9 parcel(s)" in out and "2 project(s)" in out
    assert not (tree.parent / LOCK_NAME).exists()


def test_a_held_lock_exits_five_and_writes_nothing(tree, monkeypatch):
    monkeypatch.setattr(L, "_post_taipei_api", lambda *a, **k: pytest.fail("a live request"))
    before = _tree_bytes(tree)
    lock = SingleWriterLock(tree.parent)
    lock.acquire()
    try:
        assert _main(tree, "--apply") == 5
    finally:
        lock.release()
    assert _tree_bytes(tree) == before


def test_apply_runs_under_the_lock_and_names_the_rebuild(tree, capsys, monkeypatch):
    seen = {}

    def fake_run(cache_dir, projects, backup_dir, **kw):
        seen.update(kw, lock=(tree.parent / LOCK_NAME).exists())
        rep = sup.new_report()
        rep["added"] = {WANLONG: [NEW]}
        return rep
    monkeypatch.setattr(sup, "run", fake_run)
    assert _main(tree, "--apply", "--max-searches", "7", "--max-minutes", "2") == 0
    assert seen["lock"] and seen["max_searches"] == 7 and seen["max_seconds"] == 120
    assert "--from-js viewer/projects.data.js" in capsys.readouterr().out
    SingleWriterLock(tree.parent).acquire().release()


def test_a_run_that_failures_ended_exits_one(tree, monkeypatch, capsys):
    def fake_run(*a, **kw):
        return {**sup.new_report(), "stopped": "failures"}
    monkeypatch.setattr(sup, "run", fake_run)
    assert _main(tree, "--apply") == 1
    assert "stopped early" in capsys.readouterr().out
