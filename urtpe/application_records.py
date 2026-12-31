"""The published record of each application, and the two files that the viewer loads. No I/O.

openspec change applications-publication, part B (optimization board, step 14b). `records()` is the one place that makes
a record, so two files cannot disagree about a group, a stage or a mark. The viewer (`viewer/applications.js`) says what
each field means on the page.

The list of the district pages and the case platform are two observations. Each has its own time, and neither is ever
shown as the other. The platform is read by two jobs: a refresh writes the link cache, and the lane keeps its own answers.
Of these two the newer reading counts, part by part (platform-answers-of-projects, board step 26). A record does not say which circle of the graph draws it: the page finds that by itself.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime
from typing import NamedTuple

from urtpe import answers, applications, identity, links, pending, platform_answers

SCHEMA_VERSION = 1

#: The kind of plan in the case name selects the application date (the user's rule, O-D12): (its label, the field of the
#: platform's first answer, the approval dates of that kind). It is never the date of another kind: the earliest of the
#: three was another one in 530 of 1,560 held cases.
KINDS = {"事業計畫": ("申請計畫日期", "plan_app_date", ("核定日期",)),
         "事業計畫、權利變換": ("申請計畫日期", "plan_app_date", ("核定日期", "權變核定日期")),
         "權利變換": ("申請權變日期", "plan_app_date2", ("權變核定日期",)),
         "事業概要": ("申請概要日期", "outline_app_date", ("概要核准日期",))}
_APPLIED = {label: field for label, field, _ in KINDS.values()}
#: A case number whose order says which one is earlier; 20120612 is none. `caseOrder` in the viewer has the same form.
_NUMBER = re.compile(r"(08|09|1\d)\d{6}")
#: A gazette row this many days from an approval date of the platform can be the same case under another number.
NEAR_DAYS = 10

WHY_OTHER = "需要人工判斷"
_WHY = (("is printed with two case names", "這個編號在同一行政區印出兩個案名"), ("is printed for two cases", "這個編號印在兩件不同的案件上"),
        ("the case name has no land core", "案名沒有地號，無法依地號歸戶"), ("only the number before the hyphen fits", "只有母號相符，子號不同"),
        ("a project holds this case, and its name does not fit", "有單元收錄這個編號，但案名的地號與該單元不符"),
        ("the identity ledger holds this number for other land", "身分帳本中的這個編號是另一塊土地"),
        ("the identity ledger holds its unit on two or more projects", "身分帳本中的這個永久編號目前分屬兩個以上的單元"))


def why(reason: str) -> str:
    """The reason of a placement in the words of the page. A new reason of the code never shows its English."""
    if m := re.fullmatch(r"it fits (\d+) projects", reason):
        return f"地號同時符合 {m[1]} 個單元"
    return next((said for part, said in _WHY if part in reason), WHY_OTHER)


# ── small readings ───────────────────────────────────────────────────────────

def _group(entry) -> str:
    status = entry["status"]
    if entry["under_review"]:
        return "review"
    for word, group in (("撤銷", "revoked"), ("撤回", "withdrawn"), ("駁回", "rejected"), ("失效", "expired")):
        if word in status:
            return group
    return "execution" if status.startswith("執行階段") else "approved" if "核定" in status or "核准" in status else "none"


def _plain(text: str) -> str:
    return re.sub(r"\s", "", text).replace("事事業", "事業")          # the platform prints 事事業計畫 for some cases


def _header(text: str, at: str = "") -> dict:
    """The present step of a case, as the platform states it."""
    return {"state": "phrase", "text": text, **({"at": at} if at else {})} if text else {"state": "none", **({"at": at} if at else {})}


def _differs(header: dict, status: str, group: str) -> bool:
    text = header.get("text", "")
    return header["state"] == "phrase" and text not in ("無", "其他") and group != "none" and _plain(text) != _plain(status)


def _later(at: str, than: str) -> bool:
    """A reading without a time is older than each one with a time. Two times are not compared as text: the offset can differ."""
    return not than or datetime.fromisoformat(at) > datetime.fromisoformat(than)


def _day(value) -> str:
    return str(value or "").split("T")[0].replace("/", "-")


def _stated(row) -> dict | None:
    """The fields that say something. None = nobody asked; {} = the city holds nothing."""
    return None if row is None else {k: v for k, v in (row or {}).items() if k.lower() != "case_id" and str(v or "").strip() not in ("", "0", "0.0")}


def _detail(dates, plan, rewards, times: dict[str, str]) -> dict:
    """What the platform holds of an open case. `at` is the oldest time of its parts, and `read` gives each one
    when they differ: a run can stop between two questions."""
    times = {k: t for k, t in times.items() if t}
    return {**({"at": min(times.values())} if times else {}), "dates": dates, "plan": _stated(plan), "rewards": _stated(rewards),
            **({"read": times} if len({t[:16] for t in times.values()}) > 1 else {})}


# ── the two sources of the platform's data ───────────────────────────────────

class _Cache:
    """What the link cache holds of a case: {project_id: result.json, with the times of `last_answered.json`}."""

    def __init__(self, held):
        self._held = held

    def _of(self, pid, field, cid):
        return (self._held.get(pid, {}).get(field) or {}).get(cid)

    def time(self, pid, source) -> str:
        return (self._held.get(pid, {}).get("last_answered") or {}).get(source, "")

    def dates(self, pid, cid) -> dict[str, str] | None:
        found = self._of(pid, "case_milestones", cid)
        return None if found is None else {k: _day(v) for k, v in found.items() if v}

    def header(self, pid, cid) -> dict:
        found, word = self._of(pid, "case_headers", cid), self._of(pid, "case_schedules", cid)
        text = (found.get("NAME") if isinstance(found, dict) else found) or ""
        return {"state": "word_only", "text": word} if word and not text else _header(text, self.time(pid, "headers") if text else "")

    def holds(self, pid, cid) -> bool:
        return self._of(pid, "case_headers", cid) is not None and self._of(pid, "case_milestones", cid) is not None

    def plan(self, pid, cid) -> tuple[dict | None, str]:
        """(the plan, its time). A refresh passes over the plan of a case that is not approved, or that is finished, and
        still notes the time `permits` for the project. Then nobody knows when the plan was read."""
        plan = self._of(pid, "implementation", cid)
        again = plan and answers.permit_can_change(self._of(pid, "case_schedules", cid) or "", self._of(pid, "case_milestones", cid), plan)
        return plan, self.time(pid, "permits") if again else ""

    def rewards(self, pid, cid) -> dict | None:
        """No refresh reads them a second time, so their time is never known."""
        return self._of(pid, "rewards", cid)


class _Place(NamedTuple):
    """Where an application stands, and where the link cache can hold it."""
    case_id: str            # the number that its project holds; not the printed one when the city corrected it
    project_id: str         # "" without a project
    inside: bool            # does this project hold the case?
    sources: list[str]      # the projects whose link cache can hold the case, its own one first
    holders: tuple[str, ...]


def _means(a, top) -> bool:
    """Does this first answer name the application?"""
    return bool(top and top.row) and platform_answers.same_case(a["case_name"], top.row.get("CASE_NAME") or "")


def _asked(a, place: _Place, store: platform_answers.Store) -> dict:
    """The newest answers {question: answer} of this case, or {} when the platform means another case by its number.

    The printed number goes first, because the city empties an old one. But the list can print the number of another case: it
    has 敦化449-12 under 11509011, and the platform and the project have it under 11510011."""
    for cid in (a["case_id"], place.case_id):
        if _means(a, store.newest(cid, "top")):
            return {w: found for w in platform_answers.QUESTIONS if (found := store.newest(cid, w))}
    return {}


def _step(place: _Place, cache: _Cache, asked: dict) -> tuple[dict, bool]:
    """(the present step of the case, is it the answer of the lane?)."""
    held = cache.header(place.sources[0], place.case_id) if place.sources else {"state": "not_held"}
    top = asked.get("top")
    if top is None or not _later(top.at, held.get("at", "")):
        return held, False
    return _header(top.row.get("NAME") or "", top.at), True


def _dates(place: _Place, cache: _Cache, asked: dict) -> tuple[dict[str, str], str]:
    """(the dates of the case, their time). The second answer has all of them. The first one has only the application dates,
    and it can stand alone: a run can stop between two questions."""
    found = {h: d for h in place.sources if (d := cache.dates(h, place.case_id)) is not None}
    source = next((h for h, d in found.items() if d), next(iter(found), ""))
    dates, at = found.get(source, {}), cache.time(source, "dates")
    top, second = asked.get("top"), asked.get("second")
    if top is None or not _later(top.at, at):
        return dates, at
    if second and _later(second.at, at):
        dates, at = {label: day for field, label in links.STAGE_FIELD_MAP if (day := _day((second.row or {}).get(field)))}, second.at
    return {**dates, **{label: day for label, field in _APPLIED.items() if (day := _day(top.row.get(field)))}}, at or top.at


def _figures(place: _Place, cache: _Cache, asked: dict, dates: dict, at: str) -> dict:
    """The `detail` of an open case."""
    source, cid = place.sources[0] if place.sources else "", place.case_id
    (plan, plan_at), rewards, rewards_at = cache.plan(source, cid), cache.rewards(source, cid), ""
    if (third := asked.get("third")) and (plan is None or _later(third.at, plan_at)):
        plan, plan_at = third.row, third.at
    if fourth := asked.get("fourth"):
        rewards, rewards_at = fourth.row, fourth.at
    return _detail(dates, plan, rewards, {"dates": at, "plan": plan_at, "rewards": rewards_at})


def _label(rec) -> str:
    return KINDS.get(rec["track"], ("",))[0]


# ── the records ──────────────────────────────────────────────────────────────

def _key(rec) -> tuple[str, str]:
    """As the page compares two applications: by the number that is shown and the 行政區 (O-D14)."""
    return rec["case_id"], rec["district"]


def _drawn(project, cid: str) -> bool:
    """Does the graph of the payload draw this case, on a gazette row or beside them? As `drawnBy` in the viewer."""
    return any(cid in ((n.get("links") or {}).get("taipei") or ()) for n in project["nodes"]) or any(
        o["case_id"] == cid and o.get("case_name") and o.get("stage") and o.get("track")
        for o in (project.get("links") or {}).get("orphan_nodes") or ())


def _old_numbers(entries, holders) -> dict[str, str]:
    """{application_id: the number that its project holds} when the city corrected a number: the project has the same name
    under a number that this district does not print any more. Not when two applications could take it."""
    printed = {(a["case_id"], a["district"]) for a in entries}
    found = {}
    for a in entries:
        place = a["placement"]
        if place["action"] == "unit" and place["project_id"] and place["project_id"] not in holders[a["application_id"]]:
            gone = [k for k in place["known_as"] if (k, a["district"]) not in printed]
            if gone:
                found[a["application_id"]] = (gone[0], a["district"])
    taken = Counter(found.values())
    return {i: key[0] for i, key in found.items() if taken[key] == 1}


def _maybe(a, project, entries, printed: set[str]) -> str:
    """A number of two cases: one case of the project that the list does not print, on the same land, may be this one."""
    names = (project.get("links") or {}).get("candidate_names") or {}
    core = links.extract_landcore_from_case_name(a["case_name"])
    known = {k for x in entries for k in x["placement"]["known_as"]}
    near = [o["case_id"] for o in (project.get("links") or {}).get("orphan_nodes") or ()
            if o["case_id"] not in printed | known and core and links.extract_landcore_from_case_name(names.get(o["case_id"], "")) == core]
    return near[0] if len(near) == 1 else ""


def _joined(a, project, entries) -> dict:
    """How a person joined a case that declares another parcel count (joined-application-notice, O15). The strength is the word of the
    identity ledger. The rest is compared here, and the page only says it. It holds no name.

    The applicant is compared with every approval: the one of `09308111` had the first approval of 康寧430-48 and not the latest.
    The last digit of a number says nothing about the order: 09608222 is the outline of 2007 and 09608220 the plan of 2008."""
    seen = {pending.compare_applicants(a["applicant"], n.get("implementer") or "") for n in project["nodes"]}
    own = [e["case_id"] for e in entries if e["placement"]["project_id"] == project["project_id"] and "joined" not in e["placement"]]
    first = min(filter(_NUMBER.fullmatch, [*own, *((project.get("links") or {}).get("candidate_names") or {})]), default="")
    declared = links._name_counts(a["case_name"])
    return {"strength": a["placement"]["joined"], "applicant": next(v for v in ("same", "different", "unknown") if v in seen),
            **({"declared": declared[0]} if declared else {}), "counts": list(identity.unit_of(project).own_counts),
            **({"later": True} if first and a["case_id"][:7] > first[:7] else {})}


def _rows(entry) -> list[applications.DistrictRow]:
    return [applications.DistrictRow(**r) for r in entry.get("printed", ())] or [applications.DistrictRow(
        district=entry["district"], case_id=entry["case_id"], case_name=entry["case_name"], place=entry["place"],
        implementer=entry["applicant"], status=entry["status"])]


def _places(entries, projects) -> dict[str, _Place]:
    known, by_id = pending.Places(projects), {p["project_id"]: p for p in projects}
    holders = {app.application_id: tuple(known.holders(app)) for app in applications.applications([r for a in entries for r in _rows(a)])}
    old, out = _old_numbers(entries, holders), {}
    for a in entries:
        i, place = a["application_id"], a["placement"]
        cid, pid = old.get(i) or a["case_id"], place["project_id"] if place["action"] == "unit" else ""
        if place["action"] == "person":
            drawing = [h for h in holders[i] if _drawn(by_id[h], cid)]
            pid = drawing[0] if len(drawing) == 1 else ""   # it stands where the graph has it already, with its mark
        inside = pid in by_id and (pid in holders[i] or i in old)
        out[i] = _Place(cid, pid if pid in by_id else "", inside, ([pid] if inside else []) + [h for h in holders[i] if h != pid], holders[i])
    return out


def _open_there(entries, places, cache: _Cache, store) -> set[str]:
    """The applications that only the platform calls open. The list decides when it calls a case approved or in execution."""
    return {a["application_id"] for a in entries if not a["under_review"] and _group(a) not in ("approved", "execution")
            and platform_answers.is_open(_step(where := places[a["application_id"]], cache, _asked(a, where, store))[0].get("text", ""))}


def to_ask(dataset, projects, held, store: platform_answers.Store) -> tuple[dict[str, set[str]], dict[str, bool]]:
    """(the numbers to ask about, those of them that the link cache holds). A held one says if the cache has its plan and its
    rewards too. The page shows the data of the same cases, because `records` finds them with the same rule.

    The number that the project holds is asked too when the platform was asked about the printed one and means another case."""
    entries, cache = dataset["applications"], _Cache(held)
    places = _places(entries, projects)
    second = {i: where.case_id for a in entries if (where := places[i := a["application_id"]]).case_id != a["case_id"]
              and (top := store.newest(a["case_id"], "top")) and not _means(a, top)}
    wanted, in_cache = platform_answers.wanted(dataset, projects, _open_there(entries, places, cache, store), second), {}
    for number, ids in wanted.items():
        found = [(p.project_id, p.case_id) for p in map(places.get, ids) if p.inside and cache.holds(p.project_id, p.case_id)]
        if len(found) == len(ids):
            in_cache[number] = all(cache.plan(*key)[0] is not None and cache.rewards(*key) is not None for key in found)
    return wanted, in_cache


def records(dataset, projects, held, store: platform_answers.Store) -> list[dict]:
    """One record for each application of the dataset, in the order of the printed number and the 行政區."""
    entries = sorted(dataset["applications"], key=lambda a: (a["case_id"], a["district"]))
    by_id, cache, places = {p["project_id"]: p for p in projects}, _Cache(held), _places(entries, projects)
    same_number = defaultdict(list)
    for a in entries:
        same_number[a["case_id"]].append(a)
    there = _open_there(entries, places, cache, store)
    leading, shown = platform_answers.leads(dataset, projects, there), platform_answers.with_their_zones(dataset, projects, there)
    return [_record(a, by_id, places[a["application_id"]], a["application_id"] in leading, a["application_id"] in shown, same_number, entries, cache, store)
            for a in entries]


def _record(a, by_id, where: _Place, lead: bool, shown: bool, same_number, entries, cache: _Cache, store) -> dict:
    """`lead` = the newest open case of its row, which the lane asks about; `shown` = that case and the other zones of its plan."""
    place, pid, inside, project, group = a["placement"], where.project_id, where.inside, by_id.get(where.project_id), _group(a)
    asked = _asked(a, where, store)
    rec = {"id": a["application_id"], "case_id": where.case_id, "case_name": a["case_name"], "district": a["district"], "place": a["place"],
           "applicant": a["applicant"], "applied": "", "status": a["status"], "group": group,
           "step": next((s for s in applications.UNDER_REVIEW if s in a["status"]), "") if group == "review" else "",
           "stage": links.derive_stage_from_case_name(a["case_name"]), "track": links.derive_track_from_case_name(a["case_name"])}
    rec["header"], of_the_lane = _step(where, cache, asked)
    # a case that is not the newest open one was asked at an earlier time: its old answer is not compared with the list of today
    if (lead or not of_the_lane) and _differs(rec["header"], a["status"], group):
        rec["header"]["differs"] = True
    dates, dates_at = _dates(where, cache, asked)
    rec["applied"] = dates.get(_label(rec), "")
    in_cache = inside and cache.holds(pid, where.case_id)
    if asked:
        said = asked["top"].row
        if identity.normal_name(theirs := said["CASE_NAME"]) != identity.normal_name(a["case_name"]):
            rec["platform_name"] = theirs
        # `app_name` stays out: it is the applicant of an outline, often a private person (one-form-for-every-row)
        for field, ours, theirs in (("platform_applicant", a["applicant"], said.get("EXE_NAME")), ("platform_place", a["place"], said.get("PLACE"))):
            if (theirs := str(theirs or "").strip()) and identity.normal_name(theirs) != identity.normal_name(ours or ""):
                rec[field] = theirs
    elif not in_cache and (top := store.newest(a["case_id"], "top")):
        rec["platform_note"] = "other_case" if top.row else "unknown"
        if not top.row:
            rec["header"] = _header("", top.at)
    if shown and (in_cache or asked):
        rec["detail"] = _figures(where, cache, asked, dates, dates_at)
        _add_approval(rec, project)
    if project is not None:
        rec["project_id"] = pid
        if not inside and place["known_as"]:
            rec["known_as"] = place["known_as"]
        if "joined" in place:
            rec["joined"] = _joined(a, project, entries)
    if where.case_id != a["case_id"]:
        rec["printed_as"] = a["case_id"]
    if others := [o["case_name"] for o in same_number[a["case_id"]] if o is not a]:
        rec["conflict"] = others
        if project is not None and not inside and (near := _maybe(a, project, entries, set(same_number))):
            rec["maybe"] = near
    if place["action"] == "person":
        rec.update(why=why(place["reason"]), fits=place["fits"])
        if not inside and where.holders:
            rec["held_by"] = list(where.holders)
    return rec


def _add_approval(rec: dict, project) -> None:
    """The platform can state an approval that the list and the gazette do not have yet, also under another number."""
    approved = {k: v for k in KINDS.get(rec["track"], ("", "", ()))[2] if (v := rec["detail"]["dates"].get(k))}
    if not approved:
        return
    rec["platform_approval"] = approved
    try:
        day = date.fromisoformat(max(approved.values()))
        near = [n for n in (project or {}).get("nodes", ()) if n.get("date") and abs((date.fromisoformat(n["date"]) - day).days) <= NEAR_DAYS]
    except ValueError:                                      # a date of the city that is no date
        return
    if near:
        rec["gazette_near"] = {"date": near[-1]["date"], "cases": (near[-1].get("links") or {}).get("taipei") or []}


# ── the uid of each project ──────────────────────────────────────────────────

#: How many projects the note about doubtful uids names; `identity_ledger.py status` names all.
NAMED = 3


def _waiting_uids(dataset) -> dict[str, dict[str, str]]:
    """{project: {a uid that stands on no project: the uid of the project, or the same one}} of the applications that the land
    rule places in it (uid-for-pending-units, O13)."""
    out = defaultdict(dict)
    for a in dataset["applications"]:
        place = a["placement"]
        if place["action"] == "unit" and (uid := place.get("waiting_uid")):
            out[place["project_id"]][uid] = a["project_uid"]
    return out


def merges_due(dataset) -> dict[str, tuple[str, list[str]]]:
    """{project: (its uid, the uids of units that are the same one)}. A gazette can give a project the land of a unit that has a
    uid already; the operator merges them, and until then a link with the other uid finds only what is still pending."""
    found = {pid: [(own, uid) for uid, own in sorted(uids.items()) if own != uid] for pid, uids in _waiting_uids(dataset).items()}
    return {pid: (two[0][0], [uid for _, uid in two]) for pid, two in sorted(found.items()) if two}


def uid_list(projects, state: identity.State, dataset=None) -> tuple[dict[str, str], dict[str, str], dict[str, list[str]]]:
    """({project_id: its uid}, {retired uid: the one that holds its unit now}, {project_id: the uids in doubt}).

    project-uid-on-the-page (O18). A project whose newest approval has no entry yet is in the list, because its `project_id`
    has just changed and its old link needs the uid. Two uids in one project, or one uid on two, is a finding for the
    operator: these projects have no uid in the list, and nothing here chooses. The order is the one of the names, because
    a gazette moves the rows of the payload and a day without a new uid must change no line of the file.

    With the dataset, a project without a uid takes the one of its applications: the gazette approved the unit, and the
    operator has not appended the approvals yet. The kept link of the unit must open on that day too."""
    report = identity.compare(projects, state)
    doubtful = {pid: list(uids) for pid, uids in report.conflicts.items()}
    for uid, pids in report.spread.items():
        for pid in pids:
            doubtful[pid] = sorted({*doubtful.get(pid, ()), uid})
    found = {**report.settled, **{pid: uid for pid, (uid, _) in report.partial.items()}}
    new = {pid: sorted(uids) for pid, uids in (_waiting_uids(dataset) if dataset else {}).items() if pid in report.without}
    times = Counter(uid for uids in new.values() for uid in uids)
    for pid, uids in new.items():
        if len(uids) == 1 and times[uids[0]] == 1:
            found[pid] = uids[0]
        else:
            doubtful[pid] = uids
    return ({pid: found[pid] for pid in sorted(found) if pid not in doubtful},
            {old: state.surviving(old) for old in sorted(state.merged)}, {pid: doubtful[pid] for pid in sorted(doubtful)})


def uid_note(doubtful: dict[str, list[str]], due: dict[str, tuple[str, list[str]]] | None = None) -> str:
    """One line for the record of the run, or "" when nothing is in doubt and no merge is due (`merges_due`)."""
    said = []
    if doubtful:
        named = "; ".join(f"{pid} ({', '.join(uids)})" for pid, uids in list(doubtful.items())[:NAMED])
        said.append(f"{len(doubtful)} project{'s have' if len(doubtful) > 1 else ' has'} no uid on the page, because the identity ledger gives two uids to one "
                    f"project or one uid to two: {named}" + ("; and others" if len(doubtful) > NAMED else ""))
    if due:
        named = "; ".join(f"{pid} ({', '.join(uids)} into {own})" for pid, (own, uids) in list(due.items())[:NAMED])
        said.append(f"{len(due)} project{'s wait' if len(due) > 1 else ' waits'} for a merge in the identity ledger: {named}"
                    + ("; and others" if len(due) > NAMED else ""))
    return ". ".join(said)


# ── the two files ────────────────────────────────────────────────────────────

def _held_by_payload(projects) -> list[tuple[str, str]]:
    return [_key(a) for p in projects for a in (p.get("links") or {}).get("applications") or ()]


def document(dataset, projects, recs, project_uids=None, retired_uids=None) -> dict:
    """The data file: every application that the payload does not hold, the units of those without a project, and the uid of
    each project (`uid_list`). A unit has the uid that the ledger holds for it, and never one that stands on a project of
    the list. Without a uid the file has no field for them."""
    held = set(_held_by_payload(projects))
    own = [r for r in recs if _key(r) not in held]
    alone = {r["id"]: r for r in own if "project_id" not in r}
    same = defaultdict(list)
    for pair in dataset["possible_same_unit"]:
        for side, other in (("earlier", "later"), ("later", "earlier")):
            same[pair[side]["members"][-1]].append({"id": pair[other]["members"][-1], "name": pair[other]["name"], "place": pair[other]["place"]})
    units, on = [], set((project_uids or {}).values())
    for u in dataset["pending_units"]:
        if members := [i for i in u["members"] if i in alone]:
            uid = u.get("project_uid", "")
            units.append({"name": u["name"], "district": alone[members[-1]]["district"], **({"uid": uid} if uid and uid not in on else {}), "members": members,
                          **({"applicant_changes": u["applicant_changes"]} if u["applicant_changes"] else {}),
                          **({"possible_same": same[members[-1]]} if members[-1] in same else {})})
    in_a_unit = {i for u in units for i in u["members"]}
    # A case that waits for a person is a row of its own. When it is the only one of its uid, a kept link must still open it.
    waits = {a["application_id"]: a["placement"]["waiting_uid"] for a in dataset["applications"]
             if a["application_id"] in alone and a["application_id"] not in in_a_unit and "waiting_uid" in a["placement"]}
    times = Counter([*waits.values(), *on, *(u["uid"] for u in units if "uid" in u)])
    units += [{"name": links.extract_landcore_from_case_name(identity.land_name(r["case_name"])) or r["case_name"], "district": r["district"],
               **({"uid": waits[i]} if times[waits.get(i)] == 1 else {}), "members": [i]} for i, r in alone.items() if i not in in_a_unit]
    return {"schema_version": SCHEMA_VERSION, "observed_at": dataset["observed_at"],
            "payload": {"commit": dataset["source"].get("payload_commit", "")}, "counts": dataset["counts"],
            "steps": list(applications.UNDER_REVIEW), **({"project_uids": project_uids} if project_uids else {}),
            **({"retired_uids": retired_uids} if retired_uids else {}), "units": units, "applications": own}


def problems(dataset, projects, recs, doc) -> list[str]:
    """Why these files must not be published: an application of the dataset is missing or stands twice, a uid stands twice, or
    an application is placed in no project. The last one was the fault of the trial of 2026-12-28: each application of a unit
    with a uid became a row of its own, and every other check was content (uid-for-pending-units, O13)."""
    out = []
    made = Counter(r["id"] for r in recs)
    for a in dataset["applications"]:
        if made[a["application_id"]] != 1:
            out.append(f"{a['case_id']} ({a['district']}) has {made[a['application_id']]} records")
    found = Counter(_key(r) for r in doc["applications"]) + Counter(_held_by_payload(projects))
    out += [f"{cid} ({district}) stands twice" for (cid, district), n in found.items() if n > 1]
    out += [f"{cid} ({district}) is missing" for cid, district in map(_key, recs) if (cid, district) not in found]
    in_units = Counter(i for u in doc["units"] for i in u["members"])
    alone = {r["id"] for r in doc["applications"] if "project_id" not in r}
    out += [f"{i} stands in {in_units[i]} units" for i in sorted(alone | set(in_units)) if in_units[i] != (i in alone)]
    uids = Counter([*(doc.get("project_uids") or {}).values(), *(u["uid"] for u in doc["units"] if "uid" in u)])
    out += [f"{uid} stands twice" for uid, n in uids.items() if n > 1]
    out += [f"{a['case_id']} ({a['district']}) is placed in a unit with no project" for a in dataset["applications"]
            if a["placement"]["action"] == "unit" and not a["placement"]["project_id"]]
    return out


_PREFIX = "window.APPLICATIONS = "


def data_file(doc) -> str:
    """One application on each line, and one uid, so that a day with few changes is a small commit."""
    def dense(value) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    head = {k: v for k, v in doc.items() if k not in ("project_uids", "retired_uids", "units", "applications")}
    uids = "".join(f',\n"{k}":{{\n' + ",\n".join(f"{dense(a)}:{dense(b)}" for a, b in doc[k].items()) + "\n}"
                   for k in ("project_uids", "retired_uids") if k in doc)
    return (_PREFIX + dense(head)[:-1] + uids + ',\n"units":[\n' + ",\n".join(map(dense, doc["units"])) + '\n],\n"applications":[\n'
            + ",\n".join(map(dense, doc["applications"])) + "\n]};\n")


def parse(text: str) -> dict:
    return json.loads(text.removeprefix(_PREFIX).rstrip().removesuffix(";"))


def stamp_file(data: str, *, observed_at: str, confirmed_at: str) -> str:
    """The file that the page loads first. It names the data file by its digest, so that a new time never stands over
    older data, and it changes after each good day: only the reader's clock can say that a job has stopped."""
    return "window.APPLICATIONS_STAMP = " + json.dumps(
        {"schema_version": SCHEMA_VERSION, "confirmed_at": confirmed_at, "observed_at": observed_at,
         "data_sha256": hashlib.sha256(data.encode("utf-8")).hexdigest()}) + ";\n"
