"""What the city's case platform (審議平台) answered about the open cases, and which question is due today. No I/O.

openspec change applications-publication, part A (optimization board, step 14b). The district pages have no application
date and are often behind the platform, so `scripts/pending_applications.py daily` also asks the platform about the newest
open case of each unit and, since platform-answers-of-projects (step 26), of each project. This module decides what to ask; the script asks, and appends each answer to
`pending/platform_answers.jsonl`.

The platform knows one case for each number. So the number is the key of an answer, here and nowhere else: the district
pages print four numbers for two cases each. `same_case` decides whether an answer belongs to an application.

Everything that is due comes from stored times and never from a comparison inside one run. A run can stop between two
questions, and the next one must still see what is open.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime
from typing import NamedTuple

from urtpe import applications, identity, links

#: The first gives the case row with its dates and its present step. The others give the dates of the process, the plan
#: and the rewards. The words are those of the file that was recorded on 2026-12-25 and became the first store.
QUESTIONS = ("top", "second", "third", "fourth")
#: Each case is asked once in this many days (the user's decision, O-D15). About 576 cases are 83 a day.
ROUND_DAYS = 7
#: So many cases a night, at most, that the link cache holds and the lane never asked about. Such a case needs four questions,
#: and one night has room for about 200: 99 cases on the first night would leave none for the others (design D2).
FIRST_ROUND = 20
MAX_FAILURES = 5


class NotAnAnswer(ValueError):
    """The body says nothing about the case: a block page, or another number."""


class Answer(NamedTuple):
    row: dict | list            # the row of the city as it gave it; [] when it knows nothing
    at: str


# ── one answer ───────────────────────────────────────────────────────────────

def _number(value) -> str:
    return str(value or "").zfill(8)


def _is_row(what: str, case_id: str, row) -> bool:
    """[] is an answer. Only the first question names its case, so only there another number can be seen."""
    return row == [] or isinstance(row, dict) and (what != "top" or _number(row.get("CASE_ID")) == case_id)


def answer_of(body: str, what: str, case_id: str) -> tuple[dict | list, list]:
    """(the first row, further rows) of an answer, or NotAnAnswer."""
    try:
        found = json.loads(body)
    except ValueError:
        raise NotAnAnswer(f"not an answer of the case platform: {body.strip()[:60]!r}") from None
    rows = found if isinstance(found, list) else [found]
    row = rows[0] if rows else []
    if not _is_row(what, case_id, row) or rows and row == []:
        raise NotAnAnswer(f"not an answer about {case_id}: {body.strip()[:80]!r}")
    return row, rows[1:]


def record(case_id: str, what: str, row, at: str, more=()) -> dict:
    """One line of the store. A further row stands in it once, and only when it differs from the first one: on 2026-12-27
    the city sent one row 589 times. The text of the rows is compared, because for Python 1, 1.0 and True are equal."""
    distinct = {}
    for r in (row, *more):
        distinct.setdefault(json.dumps(r, sort_keys=True), r)
    _, *others = distinct.values()
    return {"id": case_id, "what": what, "at": at, "row": row, **({"more": others} if others else {})}


def _usable(line: str) -> dict | None:
    try:
        r = json.loads(line)
        good = (re.fullmatch(r"\d{8}", r["id"]) and r["what"] in QUESTIONS and _time(r["at"]).tzinfo
                and _is_row(r["what"], r["id"], r["row"]))
    except (ValueError, KeyError, TypeError):
        return None
    return r if good else None


def _time(at: str) -> datetime:
    return datetime.fromisoformat(at)


# ── the store ────────────────────────────────────────────────────────────────

class Store:
    """The kept answers. `unreadable` counts the lines that say nothing; they hide no other line."""

    def __init__(self, lines=()):
        self._newest, self._changed = {}, {}
        found = []
        for line in lines:
            if line.strip():
                found.append(_usable(line))
        self.unreadable = found.count(None)
        for r in sorted(filter(None, found), key=lambda r: _time(r["at"])):       # stable: the later line of one second counts
            self.add(r)

    def add(self, r: dict) -> None:
        """An answer that is newer than the kept ones of its question."""
        key = r["id"], r["what"]
        before = self._newest.get(key)
        if r["what"] == "top" and (before is None or before.row != r["row"]):
            self._changed[r["id"]] = r["at"]
        self._newest[key] = Answer(r["row"], r["at"])

    def newest(self, case_id: str, what: str) -> Answer | None:
        return self._newest.get((case_id, what))

    def changed_at(self, case_id: str) -> str:
        """When the first answer became what it is now, or "" without an answer."""
        return self._changed.get(case_id, "")

    def follow_ups(self, case_id: str) -> tuple[str, ...]:
        """The other questions that are open: never read, or read before the first answer changed."""
        top = self.newest(case_id, "top")
        if top is None or top.row == []:
            return ()
        changed = _time(self.changed_at(case_id))
        return tuple(w for w in QUESTIONS[1:] if (a := self.newest(case_id, w)) is None or _time(a.at) < changed)


# ── the cases ────────────────────────────────────────────────────────────────

def case_order(case_id: str) -> int:
    """The order of case numbers, 0 for a number of another form (20120612). An order only, never a date."""
    return int(case_id) if re.fullmatch(r"(08|09|1\d)\d{6}", case_id or "") else 0


def _on_a_gazette_row(project) -> set[str]:
    return {c for n in project["nodes"] for c in (n.get("links") or {}).get("taipei") or []}


#: The words of an end. The steps before a decision are not listed, because the platform has some that the list of the city
#: does not have (業已函請實施者第二次補正). 申請報府核定中 is a step. The second line holds the short words of the link cache.
_ENDED = re.compile("撤回|駁回|失效|撤銷|廢止|執行階段|業經本府核"
                    "|^已核|完工|備查|施工")


def is_open(word: str) -> bool:
    """Does this word of the platform name a step before a decision? 無 and 其他 say nothing."""
    return word not in ("", "無", "其他") and not _ENDED.search(word)


def leads(dataset, projects, open_there=frozenset()) -> dict[str, dict]:
    """{application_id: its entry} of the newest open case of each row of the list. These are the cases that are asked
    about, and the page shows their data. `open_there` = the ids that only the platform calls open (`application_records`).

    One for each pending unit, each open case that waits for a person, and for a project the newest one that no gazette
    row holds."""
    newest = [max(g, key=_order) for g in _open_cases(dataset, projects, open_there)]
    return {a["application_id"]: a for a in newest}


def with_their_zones(dataset, projects, open_there=frozenset()) -> set[str]:
    """The ids of `leads` and of the other zones of the same plan. The city gives a case to each zone, and the page shows them
    as one (one-form-for-every-row D8). This asks nothing: `wanted` still names the newest case only.

    The zones of a plan have the same stage, kind of plan and name without the zone. Of two cases of one zone the newer one counts."""
    found = set()
    for group in _open_cases(dataset, projects, open_there):
        first, *others = sorted(group, key=_order, reverse=True)
        found.add(first["application_id"])
        zones = {links.area_of_case(first["case_name"])}
        for a in others if "" not in zones else ():
            if (zone := links.area_of_case(a["case_name"])) and zone not in zones and _plan(a) == _plan(first):
                zones.add(zone)
                found.add(a["application_id"])
    return found


def _order(a) -> int:
    return case_order(a["case_id"])


def _plan(a) -> tuple[str, str, str]:
    name = a["case_name"]
    return links.derive_stage_from_case_name(name), links.derive_track_from_case_name(name), identity.normal_name(links.name_without_area(name))


def _open_cases(dataset, projects, open_there) -> list[list[dict]]:
    """The open applications of each row of the list; no row without one."""
    apps = {a["application_id"]: a for a in dataset["applications"] if a["under_review"] or a["application_id"] in open_there}
    groups = [[apps[i] for i in u["members"] if i in apps] for u in dataset["pending_units"]]
    groups += [[a] for a in apps.values() if a["placement"]["action"] == "person"]
    of_project = defaultdict(list)
    for a in apps.values():
        if a["placement"]["action"] == "unit":
            of_project[a["placement"]["project_id"]].append(a)
    for p in projects:
        if mine := of_project.get(p["project_id"]):
            approved = _on_a_gazette_row(p)
            groups.append([a for a in mine if a["case_id"] not in approved])
    return [g for g in groups if g]


def wanted(dataset, projects, open_there=frozenset(), second=None) -> dict[str, set[str]]:
    """The numbers to ask about, the newest first, each with the ids of its applications. `second` gives a further number
    for some applications: the list of the city prints it under a number that is another case at the platform."""
    found = defaultdict(set)
    for i, a in leads(dataset, projects, open_there).items():
        found[a["case_id"]].add(i)
        if second and i in second:
            found[second[i]].add(i)
    return {c: found[c] for c in sorted(found, key=lambda c: (-case_order(c), c))}


def last_changes(batches) -> dict[str, str]:
    """application_id -> when a reading last showed a change of it, from the lines of `pending/changes.jsonl`."""
    out = {}
    for b in batches:
        at = b.get("to_observed_at")
        for c in (b.get("changes") or ()) if at else ():
            if isinstance(c, dict) and c.get("application_id"):
                out[c["application_id"]] = max(out.get(c["application_id"], at), at, key=_time)
    return out


def due(wanted: dict[str, set[str]], store: Store, changed: dict[str, str], held: dict[str, bool] | None = None) -> list[str]:
    """The cases of today in their order: never answered or with an open question; the first round; changed on the district
    pages since the last answer; then one seventh of all, the oldest answers first.

    The first round takes the cases that only the link cache holds, FIRST_ROUND of them a night. `held` names them, each with
    True when the cache has its plan and its rewards too. The ones without come first; the others wait for a later night.
    No answer expires at an age: all answers of the first store have one date, and they would come due on one day."""
    top, held = {c: store.newest(c, "top") for c in wanted}, held or {}

    def moved(c):
        return any(_time(changed[i]) > _time(top[c].at) for i in wanted[c] if i in changed)
    waiting = sorted((c for c in wanted if top[c] is None and c in held), key=held.get)
    first = [c for c in wanted if c not in waiting and (top[c] is None or store.follow_ups(c))]
    asked = [c for c in wanted if c not in waiting and c not in first]
    then = [c for c in asked if moved(c)]
    rest = sorted((c for c in asked if c not in then), key=lambda c: _time(top[c].at))
    return first + waiting[:FIRST_ROUND] + then + rest[:-(-len(wanted) // ROUND_DAYS)]


# ── whose answer it is ───────────────────────────────────────────────────────

def same_case(printed: str, answered: str) -> bool:
    """Is the case that the platform names the one that the district page prints under this number?

    Yes when the names are equal, or when the section and the first parcel of the printed name stand in the answered one,
    also as a 原 parcel. `applications.same_land` asks for the present land core and refused two right answers of 474
    (57 for 原60, 413 for 原404; design D2)."""
    if identity.normal_name(printed) == identity.normal_name(answered):
        return bool(identity.normal_name(printed))
    core = links.extract_landcore_from_case_name(applications.land_name(printed))
    parsed = links._parse_landcore_at_last_segment(core) if core else None
    return bool(parsed) and links._names_a_full_own_parcel(links.Unit(core, own_parcels=(parsed[2],)), applications.land_name(answered))
