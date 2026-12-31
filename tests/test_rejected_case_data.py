# -*- coding: utf-8 -*-
"""rejected-case-leaves-every-layer (board step 8y): no data of a rejected case stays in the project.

The national page of a project can name a case of another one. The ownership check rejected six such cases, but on
2026-12-31 their figures, status and header still stood in the caches, and 大安557 showed the site and the start of
construction of 吉林603. The pass of 2026-11-06 wrote them in two ways: it asked about a rejected case that had kept its
dates, and it read the figures of three cases before its own check rejected them. No test counts the live data (U-D12).
"""
import json
import os
import sys
from pathlib import Path

import pytest

from urtpe import links as L
from urtpe import nightly as N

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

PID, CORE = "大安區-大安段一小段-557地號等16筆", "大安區大安段一小段557地號等16筆"
FORMER = "大安區-大安段一小段-557地號等15筆"
OWN, REJECTED = "09901161", "09511211"
OWN_NAME = f"擬訂臺北市{CORE}土地都市更新事業計畫案"
OTHER_NAME = "擬訂臺北市中山區吉林段四小段603地號等40筆土地都市更新事業計畫案"
NAMES = {OWN: OWN_NAME, REJECTED: OTHER_NAME}
DATES = {OWN: {"核定日期": "2013/06/18"}, REJECTED: {"核定日期": "2010/05/04"}}
KEY = ("大安段一小段", "557", OWN_NAME, ("557", "558"), "")
RECORD = {"reason": "label is right, id is wrong (shape B)", "shape": "B", "label_ok": True, "city_ok": False}
#: Every layer that `_drop_case` empties, but the city's own name.
LAYERS = ("case_milestones", "candidate_names", "case_schedules", "case_headers", "implementation", "rewards")
OLD = 1_700_000_000


def _layers(*cids):
    return {"case_milestones": {c: dict(DATES[c]) for c in cids}, "candidate_names": {c: NAMES[c] for c in cids},
            "case_schedules": {c: "已核准" for c in cids}, "case_headers": {c: "業經本府核定" for c in cids},
            "case_case_names": {c: NAMES[c] for c in cids}, "implementation": {c: {"Base_Area": c} for c in cids},
            "rewards": {c: {"F0": c} for c in cids}}


@pytest.fixture
def cache(tmp_path):
    root = tmp_path / ".link_cache"

    def write(pid=PID, **change):
        disc = L.DiscoveryResult(project_id=pid, land_core=CORE, own_parcels=["557", "558"], own_counts=[16],
                                 city_case_ids=[OWN], **(_layers(OWN) | change))
        f = root / pid / "result.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        L.save_project_cache(root, pid, disc)
        os.utime(f, (OLD, OLD))
        return root
    return write


@pytest.fixture
def leftovers(cache):
    """The state of 大安557: rejected, out of the case list, and every layer still full."""
    return cache(view_rejected={REJECTED: dict(RECORD)}, **_layers(OWN, REJECTED))


def _saved(root, pid=PID):
    return json.loads((root / pid / "result.json").read_text(encoding="utf-8"))


def _files(root):
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.fixture
def refresh(monkeypatch):
    """A refresh whose adapters record who was asked. The national page names both cases."""
    page = "<html><body><div class='data_table_box'><table class='type1_table'><tr><td>%s</td></tr></table></div></body></html>" % "".join(
        f'<a href="https://gis.uro.taipei/r_progress_detail.aspx?case_id={c}" title="t">{OWN_NAME}</a>' for c in NAMES)
    assert set(L.extract_case_ids_from_view(page)) == set(NAMES)
    monkeypatch.setattr(L, "fetch_view_page", lambda *a, **k: page)
    asked = []

    def answer(kind, reply):
        return lambda cid: asked.append((kind, cid)) or reply(cid)
    monkeypatch.setattr(L, "fetch_taipei_milestones_api", answer("page dates", lambda c: dict(DATES[c])))

    def run(root, rows=(), listed=(), portal=(), names=NAMES, **change):
        report = L.refresh_project(
            root, PID, search_key=KEY, fetch=answer("dates", lambda c: dict(DATES[c])),
            fetch_status=answer("header", lambda c: {"CASE_NAME": names[c], "NAME": "業經本府核定"}),
            search=lambda *a, **k: list(rows), fetch_list=lambda: list(listed), fetch_portal=lambda s: list(portal),
            fetch_implementation=answer("figures", lambda c: {"Base_Area": c}),
            fetch_rewards=answer("rewards", lambda c: {"F0": c}), **change)
        assert not report["error"], report["error"]
        return report, asked
    return run


# ── the run that rejects ─────────────────────────────────────────────────────

def _held_until_now(cache):
    """The state of 犁和89 before the pass: held through the national page, its figures never read."""
    both = {OWN: dict(DATES[OWN]), REJECTED: dict(DATES[REJECTED])}
    root = cache(case_milestones=both, view_verified_case_ids=[OWN, REJECTED], twur_view_id="1")
    data = _saved(root) | {"city_case_ids": [OWN, REJECTED]}
    (root / PID / "result.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return root


def test_the_run_that_rejects_a_case_leaves_no_layer_of_it(cache, refresh):
    root = _held_until_now(cache)
    report, asked = refresh(root)
    saved = _saved(root)
    assert report["view_rejected_ids"] == [REJECTED] and ("figures", REJECTED) in asked, "read before the check"
    for layer in LAYERS:
        assert REJECTED not in saved[layer], layer
        assert layer == "candidate_names" or OWN in saved[layer], layer
    assert REJECTED not in saved["city_case_ids"] + saved["view_verified_case_ids"]
    assert REJECTED not in saved["milestones_source"].values()


def test_the_record_and_the_name_stay_so_the_owner_gets_the_offer(cache, refresh):
    import verify_view_verified_ids as script
    root = _held_until_now(cache)
    refresh(root)
    saved = _saved(root)
    assert saved["view_rejected"][REJECTED]["reason"] and saved["case_case_names"][REJECTED] == OTHER_NAME
    assert script.collect_rejections(root, [PID]) == {PID: {REJECTED: OTHER_NAME}}


# ── the next runs ────────────────────────────────────────────────────────────

def test_a_rejected_case_that_kept_its_dates_is_not_asked(cache, refresh):
    root = cache(view_rejected={REJECTED: dict(RECORD)}, case_milestones={c: dict(DATES[c]) for c in NAMES}, twur_view_id="1",
                 case_case_names=dict(NAMES))
    report, asked = refresh(root)
    saved = _saved(root)
    assert {c for _, c in asked} == {OWN}
    assert REJECTED not in saved["implementation"] and REJECTED not in saved["rewards"]
    assert REJECTED in saved["view_rejected"]


@pytest.mark.parametrize("source", [
    {"rows": [{"case_id": REJECTED, "case_name": OTHER_NAME, "schedule": "已核准"}]},
    {"rows": [{"case_id": REJECTED, "case_name": OWN_NAME, "schedule": "已核准"}]},
    {"listed": [{"case_id": REJECTED, "T_name": f"{CORE}"}]},
    {},
], ids=["parcel search", "parcel search with a name that fits", "168 list", "national page"])
def test_no_source_brings_a_rejected_case_back(cache, refresh, source):
    root = cache(view_rejected={REJECTED: dict(RECORD)}, twur_view_id="1", case_case_names=dict(NAMES))
    report, asked = refresh(root, **source)
    saved = _saved(root)
    assert saved["city_case_ids"] == [OWN] and REJECTED in saved["view_rejected"]
    assert {c for _, c in asked} == {OWN}
    for layer in LAYERS:
        assert REJECTED not in saved[layer], layer


def test_the_title_search_of_the_portal_does_not_bring_it_back(cache, refresh):
    empty = {layer: {} for layer in LAYERS}
    root = cache(view_rejected={REJECTED: dict(RECORD)}, case_case_names={REJECTED: OTHER_NAME}, **empty)
    data = _saved(root) | {"city_case_ids": []}
    (root / PID / "result.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    _, asked = refresh(root, portal=[{"view_id": "1", "title": f"{CORE}", "case_ids": [REJECTED]}])
    assert _saved(root)["city_case_ids"] == [] and asked == []


def test_a_former_folder_does_not_bring_it_back(cache):
    root = cache(view_rejected={REJECTED: dict(RECORD)})
    cache(FORMER, **_layers(OWN, REJECTED))
    data = _saved(root, FORMER) | {"city_case_ids": [OWN, REJECTED]}
    (root / FORMER / "result.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (root.parent / "project_aliases.json").write_text(json.dumps({"aliases": {FORMER: PID}}), encoding="utf-8")
    disc = L.load_project_cache(root, PID)
    assert disc.city_case_ids == [OWN] and REJECTED not in disc.case_milestones


def test_the_held_name_can_still_lift_a_rejection(cache, refresh):
    """The re-decision reads the name that stayed. The page brings the case back in the same run."""
    root = cache(view_rejected={REJECTED: dict(RECORD)}, twur_view_id="1", case_case_names={OWN: OWN_NAME, REJECTED: OWN_NAME})
    report, _ = refresh(root, names={OWN: OWN_NAME, REJECTED: OWN_NAME})
    saved = _saved(root)
    assert report["view_rejection_lifted"] == [REJECTED] and saved["view_rejected"] == {}
    assert REJECTED in saved["city_case_ids"] and REJECTED in saved["case_milestones"]


def test_a_case_that_is_held_and_recorded_is_still_asked(cache, refresh):
    """犁和102 held `09608220` in both places until the refresh lifted the record."""
    root = cache(view_rejected={REJECTED: dict(RECORD)}, **_layers(OWN, REJECTED))
    data = _saved(root) | {"city_case_ids": [OWN, REJECTED]}
    (root / PID / "result.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    _, asked = refresh(root)
    assert ("dates", REJECTED) in asked


# ── the leftovers ────────────────────────────────────────────────────────────

def test_a_look_names_the_layers_and_writes_nothing(leftovers):
    before = _files(leftovers)
    report = L.remove_foreign_cases(leftovers, [PID], apply=False)
    assert report["leftovers"] == [{"case_id": REJECTED, "holder": PID, "layers": sorted(LAYERS)}]
    assert report["selected"] == report["removed"] == report["leftovers_removed"] == []
    assert _files(leftovers) == before


def test_the_removal_empties_the_layers_and_keeps_the_record(leftovers, tmp_path):
    before = _saved(leftovers)
    report = L.remove_foreign_cases(leftovers, [PID], limit=0, backup_dir=tmp_path / "backup")
    saved = _saved(leftovers)
    assert [f["case_id"] for f in report["leftovers_removed"]] == [REJECTED] and not report["over_limit"]
    for layer in LAYERS:
        assert saved[layer] == {OWN: before[layer][OWN]}, layer
    assert saved["view_rejected"] == before["view_rejected"] and saved["case_case_names"] == before["case_case_names"]
    assert saved["city_case_ids"] == [OWN] and saved["foreign_cases"] == {}
    assert (leftovers / PID / "result.json").stat().st_mtime == OLD, "nothing was asked"
    assert json.loads((tmp_path / "backup" / PID / "result.json").read_text(encoding="utf-8")) == before
    after = _files(leftovers)
    assert L.remove_foreign_cases(leftovers, [PID])["leftovers"] == [] and _files(leftovers) == after


def test_leftovers_go_also_when_too_many_foreign_cases_wait_for_a_person(leftovers, monkeypatch):
    monkeypatch.setattr(L, "foreign_holdings", lambda *a, **k: [
        {"case_id": OWN, "holder": PID, "owner": "x", "name": "y"}])
    report = L.remove_foreign_cases(leftovers, [PID], limit=0)
    saved = _saved(leftovers)
    assert report["over_limit"] and report["removed"] == [] and saved["city_case_ids"] == [OWN]
    assert REJECTED not in saved["implementation"]


def test_a_case_recorded_as_foreign_leaves_its_name_too(cache):
    root = cache(foreign_cases={REJECTED: {"name": OTHER_NAME, "owner": "x", "removed": "d"}}, **_layers(OWN, REJECTED))
    report = L.remove_foreign_cases(root, [PID])
    assert report["leftovers_removed"][0]["layers"] == sorted((*LAYERS, "case_case_names"))
    assert REJECTED not in _saved(root)["case_case_names"]


def test_data_without_a_record_stays(cache):
    """An empty case list is no proof: without this rule it would empty the cache."""
    root = cache(**_layers(OWN, REJECTED))
    data = _saved(root) | {"city_case_ids": []}
    (root / PID / "result.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    before = _files(root)
    assert L.remove_foreign_cases(root, [PID])["leftovers"] == [] and _files(root) == before


# ── the commands ─────────────────────────────────────────────────────────────

def test_the_command_lists_and_removes(leftovers, tmp_path, capsys):
    import remove_foreign_cases as script
    payload = tmp_path / "projects.json"
    payload.write_text(json.dumps({"projects": [{"project_id": PID}]}), encoding="utf-8")
    args = ["--cache", str(leftovers), "--payload", str(payload)]
    before = _files(leftovers)
    assert script.main(args) == 0
    out = capsys.readouterr().out
    assert PID in out and REJECTED in out and "implementation" in out and "nothing written" in out
    assert _files(leftovers) == before
    assert script.main([*args, "--apply"]) == 0
    out = capsys.readouterr().out
    assert "1 rejected case(s) with leftover data cleaned" in out and "backup:" in out
    assert REJECTED not in _saved(leftovers)["implementation"]


def test_the_step_of_the_cycle_says_what_it_cleaned(leftovers, monkeypatch, capsys):
    import refresh_awaiting_caches as script
    script._remove_foreign(leftovers, {PID: KEY})
    out = capsys.readouterr().out
    assert REJECTED in out and "leftover" in out and REJECTED not in _saved(leftovers)["rewards"]


# ── the nightly rule (design D7) ─────────────────────────────────────────────

def _payload(**links):
    return {"projects": [{"project_id": "a", "implementation": {"case_id": "1"}, "nodes": [],
                          "links": {"taipei": ["1"], "case_milestones": {"1": {}}, "case_schedules": {"1": "已核准"}, **links}}]}


def test_a_night_refuses_to_lose_the_dates_of_a_case_and_accepts_the_rest():
    """The six projects are repaired by hand. The rule stays: a case that leaves is a decision that a person sees."""
    clean, asked = _payload(), {"a": {"city"}}
    figures = _payload(case_schedules={"1": "已核准", "2": "已核准"})
    figures["projects"][0]["implementation"] = {"case_id": "2"}
    assert N.explain(figures, clean, asked) == []
    dates = _payload(case_milestones={"1": {}, "2": {}})
    assert N.explain(dates, clean, asked) == [("a", "the case 2 is gone")]
    assert N.explain(_payload(taipei=["1", "2"]), clean, asked) == [("a", "the case 2 is gone")]


# ── the status page (design D8) ──────────────────────────────────────────────

def _page(tmp_path, text):
    import re
    from scripts import cycle_status as cs
    payload = tmp_path / "projects.data.js"
    if text is not None:
        payload.write_text(text if isinstance(text, str) else "window.PROJECTS = %s;" % json.dumps(text), encoding="utf-8")
    html = cs.render([], "2026-12-31T12:00:00+08:00", values=cs.check_values(payload))
    assert html.rstrip().endswith("</html>")
    found = re.search(r'<div id="values" class="([^"]*)">(.*?)</div>', html, re.S)
    return found.group(2), "show" in found.group(1).split()


def test_the_status_page_warns_about_a_foreign_value(tmp_path):
    doc = _payload()
    doc["projects"][0] |= {"project_id": "<b>x</b>", "implementation": {"case_id": REJECTED}}
    text, warns = _page(tmp_path, doc)
    assert warns and REJECTED in text and "implementation" in text and "&lt;b&gt;x" in text and "<b>" not in text


def test_the_status_page_says_when_every_value_belongs_to_its_project(tmp_path):
    text, warns = _page(tmp_path, _payload())
    assert not warns and "已核對 1 個專案" in text


@pytest.mark.parametrize("text", [None, "", "window.PROJECTS = {", 'window.PROJECTS = {"projects": 3};', "window.PROJECTS = [];"])
def test_the_status_page_never_says_that_all_is_well_without_a_payload(tmp_path, text):
    shown, warns = _page(tmp_path, text)
    assert not warns and "沒有核對" in shown and "已核對" not in shown
