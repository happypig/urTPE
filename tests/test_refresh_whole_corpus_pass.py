# -*- coding: utf-8 -*-
"""last-asked-record, goal 3 (board A14): a second full pass with refresh_whole_corpus.py is possible.

Measured 2026-12-24: the checkpoint of 2026-11-04 left 7 projects and had no reset, nothing read --delay, a
failed project counted as finished, no guard ran, no national page was asked again, and the 168 list was
downloaded for each project.
"""
import importlib
import json
import sys
from pathlib import Path

import pytest

from tests.fake_portals import BLOCK, FakePortals, view_page
from tests.test_last_answered import NAME, make
from urtpe import answers as A
from urtpe import links as L
from urtpe.lock import LOCK_NAME, SingleWriterLock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
PIDS = [f"大安區-測試段一小段-{i}地號等3筆" for i in (1, 2, 3)]
VIEW = {p: str(70 + i) for i, p in enumerate(PIDS)}
OLD_DATES = {"事業計畫核定日期": "110.01.05"}


@pytest.fixture
def tool():
    return importlib.import_module("refresh_whole_corpus")


class Corpus:
    def __init__(self, tmp_path, tool, portals):
        self.tool, self.portals = tool, portals
        self.cache, self.payload = tmp_path / "data" / ".link_cache", tmp_path / "p.js"
        self.folders = {}
        for i, pid in enumerate(PIDS):
            self.folders[pid] = make(self.cache, pid, city_case_ids=[f"1100000{i}"], twur_view_id=VIEW[pid],
                                     twur_url="u", national_milestones=dict(OLD_DATES), status="resolved")
            (self.folders[pid] / "view.html").write_text(view_page(), encoding="utf-8")
            self.copy(pid).write_text(view_page(), encoding="utf-8")
        self.payload.write_text("window.PROJECTS = " + json.dumps({"projects": [
            {"project_id": p, "anchor_recno": 1, "nodes": [{"recno": 1, "section": "測試段一小段", "first_parcel": str(i + 1),
                                                             "parcels": [str(i + 1)], "land": ""}]}
            for i, p in enumerate(PIDS)]}) + ";", encoding="utf-8")

    def copy(self, pid):
        return self.cache / f"https___twur_nlma_gov_tw_zh_urban_rebuild_view_{VIEW[pid]}.html"

    def run(self, *flags):
        return self.tool.main(["--cache", str(self.cache), "--payload", str(self.payload), "--delay", "0", *flags])

    def finished(self):
        return self.tool.read_checkpoint(self.cache / self.tool.CHECKPOINT)["finished"]

    def dates(self, pid):
        return json.loads((self.folders[pid] / "result.json").read_text(encoding="utf-8"))["national_milestones"]


@pytest.fixture
def corpus(tmp_path, tool, monkeypatch):
    p = FakePortals().install(monkeypatch)
    p.say["headers"] = [{"CASE_NAME": NAME, "NAME": "事業計畫階段─業經本府核定"}]
    p.say["dates"] = [{"Uro_Chk_Date": "2021/01/05"}]
    p.say["permits"] = [{"Ulic_Date": "2022/01/01"}]
    p.say["list"] = [{"case_id": "10000001", "T_name": "x", "TotalCount": 1}]
    return Corpus(tmp_path, tool, p)


def test_one_pass_reads_the_168_list_once_and_records_the_answers(corpus, capsys):
    assert corpus.run("--slices-size", "2") == 0                 # two slices, one list
    assert corpus.finished() == PIDS and corpus.portals.count("list") == 1 and corpus.portals.count("page") == 0
    assert all(set(A.read(f)) == {"search", "dates", "headers", "permits"} for f in corpus.folders.values())
    out = capsys.readouterr().out
    assert "header: 3 fetched" in out and "permit: 3 fetched" in out and "page: 0 fetched / 3 skipped" in out


# --- the reset --------------------------------------------------------------------------------

def test_a_reset_starts_a_new_pass_and_keeps_the_old_checkpoint(corpus):
    assert corpus.run() == 0
    asked = len(corpus.portals.asked)
    assert corpus.run() == 0 and len(corpus.portals.asked) == asked          # everything is finished
    assert corpus.run("--reset") == 0 and corpus.portals.count("headers") == 6
    kept = [p for p in corpus.cache.glob(".refresh_checkpoint.*.json")]
    assert len(kept) == 1 and corpus.tool.read_checkpoint(kept[0])["finished"] == PIDS


def test_a_reset_without_a_checkpoint_is_a_normal_run(corpus):
    assert corpus.run("--reset") == 0 and corpus.finished() == PIDS


def test_a_dry_run_shows_the_new_pass_and_changes_nothing(corpus, capsys):
    corpus.run()
    before = {p.name: p.read_bytes() for p in corpus.cache.iterdir() if p.is_file()}
    capsys.readouterr()
    assert corpus.run("--reset", "--dry-run") == 0
    assert "3 projects" in capsys.readouterr().out
    assert {p.name: p.read_bytes() for p in corpus.cache.iterdir() if p.is_file()} == before


def test_a_reset_needs_the_lock(corpus):
    corpus.run()
    holder = SingleWriterLock(corpus.cache.parent).acquire()
    try:
        assert corpus.run("--reset") == 5
    finally:
        holder.release()
    assert corpus.finished() == PIDS and not list(corpus.cache.glob(".refresh_checkpoint.*.json"))


# --- a failed project is not finished ----------------------------------------------------------

@pytest.mark.parametrize("service, what", [("headers", "11000001"), ("search", "2")])
@pytest.mark.parametrize("reply", [OSError("stall"), BLOCK])
def test_a_project_that_failed_is_named_and_asked_again(corpus, capsys, service, what, reply):
    corpus.portals.say[(service, what)] = reply
    assert corpus.run() == 1
    assert corpus.finished() == [PIDS[0], PIDS[2]]
    assert f"FAILED {'search' if service == 'search' else 'header'}: {PIDS[1]}" in capsys.readouterr().out
    del corpus.portals.say[(service, what)]
    asked = corpus.portals.count("headers")
    assert corpus.run() == 0 and corpus.finished() == [PIDS[0], PIDS[2], PIDS[1]]
    assert corpus.portals.count("headers") == asked + 1                       # only the one that failed


def test_a_permit_that_stalls_leaves_the_project_unfinished(corpus):
    f = corpus.folders[PIDS[1]] / "result.json"
    data = json.loads(f.read_text(encoding="utf-8"))
    data["implementation"] = {"11000001": {"Eng_Start_Date": "2023/05/02"}}
    f.write_text(json.dumps(data), encoding="utf-8")
    corpus.portals.say[("permits", "11000001")] = OSError("stall")
    assert corpus.run() == 1 and corpus.finished() == [PIDS[0], PIDS[2]]


# --- the delay -----------------------------------------------------------------------------------

def test_the_delay_is_between_any_two_requests_and_covers_a_retry(monkeypatch):
    p, now, slept = FakePortals().install(monkeypatch), [100.0], []

    def sleep(s):
        slept.append(s)
        now[0] += s
    p.say["headers"] = lambda fields: OSError("once") if p.count("headers") == 1 else [{"NAME": "x"}]
    p.say["page"] = view_page()
    with L.paced(5, clock=lambda: now[0], sleep=sleep):
        L.fetch_taipei_case_header_api("1")                       # fails once, then answers
        now[0] += 2
        L.fetch_view_page("7")
        now[0] += 60
        L.fetch_taipei_case_header_api("2")
    assert slept == [5, 3]                                        # no wait before the first, none after a long pause
    L.fetch_taipei_case_header_api("3")
    assert slept == [5, 3]                                        # and none outside the block


def test_the_pause_is_no_time_of_a_search(monkeypatch):
    """The slice's limit for additional parcels is 300 s of the city's time. With the default pause of 1 s, about 225
    searches in a slice would reach it by waiting alone, and parcels would be left out in silence."""
    p, now = FakePortals().install(monkeypatch), [0.0]

    def tick(s):
        now[0] += s
    p.say["search"] = lambda fields: tick(2) or []
    p.say["permits"] = lambda fields: tick(2) or [{"Ulic_Date": "2022/01/01"}]
    budget = L.ParcelSearchBudget(per_project=None, max_seconds=300, clock=lambda: now[0])
    permits = L.RereadBudget(max_seconds=300, clock=lambda: now[0])
    disc = L.DiscoveryResult(project_id=PIDS[0], land_core="x", implementation={"1": {"a": "b"}})
    report = {"permits_left_out": 0, "permits_reread": 0, "permits_kept": [], "permit_changes": []}
    with L.paced(10, clock=lambda: now[0], sleep=tick):
        L.search_additional_parcels(disc, "測試段一小段", ["2", "3", "4"], budget=budget)
        L._read_permit_again(disc, "1", L.fetch_taipei_implementation_api, permits, L.Heard(), report)
    assert now[0] == 38 and budget.seconds == 6 and permits.seconds == 2


def test_the_tool_uses_its_delay(corpus, monkeypatch):
    seen, real = [], L.paced
    monkeypatch.setattr(corpus.tool, "paced", lambda s: seen.append(s) or real(0))
    corpus.run("--delay", "2.5")
    assert seen == [2.5]


# --- the national page ------------------------------------------------------------------------------

def test_a_changed_page_reaches_the_cache_and_both_copies(corpus, capsys):
    page = view_page(dates=[("事業計畫核定日期", "110.01.05"), ("權利變換計畫核定日期", "115.10.01")], cases=["11000009"])
    corpus.portals.say["page"] = view_page(updated="115.11.30")     # a new date on the page is no change
    corpus.portals.say[("page", VIEW[PIDS[1]])] = page
    assert corpus.run("--national") == 0
    assert corpus.portals.count("page") == 3
    assert corpus.dates(PIDS[0]) == OLD_DATES and corpus.dates(PIDS[1])["權利變換計畫核定日期"] == "115.10.01"
    assert corpus.copy(PIDS[1]).read_text(encoding="utf-8") == page
    assert (corpus.folders[PIDS[1]] / "view.html").read_text(encoding="utf-8") == page
    assert all("national_page" in A.read(f) for f in corpus.folders.values())
    out = capsys.readouterr().out
    assert "權利變換計畫核定日期: (none) -> 115.10.01" in out and "11000009" in out and "page: 3 fetched" in out


@pytest.mark.parametrize("reply", [BLOCK, OSError("reset")])
def test_a_page_that_is_none_changes_nothing_and_fails_the_project(corpus, capsys, reply):
    corpus.portals.say["page"] = view_page()
    corpus.portals.say[("page", VIEW[PIDS[1]])] = reply
    assert corpus.run("--national") == 1
    assert corpus.finished() == [PIDS[0], PIDS[2]] and corpus.dates(PIDS[1]) == OLD_DATES
    assert corpus.copy(PIDS[1]).read_text(encoding="utf-8") == view_page()
    assert (corpus.folders[PIDS[1]] / "view.html").read_text(encoding="utf-8") == view_page()
    assert f"FAILED page: {PIDS[1]}" in capsys.readouterr().out


def test_a_page_without_dates_keeps_the_held_dates(corpus):
    corpus.portals.say["page"] = view_page(dates=())
    assert corpus.run("--national") == 0 and corpus.dates(PIDS[0]) == OLD_DATES


# --- the guard ----------------------------------------------------------------------------------------

def test_a_slice_that_loses_coverage_stops_the_run(corpus, monkeypatch, capsys):
    real = corpus.tool.refresh_project

    def loses(cache_dir, pid, **kw):
        rep = real(cache_dir, pid, **kw)
        if pid == PIDS[1]:
            f = corpus.folders[pid] / "result.json"
            f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), "national_milestones": {}}), encoding="utf-8")
        return rep
    monkeypatch.setattr(corpus.tool, "refresh_project", loses)
    assert corpus.run("--slices-size", "1") == 1
    assert corpus.finished() == [PIDS[0]] and corpus.portals.count("headers") == 2       # the third never started
    assert PIDS[1] in capsys.readouterr().err
    assert not (corpus.cache.parent / LOCK_NAME).exists()
    assert PIDS[1] in json.loads((corpus.cache / "coverage_alerts.jsonl").read_text(encoding="utf-8"))["regressions"]


# --- the lock of the one-off pass -----------------------------------------------------------------------

def test_the_rederive_pass_takes_the_lock_of_the_output_tree(corpus, monkeypatch):
    """It locked the cache folder itself, which excludes no other writer."""
    mod = importlib.import_module("refresh_rederive_pass")
    seen = []
    monkeypatch.setattr(mod, "refresh_project", lambda *a, **k: seen.append((corpus.cache.parent / LOCK_NAME).exists()) or {})
    flags = ["--cache", str(corpus.cache), "--out", str(corpus.cache), "--report", str(corpus.cache.parent / "r.json")]
    assert mod.main(flags) == 0 and seen == [True] * 3
    holder = SingleWriterLock(corpus.cache.parent).acquire()
    try:
        assert mod.main(flags) == 5 and len(seen) == 3
    finally:
        holder.release()


# --- the 168 list, once in a run ------------------------------------------------------------------

def test_the_list_is_asked_again_only_while_it_is_empty(monkeypatch):
    replies, asked = [[], [{"case_id": "1"}], [{"case_id": "2"}]], []
    monkeypatch.setattr(L, "fetch_taipei_168_list_api", lambda: asked.append(1) or replies[len(asked) - 1])
    once = L.CaseList168()
    assert [once(), once(), once()] == [[], [{"case_id": "1"}], [{"case_id": "1"}]] and len(asked) == 2


def test_an_empty_list_is_asked_three_times_at_most(monkeypatch):
    asked = []
    monkeypatch.setattr(L, "fetch_taipei_168_list_api", lambda: asked.append(1) or [])
    once = L.CaseList168()
    assert [once() for _ in range(9)] == [[]] * 9 and len(asked) == 3
    assert "not read" in once.summary()


def test_the_refresh_step_of_the_cycle_reads_the_list_once(corpus):
    step = importlib.import_module("refresh_awaiting_caches")
    for folder in corpus.folders.values():
        f = folder / "result.json"
        data = json.loads(f.read_text(encoding="utf-8"))
        data["case_milestones"] = {c: {"申請核定日期": "2026/07/30"} for c in data["city_case_ids"]}
        f.write_text(json.dumps(data), encoding="utf-8")
    assert step.main(["--cache", str(corpus.cache), "--payload", str(corpus.payload)]) == 0
    assert corpus.portals.count("headers") == 3 and corpus.portals.count("list") == 1
