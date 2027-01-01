# -*- coding: utf-8 -*-
"""The rules of the nightly city refresh, without I/O (openspec nightly-city-refresh, board step 8).

Between two gazettes nobody asked the city about the held cases, so a new 使照 or a new status could wait for weeks. Six
nights a week `scripts/refresh_nightly.py` now asks about some projects and publishes what changed. This module says whom
to ask, what the answers may change in the payload, and what the words of a run mean.

Three programs read it: the job, the emission publisher (`--asked`) and the status page. So it uses the standard library
and `urtpe.answers` alone; `urtpe.links` would load the network adapters.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from math import ceil

from urtpe import answers

#: Each project is asked at least once in this many days (the user's decision on U-D14, 2026-12-24).
ROUND_DAYS = 28
#: `date.weekday()` of the night of the sweep: the job does not run then.
NIGHT_OF_THE_SWEEP = 2
#: How many projects come first in one night because a district page showed a change. The others come the next night.
MAX_CHANGED = 30
#: More projects than this that break the rule in one night are no accident of one project: nothing is published (D5).
MAX_HELD_BACK = 5
#: After this many nights without a complete answer a project stands behind all others and is named.
SILENT_NIGHTS = 3
#: After this many projects in a row without a complete answer the job asks no more: one stalled request takes 127 s.
FAILURES_IN_A_ROW = 3

#: What the job asks the city. No parcel search: that is the work of `scripts/find_new_cases.py`.
CITY_SOURCES = ("dates", "headers", "permits")

#: result of a run -> exit code (design D12)
EXIT = {"published": 0, "unchanged": 0, "not_published": 0, "foreign_change": 1, "unpushed_work": 1, "refused": 1, "rebuild_failed": 1,
        "publish_failed": 1, "lock_held": 5, "dirty_tree": 6, "city_unavailable": 7}
#: What the warning of the status page counts from.
GOOD = ("published", "unchanged")
#: The endings that keep the answers of the night. After the others the earlier data came back.
KEEPS_THE_ANSWERS = (*GOOD, "not_published", "publish_failed")


# --- whom to ask (D1, D2) -------------------------------------------------------------------------------

def _time(text) -> datetime | None:
    try:
        return datetime.fromisoformat(text).astimezone()
    except (TypeError, ValueError):
        return None


def last_asked(record: dict, result: dict) -> datetime | None:
    """When the city last answered every question that this project still has: the oldest of its sources, because one new
    answer does not make the others new. None: it never answered one of them. `record` is `answers.read()`, `result` is
    `result.json`."""
    times = [_time(record.get(s)) for s in CITY_SOURCES if s in answers.applies(result)]
    return None if None in times or not times else min(times)


def nights_left(asked: datetime | None, today: date) -> int:
    """The nights from today to the last one on which a question is still in time, at least this one."""
    if asked is None:
        return 1
    days = (asked.astimezone().date() + timedelta(ROUND_DAYS) - today).days + 1
    return max(1, sum((today + timedelta(i)).weekday() != NIGHT_OF_THE_SWEEP for i in range(days)))


def number_of_a_night(times, today: date) -> int:
    """How many projects this night must ask, so that no project becomes late.

    The k oldest must all be asked before the k-th is late. So a lost night raises the number of the next ones by itself, and
    681 projects that were all asked on one day do not wait for the last day."""
    ordered = sorted(times, key=lambda t: (t is not None, t.timestamp() if t else 0))
    return max((ceil(k / nights_left(t, today)) for k, t in enumerate(ordered, 1)), default=0)


def read_changes(text: str | None) -> tuple[list[dict], str]:
    """(the good lines of `pending/changes.jsonl`, what could not be read). A damaged line costs its own changes and no
    night: its projects are asked in their turn."""
    if text is None:
        return [], "missing"
    batches, bad = [], 0
    for line in filter(str.strip, text.splitlines()):
        try:
            d = json.loads(line)
            good = isinstance(d["changes"], list) and _time(d["to_observed_at"]) is not None
        except (ValueError, KeyError, TypeError):
            good = False
        if good:
            batches.append(d)
        else:
            bad += 1
    return batches, "" if not bad else "1 line not read" if bad == 1 else "%d lines not read" % bad


def _case_key(case_id, district) -> tuple[str, str] | None:
    """A case is its number AND its 行政區: the city prints four numbers for two cases each (O-D3)."""
    return (case_id.strip().zfill(8), district) if isinstance(case_id, str) and case_id.strip() and isinstance(district, str) and district else None


def _cases(project: dict) -> set[str]:
    links = project.get("links") or {}
    return set(links.get("taipei") or []) | set(links.get("case_milestones") or {})


def changed_projects(batches: list[dict], projects: list[dict], asked: dict) -> list[str]:
    """The projects that hold a case which a district page showed as changed after their last answer, the oldest change first."""
    since: dict[tuple, list] = {}
    for b in batches:
        for c in b["changes"]:
            key = _case_key(c.get("case_id"), c.get("district")) if isinstance(c, dict) else None
            if key:
                since.setdefault(key, []).append(_time(b["to_observed_at"]))
    found = []
    for n, p in enumerate(projects):
        last = asked.get(p["project_id"])
        districts = {d for d in (p.get("district"), *(x.get("district") for x in p.get("nodes") or [])) if d}
        times = [t for c in _cases(p) for d in districts for t in since.get(_case_key(c, d), ()) if last is None or t > last]
        if times:
            found.append((min(times), n, p["project_id"]))
    return [pid for _, _, pid in sorted(found)]


def _runs(records) -> list[dict]:
    """The records with a time, oldest first."""
    return sorted((r for r in records if isinstance(r, dict) and _time(r.get("started_at"))), key=lambda r: _time(r["started_at"]))


def silent_projects(records: list[dict], asked: dict) -> list[str]:
    """The projects without a complete answer on SILENT_NIGHTS nights since their last one. Two runs of one date are one night."""
    nights: dict[str, set] = {}
    for r in _runs(records):
        t = _time(r["started_at"])
        for pid in r["failed"] if isinstance(r.get("failed"), dict) else ():
            if pid in asked and (asked[pid] is None or t > asked[pid]):
                nights.setdefault(pid, set()).add(t.date())
    return [p for p, days in nights.items() if len(days) >= SILENT_NIGHTS]


@dataclass(frozen=True)
class Choice:
    project_id: str
    why: str                             # changed | due | silent
    asked: datetime | None


def choose(projects: list[dict], asked: dict, batches: list[dict], records: list[dict], today: date, limit: int | None = None) -> list[Choice]:
    """Whom to ask tonight, in order: what changed on a district page, then the longest unasked, then the ones that never
    answer. The last ones are still asked: a project that nobody asks could never come back."""
    ids = [p["project_id"] for p in projects]
    order = {pid: (asked.get(pid) is not None, asked[pid].timestamp() if asked.get(pid) else 0, n) for n, pid in enumerate(ids)}
    silent = set(silent_projects(records, {pid: asked.get(pid) for pid in ids}))
    first = [p for p in changed_projects(batches, projects, asked) if p not in silent][:MAX_CHANGED]
    others = sorted((p for p in ids if p not in silent and p not in set(first)), key=order.get)
    due = others[:number_of_a_night([asked.get(p) for p in others], today)]
    out = [Choice(p, why, asked.get(p)) for why, group in (("changed", first), ("due", due), ("silent", sorted(silent, key=order.get)))
           for p in group]
    return out if limit is None else out[:limit]


def stop_time(started: datetime, locked: datetime, deadline: str | None, minutes: float) -> datetime:
    """When the questions end: `minutes` after the job got its turn, or at the clock time `deadline` (HH:MM, the next one
    after the start) if that is earlier. The duration counts from the turn, so the time of waiting does not shorten it."""
    stop = locked + timedelta(minutes=minutes)
    if deadline is None:
        return stop
    if not re.fullmatch(r"\d{1,2}:\d{2}", deadline):
        raise ValueError("not a clock time (HH:MM): %r" % deadline)
    hour, minute = map(int, deadline.split(":"))
    clock = started.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return min(stop, clock if clock > started else clock + timedelta(days=1))


# --- what the answers may change (D4) -------------------------------------------------------------------

#: The fields of the payload that a question to the city changes, measured on the full refresh of 2026-12-25 (115 projects,
#: `290d2aa` to `bb1a789`) and on 8i and 8j. `rewards_by_case` came with step 29. `licences` came with step 8v: the permit of the project
#: names a licence, and the permit follows the dates of the city. `buildings` came with board step 40: the record of each building
#: reads the Base_Area of the city's cases. A field that stands nowhere here is refused, so a new one fails closed and
#: `tests/test_nightly_rules.py` asks a person to sort it. What the PDF gave is in no scope.
CITY_PROJECT = frozenset({"implementation", "implementation_by_area", "base_area", "rewards"})
CITY_LINKS = frozenset({"taipei", "case_milestones", "case_schedules", "milestones_taipei", "milestones_source", "orphan_nodes", "superseded_by", "stage", "stage_note",
                        "permit", "licences", "buildings", "view_verified_case_ids", "view_rejected", "candidate_names"})
#: In addition, when the national page was asked too.
PAGE_LINKS = frozenset({"milestones_national", "twur_name"})
ASKED_NODE = frozenset({"links", "implementation", "implementation_by_case", "rewards_by_case", "national_badges", "review_flags"})
SCOPES = ("city", "page")


def _differ(a: dict, b: dict) -> list[str]:
    return sorted(k for k in {*a, *b} if a.get(k) != b.get(k))


def _explain_project(new: dict, old: dict, scopes: set) -> list[str]:
    out = ["the field %r cannot change by a question" % k for k in _differ(new, old) if k not in CITY_PROJECT | {"links", "nodes"}]
    links, before = new.get("links") or {}, old.get("links") or {}
    out += ["the case %s is gone" % c for c in sorted(_cases(old) - _cases(new))]
    words, words_before = links.get("case_schedules") or {}, before.get("case_schedules") or {}
    out += ["the case %s newly reads 無" % c for c in sorted(words) if words[c] == "無" != words_before.get(c)]
    allowed = CITY_LINKS | (PAGE_LINKS if "page" in scopes else frozenset())
    out += ["links.%s cannot change by this question" % k for k in _differ(links, before) if k not in allowed]
    nodes, nodes_before = new.get("nodes") or [], old.get("nodes") or []
    if [n.get("recno") for n in nodes] != [n.get("recno") for n in nodes_before]:
        return out + ["its nodes changed in number or order"]
    return out + ["node %s: the field %r cannot change by a question" % (a.get("recno"), k)
                  for a, b in zip(nodes, nodes_before) for k in _differ(a, b) if k not in ASKED_NODE]


def explain(old: dict, new: dict, asked: dict) -> list[tuple[str, str]]:
    """The violations of the publication rule: (project id, or "" for the payload as a whole; what is wrong).

    `asked`: {project id: its scopes}. The job and the publisher both call this function, so what the job lets through is
    what the publisher accepts. It loses nothing: no case, no national link, no case that newly reads 無."""
    if [p["project_id"] for p in old["projects"]] != [p["project_id"] for p in new["projects"]]:
        return [("", "the project ids or their order changed")]
    out = [("", "the top-level field %r changed" % k) for k in _differ(new, old) if k != "projects"]
    for p, q in zip(new["projects"], old["projects"]):
        if p == q:
            continue
        pid, scopes = p["project_id"], set(asked.get(p["project_id"]) or ()) & set(SCOPES)
        out += [(pid, text) for text in (_explain_project(p, q, scopes) if scopes else ["it differs and was not asked"])]
    return out


def changed_ids(old: dict, new: dict) -> list[str]:
    before = {p["project_id"]: p for p in old["projects"]}
    return [p["project_id"] for p in new["projects"] if p != before.get(p["project_id"])]


def moved_cards(old: dict, new: dict) -> list[dict]:
    """The projects whose card takes its statistics from another case than before. The rule cannot judge a value, and the
    full refresh of 2026-12-25 moved seven of these, so the record names them for a person."""
    def source(p):
        return (p.get("implementation") or {}).get("case_id") or ""
    before = {p["project_id"]: source(p) for p in old["projects"]}
    return [{"project_id": p["project_id"], "from": before[p["project_id"]], "to": source(p)} for p in new["projects"]
            if before.get(p["project_id"]) and source(p) != before[p["project_id"]]]


# --- the list of asked projects (D7) --------------------------------------------------------------------

def read_note(text: str | None) -> dict[str, dict]:
    """{project id: {"scopes": [...], "at": ...}}. A missing or damaged list names nobody, and so allows no change."""
    try:
        data = json.loads(text or "")
    except ValueError:
        return {}
    return {p: e for p, e in data.items() if isinstance(e, dict) and isinstance(e.get("scopes"), list)} if isinstance(data, dict) else {}


def scopes(note: dict[str, dict]) -> dict[str, set]:
    return {p: {s for s in e["scopes"] if s in SCOPES} for p, e in note.items()}


# --- what the records say (D12) -------------------------------------------------------------------------

def held_back(records: list[dict]) -> dict[str, str]:
    """{project: why} for each project that waits for a person: it was held back, and no later run asked it and accepted its
    answer. A night that put the earlier data back neither adds nor settles one."""
    out: dict[str, str] = {}
    for r in _runs(records):
        if r.get("result") not in KEEPS_THE_ANSWERS:
            continue
        for pid in r["answered"] if isinstance(r.get("answered"), list) else ():
            out.pop(pid, None)
        for e in r["held_back"] if isinstance(r.get("held_back"), list) else ():
            if isinstance(e, dict) and e.get("project_id"):
                out[str(e["project_id"])] = str(e.get("reason", ""))
    return out
