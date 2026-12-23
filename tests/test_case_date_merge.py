"""keep-latest-case-date: a merged project date is the latest one its own cases hold.

Until 2026-12-23 the last case in the list won. The list is in the order the cases were FOUND,
so 吉林段二小段898's card showed 核定日期 2023-10-18 while the gazette and case 11403002 said
2026-03-10, and 560 dates in 111 projects were older than one an own case held. The fixture
holds real case lists, frozen; no test pins a count of the live payload (board U-D12).
"""
import json
import os
import random
from pathlib import Path
from types import SimpleNamespace

import pytest

from urtpe import links as L
from urtpe.cleanse import cleanse
from urtpe.models import Project, RawRecord

UNITS = json.loads((Path(__file__).parent / "fixtures" / "case_date_merge.json")
                   .read_text(encoding="utf-8"))


def _merge(name, ids=None):
    u = UNITS[name]
    return L.merged_case_dates(u["case_ids"] if ids is None else ids, u["case_milestones"])


# ── the rule ─────────────────────────────────────────────────────────────────

def test_the_newest_approval_wins_although_an_older_case_is_listed_later():
    ids = UNITS["吉林898"]["case_ids"]
    assert ids.index("11403002") < ids.index("10906092")
    dates, source = _merge("吉林898")
    assert (dates["核定日期"], source["核定日期"]) == ("2026/03/10", "11403002")


def test_an_older_case_listed_last_moves_no_date_back():
    ids = [c for c in UNITS["雙園505"]["case_ids"] if c != "09610232"]
    before, _ = _merge("雙園505", ids)
    after, source = _merge("雙園505", ids + ["09610232"])
    assert before["申請權變日期"] == after["申請權變日期"] == "2017/06/01"
    assert {k: after[k] for k in before} == before
    assert (after["權變申請聽證日期"], source["權變申請聽證日期"]) == ("2014/08/26", "09610232")


def test_a_running_amendment_supplies_its_newer_date():
    dates, source = _merge("吉林508")
    assert (dates["召開幹事會日期"], source["召開幹事會日期"]) == ("2026/10/02", "11508023")


def test_two_zones_show_the_later_date_and_name_its_case():
    dates, source = _merge("木柵623")
    assert (dates["建照核發日期"], source["建照核發日期"]) == ("2024/11/08", "09907223")


@pytest.mark.parametrize("name", [k for k in UNITS if k != "_source"])
def test_no_order_of_the_cases_changes_a_date(name):
    ids, rng = list(UNITS[name]["case_ids"]), random.Random(1)
    want, _ = _merge(name)
    per_case = UNITS[name]["case_milestones"]
    assert set(want) == {k for ms in per_case.values() for k in ms}
    for _ in range(40):
        rng.shuffle(ids)
        dates, source = _merge(name, ids)
        assert dates == want
        assert all(per_case[source[k]][k] == v for k, v in dates.items())


def test_an_equal_date_credits_the_first_case_read():
    ids = UNITS["榮星53"]["case_ids"]
    assert ids.index("09001120") < ids.index("09001123")
    assert _merge("榮星53")[1]["建照核發日期"] == "09001120"


def test_dates_compare_as_dates_not_as_text():
    ms = {"a": {"x": "2026/9/3", "y": "2026/10/02"}, "b": {"x": "2026/10/02", "y": "2026/9/3"}}
    assert L.merged_case_dates(["a", "b"], ms)[0] == {"x": "2026/10/02", "y": "2026/10/02"}
    assert L.merged_case_dates(["a", "b"], {"a": {"x": "2020-11-17"}, "b": {"x": "2020/11/16"}}
                               )[0] == {"x": "2020-11-17"}


def test_a_value_that_is_not_a_date_never_replaces_a_date():
    for ids in (["a", "b"], ["b", "a"]):
        dates, source = L.merged_case_dates(ids, {"a": {"x": "2020/01/02"}, "b": {"x": "未定"}})
        assert (dates, source) == ({"x": "2020/01/02"}, {"x": "a"})
    assert L.merged_case_dates(["b"], {"b": {"x": "未定", "y": ""}})[0] == {"x": "未定"}


def test_a_case_outside_the_list_does_not_count():
    ms = {"a": {"x": "2020/01/02"}, "rejected": {"x": "2024/01/02"}}
    assert L.merged_case_dates(["a", "no-dates"], ms) == ({"x": "2020/01/02"}, {"x": "a"})


def test_a_recorded_credit_stays_only_while_its_case_holds_the_date():
    ms = {"a": {"x": "2020/01/02"}, "b": {"x": "2020/01/02"}, "c": {"x": "2019/01/02"}}
    credit = lambda c: L.merged_case_dates(["a", "b", "c"], ms, credit=c)[1]["x"]
    assert credit({"x": "b"}) == "b"
    assert credit({"x": "c"}) == credit({"x": "gone"}) == credit({}) == credit(None) == "a"


# ── the refresh and the command ──────────────────────────────────────────────

def _write_cache(root, pid, ids, per_case, **extra):
    d = root / pid
    d.mkdir(parents=True)
    (d / "result.json").write_text(json.dumps(
        {"project_id": pid, "land_core": "x", "status": "resolved", "city_case_ids": ids,
         "case_milestones": per_case, **extra}, ensure_ascii=False), encoding="utf-8")
    return d / "result.json"


def _refresh(root, pid, live):
    rep = L.refresh_project(root, pid, fetch=lambda c: dict(live[c]), fetch_status=lambda c: None,
                            fetch_implementation=lambda c: {}, fetch_rewards=lambda c: {})
    assert not rep["error"]
    return json.loads((root / pid / "result.json").read_text(encoding="utf-8"))


def test_a_refresh_with_an_older_case_at_the_end_keeps_the_date_and_its_source(tmp_path):
    live = {"new": {"核定日期": "2026/03/10"}, "old": {"核定日期": "2023/10/18"}}
    _write_cache(tmp_path, "甲", ["new", "old"], {"new": live["new"], "old": {}},
                 taipei_milestones={"核定日期": "2026/03/10"}, milestones_source={"核定日期": "new"})
    saved = _refresh(tmp_path, "甲", live)
    assert saved["taipei_milestones"] == {"核定日期": "2026/03/10"}
    assert saved["milestones_source"] == {"核定日期": "new"}


@pytest.mark.parametrize("stored, now", [("2026/03/18", "2026/09/23"), ("2026/09/23", "2026/03/18")])
def test_a_refresh_follows_a_case_that_the_city_re_dated_either_way(tmp_path, stored, now):
    """光華282: the stored merge is never an input, or a withdrawn later date would stay."""
    u = UNITS["光華282"]
    live = {c: dict(ms) for c, ms in u["case_milestones"].items()}
    live["11408032"]["審議通過日期"] = now
    _write_cache(tmp_path, "光華", u["case_ids"], u["case_milestones"],
                 taipei_milestones={"審議通過日期": stored, "已撤日期": "2030/01/01"},
                 milestones_source={"審議通過日期": "11408032", "已撤日期": "11408032"})
    saved = _refresh(tmp_path, "光華", live)
    assert saved["taipei_milestones"]["審議通過日期"] == now
    assert "已撤日期" not in saved["taipei_milestones"]


def test_the_catch_up_command_joins_an_older_case_without_moving_a_date():
    import importlib.util
    path = Path(__file__).resolve().parents[1] / "scripts" / "search_unit_parcels.py"
    spec = importlib.util.spec_from_file_location("sup_merge", path)
    sup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sup)
    u = UNITS["雙園505"]
    ids = [c for c in u["case_ids"] if c != "09610232"]
    disc = L.DiscoveryResult(project_id=u["project_id"], land_core="x", city_case_ids=ids,
                             case_milestones={c: dict(u["case_milestones"][c]) for c in ids})
    name = "變更臺北市萬華區雙園段二小段505地號等77筆土地都市更新權利變換計畫案-A區"
    sup.links.join_case(disc, {"case_id": "09610232", "case_name": name, "schedule": ""},
                  {"header": lambda c: {"CASE_NAME": name}, "implementation": lambda c: {},
                   "rewards": lambda c: {}, "milestones": lambda c: u["case_milestones"][c]})
    assert disc.city_case_ids[-1] == "09610232"
    assert disc.taipei_milestones["申請權變日期"] == "2017/06/01"
    assert disc.taipei_milestones["權變申請聽證日期"] == "2014/08/26"


# ── the emission ─────────────────────────────────────────────────────────────

PID = "中山區-吉林段二小段-898地號等3筆"
NEW, OLD, LONE = "11403002", "10906092", "10906091"
STALE = {"taipei_milestones": {"核定日期": "2023/10/18", "申請計畫日期": "2021/01/05"},
         "milestones_source": {"核定日期": OLD, "申請計畫日期": OLD}}
PER_CASE = {NEW: {"核定日期": "2026/03/10", "申請計畫日期": "2025/03/04"},
            OLD: {"核定日期": "2023/10/18", "申請計畫日期": "2021/01/05"},
            LONE: {"計畫公聽會日期": "2020/06/09"},
            "rejected": {"核定日期": "2027/01/01"}}


def _project():
    """Two approvals of one unit. Neither date is a date of the cases, so no node has a case."""
    def rec(recno, date, stage):
        name = f"{stage}臺北市中山區吉林段二小段898地號等3筆土地都市更新事業計畫案"
        return cleanse(RawRecord(recno, date, "中山區", name, "臺北市中山區吉林段二小段898地號等3筆土地",
                                 "某建設", "某規劃"))
    return Project(project_id=PID, anchor_recno=84,
                   members=[rec(84, "115/1/2", "變更"), rec(300, "101/1/2", "擬訂")])


def _emit(disc):
    p = _project()
    L.attach_links_to_projects([p], {PID: disc})
    return p


@pytest.fixture
def stale_cache(tmp_path):
    """A cache written under the old rule: its stored merge is the older case's."""
    names = {c: "擬訂臺北市中山區吉林段二小段898地號等3筆土地都市更新事業計畫案" for c in (NEW, OLD, LONE)}
    f = _write_cache(tmp_path, PID, [LONE, NEW, OLD], PER_CASE, candidate_names=names, **STALE)
    os.utime(f, (1_700_000_000, 1_700_000_000))
    return SimpleNamespace(root=tmp_path, file=f, load=lambda: L.load_project_cache(tmp_path, PID))


def test_the_emission_repairs_a_stale_merge_and_leaves_the_cache_alone(stale_cache):
    before = stale_cache.file.read_bytes()
    links = _emit(stale_cache.load()).links
    assert links["milestones_taipei"] == {"計畫公聽會日期": "2020/06/09", "核定日期": "2026/03/10",
                                          "申請計畫日期": "2025/03/04"}
    assert links["milestones_source"] == {"計畫公聽會日期": LONE, "核定日期": NEW, "申請計畫日期": NEW}
    assert stale_cache.file.read_bytes() == before
    assert stale_cache.file.stat().st_mtime == 1_700_000_000   # "when the city was last read"


def test_a_node_without_a_case_of_its_own_shows_the_same_dates_as_the_card(stale_cache):
    p = _emit(stale_cache.load())
    node = next(m for m in p.members if m.recno == 84)
    assert node.links["taipei"] == [], "the premise: no case is dated like this node"
    assert node.links["milestones_taipei"] == p.links["milestones_taipei"]


def test_an_orphan_node_is_credited_with_the_dates_it_supplies(stale_cache):
    orphans = {o["case_id"]: o["milestones_taipei"] for o in _emit(stale_cache.load()).links["orphan_nodes"]}
    assert orphans == {LONE: {"計畫公聽會日期": "2020/06/09"}, OLD: {},
                       NEW: {"核定日期": "2026/03/10", "申請計畫日期": "2025/03/04"}}


def test_a_twin_case_shows_its_shared_dates_in_the_order_of_its_own_dates():
    """玉成166's 11412011 holds no credit under the latest-date rule, so the twin rule shows it.
    That rule built its dates from a set: each rebuild wrote the payload in another order."""
    own = {f"標籤{i}日期": f"2020/01/{i:02d}" for i in range(1, 13)}
    disc = L.DiscoveryResult(project_id=PID, land_core="x", city_case_ids=[NEW, OLD],
                             case_milestones={NEW: {"核定日期": "2026/01/02", **own}, OLD: dict(own)})
    links = _emit(disc).links                            # NEW is node 84's own case, by its date
    assert OLD not in links["milestones_source"].values()
    twin, = links["orphan_nodes"]
    assert twin["case_id"] == OLD and list(twin["milestones_taipei"].items()) == list(own.items())


def _dict_of(links):
    """The payload form of a project's links, as a rebuild without caches holds it."""
    return json.loads(json.dumps(links, ensure_ascii=False))


def test_a_payload_emitted_again_keeps_every_date_and_source(stale_cache):
    first = _emit(stale_cache.load()).links
    again = _emit(_dict_of(first)).links
    for key in ("milestones_taipei", "milestones_source", "case_milestones"):
        assert again[key] == first[key], key


def test_the_credit_survives_the_sorted_list_of_a_payload():
    """The payload sorts its case ids, so the first case READ is not the first one listed."""
    disc = L.DiscoveryResult(project_id=PID, land_core="x", city_case_ids=[NEW, OLD],
                             case_milestones={NEW: {"核定日期": "2026/03/10"},
                                              OLD: {"核定日期": "2026/03/10"}})
    first = _emit(disc).links
    assert first["taipei"] == [OLD, NEW] and first["milestones_source"] == {"核定日期": NEW}
    assert _emit(_dict_of(first)).links["milestones_source"] == {"核定日期": NEW}


def test_the_construction_dates_stay_on_top_of_the_merge(stale_cache):
    disc = stale_cache.load()
    disc.implementation = {OLD: {"Eng_Start_Date": "2024/05/06", "Exe_Way": "協議合建"}}
    first = _emit(disc).links
    assert first["milestones_taipei"]["開工日期"] == "2024/05/06"
    assert first["milestones_source"]["開工日期"] == OLD
    again = _emit(_dict_of(first)).links                 # no case holds 開工 in its own dates
    assert again["milestones_taipei"] == first["milestones_taipei"]
    assert again["milestones_source"] == first["milestones_source"]


def test_a_project_without_per_case_dates_keeps_what_it_has():
    links = _emit({"twur": "", "taipei": [OLD], "milestones_national": {}, "case_milestones": {},
                   "milestones_taipei": {"核定日期": "2023/10/18"},
                   "milestones_source": {"核定日期": OLD}}).links
    assert links["milestones_taipei"] == {"核定日期": "2023/10/18"}
    assert links["milestones_source"] == {"核定日期": OLD}
