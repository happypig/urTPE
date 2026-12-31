# -*- coding: utf-8 -*-
"""One night of the city refresh: turn, checks, questions, rule, publication, and what each ending leaves behind.

openspec nightly-city-refresh (board step 8). The Git repository, its remote, the locks, the cache files and the publisher are
real, in temporary folders. Doubles stand for the city, for the rebuild (it derives the payload from the cache files, as the
real one does) and for the check of the viewer. The clock moves only when somebody works.
"""
from __future__ import annotations

import contextlib
import copy
import json
import sys
from datetime import timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.fake_portals import BLOCK, FakePortals, view_page  # noqa: E402
from tests.test_nightly_rules import MONDAY, at, batch, payload  # noqa: E402
from tests import git_sandbox  # noqa: E402
from tests.test_publish_emission import _head, _remote_head, pub, sandbox_template  # noqa: E402,F401
from urtpe import answers, cycle, links, nightly  # noqa: E402
from urtpe.lock import LOCK_NAME, PORTAL_JOB_LOCK, SingleWriterLock  # noqa: E402
from scripts import refresh_nightly as job  # noqa: E402

JS, JSON = "viewer/projects.data.js", "data/projects.json"
PIDS = ["大安區-測試段一小段-%d地號等3筆" % i for i in range(1, 13)]
APPROVED = {"核定日期": "2021/01/05"}


class Killed(BaseException):
    """The computer goes off: no handler of the job may run its course on this."""


def case(i):
    return "110%05d" % i


class City:
    """What the city says about a project: `news[pid](result)` changes its cache file, `down` answers nothing."""

    def __init__(self, box):
        self.box, self.news, self.down, self.asked, self.seconds, self.kill_after = box, {}, set(), [], 10, None

    @contextlib.contextmanager
    def asking(self):
        yield self.ask

    def ask(self, cache, pid):
        assert (self.box.data / LOCK_NAME).exists(), "a cache file is written only under the lock of data/"
        if self.kill_after is not None and len(self.asked) >= self.kill_after:
            raise Killed()
        self.asked.append(pid)
        since = self.box.now
        self.box.now += timedelta(seconds=self.seconds)
        if pid in self.down:
            return {"error": "%s: HTTPError: 503" % pid, "not_answered": ["dates"]}
        folder = links._project_cache_dir(cache, pid)
        result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        if pid in self.news:
            self.news[pid](result)
            (folder / "result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        answers.note(folder, nightly.CITY_SOURCES, since.isoformat(timespec="seconds"))
        return {"error": "", "not_answered": []}


def rebuilt(doc, cache):
    """The payload that these caches give: the part of `urtpe.cli --from-js --links` that matters here."""
    out = copy.deepcopy(doc)
    for p in out["projects"]:
        r = json.loads((links._project_cache_dir(cache, p["project_id"]) / "result.json").read_text(encoding="utf-8"))
        p["links"].update(taipei=sorted(r["city_case_ids"]), case_milestones=r["case_milestones"], case_schedules=r["case_schedules"],
                          twur=r["twur_url"])
        p["implementation"] = r["implementation"]
    return out


def _put(box, doc):
    box.write(JS, "window.PROJECTS = %s;\n" % json.dumps(doc, ensure_ascii=False))
    box.write(JSON, json.dumps(doc, ensure_ascii=False))


@pytest.fixture(scope="session")
def night_template(sandbox_template, tmp_path_factory):
    """Twelve projects, each last asked 40 days ago, so all of them are due. The payload of their caches is published."""
    box = git_sandbox.copy_of(sandbox_template, tmp_path_factory.mktemp("night"))
    box.write(".gitignore", "data/*\npending/\ngazettes/\n*.ready\ngo\nevents.txt\n")
    cache, projects = box.repo / "data" / ".link_cache", []
    for i, pid in enumerate(PIDS):
        folder = links._project_cache_dir(cache, pid)
        folder.mkdir(parents=True)
        result = {"city_case_ids": [case(i), case(100 + i)], "case_milestones": {case(i): dict(APPROVED), case(100 + i): {}},
                  "case_schedules": {case(i): "施工中", case(100 + i): "審議中"}, "implementation": {"case_id": case(i)},
                  "twur_url": "https://x/view/%d" % i}
        (folder / "result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        answers.note(folder, answers.SOURCES, at(MONDAY - timedelta(40)).isoformat(timespec="seconds"))
        projects.append({"project_id": pid, "district": "大安區", "links": {}, "implementation": {},
                         "nodes": [{"recno": i, "district": "大安區", "links": {"taipei": [case(i)]}}]})
    box.base = rebuilt(payload(*projects), cache)
    _put(box, box.base)
    box.git("add", "-u")
    box.git("add", ".gitignore")
    box.git("commit", "-qm", "published")
    box.git("push", "-q", "origin", "main")
    return box


@pytest.fixture
def night(night_template, tmp_path, monkeypatch):
    box = git_sandbox.copy_of(night_template, tmp_path)
    monkeypatch.setattr(pub, "ROOT", box.repo)
    box.base = copy.deepcopy(night_template.base)
    box.data, box.cache, box.gazettes = box.repo / "data", box.repo / "data" / ".link_cache", tmp_path / "gazettes"
    box.now, box.city, box.calls = at(MONDAY), City(box), []
    box.answers_city, box.viewer, box.fail_rebuild, box.publisher = (True, ""), (True, ""), set(), None
    box.put = lambda doc: _put(box, doc)

    def commit(text="published"):
        box.git("add", "-u")
        box.git("commit", "-qm", text)
        box.git("push", "-q", "origin", "main")
    box.commit = commit

    def rebuild(source, out, viewer):
        what = "tree" if Path(out) == box.data else "copy"
        box.calls.append(what)
        if what in box.fail_rebuild or (what, box.calls.count(what)) in box.fail_rebuild:
            return False, "exit 1"
        with SingleWriterLock(out):                                 # the child takes the lock of its output tree
            doc = pub._parse_payload(Path(source).read_text(encoding="utf-8"))
            new = rebuilt(doc, Path(out) / ".link_cache")
            Path(viewer).mkdir(parents=True, exist_ok=True)
            (Path(viewer) / "projects.data.js").write_text("window.PROJECTS = %s;\n" % json.dumps(new, ensure_ascii=False), encoding="utf-8")
            (Path(out) / "projects.json").write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
        return True, ""

    def publish(asked):
        box.calls.append("publish")
        assert (box.data / PORTAL_JOB_LOCK).exists(), "the turn of the job covers its publication"
        if isinstance(box.publisher, BaseException):
            raise box.publisher
        if box.publisher is not None:
            return box.publisher
        return pub.main(["--asked", str(asked)]), ""

    def viewer_check():
        box.calls.append("viewer")
        return box.viewer

    def city_answers():
        box.calls.append("city")
        return box.answers_city

    def sleep(seconds):
        box.now += timedelta(seconds=seconds)

    box.deps = job.Deps(asking=box.city.asking, city_answers=city_answers, rebuild=rebuild, viewer_check=viewer_check,
                        publish=publish, clock=lambda: box.now, sleep=sleep)
    box.place = job.Place(box.repo, box.gazettes)

    def run(day=None, publish=True, **options):
        if day is not None:
            box.now = at(day)
        box.calls, box.city.asked = [], []
        return job.run(job.Options(publish=publish, **options), box.deps, box.place)
    box.run = run

    def moved(day, *numbers):
        """A line of `pending/changes.jsonl`: these cases read otherwise on the district page of that morning."""
        box.place.changes.parent.mkdir(exist_ok=True)
        with open(box.place.changes, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(batch(day, *(("changed", case(i), "大安區") for i in numbers)), ensure_ascii=False) + "\n")
    box.moved = moved
    box.records = lambda: [json.loads(x) for x in box.place.record.read_text(encoding="utf-8").splitlines()]
    box.folder = lambda pid: links._project_cache_dir(box.cache, pid)
    box.result = lambda pid: json.loads((box.folder(pid) / "result.json").read_text(encoding="utf-8"))
    box.times = lambda: {p: answers.read(box.folder(p)) for p in PIDS}
    box.files = lambda: {str(f.relative_to(box.cache)): f.read_bytes() for p in PIDS for f in sorted(box.folder(p).iterdir())}
    box.published = lambda: pub._parse_payload(box.git("show", "origin/main:" + JS).stdout)
    box.dirty = lambda: box.git("status", "--porcelain", "--untracked-files=no").stdout
    box.leftovers = lambda: sorted(p.name for p in box.data.iterdir() if p.name.startswith(".") and p.name != ".link_cache")
    return box


def status(i, text="已核准"):
    return lambda r: r["case_schedules"].__setitem__(case(100 + i), text)


def lose(i):
    def mutate(r):
        r["city_case_ids"].remove(case(100 + i))
        del r["case_milestones"][case(100 + i)]
    return mutate


def note(box):
    return nightly.read_note(box.place.note.read_text(encoding="utf-8") if box.place.note.exists() else None)


# --- 1.8 the questions ----------------------------------------------------------------------------------

@pytest.fixture
def portals(monkeypatch):
    p = FakePortals().install(monkeypatch)
    p.say["headers"] = [{"CASE_NAME": "擬訂臺北市大安區測試段一小段1地號等3筆土地都市更新事業計畫案", "NAME": "事業計畫階段─業經本府核定"}]
    p.say["dates"] = [{"Uro_Chk_Date": "2021/01/05"}]
    p.say["permits"] = [{"Ulic_Date": ""}]
    return p


@pytest.fixture
def held(tmp_path):
    from tests.test_last_answered import make
    cache = tmp_path / "data" / ".link_cache"
    folder = make(cache, PIDS[0], city_case_ids=["11000001", "11000002"], twur_view_id="7", twur_url="u",
                  implementation={"11000001": {"Alic_Date": "2024/01/01"}, "11000002": {"Alic_Date": "2024/01/01"}})
    (folder / "view.html").write_text(view_page(), encoding="utf-8")
    links._url_copy(cache, links.VIEW_URL_BASE + "7").write_text(view_page(), encoding="utf-8")
    return cache, folder


def ask(cache):
    with job.asking() as question:
        return question(cache, PIDS[0])


def test_the_questions_are_about_known_cases_only(held, portals):
    cache, folder = held
    before = answers.now_iso()
    report = ask(cache)
    assert job.why_no_answer(report) == ""
    assert {s for s, _ in portals.asked} == {"dates", "headers", "permits"}                # no search, no 168 list, no page
    assert {c for _, c in portals.asked} == {"11000001", "11000002"}
    told = answers.read(folder)
    assert set(told) == set(nightly.CITY_SOURCES) and min(told.values()) >= before
    assert json.loads((folder / "result.json").read_text(encoding="utf-8"))["city_case_ids"] == ["11000001", "11000002"]


@pytest.mark.parametrize("service", ["dates", "headers", "permits"])
@pytest.mark.parametrize("reply", [BLOCK, OSError("no answer")], ids=["a block page", "no answer"])
def test_a_project_without_a_complete_answer_is_named_and_gets_no_time(held, portals, service, reply):
    cache, folder = held
    portals.say[service] = reply
    why = job.why_no_answer(ask(cache))
    assert why and nightly.last_asked(answers.read(folder), json.loads((folder / "result.json").read_text(encoding="utf-8"))) is None


def test_after_one_failed_permit_the_project_is_left(held, portals):
    """One stalled request takes 127 s, so three failed projects must not take three times that each."""
    cache, _ = held
    portals.say["permits"] = OSError("no answer")
    ask(cache)
    assert len({c for s, c in portals.asked if s == "permits"}) == 1


def test_a_stored_national_page_that_is_missing_is_no_failure_of_the_city(held, portals):
    cache, folder = held
    (folder / "view.html").unlink()
    links._url_copy(cache, links.VIEW_URL_BASE + "7").unlink()
    assert job.why_no_answer(ask(cache)) == "" and len(answers.read(folder)) == 3


# --- 1.9 the nights -------------------------------------------------------------------------------------

def test_a_quiet_night_writes_no_emitted_file_and_makes_no_commit(night):
    files = [night.repo / JS, night.repo / JSON]
    before, head = [(f.read_bytes(), f.stat().st_mtime_ns) for f in files], _head(night)
    assert night.run() == 0
    assert sorted(night.city.asked) == sorted(PIDS) and night.calls == ["city", "copy", "copy"]
    assert [(f.read_bytes(), f.stat().st_mtime_ns) for f in files] == before and _head(night) == head
    record, = night.records()
    assert (record["result"], record["exit_code"], record["asked"], record["changed"], record["publish"]) == ("unchanged", 0, 12, [], "skipped")
    assert note(night) == {} and night.leftovers() == []
    assert all(min(t[s] for s in nightly.CITY_SOURCES) >= at(MONDAY).isoformat() for t in night.times().values())


def test_a_change_reaches_the_reader_the_same_night(night):
    night.city.news = {PIDS[0]: status(0), PIDS[4]: status(4, "施工中")}
    assert night.run() == 0
    assert night.calls == ["city", "copy", "copy", "tree", "viewer", "publish"]
    assert _remote_head(night) == _head(night) and night.dirty() == ""
    assert night.published()["projects"][0]["links"]["case_schedules"][case(100)] == "已核准"
    record, = night.records()
    assert (record["result"], record["changed"], record["publish"]) == ("published", [PIDS[0], PIDS[4]], "published")
    assert note(night) == {} and night.leftovers() == []
    assert "(2 projects changed, 12 asked)" in night.git("log", "-1", "--format=%s").stdout


def test_a_project_that_would_lose_a_case_is_held_back_and_holds_up_nobody(night):
    night.city.news = {PIDS[0]: status(0), PIDS[1]: lose(1), PIDS[2]: status(2)}
    before = night.result(PIDS[1])
    assert night.run() == 0
    record, = night.records()
    assert record["result"] == "published" and record["changed"] == [PIDS[0], PIDS[2]]
    (held,) = record["held_back"]
    assert held["project_id"] == PIDS[1] and case(101) in held["reason"]
    assert night.result(PIDS[1]) == before                              # its earlier data
    assert night.times()[PIDS[1]]["dates"] >= at(MONDAY).isoformat()    # and tonight's time: the city did answer
    night.city.news = {}
    assert night.run(MONDAY + timedelta(1)) == 0 and night.records()[-1]["result"] == "unchanged"


def test_an_emptied_case_reaches_no_reader(night):
    night.city.news = {PIDS[3]: status(3, "無")}
    assert night.run() == 0
    record, = night.records()
    assert record["result"] == "unchanged" and [h["project_id"] for h in record["held_back"]] == [PIDS[3]]
    assert "tree" not in night.calls and night.dirty() == ""


def test_five_are_held_back_and_six_refuse_the_night(night):
    night.city.news = {PIDS[i]: lose(i) for i in range(5)} | {PIDS[7]: status(7)}
    assert night.run() == 0 and len(night.records()[-1]["held_back"]) == 5 == nightly.MAX_HELD_BACK


def refused_night(night, result="refused", word=""):
    """The common part of each refusal: the tree equals HEAD, and the data and the times are those of before."""
    files, head, js = night.files(), _head(night), (night.repo / JS).read_bytes()
    assert night.run() == 1
    record = night.records()[-1]
    assert record["result"] == result and word in record["cause"]
    assert _head(night) == head == _remote_head(night) and night.dirty() == "" and (night.repo / JS).read_bytes() == js
    assert night.files() == files, "the data and the times of the answers go back"
    assert note(night) == {} and night.leftovers() == []
    return record


def test_a_refused_night_is_asked_again(night):
    night.moved(MONDAY, 9)
    night.city.news = {PIDS[i]: lose(i) for i in range(6)}
    record = refused_night(night, word="6 projects")
    first = list(night.city.asked)
    assert first[0] == PIDS[9] and len(record["held_back"]) == 6
    assert night.calls == ["city", "copy", "copy"]                     # nothing was written into the tree
    night.city.news = {}
    assert night.run() == 0 and night.city.asked == first


@pytest.mark.parametrize("what", ["publisher", "viewer"])
def test_a_refused_publication_leaves_the_published_payload(night, what):
    night.city.news = {PIDS[0]: status(0)}
    if what == "publisher":
        night.publisher = (2, "the code has uncommitted changes")
    else:
        night.viewer = (False, "exit 1")
    refused_night(night, word="uncommitted changes" if what == "publisher" else "viewer")
    assert night.calls.count("tree") == 2                              # the rebuild, and the way back


@pytest.mark.parametrize("when,asked", [(("copy", 1), 0), (("copy", 2), 12), (("tree", 1), 12)],
                         ids=["before the questions", "after them", "in the tree"])
def test_a_failed_rebuild_ends_the_night(night, when, asked):
    night.city.news = {PIDS[0]: status(0)}
    night.fail_rebuild = {when}
    refused_night(night, result="rebuild_failed", word="exit 1")
    assert len(night.city.asked) == asked


def test_a_fault_of_the_job_itself_leaves_a_clean_tree_and_a_record(night):
    night.city.news = {PIDS[0]: status(0)}
    night.publisher = RuntimeError("a fault")
    refused_night(night, word="RuntimeError: a fault")


def test_a_failed_push_keeps_the_commit_and_the_next_run_pushes_it(night):
    night.city.news = {PIDS[0]: status(0)}
    night.git("remote", "set-url", "origin", str(night.repo.parent / "no-such-remote.git"))
    assert night.run() == 1
    record = night.records()[-1]
    assert (record["result"], record["exit_code"], record["publish"]) == ("publish_failed", 1, "failed")
    assert night.dirty() == "" and note(night) == {} and night.result(PIDS[0])["case_schedules"][case(100)] == "已核准"
    night.git("remote", "set-url", "origin", str(night.remote))
    night.city.news = {}
    assert _remote_head(night) != _head(night)
    assert night.run(MONDAY + timedelta(1)) == 0
    assert _remote_head(night) == _head(night) and night.records()[-1]["publish"] == "published" and "tree" not in night.calls


# --- the checks before the first request ----------------------------------------------------------------

def stopped(night, code, result, *words):
    files, tree, head = night.files(), night.dirty(), _head(night)
    assert night.run() == code
    record = night.records()[-1]
    assert record["result"] == result and record["asked"] == 0 and all(w in record["cause"] for w in words), record["cause"]
    assert night.city.asked == [] and night.files() == files and night.dirty() == tree and _head(night) == head
    assert night.leftovers() == []


def edit_cache(night, i, mutate):
    r = night.result(PIDS[i])
    mutate(r)
    (night.folder(PIDS[i]) / "result.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")


def test_a_change_that_nobody_published_stops_the_night_and_is_named(night):
    for i in (3, 5):
        edit_cache(night, i, status(i))
    stopped(night, 1, "foreign_change", PIDS[3], PIDS[5])
    night.put(rebuilt(night.base, night.cache))                        # a person publishes it during the day
    night.commit()
    assert night.run(MONDAY + timedelta(1)) == 0


def test_unpushed_work_stops_the_night_before_any_request(night):
    night.write("docs/note.md", "waits")
    night.git("add", "docs/note.md")
    night.git("commit", "-qm", "docs: waits for a word")
    stopped(night, 1, "unpushed_work", "docs: waits for a word")
    assert night.calls == []                                           # not even the known case


@pytest.mark.parametrize("path", ["scripts/tool.py", "data/raw.tsv", "viewer/index.html"])
def test_an_uncommitted_file_stops_the_night(night, path):
    night.write(path, "changed")
    stopped(night, 6, "dirty_tree", path)
    assert night.calls == []


def test_a_payload_that_somebody_else_changed_stops_the_night(night):
    doc = copy.deepcopy(night.base)
    doc["projects"][3]["links"]["case_schedules"][case(103)] = "已核准"
    night.put(doc)
    night.place.note.write_text(json.dumps({PIDS[0]: {"scopes": ["city"], "at": "2027-01-10T03:30:00+08:00"}}), encoding="utf-8")
    stopped(night, 6, "dirty_tree", PIDS[3])


def test_a_payload_that_cannot_be_read_stops_the_night(night):
    night.place.note.write_text(json.dumps({PIDS[0]: {"scopes": ["city"], "at": "2027-01-10T03:30:00+08:00"}}), encoding="utf-8")
    night.write(JSON, "{")
    stopped(night, 6, "dirty_tree", JSON)


def test_a_city_that_does_not_answer_ends_the_night_before_anything_is_copied(night):
    night.answers_city = (False, "case header of case 08907101: 503")
    stopped(night, 7, "city_unavailable", "503")
    assert night.calls == ["city"]


# --- a broken night -------------------------------------------------------------------------------------

def test_the_projects_of_a_broken_night_are_published_by_the_next_run(night):
    night.city.news = {PIDS[0]: status(0), PIDS[1]: status(1)}
    night.city.kill_after = 5
    with pytest.raises(Killed):
        night.run()
    assert set(night.city.asked) <= set(note(night)) and note(night)[PIDS[0]]["scopes"] == ["city"]
    night.city.kill_after, night.city.news = None, {PIDS[8]: status(8)}      # not asked yet, so it is late
    assert night.run(MONDAY + timedelta(1)) == 0
    record = night.records()[-1]
    assert record["result"] == "published" and record["changed"] == [PIDS[0], PIDS[1], PIDS[8]]
    assert note(night) == {} and night.leftovers() == [] and night.dirty() == ""


def test_a_night_that_broke_between_the_rebuild_and_the_commit_is_finished_by_the_next_run(night):
    night.city.news, night.publisher = {PIDS[0]: status(0)}, Killed()
    with pytest.raises(Killed):
        night.run()
    assert night.dirty() != ""
    night.publisher, night.city.news = None, {PIDS[8]: status(8)}
    night.moved(MONDAY + timedelta(1), 8)
    assert night.run(MONDAY + timedelta(1)) == 0
    assert night.records()[-1]["changed"] == [PIDS[0], PIDS[8]] and night.dirty() == "" and _remote_head(night) == _head(night)


@pytest.mark.parametrize("rel", [JS, JSON])
def test_a_night_that_broke_between_the_two_payload_files_is_finished_too(night, rel):
    night.city.news, night.publisher = {PIDS[0]: status(0)}, Killed()
    with pytest.raises(Killed):
        night.run()
    night.git("checkout", "--", rel)                                   # only the other file was written
    night.publisher, night.city.news = None, {}
    assert night.run(MONDAY + timedelta(1)) == 0
    assert night.records()[-1]["changed"] == [PIDS[0]] and night.dirty() == "" and _remote_head(night) == _head(night)


def test_a_payload_of_a_broken_night_that_the_city_took_back_is_cleaned(night):
    """The tree holds a change, and tonight's answers give the published payload again."""
    night.city.news, night.publisher = {PIDS[0]: status(0)}, Killed()
    with pytest.raises(Killed):
        night.run()
    night.publisher, night.city.news = None, {PIDS[0]: status(0, "審議中")}
    night.moved(MONDAY + timedelta(1), 0)
    assert night.run(MONDAY + timedelta(1)) == 0
    assert PIDS[0] in night.city.asked and night.dirty() == "" and night.records()[-1]["result"] == "unchanged"


def test_a_gazette_that_published_the_rest_in_between_empties_the_list(night):
    night.city.news, night.city.kill_after = {PIDS[0]: status(0)}, 5
    with pytest.raises(Killed):
        night.run()
    night.put(rebuilt(night.base, night.cache))
    night.commit("chore: emit the gazette")
    night.city.kill_after, night.city.news = None, {}
    assert night.run(MONDAY + timedelta(1)) == 0
    assert night.records()[-1]["result"] == "unchanged" and note(night) == {} and night.leftovers() == []


def test_the_copy_of_before_the_broken_night_is_kept(night):
    """The second run asks the same project, and its answer breaks the rule: the data of before the FIRST night return,
    because only they are published."""
    published = night.result(PIDS[0])
    night.city.news, night.city.kill_after = {PIDS[0]: status(0)}, 5
    with pytest.raises(Killed):
        night.run()
    night.city.kill_after, night.city.news = None, {PIDS[0]: lose(0)}
    night.moved(MONDAY + timedelta(1), 0)
    assert night.run(MONDAY + timedelta(1)) == 0
    record = night.records()[-1]
    assert PIDS[0] in night.city.asked and [h["project_id"] for h in record["held_back"]] == [PIDS[0]]
    assert night.result(PIDS[0]) == published and night.dirty() == ""


def test_a_copy_from_before_a_gazette_never_comes_back(night):
    """The gazette published the answers of the broken night. The copy of before that night is then older than the payload:
    to put it back would leave a change that nobody can explain."""
    night.city.news, night.city.kill_after = {PIDS[0]: status(0)}, 5
    with pytest.raises(Killed):
        night.run()
    night.put(rebuilt(night.base, night.cache))
    night.commit("chore: emit the gazette")
    published = night.result(PIDS[0])
    assert published["case_schedules"][case(100)] == "已核准"
    night.city.kill_after, night.city.news = None, {PIDS[0]: lose(0)}
    night.moved(MONDAY + timedelta(1), 0)
    assert night.run(MONDAY + timedelta(1)) == 0
    assert [h["project_id"] for h in night.records()[-1]["held_back"]] == [PIDS[0]]
    assert night.result(PIDS[0]) == published and night.dirty() == ""


@pytest.mark.parametrize("ending", ["exception", "no code"])
def test_a_publisher_that_breaks_after_its_commit_keeps_the_new_data(night, ending):
    """`HEAD` holds the new payload. The old data would give a payload that differs from it."""
    def publish(asked):
        assert pub.main(["--asked", str(asked)]) == 0
        if ending == "exception":
            raise RuntimeError("a fault after the commit")
        return -1, "timed out"
    night.city.news, night.deps.publish = {PIDS[0]: status(0)}, publish
    assert night.run() == 1
    record = night.records()[-1]
    assert record["result"] == "publish_failed" and night.dirty() == "" and note(night) == {}
    assert night.result(PIDS[0])["case_schedules"][case(100)] == "已核准"
    night.deps.publish = lambda asked: pytest.fail("nothing is left to publish")
    night.city.news = {}
    assert night.run(MONDAY + timedelta(1)) == 0 and night.records()[-1]["result"] == "unchanged"


@pytest.mark.parametrize("which,result,asked", [(1, "foreign_change", 0), (2, "refused", 12)], ids=["before", "after"])
def test_a_change_that_belongs_to_no_project_is_never_held_back_but_ends_the_night(night, which, result, asked):
    rebuild = night.deps.rebuild

    def other_stamp(source, out, viewer):
        done = rebuild(source, out, viewer)
        if night.calls.count("copy") >= which:
            js = Path(viewer) / "projects.data.js"
            js.write_text(js.read_text(encoding="utf-8").replace('"generated_at": "g"', '"generated_at": "h"'), encoding="utf-8")
        return done
    night.deps.rebuild = other_stamp
    record = refused_night(night, result=result, word="generated_at")
    assert record["asked"] == asked and record["held_back"] == []


def test_when_the_tree_is_not_free_for_the_way_back_the_next_run_goes_on(night):
    night.city.news = {PIDS[0]: status(0)}
    other = SingleWriterLock(night.data)

    def publish(asked):
        other.acquire()                                                # a person starts a tool in this moment
        return 2, "refused"
    night.deps.publish = publish
    assert night.run() == 1
    record = night.records()[-1]
    assert record["result"] == "refused" and "lock" in record["cause"] and PIDS[0] in note(night)
    other.release()
    night.deps.publish = lambda asked: (pub.main(["--asked", str(asked)]), "")
    night.city.news = {}
    assert night.run(MONDAY + timedelta(1)) == 0
    assert night.records()[-1]["changed"] == [PIDS[0]] and night.dirty() == ""


# --- the limits of a night ------------------------------------------------------------------------------

def test_a_slow_night_publishes_what_was_answered_and_the_others_come_first_next(night):
    night.city.seconds, night.city.news = 200, {PIDS[0]: status(0), PIDS[11]: status(11)}
    assert night.run(max_minutes=25) == 0
    record = night.records()[-1]
    assert record["asked"] == 8 and record["due"] == 12 and record["changed"] == [PIDS[0]]    # 25 minutes, the one in hand is finished
    night.city.seconds = 10
    night.run(MONDAY + timedelta(1), max_projects=4)
    assert set(night.city.asked) == set(PIDS[8:]) and night.records()[-1]["changed"] == [PIDS[11]]


def test_the_clock_time_ends_the_questions_too(night):
    night.city.seconds = 60
    assert night.run(deadline="03:35") == 0 and len(night.city.asked) <= 5


def test_three_projects_in_a_row_without_an_answer_end_the_questions(night):
    night.city.news, night.city.down = {PIDS[0]: status(0)}, set(PIDS[2:])
    times = night.times()
    assert night.run() == 0
    record = night.records()[-1]
    assert night.city.asked == PIDS[:5] and list(record["failed"]) == PIDS[2:5] and record["answered"] == PIDS[:2]
    assert record["result"] == "published" and record["changed"] == [PIDS[0]]
    assert all(night.times()[p] == times[p] for p in PIDS[2:5]), "no answer, no time"


def test_failures_that_do_not_follow_each_other_do_not_end_the_questions(night):
    night.city.down = {PIDS[0], PIDS[1], PIDS[3], PIDS[4], PIDS[6]}
    assert night.run() == 0 and len(night.city.asked) == 12 and len(night.records()[-1]["failed"]) == 5


def test_a_night_on_which_nobody_answered_is_no_good_night(night):
    """The city answers about the known case and then no more. `unchanged` would count as good, and the warning of the page would wait
    until an answer is 28 days old (seen 2026-12-31 in an offline night: 3 asked, 0 answered, exit 0)."""
    night.city.down = set(PIDS)
    times = night.times()
    assert night.run() == 7
    record = night.records()[-1]
    assert record["result"] == "city_unavailable" and "3 projects" in record["cause"] and PIDS[0] in record["cause"]
    assert (record["asked"], record["answered"], list(record["failed"])) == (3, [], PIDS[:3])
    assert night.times() == times and night.dirty() == "" and note(night) == {}


def test_the_rest_of_a_broken_night_is_published_also_when_nobody_answers(night):
    night.city.news, night.city.kill_after = {PIDS[0]: status(0)}, 5
    with pytest.raises(Killed):
        night.run()
    night.city.kill_after, night.city.down = None, set(PIDS)
    assert night.run(MONDAY + timedelta(1)) == 0
    record = night.records()[-1]
    assert (record["result"], record["changed"], record["answered"]) == ("published", [PIDS[0]], [])


def test_a_project_that_never_answers_is_named(night):
    night.city.down = {PIDS[0]}
    for i in (0, 1, 3):                                                # no run on Wednesday
        for p in PIDS[1:]:
            answers.note(night.folder(p), nightly.CITY_SOURCES, at(MONDAY + timedelta(i) - timedelta(1)).isoformat())
        assert night.run(MONDAY + timedelta(i)) == 0
    assert night.records()[-1]["silent"] == [PIDS[0]]
    night.run(MONDAY + timedelta(4))
    assert night.city.asked[-1] == PIDS[0] and len(night.city.asked) > 1


# --- the record and the options -------------------------------------------------------------------------

def test_the_record_holds_what_the_page_and_a_person_need(night):
    night.city.news = {PIDS[0]: lambda r: r.__setitem__("implementation", {"case_id": case(100)})}
    assert night.run() == 0
    record, = night.records()
    assert record["cards"] == [{"project_id": PIDS[0], "from": case(0), "to": case(100)}]
    assert record["change_log"] == "missing" and record["first"] == 0 and record["due"] == 12 and record["waited_s"] == 0
    assert record["started_at"] == at(MONDAY).isoformat(timespec="seconds") < record["finished_at"]
    assert record["oldest_days"] == 0 and record["answered"] == PIDS and record["failed"] == {} and record["held_back"] == []


def test_the_oldest_answer_after_the_run_is_recorded(night):
    assert night.run(max_projects=5) == 0
    assert night.records()[-1]["oldest_days"] == 40


def test_a_record_that_cannot_be_written_changes_no_exit_code(night, capsys):
    night.place.record.mkdir()
    assert night.run() == 0 and "record" in capsys.readouterr().err


def test_a_dry_run_names_the_projects_and_writes_nothing(night, capsys):
    before = {str(p): p.stat().st_mtime_ns for p in night.data.rglob("*")}
    assert night.run(dry_run=True, max_projects=3) == 0
    out = capsys.readouterr().out.encode("ascii", "backslashreplace").decode()
    assert all(p.encode("ascii", "backslashreplace").decode() in out for p in PIDS[:3]) and "due" in out
    assert night.calls == [] and night.city.asked == []
    assert {str(p): p.stat().st_mtime_ns for p in night.data.rglob("*")} == before


def test_without_the_option_nothing_is_published_and_the_next_run_does_it(night):
    night.city.news = {PIDS[0]: status(0)}
    head = _head(night)
    assert night.run(publish=False, max_projects=3) == 0
    record = night.records()[-1]
    assert (record["result"], record["changed"], record["publish"]) == ("not_published", [PIDS[0]], "skipped")
    assert _head(night) == head and night.dirty() == "" and PIDS[0] in note(night)      # a gazette meets a clean tree
    night.city.news = {}
    assert night.run(MONDAY + timedelta(1), max_projects=3) == 0
    assert night.records()[-1]["changed"] == [PIDS[0]] and note(night) == {} and _remote_head(night) == _head(night)


def test_a_wrong_option_leaves_no_record(night, monkeypatch):
    monkeypatch.setattr(job, "real_place", lambda: night.place)
    monkeypatch.setattr(job, "real_deps", lambda place: night.deps)
    for wrong in (["--max-projects", "0"], ["--wait-minutes", "-1"], ["--deadline", "25:00"], ["--max-minutes", "x"]):
        try:
            code = job.main(wrong)
        except SystemExit as stop:
            code = stop.code
        assert code == 2, wrong
    assert not night.place.record.exists() and night.city.asked == []


def test_the_command_does_not_publish_unless_it_is_told(night, monkeypatch):
    monkeypatch.setattr(job, "real_place", lambda: night.place)
    monkeypatch.setattr(job, "real_deps", lambda place: night.deps)
    night.city.news = {PIDS[0]: status(0)}
    assert job.main(["--max-minutes", "25"]) == 0 and night.records()[-1]["result"] == "not_published"
    night.now = at(MONDAY + timedelta(1))
    assert job.main(["--max-minutes", "25", "--deadline", "00:15", "--publish"]) == 0 and night.records()[-1]["result"] == "published"


def test_a_project_that_reads_an_older_name_is_given_back_whole(night, monkeypatch):
    """A cache under a former name is written under the new one, so the way back must take the new folder away again."""
    new = "大安區-測試段一小段-77地號等3筆"
    monkeypatch.setitem(links._ALIAS_CACHE, night.cache, {new: (PIDS[0],)})
    before = sorted(p.name for p in night.cache.iterdir())
    backup = job.Backup(night.place, night.now)
    backup.take(new)
    folder = links._project_cache_dir(night.cache, new)
    folder.mkdir()
    (folder / "result.json").write_text("{}", encoding="utf-8")
    (folder / answers.RECORD).write_text(json.dumps({"dates": at(MONDAY).isoformat()}), encoding="utf-8")
    backup.give_back([new], keep_times=True)
    assert sorted(p.name for p in night.cache.iterdir()) == before
    assert answers.read(night.folder(PIDS[0]))["dates"] == at(MONDAY).isoformat()


# --- 1.10 turns -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("who", ["cycle", "writer", "job"])
def test_without_a_turn_only_the_record_is_written(night, who):
    lock = {"cycle": SingleWriterLock(night.gazettes), "writer": SingleWriterLock(night.data),
            "job": SingleWriterLock(night.data, name=PORTAL_JOB_LOCK)}[who]
    files = night.files()
    with lock:
        kept = lock.path.read_bytes()
        assert night.run(wait_minutes=90) == 5
        assert lock.path.read_bytes() == kept
    record, = night.records()
    assert (record["result"], record["exit_code"], record["waited_s"]) == ("lock_held", 5, 5400) and who in record["cause"]
    assert night.files() == files and night.calls == [] and night.city.asked == []


def test_the_time_of_waiting_does_not_shorten_the_questions(night):
    cycle_lock = SingleWriterLock(night.gazettes).acquire()
    wait = night.deps.sleep

    def sleep(seconds):
        wait(seconds)
        if night.now >= at(MONDAY) + timedelta(minutes=40):
            cycle_lock.release()
    night.deps.sleep, night.city.seconds = sleep, 100
    assert night.run(wait_minutes=90, max_minutes=25) == 0
    record, = night.records()
    assert record["asked"] == 12 and 2400 <= record["waited_s"] <= 2500


def test_the_tree_is_free_for_the_rebuild_and_the_job_keeps_its_turn(night):
    night.city.news, seen = {PIDS[0]: status(0)}, []
    rebuild = night.deps.rebuild

    def look(source, out, viewer):
        seen.append((Path(out) == night.data, (night.data / LOCK_NAME).exists(), (night.data / PORTAL_JOB_LOCK).exists()))
        return rebuild(source, out, viewer)
    night.deps.rebuild = look
    assert night.run() == 0
    assert seen == [(False, True, True), (False, True, True), (True, False, True)]
    assert not (night.data / LOCK_NAME).exists() and not (night.data / PORTAL_JOB_LOCK).exists()


# --- the real commands ----------------------------------------------------------------------------------

def test_the_rebuild_is_the_one_of_the_cycle():
    step = next(s for s in cycle.build_steps("py") if s.name == "rebuild")
    assert job.rebuild_command("py", "viewer/projects.data.js", "data", "viewer") == step.argv


def test_the_copy_holds_what_a_rebuild_reads_beside_the_cache(night):
    """Without the names of former projects or the gate's own list, the copy would give another payload than the tree."""
    for name in ("project_aliases.json", "twur_overrides.json", "clean.tsv"):
        night.write("data/" + name, name)
        assert name in job.TREE_FILES
    night.git("add", "-f", "data")
    night.commit()
    seen = []
    rebuild = night.deps.rebuild
    night.deps.rebuild = lambda s, out, v: seen.append(sorted(p.name for p in Path(out).iterdir() if p.is_file())) or rebuild(s, out, v)
    assert night.run() == 0
    assert set(job.TREE_FILES) <= set(seen[0])


def test_the_question_before_the_first_request_is_the_one_of_the_cycle():
    from scripts import run_cycle
    from urtpe import city_host
    assert job.city_answers is run_cycle._city_answers is city_host.city_answers
