"""Which renewal unit does a record belong to, for good? Pure decisions, no I/O.

openspec change identity-ledger (optimization board, O1). `project_id` is the slug of the latest
approval's land core and moves: 7 ids of the 2026-10-15 gazette are gone from the 2026-12-17 one.
`case_id` names an application, and 編號 is a position in one PDF. A `project_uid` is made once and
kept in an append-only ledger (`urtpe/identity_store.py`) that only a person writes.

An approval is named by the land core of its 案名 and its date. The correction ledger's key, the
whole 地號 cell, was measured first and rejected: the city printed ten cut cells in full between
2026-11-25 and 2026-12-09, and three families lost every key they had. The land core lost none.

Nothing here chooses between two uids. The merge can part one unit between two gazettes (萬隆519
and 萬隆623 on 2026-12-16), so a disagreement of the ledger and the projects is a finding.
"""
from __future__ import annotations

import datetime as dt
import re
import secrets
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field, replace

from urtpe import links
from urtpe.ledger import normalize_land
from urtpe.new_cases import DISTRICTS

UID = re.compile(r"u-[0-9a-f]{10}")
ACTIONS = ("assign", "merge", "split", "withdraw")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
#: The evidence of an entry when a person joined a case that declares another parcel count (joined-application-notice, O15):
#: how much of its land was confirmed. No build can compute it, and the page says it in words of its own.
JOIN_STRENGTHS = ("parcels_most", "parcels_part", "parcel_named")
#: The keys of a member in the file, by its kind.
MEMBER_FIELDS = {"approval": ("land_core", "iso_date"), "application": ("case_id", "district", "case_name")}
#: An application in the 23 entries of 2026-12-24. They stay as they are, and `from_json` adds the district.
OLD_APPLICATION = {"kind", "case_id", "case_name"}

#: ("approval", land core, YYYY-MM-DD) or ("application", eight-digit case id, district, normalized case name).
#: The first three are the key. The name of an application is evidence, and the city corrects it (application-key, O14).
Member = tuple


class IdentityError(ValueError):
    """An entry, a line or a set of entries that the ledger must not hold."""


def new_uid() -> str:
    """Random, not a counter: two drafts made at the same time must not name two units alike."""
    return "u-" + secrets.token_hex(5)


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def key(member: Member) -> Member:
    """What two members are compared by."""
    return member[:3]


def _district_in(case_name) -> str:
    """The district of a member that was written without one. A person cannot see a guess in an append-only file, so
    a name with no district (公館地區都市更新案) or with two is no member."""
    found = [d for d in DISTRICTS if d in str(case_name or "")]
    if len(found) != 1:
        raise IdentityError(f"an application without a district, and its case name states {len(found)}: {case_name!r}")
    return found[0]


@dataclass(frozen=True)
class Entry:
    """One decision. `project_uid` is the unit that holds the members afterwards; `from_uid` is the
    unit that a merge retires or a split takes from."""

    action: str
    project_uid: str = ""
    members: tuple[Member, ...] = ()
    new_unit: bool = False
    from_uid: str = ""
    evidence: str = ""
    why: str = ""
    by: str = ""
    gazette_date: str = ""
    supersedes: str = ""
    at: str = field(default_factory=_now)
    entry_id: str = field(default_factory=lambda: "e-" + secrets.token_hex(6))

    @property
    def makes_unit(self) -> bool:
        return self.new_unit or self.action == "split"

    def to_json(self) -> dict:
        out = {k: v for k, v in self.__dict__.items() if k != "members"}
        out["members"] = [{"kind": m[0], **dict(zip(MEMBER_FIELDS[m[0]], m[1:]))} for m in self.members]
        return out

    @classmethod
    def from_json(cls, data) -> "Entry":
        if not isinstance(data, dict):
            raise IdentityError("not an entry")
        data = dict(data)
        for name in ("entry_id", "at", "action"):
            if not data.get(name):
                raise IdentityError(f"no {name}")
        members = []
        for m in data.pop("members", ()):
            if isinstance(m, dict) and m.get("kind") == "application" and set(m) == OLD_APPLICATION:
                m = {**m, "district": _district_in(m["case_name"])}
            names = MEMBER_FIELDS.get(m.get("kind")) if isinstance(m, dict) else None
            if not names or set(m) != {"kind", *names}:
                raise IdentityError(f"not a member: {m!r}")
            members.append((m["kind"], *(m[n] for n in names)))
        try:
            return cls(members=tuple(members), **data)
        except TypeError as exc:
            raise IdentityError(str(exc)) from None


def with_author(entry: Entry, by: str) -> Entry:
    """The entry as the person who appends it signs it; an author already there stays."""
    return replace(entry, by=entry.by or by, at=_now())


# ── replay ───────────────────────────────────────────────────────────────────

@dataclass
class State:
    """What the standing entries say: each member's uid by its key and the evidence of the entry that gave it, the latest
    case name of each application, and the units that were merged away. The evidence is any text here, because a reader
    that refuses a word stops every run of the lane."""

    assigned: dict[Member, str] = field(default_factory=dict)
    evidence: dict[Member, str] = field(default_factory=dict)
    names: dict[Member, str] = field(default_factory=dict)
    merged: dict[str, str] = field(default_factory=dict)
    units: set[str] = field(default_factory=set)

    def surviving(self, uid: str) -> str:
        while uid in self.merged:
            uid = self.merged[uid]
        return uid

    def uid_of(self, member: Member) -> str | None:
        uid = self.assigned.get(key(member))
        return self.surviving(uid) if uid else None


def _problem(e: Entry) -> str:
    """Why an entry is wrong on its own, or ""."""
    if e.action not in ACTIONS:
        return f"unknown action {e.action!r}"
    for name in ("why", "by"):
        if not str(getattr(e, name) or "").strip():
            return f"no {name}"
    if e.action == "withdraw":
        return "" if e.supersedes else "a withdrawal names the entry it withdraws"
    for uid in (e.project_uid, *([e.from_uid] if e.action != "assign" else [])):
        if not UID.fullmatch(str(uid)):
            return f"{uid!r} is not a uid"
    if e.action != "merge" and not e.members:
        return "it names no member"
    for m in e.members:
        if m[0] not in MEMBER_FIELDS or len(m) != 1 + len(MEMBER_FIELDS[m[0]]) or not m[1]:
            return f"not a member: {m!r}"
        if m[0] == "approval" and not _DAY.fullmatch(str(m[2])):
            return f"not a date as YYYY-MM-DD: {m[2]!r}"
        if m[0] == "application" and not (re.fullmatch(r"\d{8}", str(m[1])) and m[2] in DISTRICTS and m[3]
                                          and m == application(*m[1:])):
            return f"not an eight-digit case id, a district and a case name without spaces: {m[1:]!r}"
        if m[0] == "application" and is_meeting_label(m[3]):
            return f"{m[3]} is a meeting and not a case"
    return ""


def _standing(entries: list[Entry]) -> list[Entry]:
    """The entries that count, each superseding one in the place of the one it corrects.

    In place, because a corrected first assignment must still come before the entries that join
    its unit."""
    slots: list[Entry | None] = []
    place: dict[str, int] = {}
    replaced: set[str] = set()
    made: set[str] = set()
    for e in entries:
        why = _problem(e)
        if not why and e.entry_id in place:
            why = "its id is used twice"
        target = None
        if not why and e.supersedes:
            if e.supersedes not in place:
                why = f"no entry {e.supersedes} to supersede"
            elif e.supersedes in replaced:
                why = f"{e.supersedes} is already superseded"
            else:
                target = slots[place[e.supersedes]]
                if target is None:
                    why = f"{e.supersedes} is a withdrawal; append the entry again instead"
        if not why and e.makes_unit:
            corrects = target is not None and target.makes_unit and target.project_uid == e.project_uid
            if e.project_uid in made and not corrects:
                why = f"{e.project_uid} was already made"
        if why:
            raise IdentityError(f"entry {e.entry_id}: {why}")
        if e.makes_unit:
            made.add(e.project_uid)
        if target is not None:
            place[e.entry_id] = place[e.supersedes]
            replaced.add(e.supersedes)
            slots[place[e.entry_id]] = None if e.action == "withdraw" else e
        else:
            place[e.entry_id] = len(slots)
            slots.append(e)
    return [e for e in slots if e is not None]


def replay(entries: list[Entry]) -> State:
    """The state after every entry, or IdentityError with the first entry that does not hold."""
    state = State()
    for e in _standing(list(entries)):
        why = _apply(state, e)
        if why:
            raise IdentityError(f"entry {e.entry_id}: {why}")
    return state


def _apply(state: State, e: Entry) -> str:
    known = [e.from_uid] if e.action == "split" else [e.project_uid, e.from_uid] if e.action == "merge" \
        else [] if e.new_unit else [e.project_uid]
    for uid in known:
        if uid not in state.units:
            return f"no entry made {uid} (a new unit must say new_unit)"
        if uid in state.merged:
            return f"{uid} was merged into {state.surviving(uid)}"
    if e.action == "merge":
        if e.project_uid == e.from_uid:
            return "a unit cannot be merged into itself"
        state.merged[e.from_uid] = e.project_uid
        return ""
    if e.action == "split":
        for m in e.members:
            if state.uid_of(m) != e.from_uid:
                return f"{e.from_uid} does not hold {m[1:]}"
        if set(map(key, e.members)) == {m for m in state.assigned if state.uid_of(m) == e.from_uid}:
            return f"it takes every approval and application of {e.from_uid}"
    else:
        for m in e.members:
            held = state.uid_of(m)
            if held and held != e.project_uid:
                return f"{m[1:]} already has {held}"
    state.units.add(e.project_uid)
    state.assigned.update((key(m), e.project_uid) for m in e.members)
    state.evidence.update((key(m), e.evidence) for m in e.members)
    state.names.update((key(m), m[3]) for m in e.members if m[0] == "application")
    return ""


# ── what a member is called ───────────────────────────────────────────────────

def normal_name(name: str) -> str:
    """A case name for comparison: one width of characters and no white space. A suffix such as
    (A基地) stays, because it parts two applications."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", name or ""))


def land_name(case_name: str) -> str:
    """A case name for a comparison of land. Three cases of 仁愛段四小段114 print 台北市, and then the district is
    not found (2026-12-24). The printed name stays in the record."""
    return case_name.replace("台北市", "臺北市")


def application(case_id: str, district: str, case_name: str) -> Member:
    """An application in the ledger: its number, the district of the page that prints it, and its name as evidence
    (application-key, O14). The number alone is no key: four are printed for two cases each, in two districts."""
    return ("application", str(case_id).zfill(8), district, normal_name(case_name))


def is_meeting_label(case_name: str) -> bool:
    """Is the whole name the number of a council meeting (516次審議會, 第522次審議會)?

    Three rows of 大安區 print one where the case name belongs (meeting-label-rows, O3). "No land core"
    is not the rule: it would also hide nine real cases, 崇仁新村 among them."""
    return bool(re.fullmatch(r"第?\d+次審議會", normal_name(case_name)))


# ── the emitted projects ─────────────────────────────────────────────────────

def approval(node: dict) -> Member:
    """The name of an approval in the ledger. The 地號 cell stands in for a 案名 with no land core
    (10 of 1,457 records on 2026-12-23), and is marked as one."""
    core = links.extract_landcore_from_case_name(node.get("case_name") or "")
    return ("approval", core or "cell:" + normalize_land(node.get("land") or ""), node.get("date") or "")


@dataclass
class Report:
    """How the ledger and the projects agree. Every project is in exactly one of the first four."""

    settled: dict[str, str] = field(default_factory=dict)
    partial: dict[str, tuple[str, list[int]]] = field(default_factory=dict)
    without: list[str] = field(default_factory=list)
    conflicts: dict[str, list[str]] = field(default_factory=dict)
    spread: dict[str, list[str]] = field(default_factory=dict)
    lost: list[tuple[Member, str]] = field(default_factory=list)


def compare(projects: list[dict], state: State) -> Report:
    report, on, seen = Report(), defaultdict(list), set()
    for p in projects:
        pid, uids, bare = p["project_id"], set(), []
        for n in p["nodes"]:
            key = approval(n)
            seen.add(key)
            uid = state.uid_of(key)
            if uid:
                uids.add(uid)
            else:
                bare.append(n["recno"])
        for uid in uids:
            on[uid].append(pid)
        if len(uids) > 1:
            report.conflicts[pid] = sorted(uids)
        elif not uids:
            report.without.append(pid)
        elif bare:
            report.partial[pid] = (min(uids), bare)
        else:
            report.settled[pid] = min(uids)
    report.spread = {uid: pids for uid, pids in on.items() if len(pids) > 1}
    report.lost = [(m, state.uid_of(m)) for m in state.assigned if m[0] == "approval" and m not in seen]
    return report


def stands_on(report: Report) -> dict[str, list[str]]:
    """{uid: the projects that hold an approval of it}, also a project with two uids."""
    on = defaultdict(list)
    for pid, uids in [*((pid, [uid]) for pid, uid in report.settled.items()),
                      *((pid, [uid]) for pid, (uid, _) in report.partial.items()), *report.conflicts.items()]:
        for uid in uids:
            on[uid].append(pid)
    return dict(on)


def waiting(projects: list[dict], state: State, report: Report | None = None) -> dict[str, tuple[str, ...]]:
    """{uid: the case names of its applications} for each uid that stands on no project: a unit that no gazette has
    approved yet, or one whose approvals the gazette dropped (uid-for-pending-units, O13). The names are the ones of the
    ledger, so a number that the city does not print any more still says which land the uid has."""
    on = stands_on(report or compare(projects, state))
    return {uid: names for uid, names in names_of(state).items() if uid not in on}


def names_of(state: State) -> dict[str, tuple[str, ...]]:
    """{uid: the case names of its applications}, in the order of the uids."""
    names = defaultdict(list)
    for member, name in state.names.items():
        names[state.uid_of(member)].append(name)
    return {uid: tuple(dict.fromkeys(names[uid])) for uid in sorted(names)}


def check_waiting(uid: str, projects: list[dict], state: State) -> None:
    """Refuse a uid that a person states when it is not one of a unit without a project."""
    if uid not in state.units:
        raise IdentityError(f"no entry made {uid}")
    if uid in state.merged:
        raise IdentityError(f"{uid} was merged into {state.surviving(uid)}")
    if on := stands_on(compare(projects, state)).get(uid):
        raise IdentityError(f"{uid} stands on {'、'.join(on)}")


# ── the draft ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Review:
    """An approval that a person must decide."""

    project_id: str
    recno: int
    case_name: str
    reason: str


@dataclass
class Draft:
    entries: list[Entry] = field(default_factory=list)
    review: list[Review] = field(default_factory=list)


def unit_of(project: dict) -> links.Unit:
    """A project as the unit rule sees it: the core of its id, its own parcels and the counts of all its approvals.

    The parcels are the list that every other rule reads (`links.own_parcels_of_node`), and not the parcels of all
    approvals: 福和165 had 10-1 and the count 26 in 2007, and four cases of its neighbour 福和10-1 waited for a person
    (pending-reads-own-parcels, 2026-12-25). A project that does not name its latest approval is refused, because a
    shorter list would make its applications pending without a sign."""
    anchor = next((n for n in project["nodes"] if n["recno"] == project.get("anchor_recno")), None)
    if anchor is None:
        raise IdentityError(f"{project['project_id']}: anchor_recno names none of its approvals")
    counts = dict.fromkeys(n[k] for n in project["nodes"] for k in ("land_count", "orig_count") if n.get(k))
    return links.Unit(links.expected_land_core_of_project_id(project["project_id"]) or "",
                      tuple(links.own_parcels_of_node(anchor, project)), tuple(counts))


def _doubt(name: str, own: str, units: dict[str, links.Unit]) -> str:
    """Why the evidence rule (O-D2) does not decide a 案名 for its own project, or ""."""
    core = links.extract_landcore_from_case_name(name)
    if not core:
        return "the 案名 has no land core"
    fits = {pid: v.reason for pid, u in units.items()
            if u.land_core[:3] == core[:3] and (v := links.membership_verdict(name, u, "application")).accept}
    others = [pid for pid in fits if pid != own]
    if others:
        return "it also fits " + "、".join(others)
    if own not in fits:
        return "it does not fit its own project"
    return "" if fits[own] == "land_core" else "it fits its project by one of its parcels only"


def _section(member: Member) -> str:
    return links._section_text(member[1].removeprefix("cell:").removeprefix("臺北市"))


def _changed_key(keys: list[Member], lost: list[tuple[Member, str]]) -> str:
    """The uid whose lost approval one of these can be, under a key that the city changed."""
    for old, uid in lost:
        if any(k[1] == old[1] or (k[2] == old[2] and _section(k) == _section(old)) for k in keys):
            return uid
    return ""


class _Waiting:
    """Which waiting uid a project can be, by the land of the applications."""

    def __init__(self, projects, state: State, report: Report, units: dict[str, links.Unit]):
        self._units = units
        self._names = {uid: [((links.extract_landcore_from_case_name(n) or "")[:3], n) for n in map(land_name, names)]
                       for uid, names in waiting(projects, state, report).items()}
        self._lost = {uid for _, uid in report.lost}

    def _reasons(self, uid: str, unit: links.Unit) -> set[str]:
        """How the names fit the project. 232-4 is not 232 here, as in the placement of an application."""
        return {reason for district, name in self._names[uid] if district == unit.land_core[:3]
                and (reason := links.membership_verdict(name, unit, "application").reason) in ("land_core", "full_parcel")}

    def of(self, pid: str) -> dict[str, set[str]]:
        """{uid: how the names of its applications fit the project}."""
        return {uid: found for uid in self._names if (found := self._reasons(uid, self._units[pid]))}

    def choose(self, pid: str) -> tuple[str, str]:
        """(the uid that the approvals take, why a person decides). At most one of them."""
        fits = self.of(pid)
        if not fits:
            return "", ""
        if len(fits) > 1:
            return "", f"it can be {'、'.join(fits)}: the applications of each fit it, and none has a project"
        ((uid, how),) = fits.items()
        others = [p for p in self._units if p != pid and self._reasons(uid, self._units[p])]
        if others:
            return "", f"it can be {uid}, whose applications also fit " + "、".join(others)
        if uid in self._lost:
            return "", f"it can be {uid}, which has an approval that no record matches"
        if "land_core" not in how:
            return "", f"it can be {uid}, whose applications name one of its parcels only"
        return uid, ""


def draft(projects: list[dict], state: State, gazette_date: str = "", only=None) -> Draft:
    """The entries that the evidence rule decides, and every other approval without a uid. `only` names the
    projects to draft; each is still compared with every project. The approvals of a unit whose applications have a uid
    already take that uid: a new one would be the second one of the unit, and a kept link would open nothing."""
    if unknown := set(only or ()) - {p["project_id"] for p in projects}:
        raise IdentityError("no project " + "、".join(sorted(unknown)))
    out, report = Draft(), compare(projects, state)
    units = {p["project_id"]: unit_of(p) for p in projects}
    known_units = _Waiting(projects, state, report, units)
    holders = defaultdict(set)
    for p in projects:
        for n in p["nodes"]:
            holders[approval(n)].add(p["project_id"])
    for p in projects:
        pid = p["project_id"]
        uid = report.partial[pid][0] if pid in report.partial else ""
        if not (uid or pid in report.without) or (only is not None and pid not in only):
            continue
        bare = [n for n in p["nodes"] if not state.uid_of(approval(n))]
        everywhere, before = "", ""
        if uid in report.spread:
            everywhere = f"{uid} is on {len(report.spread[uid])} projects"
        elif not uid and (known := _changed_key([approval(n) for n in bare], report.lost)):
            everywhere = f"it can be {known}, which has an approval that no record matches"
        elif not uid:
            before, everywhere = known_units.choose(pid)
        sure = []
        for n in bare:
            shared = holders[approval(n)] - {pid}
            why = everywhere or ("the same land core and date are on " + "、".join(sorted(shared)) if shared
                                 else _doubt(n.get("case_name") or "", pid, units))
            if why:
                out.review.append(Review(pid, n["recno"], n.get("case_name") or "", why))
            else:
                sure.append(approval(n))
        if sure:
            out.entries.append(Entry("assign", uid or before or new_uid(), tuple(dict.fromkeys(sure)), new_unit=not (uid or before),
                                     evidence="land_core", gazette_date=gazette_date,
                                     why="the land core of the 案名 fits this project and no other"
                                         + (", and the applications of this uid state the same land" if before else "")))
    return out


def draft_by_hand(projects: list[dict], state: State, project_id: str, gazette_date: str = "", uid: str = "") -> Entry:
    """Every approval of one project that has no uid, for a person who read them. The reason is
    empty, and an append refuses an entry without one.

    `uid` names the unit without a project that this one is, or "new". Without it a project that such a unit fits is
    refused, because a new uid would be the second one. When the project has a uid of its own, the entry merges the two:
    the uid of the project stays, and the other one is retired and still opens (uid-for-pending-units, O13)."""
    project = next((p for p in projects if p["project_id"] == project_id), None)
    if project is None:
        raise IdentityError(f"no project {project_id}")
    report = compare(projects, state)
    if project_id in report.conflicts:
        raise IdentityError(f"{project_id} holds {'、'.join(report.conflicts[project_id])}: merge or split them first")
    own = report.settled.get(project_id) or report.partial.get(project_id, ("",))[0]
    if own and uid in (own, "new"):
        raise IdentityError(f"{project_id} has the uid {own} already")
    if uid not in ("", "new"):
        check_waiting(uid, projects, state)
        if own:
            return Entry("merge", own, from_uid=uid, evidence="manual", gazette_date=gazette_date)
    if not (uid or own) and (fits := _Waiting(projects, state, report, {project_id: unit_of(project)}).of(project_id)):
        raise IdentityError(f"{project_id} can be {'、'.join(fits)}, whose applications state its land: say which with --uid, or --uid new")
    members = tuple(dict.fromkeys(k for n in project["nodes"] if not state.uid_of(k := approval(n))))
    if not members:
        raise IdentityError(f"every approval of {project_id} has a uid")
    uid = own or uid.removeprefix("new")
    return Entry("assign", uid or new_uid(), members, new_unit=not uid, evidence="manual", gazette_date=gazette_date)
