# -*- coding: utf-8 -*-
"""last-asked-record, goal 1 (board A14): when did a portal last ANSWER for a project?

The status page showed file times, and a file time is no proof: an offline script wrote 543 caches in 49
seconds on 2026-11-15. A block page, a stored copy and a failed request are no answer either.
"""
import importlib
import json
import os
import sys
from pathlib import Path

import pytest

from tests.fake_portals import BLOCK, FakePortals, view_page
from urtpe import answers as A
from urtpe import links as L

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
PID = "大安區-測試段一小段-1地號等3筆"
KEY = ("測試段一小段", "1", "", ["1"], "測試段一小段")
CASES = ("11000001", "11000002", "11000003")
NAME = "擬訂臺北市大安區測試段一小段1地號等3筆土地都市更新事業計畫案"
OLD = "2026-01-01T00:00:00+08:00"


@pytest.fixture
def portals(monkeypatch):
    p = FakePortals().install(monkeypatch)
    p.say["headers"] = [{"CASE_NAME": NAME, "NAME": "事業計畫階段─業經本府核定"}]
    p.say["dates"] = [{"Uro_Chk_Date": "2021/01/05"}]
    p.say["permits"] = [{"Eng_Start_Date": "2023/05/02"}]
    return p


def make(cache, pid=PID, record=None, **fields):
    folder = cache / L._project_cache_dir(cache, pid).name
    folder.mkdir(parents=True)
    fields.setdefault("city_case_ids", list(CASES))
    fields.setdefault("case_milestones", {c: {"核定日期": "2021/01/05"} for c in fields["city_case_ids"]})
    disc = L.DiscoveryResult(project_id=pid, land_core="大安區測試段一小段1地號等3筆", own_parcels=["1"], own_counts=[3], **fields)
    (folder / "result.json").write_text(json.dumps(L.asdict(disc), ensure_ascii=False), encoding="utf-8")
    if record is not None:
        (folder / A.RECORD).write_text(json.dumps(record), encoding="utf-8")
    return folder


# --- the record itself ---------------------------------------------------------------------

def test_the_record_keeps_the_other_sources(tmp_path):
    A.note(tmp_path, ["search", "dates"], OLD)
    A.note(tmp_path, ["dates"], "2026-12-24T03:00:00+08:00")
    assert A.read(tmp_path) == {"search": OLD, "dates": "2026-12-24T03:00:00+08:00"}
    assert [p.name for p in tmp_path.iterdir()] == [A.RECORD]


def test_a_time_never_goes_back_and_an_unknown_source_is_refused(tmp_path):
    A.note(tmp_path, ["search"], "2026-12-24T03:00:00+08:00")
    A.note(tmp_path, ["search"], OLD)
    assert A.read(tmp_path)["search"] == "2026-12-24T03:00:00+08:00"
    with pytest.raises(ValueError):
        A.note(tmp_path, ["taipei"], OLD)


@pytest.mark.parametrize("text", [None, "{broken", "[]", '{"search": 5, "dates": "yesterday"}'])
def test_a_missing_or_damaged_record_reads_as_no_record(tmp_path, text):
    if text is not None:
        (tmp_path / A.RECORD).write_text(text, encoding="utf-8")
    assert A.read(tmp_path) == {}


def test_a_note_creates_no_folder(tmp_path):
    """A folder without a result.json would hide the aliased folder of the project (D9c-2a)."""
    A.note(tmp_path / "gone", ["search"], OLD)
    assert not (tmp_path / "gone").exists()


# --- the refresh ----------------------------------------------------------------------------

def test_a_refresh_records_every_source_that_answered(tmp_path, portals):
    folder = make(tmp_path, record={"national_page": OLD})
    rep = L.refresh_project(tmp_path, PID, search_key=KEY)
    assert rep["error"] == ""
    got = A.read(folder)
    assert set(got) == {"search", "dates", "headers", "permits", "national_page"}
    assert got["national_page"] == OLD and got["dates"] > OLD


def test_an_empty_search_is_an_answer(tmp_path, portals):
    folder = make(tmp_path)
    portals.say["search"] = ""                      # how the platform says "no case" (2026-12-23)
    L.refresh_project(tmp_path, PID, search_key=KEY)
    assert "search" in A.read(folder)


def test_the_third_case_did_not_answer(tmp_path, portals):
    folder = make(tmp_path, record={"dates": OLD, "headers": OLD})
    portals.say[("headers", CASES[2])] = OSError("stall")
    assert L.refresh_project(tmp_path, PID, search_key=KEY)["error"]
    assert A.read(folder) == {"dates": OLD, "headers": OLD}


@pytest.mark.parametrize("service", ["search", "dates", "headers", "permits"])
def test_a_block_page_is_no_answer(tmp_path, portals, service):
    folder = make(tmp_path)
    portals.say[(service, "1" if service == "search" else CASES[1])] = BLOCK
    rep = L.refresh_project(tmp_path, PID, search_key=KEY)
    assert rep["error"] == "" and service in rep["not_answered"]
    assert set(A.read(folder)) == {"search", "dates", "headers", "permits"} - {service}


def test_two_block_pages_do_not_label_a_case_as_emptied(tmp_path, portals):
    """無 needs two EMPTY answers (D13). A block page is none."""
    folder = make(tmp_path, case_schedules={CASES[0]: "已核准"})
    portals.say[("headers", CASES[0])] = portals.say[("dates", CASES[0])] = BLOCK
    rep = L.refresh_project(tmp_path, PID, search_key=KEY)
    assert rep["labelled_wu"] == []
    assert json.loads((folder / "result.json").read_text(encoding="utf-8"))["case_schedules"][CASES[0]] == "已核准"


def test_an_emptied_case_answered_too(tmp_path, portals):
    """無: both services answer "nothing". That is an answer, or such a project never gets a time."""
    folder = make(tmp_path)
    portals.say[("headers", CASES[0])] = portals.say[("dates", CASES[0])] = []
    assert L.refresh_project(tmp_path, PID, search_key=KEY)["labelled_wu"] == [CASES[0]]
    assert {"headers", "dates"} <= set(A.read(folder))


def test_a_stored_page_is_no_answer_and_an_asked_one_is(tmp_path, portals):
    folder = make(tmp_path, twur_view_id="77")
    portals.say["page"] = view_page()
    L.refresh_project(tmp_path, PID)                # no stored copy yet: the portal is asked
    first = A.read(folder).pop("national_page")
    (folder / A.RECORD).unlink()
    L.refresh_project(tmp_path, PID)                # from the copy
    assert first and portals.count("page") == 1 and "national_page" not in A.read(folder)


def test_a_damaged_stored_page_is_not_a_portal_that_failed(tmp_path, portals):
    """1 of the 654 stored copies has no title (2026-12-24). Nobody was asked, so the project can still be finished."""
    folder = make(tmp_path, twur_view_id="77")
    (tmp_path / "https___twur_nlma_gov_tw_zh_urban_rebuild_view_77.html").write_text(BLOCK, encoding="utf-8")
    rep = L.refresh_project(tmp_path, PID)
    assert rep["not_answered"] == [] and rep["page"] == "stored" and "national_page" not in A.read(folder)


def test_a_block_page_is_never_stored(tmp_path, portals):
    """29 linked projects have no stored copy, so a refresh asks for their page. A stored block page would read as "the
    page" at every later refresh, and the portal would never be asked again."""
    folder = make(tmp_path, twur_view_id="77")
    portals.say["page"] = BLOCK
    rep = L.refresh_project(tmp_path, PID)
    assert rep["error"] == "" and rep["not_answered"] == ["national_page"]     # no error: the cycle would stop
    assert not list(tmp_path.glob("https*"))
    portals.say["page"] = view_page()
    L.refresh_project(tmp_path, PID)
    assert portals.count("page") == 2 and "national_page" in A.read(folder) and list(tmp_path.glob("https*"))


def test_a_refresh_without_a_search_key_records_no_search(tmp_path, portals):
    folder = make(tmp_path)
    L.refresh_project(tmp_path, PID)
    assert "search" not in A.read(folder) and "dates" in A.read(folder)


def test_a_failed_additional_parcel_does_not_touch_the_search(tmp_path, portals):
    folder = make(tmp_path)
    portals.say[("search", "2")] = OSError("stall")
    rep = L.refresh_project(tmp_path, PID, search_key=("測試段一小段", "1", "", ["1", "2"], ""),
                            parcel_budget=L.ParcelSearchBudget())
    assert rep["parcel_search"]["unanswered"] and "search" in A.read(folder)


def test_a_double_of_an_adapter_is_no_portal(tmp_path):
    folder = make(tmp_path)
    L.refresh_project(tmp_path, PID, fetch=lambda c: {"核定日期": "2021/01/05"}, fetch_status=lambda c: {"CASE_NAME": NAME},
                      fetch_implementation=lambda c: {"F": "1"}, search=lambda *a, **k: [], search_key=KEY)
    assert not (folder / A.RECORD).exists()


def test_a_case_that_the_page_adds_has_no_header_yet(tmp_path, portals):
    folder = make(tmp_path, twur_view_id="77")
    portals.say["page"] = view_page(cases=["11000009"])
    L.refresh_project(tmp_path, PID)
    assert "11000009" in json.loads((folder / "result.json").read_text(encoding="utf-8"))["city_case_ids"]
    assert "dates" in A.read(folder) and not {"headers", "permits"} & set(A.read(folder))


def test_a_case_that_the_page_adds_is_not_lost_when_its_dates_stall(tmp_path, portals):
    """The id joins before its dates are read. Without a dates entry no later refresh asks for them, and the project
    would count as complete."""
    folder = make(tmp_path, twur_view_id="77")
    portals.say["page"], portals.say[("dates", "11000009")] = view_page(cases=["11000009"]), OSError("stall")
    assert "dates" in L.refresh_project(tmp_path, PID)["not_answered"] and "dates" not in A.read(folder)
    del portals.say[("dates", "11000009")]
    L.refresh_project(tmp_path, PID)
    data = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    assert data["case_milestones"]["11000009"] == {"核定日期": "2021/01/05"}
    assert {"dates", "headers"} <= set(A.read(folder))


# --- first discovery ---------------------------------------------------------------------------

@pytest.fixture
def project(monkeypatch):
    from urtpe.cleanse import cleanse
    from urtpe.models import Project, RawRecord
    monkeypatch.setattr(L, "load_fallback_mapping", lambda *a, **k: {})
    monkeypatch.setattr(L, "_OVERRIDE_CACHE", {})
    rec = cleanse(RawRecord(1, "115/8/11", "大安區", NAME, "測試段一小段1、2、3地號等3筆土地", "某建設", "某規劃"))
    return Project(project_id=PID, anchor_recno=1, members=[rec], borderline=())


def _found(*ids):
    return [{"details": f"r_progress_detail.aspx?case_id={c}", "case_name": NAME, "schedule": "已核准"} for c in ids]


def test_first_discovery_records_what_it_asks_and_no_header(tmp_path, portals, project):
    portals.say["search"] = _found(*CASES)
    L.discover_project_links(project, tmp_path, delay=0)
    folder = L.resolve_cache_dir(tmp_path, PID)
    assert set(A.read(folder)) == {"search", "dates", "permits"}
    before = (folder / A.RECORD).read_bytes()
    asked = len(portals.asked)
    L.discover_project_links(project, tmp_path, delay=0)        # from the cache: nobody is asked
    assert (folder / A.RECORD).read_bytes() == before and len(portals.asked) == asked


def test_first_discovery_with_a_failed_case_records_no_dates(tmp_path, portals, project):
    portals.say["search"] = _found(*CASES)
    portals.say[("dates", CASES[1])] = OSError("stall")
    L.discover_project_links(project, tmp_path, delay=0)
    assert set(A.read(L.resolve_cache_dir(tmp_path, PID))) == {"search", "permits"}


# --- the other jobs that ask ---------------------------------------------------------------------

@pytest.mark.parametrize("apply", [True, False])
def test_the_search_for_new_cases(tmp_path, apply):
    fnc = importlib.import_module("find_new_cases")
    cache = tmp_path / "data" / ".link_cache"
    good, bad = make(cache), make(cache, "大安區-測試段一小段-9地號等3筆", city_case_ids=[])
    os.utime(good / "result.json", (1_700_000_000, 1_700_000_000))

    def search(key):
        if key[1] == "9":
            raise TimeoutError("stall")
        return []
    projects = {PID: {"key": KEY, "latest": ""}, "大安區-測試段一小段-9地號等3筆": {"key": ("測試段一小段", "9", "", ["9"], ""), "latest": ""}}

    def no_page(url):
        raise OSError("not used here")
    fnc.run(cache, projects, apply=apply, now="2026-12-24T01:00:00+08:00", backup_dir=tmp_path / "b", fetch_page=no_page,
            search=search, fetch={}, sleep=lambda s: None)
    assert A.read(good) == ({"search": "2026-12-24T01:00:00+08:00"} if apply else {})
    assert A.read(bad) == {}
    assert (good / "result.json").stat().st_mtime == 1_700_000_000


@pytest.mark.parametrize("outcome, sources", [("match", {"national_search", "national_page"}), ("miss", {"national_search"}),
                                              ("error", set())])
def test_the_sweep(tmp_path, monkeypatch, outcome, sources):
    import argparse
    from datetime import datetime, timedelta
    sweep = importlib.import_module("fetch_remaining_national_portal")
    monkeypatch.chdir(tmp_path)
    folder = make(tmp_path / "data" / ".link_cache")
    monkeypatch.setattr(sweep, "load_candidates", lambda *a, **k: [
        {"project_id": PID, "section": "測試段一小段", "parcel": "1", "count": "3", "current_date": "2026-11-01"}])
    monkeypatch.setattr(sweep, "find_matching_view_with_outcome",
                        lambda *a, **k: ("77" if outcome == "match" else "", {}, [], "<html>" if outcome == "match" else "", ["77"], outcome))
    monkeypatch.setattr(sweep, "_DEADLINE", [datetime.now() + timedelta(hours=1)])
    args = argparse.Namespace(reprobe_days=14, dry_run=False, max_projects=0, max_probe=8)
    sweep._sweep(args, datetime.now() + timedelta(hours=1))
    assert set(A.read(folder)) == sources


@pytest.mark.parametrize("titles, page, answered", [
    ("<title>重建更新事業-都更查詢-內政部</title>", None, True),                  # an empty list is an answer
    (BLOCK, None, False),
    ("<title>重建更新事業-都更查詢-內政部</title><a href='/view/77'></a>", view_page(), True),
    ("<title>重建更新事業-都更查詢-內政部</title><a href='/view/77'></a><a href='/view/78'></a>", view_page(), False)])
def test_a_search_of_the_sweep_with_a_request_that_failed_is_no_answer(monkeypatch, portals, titles, page, answered):
    """A miss needs only one probe that answered. The record needs every one of them."""
    sweep = importlib.import_module("fetch_remaining_national_portal")
    portals.say["titles"], portals.say[("page", "77")] = titles, page
    with L.listening(L.Heard()) as heard:
        assert sweep.find_matching_view_with_outcome("測試段一小段", "1", "3")[-1] == "miss"
    assert heard.complete is answered


@pytest.mark.parametrize("reply, sources", [([], {"search"}), (BLOCK, set())])
def test_harvest_case_names(tmp_path, monkeypatch, portals, project, reply, sources):
    import argparse
    harvest = importlib.import_module("harvest_case_names")
    folder = make(tmp_path)
    portals.say["search"] = reply
    monkeypatch.setattr(harvest, "CACHE", tmp_path)
    monkeypatch.setattr(harvest, "_load_projects_from_js", lambda *a, **k: ([project], {}))
    harvest._harvest(argparse.Namespace(pid=None, delay=0, force=True))
    assert set(A.read(folder)) == sources


@pytest.mark.parametrize("reply, sources", [(view_page(), {"national_page"}), (BLOCK, set())])
def test_repair_wiped_caches(tmp_path, monkeypatch, portals, reply, sources):
    repair = importlib.import_module("repair_wiped_caches")
    folder = make(tmp_path, twur_view_id="77")
    portals.say["page"] = reply
    monkeypatch.setattr(repair, "ROOT", tmp_path)
    repair._repair()
    assert set(A.read(folder)) == sources


# --- which source applies to a project -------------------------------------------------------------

def test_the_sources_of_a_project():
    case = {"case_milestones": {"1": {"核定日期": "2021/01/05"}}, "city_case_ids": ["1"]}
    assert A.applies(case) == {"search", "dates", "headers", "permits", "national_search"}
    linked = {**case, "twur_view_id": "7", "implementation": {"1": {"Ulic_Date": "2022/01/01"}}}
    assert A.applies(linked) == {"search", "dates", "headers", "national_page"}


def test_every_job_that_opens_a_connection_is_decided():
    """A new job that asks a portal must write the record or be named here with its reason (design D3). The question about a
    known case (`urtpe/city_host.py`), which the cycle and the nightly refresh ask first, reads nothing for a project."""
    import ast
    asks = {"fetch_url", "_post_taipei_api", "refresh_project", "discover_project_links", "LinksDiscovery", "fetch_view_page",
            "fetch_portal_title_search", "admit_named_case", "resolve_node_cases", "walk_unit_siblings", "offer_rejected_ids",
            "search_additional_parcels", "live_case_adapters"} | {
        n for n in dir(L) if n.startswith(("fetch_taipei_", "search_taipei_")) or n.startswith("TAIPEI_") and n.endswith("_API")}
    through_links = {"refresh_awaiting_caches", "refresh_whole_corpus", "refresh_rederive_pass", "refresh_second_id_source",
                     "refresh_unplaced_by_cell_section", "verify_view_verified_ids", "run_links_from_js", "validate_poc",
                     "restore_twur_override_project", "refresh_nightly"}
    writes = {"find_new_cases", "fetch_remaining_national_portal", "harvest_case_names", "repair_wiped_caches"}
    single_cases_or_lists = {"search_unit_parcels", "admit_unit_cases", "walk_unit_siblings", "resolve_fallback_nodes",
                             "curated_resolve", "poll_p168", "explore_twurless_status",
                             "pending_applications"}    # single cases; each answer stands in pending/ with its own time
    found = set()
    for path in (ROOT / "scripts").glob("*.py"):
        dated = any(part.isdigit() and len(part) == 8 for part in path.stem.split("_")) or "2026_08" in path.stem
        if path.stem.startswith("probe_") or dated:
            continue                                                # one-off archaeology (AGENTS.md)
        used = {n.id if isinstance(n, ast.Name) else n.attr for n in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                if isinstance(n, (ast.Name, ast.Attribute))}
        if used & asks:
            found.add(path.stem)
    assert found == through_links | writes | single_cases_or_lists
