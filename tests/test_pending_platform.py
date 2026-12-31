# -*- coding: utf-8 -*-
"""The questions to the case platform inside one day of the pending lane (openspec applications-publication, part A;
platform-answers-of-projects).

The city is a stub. The live `pending/` is never read: the gazette cycle runs this suite (O-D4)."""
from __future__ import annotations

import gzip
import http.client
import io
import json
import shutil
import urllib.error
import urllib.parse
from pathlib import Path

import pytest

from scripts import pending_applications as CLI
from tests.test_application_records import REVIEW, name, project
from tests.test_pending_daily import BASE, LOST, MOVED, City, day, edited  # noqa: F401 - `day` is a fixture
from tests.test_pending_dataset import PROJECTS, reading
from urtpe import identity, pending_daily
from urtpe import pending_dataset as D
from urtpe import platform_answers as P

FROZEN = Path(__file__).parent / "fixtures" / "platform_answers.jsonl"


class Platform:
    """The case platform. It knows every number with the name that the list prints, and a status that a test can change."""

    def __init__(self, status=None, unknown=(), broken=None, names=None):
        self.status, self.unknown, self.broken, self.asked = dict(status or {}), unknown, broken or (lambda what, cid: None), []
        self.names = {**PRINTED, **(names or {})}

    def __call__(self, what, case_id, _seconds=20):
        self.asked.append((what, case_id))
        if (bad := self.broken(what, case_id)) is not None:
            if isinstance(bad, Exception):
                raise bad
            return bad
        if case_id in self.unknown:
            return "[]"
        return json.dumps([{"CASE_ID": case_id, "CASE_NAME": self.names.get(case_id, "某案"), "NAME": self.status.get(case_id, "甲")}] if what == "top" else [])

    def cases(self):
        return [c for w, c in self.asked if w == "top"]


def lines(day):  # noqa: F811
    path = day.out / CLI.ANSWERS
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def test_the_first_day_asks_four_questions_for_each_open_case(day):  # noqa: F811
    city = Platform()
    assert day(ask=city) == 0, day.said.err
    r = day.runs()[-1]
    open_cases = {a["case_id"] for a in day.data()["applications"] if a["under_review"]}
    assert set(city.cases()) <= open_cases and len(city.cases()) == len(set(city.cases())) == r["platform"]["due"] > 40
    assert [w for w, c in city.asked if c == city.cases()[0]] == list(P.QUESTIONS) == [w for w, _ in city.asked[:4]]
    assert r["platform"] == {"due": r["platform"]["due"], "requests": len(city.asked), "answers": len(city.asked), "not_reached": 0,
                             "unreadable_lines": 0, "stopped": ""}
    kept = lines(day)
    assert len(kept) == len(city.asked) and set(kept[0]) == {"id", "what", "at", "row"}
    assert kept[0]["at"] == r["time"] and kept[0]["at"].endswith("+08:00") and kept[1]["row"] == []


def test_a_quiet_day_asks_one_seventh_and_one_question_for_each(day):  # noqa: F811
    day(ask=Platform())
    due = day.runs()[-1]["platform"]["due"]
    city = Platform()
    assert day(ask=city) == 0 and day.runs()[-1]["result"] == "unchanged"
    assert {w for w, _ in city.asked} == {"top"} and len(city.asked) == -(-due // 7)


def test_a_changed_row_and_a_changed_answer(day):  # noqa: F811
    """The row of 10900001 is approved in MOVED, so another case changes here."""
    def edit(pages):
        next(r for r in pages[LOST] if r[1] == "10900007")[5] = "業經幹事會審查"
    moved = edited(edit)
    day(ask=Platform())
    city = Platform(status={"10900007": "乙"})
    assert day(moved, ask=city) == 0
    assert city.asked[:4] == [(w, "10900007") for w in P.QUESTIONS]
    later = Platform(status={"10900007": "乙"})
    day(moved, ask=later)
    assert "10900007" not in later.cases()


@pytest.mark.parametrize("bad,cause", [
    (urllib.error.URLError("refused"), "refused"), (TimeoutError("timed out"), "timed out"), (ConnectionError("broke off"), "broke off"),
    ("<html>Request Rejected</html>", "not an answer"), ("<html>系統維護中</html>", "系統維護中"), ('[{"CASE_ID": "00000000"}]', "00000000")])
def test_a_platform_that_does_not_answer_leaves_the_reading_good(day, bad, cause):  # noqa: F811
    city = Platform(broken=lambda what, cid: bad)
    assert day(MOVED, ask=city) == 0
    r = day.runs()[-1]
    assert (r["result"], r["exit_code"], r["reading"], r["dataset"], r["reason"]) == ("updated", 0, "kept", "built", "")
    assert len(city.asked) == P.MAX_FAILURES == 5 and lines(day) == []
    p = r["platform"]
    assert "5 failures in a row" in p["stopped"] and cause in p["stopped"] and p["answers"] == 0 and p["not_reached"] == p["due"]


def test_the_older_answer_stays_with_its_time(day):  # noqa: F811
    day(ask=Platform())
    before = lines(day)
    day(ask=Platform(broken=lambda what, cid: TimeoutError("x")))
    assert lines(day) == before


def test_one_failure_stops_nothing(day):  # noqa: F811
    """A case whose third question always fails is asked first each day, and the others still have their turn."""
    broken = lambda what, cid: TimeoutError("x") if what == "third" and cid == "10900003" else None  # noqa: E731
    city = Platform(broken=broken)
    day(ask=city)
    p = day.runs()[-1]["platform"]
    assert (p["not_reached"], p["stopped"], p["answers"]) == (1, "", p["requests"] - 1) and ("fourth", "10900003") in city.asked
    again = Platform(broken=broken)
    day(ask=again)
    assert again.asked[:2] == [("top", "10900003"), ("third", "10900003")] and len(again.cases()) > 5


def test_a_failed_first_question_asks_no_other_of_that_case(day):  # noqa: F811
    city = Platform(broken=lambda what, cid: TimeoutError("x") if cid == "10900003" else None)
    day(ask=city)
    assert [w for w, c in city.asked if c == "10900003"] == ["top"]


def test_an_unknown_number_is_kept_and_has_no_other_question(day):  # noqa: F811
    city = Platform(unknown=("10900003",))
    day(ask=city)
    assert [w for w, c in city.asked if c == "10900003"] == ["top"]
    assert [x["row"] for x in lines(day) if x["id"] == "10900003"] == [[]]
    again = Platform()
    day(ask=again)
    assert again.cases()[0] != "10900003"


def test_a_repeated_row_is_stored_once_and_the_old_lines_are_not_touched(day):  # noqa: F811
    """The city repeats one `second` row for some cases. The store is append-only: an old line keeps its repeats."""
    row, other = {"uro_chk_date": "2026/01/05"}, {"uro_chk_date": "2026/02/06"}
    path = day.out / CLI.ANSWERS
    path.parent.mkdir(parents=True, exist_ok=True)
    CLI._append(path, {**P.record("10800001", "second", row, "2026-12-27T03:00:00+08:00"), "more": [row] * 4})
    before = path.read_bytes()
    city = Platform(broken=lambda what, cid: json.dumps([row] * 4 + [other] * (cid == "10900003")) if what == "second" else None)
    assert day(ask=city) == 0 and day.runs()[-1]["platform"]["unreadable_lines"] == 0
    assert before.count(b"uro_chk_date") == 5 and path.read_bytes().startswith(before)
    second = {x["id"]: x for x in lines(day)[1:] if x["what"] == "second"}
    assert second.pop("10900003")["more"] == [other] and second and all(x["row"] == row and "more" not in x for x in second.values())


def test_a_bad_reading_asks_nothing(day):  # noqa: F811
    city = Platform()
    assert day(fetch=City(BASE, broken="文山區"), ask=city) == 1
    assert city.asked == [] and "platform" not in day.runs()[-1]


@pytest.mark.parametrize("command", ["read", "build"])
def test_only_the_daily_command_asks(day, command):  # noqa: F811
    day(ask=Platform())
    city = Platform()
    assert day(command=command, ask=city) == 0 and city.asked == []


def test_a_store_that_cannot_be_written_leaves_the_reading_good(day):  # noqa: F811
    day.out.mkdir()
    (day.out / CLI.ANSWERS).mkdir()
    assert day(ask=Platform()) == 0
    r = day.runs()[-1]
    assert r["result"] == "updated" and r["platform"]["stopped"]


def test_a_cut_line_of_the_store_is_counted_and_the_next_one_stands_alone(day):  # noqa: F811
    day(ask=Platform())
    path = day.out / CLI.ANSWERS
    path.write_bytes(path.read_bytes()[:-20])
    day(ask=Platform())
    assert day.runs()[-1]["platform"]["unreadable_lines"] == 1
    good = 0
    for x in path.read_text(encoding="utf-8").splitlines():
        try:
            good += bool(json.loads(x))
        except ValueError:
            pass
    assert good == len(path.read_text(encoding="utf-8").splitlines()) - 1


# ── the cases of the projects, which the link cache holds (platform-answers-of-projects) ──

PARCELS = range(101, 127)                                   # 26 projects of 中山區 with one open case each
OPEN = {i: f"11411{i}" for i in PARCELS}
BARE = [OPEN[i] for i in (103, 105, 107)]                   # a refresh read their header and dates, and no plan
HELD_PAGES = edited(lambda p: p["中山區"].extend(["中山區", OPEN[i], name(i, verb="變更"), "某街廓", "甲建設股份有限公司", REVIEW] for i in PARCELS))


@pytest.fixture
def held(day):  # noqa: F811
    """`day` with these projects in the payload and in the link cache."""
    def emit(date="2026-12-17"):
        projects = [*PROJECTS, *(project(i, on_row=(f"10901{i}",), held={OPEN[i]: name(i, verb="變更")}) for i in PARCELS)]
        (day.root / "data" / "projects.json").write_text(json.dumps({"published_date": date, "projects": projects}, ensure_ascii=False), encoding="utf-8")
    emit()
    day.cache = {}
    for i, cid in OPEN.items():
        folder = day.cache[cid] = day.root / "data" / ".link_cache" / project(i)["project_id"]
        folder.mkdir(parents=True)
        parts = {} if cid in BARE else {"implementation": {cid: {"Base_Area": "1.0"}}, "rewards": {cid: {"F0": "2.0"}}}
        (folder / "result.json").write_text(json.dumps({"case_headers": {cid: REVIEW}, "case_milestones": {cid: {}}, **parts}, ensure_ascii=False), encoding="utf-8")
        (folder / "last_answered.json").write_text(json.dumps(dict.fromkeys(("headers", "dates", "permits"), "2026-12-24T00:30:00+08:00")), encoding="utf-8")
    return day


PRINTED = {r[1].zfill(8): r[2] for rows in HELD_PAGES.values() for r in rows}


def of_projects(city):
    return [c for c in city.cases() if c in day_cases]


day_cases = set(OPEN.values())
NEWEST_FIRST = sorted(day_cases - set(BARE), reverse=True)


def test_the_first_nights_ask_about_the_held_cases_too(held):
    before = {p: p.read_bytes() for p in (held.root / "data").rglob("*") if p.is_file()}
    cities = [Platform() for _ in range(3)]
    for city in cities:
        assert held(HELD_PAGES, ask=city) == 0, held.said.err
    first, second, _ = map(of_projects, cities)
    assert first == [*sorted(BARE, reverse=True), *NEWEST_FIRST[:17]] and P.FIRST_ROUND == 20
    others = [c for c in cities[0].cases() if c not in day_cases]
    assert cities[0].cases() == others + first and len(others) > 40                  # what nobody holds comes before them
    assert second[:6] == NEWEST_FIRST[17:]
    assert [w for w, c in cities[1].asked if c == second[0]] == list(P.QUESTIONS)
    assert {w for w, _ in cities[2].asked} == {"top"}                                # and then one question in its turn
    p = held.runs()[0]["platform"]
    assert (p["due"], p["not_reached"], p["stopped"]) == (len(cities[0].cases()), 0, "")           # 6 wait, and nobody failed to reach them
    assert {p: p.read_bytes() for p in (held.root / "data").rglob("*") if p.is_file()} == before


def test_a_new_case_of_a_project_comes_before_the_first_round(held):
    """The list prints it, and no refresh has read it yet."""
    pages = edited(lambda p: p["中山區"].append(["中山區", "11512001", name(101, verb="變更(第二次)"), "某街廓", "甲建設股份有限公司", REVIEW]), HELD_PAGES)
    city = Platform()
    held(pages, ask=city)
    assert city.cases().index("11512001") < city.cases().index(of_projects(city)[0]) and len(of_projects(city)) == 20
    assert OPEN[101] not in city.cases()                    # it is not the newest open case of its project any more


def test_a_case_under_the_number_of_another_case_is_asked_under_the_number_of_its_project(held):
    """敦化449-12: the list prints it under 11509011, which is a case of 大同區 at the platform. The project holds it as 11510011."""
    pages = edited(lambda p: next(r for r in p["中山區"] if r[1] == OPEN[101]).__setitem__(1, "11512050"), HELD_PAGES)
    for expected in ([], [OPEN[101]], []):
        city = Platform(names={"11512050": name(9), OPEN[101]: name(101, verb="變更")})
        held(pages, ask=city)
        assert [c for c in city.cases() if c == OPEN[101]] == expected
    assert {x["what"] for x in lines(held) if x["id"] == OPEN[101]} == set(P.QUESTIONS)


def test_a_damaged_cache_is_no_cache(held):
    (held.cache[OPEN[101]] / "result.json").write_text('{"cut', encoding="utf-8")
    city = Platform()
    assert held(HELD_PAGES, ask=city) == 0
    assert of_projects(city)[0] == OPEN[101] and len(of_projects(city)) == 21


def test_a_case_that_only_the_platform_calls_open_is_asked_about(held):
    def edit(p):
        for cid in (OPEN[120], OPEN[121]):
            next(r for r in p["中山區"] if r[1] == cid)[5] = "其他"
        next(r for r in p["中山區"] if r[1] == OPEN[122])[5] = "事業計畫及權利變換計畫階段─業經本府核定"
    pages, path = edited(edit, HELD_PAGES), held.cache[OPEN[121]] / "result.json"
    path.write_text(path.read_text(encoding="utf-8").replace(REVIEW, "自行撤回"), encoding="utf-8")
    seen = []
    for _ in range(2):
        city = Platform()
        held(pages, ask=city)
        seen += of_projects(city)
    assert set(seen) == day_cases - {OPEN[121], OPEN[122]}
    entry = next(a for a in held.data()["applications"] if a["case_id"] == OPEN[120])
    assert entry["under_review"] is False and entry["status"] == "其他"


def test_a_day_with_the_recorded_file_as_the_store_writes_only_its_own_tree(day):  # noqa: F811
    """Acceptance: the file of 2026-12-25 is put in place, and one day runs with the whole city as a stub."""
    day.out.mkdir()
    shutil.copy(FROZEN, day.out / CLI.ANSWERS)
    before = lines(day)
    day.clock["now"] = day.clock["now"].replace(day=25)
    city = Platform()
    assert day(ask=city) == 0
    first = [c for c in city.cases() if c not in {x["id"] for x in before}]
    assert city.cases()[:len(first)] == first                       # the cases that the file does not hold come first
    rest = city.cases()[len(first):]
    assert 0 < len(rest) <= -(-len(set(day_wanted(day))) // 7)      # and then only the quota
    assert lines(day)[:len(before)] == before
    outside = {p.relative_to(day.root).parts[0] for p in day.root.rglob("*") if p.is_file()}
    assert outside == {"data", "pending"} and [p.name for p in (day.root / "data").iterdir()] == ["projects.json"]
    assert set(day.tree()) == {CLI.DATASET, CLI.RUNS, CLI.ANSWERS, *("readings/" + n for n in day.kept())}


def day_wanted(day):  # noqa: F811
    return P.wanted(day.data(), PROJECTS)


# ── one clock ────────────────────────────────────────────────────────────────

@pytest.fixture
def clock(monkeypatch):
    """A false clock. Sleeping and every answer of the city move it."""
    now = {"s": 1000.0}
    monkeypatch.setattr(CLI.time, "monotonic", lambda: now["s"])
    monkeypatch.setattr(CLI.time, "sleep", lambda s: now.__setitem__("s", now["s"] + s))
    return now


MANY = edited(lambda p: p[LOST].extend(
    [LOST, f"1091{i:04d}", f"擬訂臺北市大安區壬段{i}地號等2筆土地都市更新事業計畫案", "某街廓", "壬建設", "業已提出申請審查"] for i in range(1, 60)))

#: design.md, point 2: seconds for one answer, how many questions fit at least, the end of the city part at most
TABLE = [(0.12, 68, 310), (1, 68, 310), (2, 68, 310), (2.5, 67, 310), (5, 34, 310), (10, 13, 310), (20, 1, 320), (30, 0, 393), (32, 0, 417)]


@pytest.mark.parametrize("seconds,at_least,end", TABLE)
def test_the_table_of_the_design(day, clock, monkeypatch, seconds, at_least, end):  # noqa: F811
    monkeypatch.setattr(CLI, "PAUSE", 3.0)
    monkeypatch.setattr(CLI, "ASK_PAUSE", 1.0)
    started, city, answers = [], City(MANY), Platform()

    def slow(url):
        clock["s"] += seconds
        return city(url)

    def ask(what, cid, limit):
        started.append(clock["s"] - 1000)
        assert limit <= 20
        clock["s"] += min(seconds, limit)
        if seconds > limit:
            raise TimeoutError("too slow")
        return answers(what, cid)
    assert day(MANY, fetch=slow, ask=ask) == 0
    assert len(started) >= at_least and clock["s"] - 1000 <= end + 1
    assert all(s <= pending_daily.ASK_SECONDS == 300 for s in started)
    p = day.runs()[-1]["platform"]
    assert p["requests"] == len(started) and (p["not_reached"] == 0 or "limit" in p["stopped"])


@pytest.mark.parametrize("seconds,at_least", [(0.12, 20), (1, 20), (2, 20), (5, 8)])
def test_the_first_round_never_makes_a_night_longer(held, clock, monkeypatch, seconds, at_least):
    """A slow city makes the round longer and not the night. The others have their answers already."""
    held.out.mkdir()
    others = {a["case_id"] for a in D.build(D.rows_of(reading(HELD_PAGES), PROJECTS), PROJECTS, identity.replay([]), observed_at="", source={})["applications"]} - day_cases
    (held.out / CLI.ANSWERS).write_text("".join(json.dumps(P.record(c, w, {"CASE_ID": c, "CASE_NAME": PRINTED[c]} if w == "top" else [], "2026-12-20T03:00:00+08:00")) + "\n"
                                                for c in others for w in P.QUESTIONS), encoding="utf-8")
    monkeypatch.setattr(CLI, "PAUSE", 3.0)
    monkeypatch.setattr(CLI, "ASK_PAUSE", 1.0)
    started, answers, pages = [], Platform(), City(HELD_PAGES)

    def slow(url):
        clock["s"] += seconds
        return pages(url)

    def ask(what, cid, _limit):
        started.append(clock["s"] - 1000)
        clock["s"] += seconds
        return answers(what, cid)
    assert held(HELD_PAGES, fetch=slow, ask=ask) == 0
    whole = [c for c in day_cases if ("fourth", c) in answers.asked]
    assert at_least <= len(whole) <= 20 and answers.cases()[0] == max(BARE) and all(s <= pending_daily.ASK_SECONDS for s in started)


def test_a_city_that_needs_33_seconds_gives_no_reading(day, clock, monkeypatch):  # noqa: F811
    monkeypatch.setattr(CLI, "PAUSE", 3.0)
    city, pages = Platform(), City(BASE)

    def slow(url):
        clock["s"] += 36
        return pages(url)
    assert day(fetch=slow, ask=city) == 1
    r = day.runs()[-1]
    assert r["result"] == "failed" and "7 minutes" in r["reason"] and city.asked == [] and clock["s"] - 1000 <= 420 + 36


# ── the two readers of the lane ──────────────────────────────────────────────

class Answer(io.BytesIO):
    """An open answer of the city. Each piece takes `slow` seconds."""

    def __init__(self, body, clock=None, slow=0.0, length=0):
        super().__init__(body)
        self.clock, self.slow, self.length = clock, slow, length

    def read1(self, _n=-1):
        if self.clock is not None:
            self.clock["s"] += self.slow
        return super().read(10)

    read = None


@pytest.fixture
def web(monkeypatch):
    """`web.do` is what the city does with a request; `web.asked` holds (request, timeout)."""
    class Web:
        asked, do = [], staticmethod(lambda: Answer(b"[]"))
    web = Web()
    web.asked = []

    def urlopen(req, timeout=None):
        web.asked.append((req, timeout))
        return web.do()
    monkeypatch.setattr(CLI.urllib.request, "urlopen", urlopen)
    return web


def test_a_question_is_one_request(web, clock):
    web.do = lambda: Answer('[{"NAME": "業已提出申請審查"}]'.encode())
    assert CLI.ask_platform("second", "11512009", 20) == '[{"NAME": "業已提出申請審查"}]'
    ((req, timeout),) = web.asked
    assert req.full_url == CLI.links.TAIPEI_STAGE_API and urllib.parse.parse_qs(req.data.decode()) == {"case_id": ["11512009"]}
    assert timeout == 20 and req.get_header("User-agent")


@pytest.mark.parametrize("what,address", [("top", "top"), ("second", "second"), ("third", "third"), ("fourth", "fourth")])
def test_each_question_has_its_address(web, what, address):
    CLI.ask_platform(what, "11512009", 20)
    assert web.asked[0][0].full_url.endswith(f"roject168_{address}.ashx")


def test_a_question_is_never_repeated(web, clock):
    def refuse():
        raise ConnectionResetError("reset")
    web.do = refuse
    with pytest.raises(OSError):
        CLI.ask_platform("top", "11512009", 20)
    assert len(web.asked) == 1 and clock["s"] == 1000


def test_an_answer_that_comes_byte_by_byte_ends_at_the_limit(web, clock):
    """The timeout of a socket counts from piece to piece, so the whole answer needs a clock."""
    web.do = lambda: Answer(b"x" * 1000, clock, slow=3)
    with pytest.raises(TimeoutError):
        CLI.ask_platform("top", "11512009", 20)
    assert clock["s"] - 1000 <= 24


@pytest.mark.parametrize("cut", [lambda: Answer(b'[{"a": 1}]', length=7), lambda: Answer(gzip.compress(b"[]" * 99)[:-9]),
                                 lambda: Answer(b"\x1f\x8b\x08\x00" + b"\xff" * 30)])
def test_a_cut_answer_is_a_failed_request(web, clock, cut):
    """One kind of error for every caller: the reader of the pages tries again, and `read` prints a refusal."""
    web.do = cut
    with pytest.raises(OSError):
        CLI.ask_platform("top", "11512009", 20)


def test_a_compressed_answer(web, clock):
    web.do = lambda: Answer(gzip.compress(b"[]"))
    assert CLI.ask_platform("top", "11512009", 20) == "[]"


def test_a_page_is_tried_three_times(web, clock):
    tries = iter([OSError("a"), OSError("b"), Answer("<html>頁</html>".encode())])

    def do():
        found = next(tries)
        if isinstance(found, Exception):
            raise found
        return found
    web.do = do
    assert CLI.read_page("https://x", CLI.Clock()) == "<html>頁</html>" and [t for _, t in web.asked] == [40, 40, 40]


def test_a_page_that_breaks_off_is_tried_again(web, clock):
    tries = iter([Answer(b"<html>", length=9), Answer("<html>頁</html>".encode())])
    web.do = lambda: next(tries)
    assert CLI.read_page("https://x", CLI.Clock()) == "<html>頁</html>"


@pytest.mark.parametrize("command", ["daily", "read"])
def test_a_page_that_always_breaks_off_is_a_failed_reading(day, web, clock, command):  # noqa: F811
    web.do = lambda: Answer(b"<html>", length=9)
    assert day(command=command, fetch=lambda url: CLI.read_page(url, CLI.Clock())) == 1 and len(web.asked) == 3
    assert day.kept() == [] and "broke off" in (day.runs()[-1]["reason"] if command == "daily" else day.said.err)


def test_a_page_that_starts_at_419_seconds_ends_at_420(web, clock):
    run = CLI.Clock()
    clock["s"] += 419

    def stall():
        clock["s"] += web.asked[-1][1]
        raise TimeoutError("timed out")
    web.do = stall
    with pytest.raises(TimeoutError, match="7 minutes"):
        CLI.read_page("https://x", run)
    assert len(web.asked) == 1 and web.asked[0][1] == 1 and clock["s"] - 1000 <= 421


def test_a_page_that_comes_byte_by_byte_ends_at_420(web, clock):
    run = CLI.Clock()
    clock["s"] += 400
    web.do = lambda: Answer(b"x" * 5000, clock, slow=3)
    with pytest.raises(TimeoutError, match="7 minutes"):
        CLI.read_page("https://x", run)
    assert clock["s"] - 1000 <= 424


@pytest.fixture
def server(monkeypatch):
    """A real server on this computer: the objects of http.client, and no stub."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            httpd.seen.append(sorted(self.headers.items()))     # before the answer: the reader does not wait for this thread
            body = httpd.page
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True

        def do_POST(self):
            found = urllib.parse.parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())["case_id"][0]
            body = json.dumps([{"CASE_ID": found, "text": "字" * 60000}], ensure_ascii=False).encode()
            self.send_response(200)
            if found == "11500002":
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                for i in range(0, len(body), 5000):
                    part = body[i:i + 5000]
                    self.wfile.write(b"%x\r\n%s\r\n" % (len(part), part))
                self.wfile.write(b"0\r\n\r\n")
                return
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body[:1000] if found == "11500003" else body)
            self.close_connection = True

        def log_message(self, *_args):
            pass
    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=httpd.serve_forever, daemon=True).start()
    httpd.url, httpd.seen = f"http://127.0.0.1:{httpd.server_port}/top", []
    monkeypatch.setitem(CLI.QUESTION_URLS, "top", httpd.url)
    yield httpd
    httpd.shutdown()
    httpd.server_close()


def test_a_real_answer_of_a_server(server):
    for case_id in ("11500001", "11500002"):                # with a length, and in chunks
        row, more = P.answer_of(CLI.ask_platform("top", case_id, 20), "top", case_id)
        assert row["CASE_ID"] == case_id and len(row["text"]) == 60000 and more == []


def test_the_lane_and_the_cycle_read_the_same_page(server):
    """Two readers, one city: the same request, and the same text to the last character."""
    from scripts.find_new_cases import fetch_page
    page = "\ufeff<html>\r\n<td>擬訂臺北市&nbsp;某案</td>\n".encode() + b"\xe6\x93 cut \xff" + "字".encode() * 90000
    for server.page in (page, gzip.compress(page), b""):
        assert CLI.read_page(server.url, CLI.Clock()) == fetch_page(server.url)
    assert len(server.seen) == 6 and all(h == server.seen[0] for h in server.seen)


def test_a_server_that_breaks_off_gives_no_answer(server):
    with pytest.raises(OSError, match="broke off"):
        CLI.ask_platform("top", "11500003", 20)


def test_the_cycle_keeps_its_own_page_reader():
    """find_new_cases runs in the gazette night and must be proven as it is, so the lane does not share its reader."""
    source = (CLI.ROOT / "scripts" / "pending_applications.py").read_text(encoding="utf-8")
    assert "scripts.find_new_cases" not in source
