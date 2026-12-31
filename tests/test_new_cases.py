# -*- coding: utf-8 -*-
"""find-new-cases (board step 5m): cases that the city lists and no project holds.

The daily refresh reads only projects with a case that waits for an approval, so a new application
of a quiet project was not seen. The names, numbers and headers are the city's of 2026-12-23. No
test pins a count of the live caches (board U-D12).
"""
import importlib
import json
import os
import sys
from pathlib import Path

import pytest

from urtpe import cycle
from urtpe import links as L
from urtpe import new_cases as N
from urtpe.lock import SingleWriterLock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
OLD = 1_700_000_000

DH = "內湖區-東湖段一小段-14-2地號等1筆"       # a new 變更 application, 11508005
CG = "中正區-成功段三小段-3地號等46筆"          # three applications from before its approval
DL265, DL265_7 = "大同區-大龍段一小段-265地號等30筆", "大同區-大龍段一小段-265-7地號等2筆"
UNITS = {DH: ("東湖段一小段", ["14-2"], [1], "2021-11-30"),
         CG: ("成功段三小段", ["3"], [46], "2026-12-15"),
         DL265: ("大龍段一小段", ["265"], [27, 30], "2026-11-10"),
         DL265_7: ("大龍段一小段", ["265-7"], [2], "2012-04-26")}
NAME = {"11508005": "變更臺北市內湖區東湖段一小段14-2地號等1筆土地都市更新事業計畫及權利變換計畫案",
        "11310201": "擬訂臺北市中正區成功段三小段3地號等46筆土地都市更新事業計畫及權利變換計畫案",
        "11512099": "變更(第三次)臺北市大同區大龍段一小段265地號等30筆(原27筆)土地都市更新事業計畫案",
        "11509011": "擬訂臺北市大同區大同段一小段393地號等19筆土地都市更新事業計畫案"}
REVIEW, APPROVED = "事業計畫階段─業已提出申請審查", "事業計畫階段─業經本府核定"


def _core(pid):
    district, section, rest = pid.split("-", 2)
    return f"{district}{section}{rest}"


def _header(cid, status=REVIEW, name=None):
    return {"CASE_ID": cid, "CASE_NAME": NAME[cid] if name is None else name, "NAME": status}


def _page(rows, links=True):
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in ("區", cid, name, "", "", status)) + "</tr>"
                   for cid, name, status in rows)
    anchors = "".join(f'<a href="cp.aspx?n=E06DCE2A43AF2B4F&amp;s={i:016X}">{d}</a>'
                      for i, d in enumerate(N.DISTRICTS)) if links else ""
    return (f"<html><script>var x='<tr><td>';</script>{anchors}<table><tr><th>行政區</th><th>案件編號</th>"
            f"<th>案名</th><th>區位</th><th>實施者</th><th>目前辦理情形</th></tr>{body}</table></html>")


class City:
    """The district pages, the parcel search and the case server, in memory."""

    def __init__(self):
        self.rows = {d: [(f"0900{i:04d}", "擬訂臺北市某案", "無")] for i, d in enumerate(N.DISTRICTS)}
        self.found, self.headers, self.dates = {}, {}, {}
        self.asked, self.read, self.now, self.cost = [], [], 0.0, 0.0
        self.search_fails, self.header_fails = set(), set()

    def add(self, cid, applied="2026/07/31", status=REVIEW, **dates):
        self.headers[cid] = _header(cid, status)
        self.dates[cid] = ({"申請計畫日期": applied} if applied else {}) | dates

    def page(self, url):
        if url == N.DISTRICT_PAGE:
            return _page([])
        return _page(self.rows[N.DISTRICTS[int(url[-16:], 16)]], links=False)

    def search(self, key):
        self.now += self.cost
        self.asked.append(key[1])
        if key[1] in self.search_fails:
            raise TimeoutError("stall")
        return self.found.get(key[1], [])

    def header(self, cid):
        self.read.append(cid)
        if cid in self.header_fails:
            raise ValueError("not a case header: '<html>'")
        return self.headers.get(cid, {})

    def fetch(self):
        return {"header": self.header, "milestones": lambda c: dict(self.dates.get(c, {})),
                "implementation": lambda c: {"樓層": "15"}, "rewards": lambda c: {"基地面積": "900"}}


@pytest.fixture
def fnc():
    return importlib.import_module("find_new_cases")


class World:
    def __init__(self, tmp_path, mod):
        self.mod, self.city, self.cache = mod, City(), tmp_path / "data" / ".link_cache"
        self.projects = {}
        for pid, (section, parcels, counts, latest) in UNITS.items():
            self.projects[pid] = {"key": (section, parcels[0], "", parcels, section), "latest": latest}
            self.write(pid, own_parcels=parcels, own_counts=counts)

    def write(self, pid, **fields):
        f = self.cache / pid / "result.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        disc = L.DiscoveryResult(project_id=pid, land_core=_core(pid), **fields)
        f.write_text(json.dumps(L.asdict(disc), ensure_ascii=False), encoding="utf-8")
        os.utime(f, (OLD, OLD))

    def saved(self, pid):
        return L.DiscoveryResult(**json.loads((self.cache / pid / "result.json").read_text(encoding="utf-8")))

    def run(self, apply=True, today="2026-12-23T04:20", **limits):
        return self.mod.run(self.cache, self.projects, apply=apply, now=today, fetch_page=self.city.page,
                            search=self.city.search, fetch=self.city.fetch(), clock=lambda: self.city.now,
                            sleep=lambda s: None, backup_dir=self.cache.parent / "backup", **limits)

    def record(self):
        return json.loads((self.cache / self.mod.RECORD).read_text(encoding="utf-8"))


@pytest.fixture
def w(tmp_path, fnc):
    return World(tmp_path, fnc)


def _units():
    return N.Units({pid: L.Unit(_core(pid), tuple(p), tuple(c), "") for pid, (_, p, c, _d) in UNITS.items()})


# ── the district pages ───────────────────────────────────────────────────────

def test_a_page_gives_its_rows_and_the_district_links():
    rows, links = N.parse_district_page(_page([("9001161", " 擬訂 \n 案 ", "無"), ("11508005", "甲", REVIEW)]))
    assert rows == [N.Row("09001161", "擬訂 案", "無"), N.Row("11508005", "甲", REVIEW)]
    assert set(links) == set(N.DISTRICTS)
    assert all(u.startswith("https://uro.gov.taipei/cp.aspx?n=E06DCE2A43AF2B4F&s=") for u in links.values())


def test_the_page_set_is_used_whole_or_not_at_all():
    pages = {d: [N.Row(f"{i:04d}{j:04d}", "", "") for j in range(10)] for i, d in enumerate(N.DISTRICTS)}
    held = {d: {r.case_id for r in rows} for d, rows in pages.items()}
    assert N.table_problem(pages, held) == ""
    held["大同區"] |= {"11510011"}                                   # 10 of 11: a renumbered application
    assert N.table_problem(pages, held) == ""
    held["大同區"] |= {"1", "2"}                                     # 10 of 13
    assert "大同區" in N.table_problem(pages, held)
    assert "士林區" in N.table_problem({d: r for d, r in pages.items() if d != "士林區"}, {})


# ── which project ────────────────────────────────────────────────────────────

def test_the_fit_is_computed_over_all_projects():
    units = _units()
    assert units.fits(NAME["11508005"]) == [DH]
    assert units.fits(NAME["11512099"]) == [DL265]                   # not the split unit 265-7
    assert units.fits(NAME["11509011"]) == [] == units.fits("") == units.fits("第612次審議會")
    many = N.Units({DH: L.Unit(_core(DH), ("14-2",), (1,), ""), "other": L.Unit(_core(DH), ("14-2",), (1,), "")})
    assert many.fits(NAME["11508005"]) == [DH, "other"]


def test_a_holder_that_the_name_does_not_fit_does_not_count():
    units = _units()
    assert N.is_open_question(NAME["11512099"], [], units)
    assert N.is_open_question(NAME["11512099"], [DL265_7], units)
    assert not N.is_open_question(NAME["11512099"], [DL265_7, DL265], units)


# ── join, review, closed or stale ────────────────────────────────────────────

@pytest.mark.parametrize("status, dates, latest, action", [
    (REVIEW, {"申請計畫日期": "2026/07/31"}, "2021-11-30", "join"),
    ("事業計畫階段─申請報府核定中", {"申請計畫日期": "2026/07/31"}, "2021-11-30", "join"),
    (REVIEW, {"申請計畫日期": "2024/12/13"}, "2026-12-15", "review"),
    (REVIEW, {}, "2021-11-30", "review"),
    (APPROVED, {"申請計畫日期": "2024/12/13", "核定日期": "2026/12/15"}, "2026-12-15", "join"),
    ("事業概要階段─業經本府核准", {}, "2024-05-02", "join"),
    ("無", {"核定日期": "2026/12/16"}, "2026-12-15", "review"),
    ("", {}, "", "review"),
    ("事業計畫階段─某新字樣", {}, "", "review"),
    ("事業計畫階段─實施者自行撤回", {}, "", "closed"),
    ("事業計畫階段─業經本府駁回", {}, "", "closed"),
    ("事業概要階段─事業概要業已失效", {}, "", "closed"),
    ("事業計畫階段─業經本府撤銷核准", {}, "", "closed"),
])
def test_the_decision_on_a_case_that_fits_one_project(status, dates, latest, action):
    d = N.decide(_header("11508005", status), dates, [DH], latest)
    assert d.action == action and d.reason


def test_a_number_that_names_no_unit_of_ours_is_out_of_date_and_several_fits_are_listed():
    assert N.decide({}, {}, [], "").action == "stale"
    assert N.decide(_header("11509011"), {}, [], "").action == "stale"
    several = N.decide(_header("11508005", APPROVED), {}, [DH, CG], "")
    assert several.action == "review" and "2" in several.reason


# ── the run ──────────────────────────────────────────────────────────────────

def test_a_new_application_of_a_quiet_project_joins_with_every_layer(w):
    w.city.add("11508005")
    w.city.rows["內湖區"].append(("11508005", NAME["11508005"], "無"))
    before = (w.cache / DH / "result.json").read_bytes()
    rec = w.run()
    d = w.saved(DH)
    assert d.city_case_ids == ["11508005"] and d.case_schedules["11508005"] == "審查中"
    assert d.case_milestones["11508005"] == {"申請計畫日期": "2026/07/31"}
    assert d.implementation["11508005"] and d.rewards["11508005"]
    assert [(j["case_id"], j["project_id"], j["source"]) for j in rec["joined"]] == [("11508005", DH, "page")]
    assert (w.cache / DH / "result.json").stat().st_mtime == OLD     # nobody read its other cases
    assert (w.cache.parent / "backup" / DH / "result.json").read_bytes() == before
    assert w.run()["joined"] == []                                   # and a second run finds nothing


def test_the_parcel_search_finds_what_the_page_does_not_list(w):
    w.city.add("11508005")
    w.city.found["14-2"] = [{"case_id": "11508005", "case_name": NAME["11508005"], "schedule": "審查中"},
                            {"case_id": "11509011", "case_name": NAME["11509011"], "schedule": "審查中"}]
    rec = w.run()
    assert [(j["case_id"], j["source"]) for j in rec["joined"]] == [("11508005", "parcel")]
    assert w.city.read == ["11508005"]                               # a neighbour's case costs no request


def test_a_look_writes_nothing(w):
    w.city.add("11508005")
    w.city.rows["內湖區"].append(("11508005", NAME["11508005"], "無"))
    before = {p: p.read_bytes() for p in w.cache.parent.rglob("*") if p.is_file()}
    rec = w.run(apply=False)
    assert [j["case_id"] for j in rec["joined"]] == ["11508005"]
    assert {p: p.read_bytes() for p in w.cache.parent.rglob("*") if p.is_file()} == before


def test_a_page_row_that_is_out_of_date_joins_nothing(w):
    """The page prints 11509011 for 東湖14-2; the case server gave the number to 大同393."""
    w.city.headers["11509011"] = _header("11509011")
    w.city.rows["內湖區"].append(("11509011", NAME["11508005"], REVIEW))
    rec = w.run()
    assert rec["joined"] == rec["review"] == [] and rec["stale"] == ["11509011"]


def test_the_wrong_holder_loses_the_case_in_the_same_run(w):
    w.write(DL265_7, own_parcels=["265-7"], own_counts=[2], city_case_ids=["11512099"],
            candidate_names={"11512099": NAME["11512099"]}, case_case_names={"11512099": NAME["11512099"]})
    w.city.add("11512099", applied="2026/12/20")
    w.city.found["265"] = [{"case_id": "11512099", "case_name": NAME["11512099"], "schedule": "審查中"}]
    rec = w.run()
    assert w.saved(DL265).city_case_ids == ["11512099"]
    assert w.saved(DL265_7).city_case_ids == [] and "11512099" in w.saved(DL265_7).foreign_cases
    assert rec["foreign_removed"] == ["11512099"]


@pytest.mark.parametrize("night", ["a stall", "no time left", "nothing to ask"])
def test_leftovers_of_a_rejected_case_go_whatever_the_city_answers(w, night):
    """rejected-case-leaves-every-layer D8. The step ends with 0 on such a night, and the rebuild follows. A project that
    came with this gazette counts too: the payload that the ingest wrote names it."""
    w.projects["新案"] = {"key": None, "latest": "2026-12-01"}
    for pid, held in ((DL265, "11512099"), ("新案", "11512098")):
        f = w.cache / pid / "result.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        disc = L.DiscoveryResult(project_id=pid, land_core="x", city_case_ids=[held], view_rejected={"09511211": {"shape": "A"}},
                                 implementation={held: {"a": "1"}, "09511211": {"a": "2"}})
        f.write_text(json.dumps(L.asdict(disc), ensure_ascii=False), encoding="utf-8")
    if night == "a stall":
        w.city.search_fails = {key["key"][1] for key in w.projects.values() if key["key"]}
    if night == "nothing to ask":
        w.projects = {pid: {**p, "key": None} for pid, p in w.projects.items()}
    rec = w.run(**({"max_seconds": 0} if night == "no time left" else {}))
    assert rec["leftovers_removed"] == ["09511211", "09511211"]
    assert w.saved(DL265).implementation == {"11512099": {"a": "1"}}
    assert w.saved("新案").implementation == {"11512098": {"a": "1"}}


def test_a_case_recorded_as_foreign_or_refused_by_the_page_gate(w):
    """A record whose name fits now is lifted, as every other join does. A refusal of the project's
    own national page stays a person's question."""
    w.write(DH, own_parcels=["14-2"], own_counts=[1], foreign_cases={"11508005": {"name": "x", "owner": "y"}})
    w.city.add("11508005")
    w.city.rows["內湖區"].append(("11508005", NAME["11508005"], "無"))
    w.run()
    assert w.saved(DH).city_case_ids == ["11508005"] and w.saved(DH).foreign_cases == {}
    w.write(DH, own_parcels=["14-2"], own_counts=[1], view_rejected={"11508005": "x"})
    rec = w.run()
    assert rec["joined"] == [] and [r["case_id"] for r in rec["review"]] == ["11508005"]


# ── the limits ───────────────────────────────────────────────────────────────

def test_failures_end_the_run_and_what_is_decided_still_joins(w):
    w.city.add("11508005")
    w.city.rows["內湖區"].append(("11508005", NAME["11508005"], "無"))
    w.city.search_fails = {"14-2", "3"}
    rec = w.run(max_failures=2)
    assert [j["case_id"] for j in rec["joined"]] == ["11508005"]
    assert len(w.city.asked) == 2 and rec["ended_by"] == "2 failed requests"
    assert (rec["asked"], rec["projects"]) == (0, 4)


def test_a_block_page_is_a_failure_and_not_a_finding(w):
    w.city.rows["內湖區"].append(("11508005", NAME["11508005"], "無"))
    w.city.header_fails = {"11508005"}
    rec = w.run(max_failures=1)
    assert rec["joined"] == rec["review"] == rec["stale"] == [] and rec["ended_by"] == "1 failed requests"
    assert w.city.asked == []


def test_the_next_run_starts_with_the_projects_that_were_not_asked(w):
    w.city.cost = 10
    first = w.run(max_seconds=15, today="2026-12-23")
    assert first["asked"] == 2 and "seconds" in first["ended_by"]
    done = list(w.city.asked)
    w.city.asked, w.city.now = [], 0.0
    w.run(max_seconds=15, today="2026-12-24")
    assert len(w.city.asked) == 2 and not set(done) & set(w.city.asked)


def test_a_project_whose_found_case_was_not_read_is_asked_again_first(w):
    w.city.found["14-2"] = [{"case_id": "11508005", "case_name": NAME["11508005"], "schedule": "審查中"}]
    w.city.header_fails = {"11508005"}
    assert w.run(today="2026-12-23")["asked"] == 3
    w.city.asked, w.city.header_fails = [], set()
    w.city.add("11508005")
    assert [j["case_id"] for j in w.run(today="2026-12-30")["joined"]] == ["11508005"]
    assert w.city.asked[0] == "14-2"


def test_too_many_joins_change_nothing_and_are_all_listed(w):
    for cid, pid in (("11508005", DH), ("11512099", DL265)):
        w.city.add(cid, applied="2026/12/20")
        w.city.rows[pid[:3]].append((cid, NAME[cid], "無"))
    rec = w.run(max_joins=1)
    assert rec["joined"] == [] and rec["joins_over_limit"] == 2
    assert {r["case_id"] for r in rec["review"]} == {"11508005", "11512099"}
    assert w.saved(DH).city_case_ids == [] and not (w.cache.parent / "backup").exists()


def test_a_page_set_with_a_hole_is_not_used_and_the_search_runs(w):
    w.city.add("11508005")
    w.city.rows["內湖區"].append(("11508005", NAME["11508005"], "無"))
    w.city.rows["士林區"] = []
    rec = w.run()
    assert "士林區" in rec["page_problem"] and rec["joined"] == [] and len(w.city.asked) == 4


def test_a_page_that_cannot_be_read_is_a_problem_of_the_page_only(w, monkeypatch):
    def down(url):
        raise TimeoutError("stall")
    monkeypatch.setattr(w.city, "page", down)
    rec = w.run()
    assert "TimeoutError" in rec["page_problem"] and rec["asked"] == 4 and rec["ended_by"] == ""


# ── the record ───────────────────────────────────────────────────────────────

def test_the_review_list_keeps_the_first_day_and_drops_a_settled_case(w):
    w.city.add("11310201", applied="2024/12/13", status="無")
    w.city.rows["中正區"].append(("11310201", NAME["11310201"], REVIEW))
    w.run(today="2026-12-23")
    [entry] = w.record()["review"]
    assert (entry["case_id"], entry["project_id"], entry["first_seen"]) == ("11310201", CG, "2026-12-23")
    assert entry["reason"] and entry["name"] == NAME["11310201"]
    w.city.rows["中正區"].pop()                                       # no source names it any more
    w.run(today="2026-12-30")
    [entry] = w.record()["review"]
    assert entry["first_seen"] == "2026-12-23"
    w.city.header_fails = {"11310201"}                                # not read: it stays
    assert [r["case_id"] for r in w.run(today="2027-01-06")["review"]] == ["11310201"]
    w.city.header_fails = set()
    w.city.add("11310201", status="事業計畫階段─實施者自行撤回")
    assert w.run(today="2027-01-13")["review"] == []
    assert [r["time"] for r in w.record()["runs"]] == ["2026-12-23", "2026-12-30", "2027-01-06", "2027-01-13"]


def test_the_record_holds_more_foreign_cases_than_the_limit(w, monkeypatch):
    monkeypatch.setattr(w.mod, "MAX_FOREIGN", 0)
    for pid in (DL265, DL265_7):
        s = UNITS[pid]
        w.write(pid, own_parcels=s[1], own_counts=s[2], city_case_ids=["11512099"],
                case_case_names={"11512099": NAME["11512099"]})
    rec = w.run()
    assert rec["foreign_over_limit"] == 1 and rec["foreign_removed"] == []
    assert w.saved(DL265_7).city_case_ids == ["11512099"]


def _payload(tmp_path):
    f = tmp_path / "projects.json"
    f.write_text(json.dumps({"projects": []}), encoding="utf-8")
    return f


def test_the_command_refuses_a_held_lock_and_says_so_with_exit_5(w, tmp_path, monkeypatch):
    argv = ["--cache", str(w.cache), "--payload", str(_payload(tmp_path)), "--apply"]
    monkeypatch.setattr(w.mod, "run", lambda *a, **k: pytest.fail("a held lock starts nothing"))
    with SingleWriterLock(w.cache.parent):
        assert w.mod.main(argv) == 5


def test_the_projects_of_the_payload_carry_their_key_and_newest_row(tmp_path, fnc):
    doc = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
    p = next(p for p in doc["projects"] if len(p["nodes"]) > 1)
    f = tmp_path / "projects.json"
    f.write_text(json.dumps({"projects": [p]}, ensure_ascii=False), encoding="utf-8")
    got = fnc.load_projects(f)
    assert got[p["project_id"]]["key"] == L.anchor_search_key(p)
    assert got[p["project_id"]]["latest"] == max(n["date"] for n in p["nodes"])


@pytest.mark.parametrize("adapter", ["fetch_taipei_case_header_api", "fetch_taipei_milestones_api"])
def test_the_strict_adapters_tell_a_block_page_from_an_empty_answer(adapter, monkeypatch):
    read = getattr(L, adapter)
    monkeypatch.setattr(L, "_post_taipei_api", lambda *a, **k: "[]")
    assert read("11410050", strict=True) == {}
    monkeypatch.setattr(L, "_post_taipei_api", lambda *a, **k: "<html>Request Rejected</html>")
    assert read("11410050") == {}
    with pytest.raises(ValueError):
        read("11410050", strict=True)


# ── the cycle and the status page ────────────────────────────────────────────

def test_the_step_runs_between_the_refresh_and_the_rebuild_inside_its_limit(fnc):
    steps = {s.name: s for s in cycle.build_steps(python="py")}
    order = list(steps)
    assert order[order.index("refresh"):][:5] == ["refresh", "find_new_cases", "renew_permits", "renew_licences", "rebuild"]
    step = steps["find_new_cases"]
    assert step.argv == ("py", "scripts/find_new_cases.py", "--apply") and step.writes
    assert fnc.MAX_SECONDS <= step.timeout * 3 / 4                   # a slow last request still ends inside


def test_the_status_page_shows_the_newest_run_and_the_review_list(tmp_path):
    import cycle_status as cs
    run = {"time": "2026-12-23T04:20:00+08:00", "asked": 200, "projects": 681, "page_problem": "",
           "ended_by": "3 failed requests", "joined": [{"case_id": "11508005", "project_id": DH, "source": "page"}],
           "foreign_over_limit": 12, "joins_over_limit": 0}
    review = [{"case_id": "11310201", "name": "擬訂<b>案", "project_id": CG, "reason": "the city states no status",
               "first_seen": "2026-12-23"}]
    f = tmp_path / "new_cases.json"
    f.write_text(json.dumps({"runs": [run], "review": review}, ensure_ascii=False), encoding="utf-8")
    html = cs.render([], "2026-12-23T09:00:00+08:00", new_cases=cs.read_new_cases(f))
    for text in ("200", "681", "3 failed requests", "11508005", DH, "11310201", CG, "2026-12-23",
                 "擬訂&lt;b&gt;案", 'id="new-cases-foreign"', "12"):
        assert text in html
    assert 'id="new-cases-joins"' not in html


@pytest.mark.parametrize("text", [None, "{", "[]", '{"runs": 3}', '{"runs": [], "review": []}'])
def test_a_missing_or_damaged_record_gives_a_section_that_says_so(tmp_path, text):
    import cycle_status as cs
    f = tmp_path / "new_cases.json"
    if text is not None:
        f.write_text(text, encoding="utf-8")
    assert 'id="new-cases-none"' in cs.render([], "2026-12-23T09:00:00+08:00", new_cases=cs.read_new_cases(f))


def test_the_page_and_the_command_name_the_same_record(fnc):
    import cycle_status as cs
    assert cs.NEW_CASES == ROOT / "data" / ".link_cache" / fnc.RECORD
