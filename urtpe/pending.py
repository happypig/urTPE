"""Where does an application of the district pages belong? Pure decisions, no I/O.

openspec change application-to-unit (optimization board, O5). An application is placed in a unit by its land,
through `links.membership_verdict`, and by nothing else. `case_id` is printed for two cases four times, and the
applicant changed in 121 of 925 steps between two filings (measured 2026-12-24). What the land does not decide
is a person's: the identity ledger (`urtpe/identity.py`) holds that decision.

An application that fits no project is pending. Pending applications with one land core are one pending unit: its members
are the `application_id`s. The identity ledger can hold a uid for it (uid-for-pending-units, O13). That uid says which
applications belong together, and never where they stand, because it stands on no project.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field

from urtpe import identity, links
from urtpe.applications import Application, land_name, other_case


def _land_core(app: Application) -> str:
    return links.extract_landcore_from_case_name(land_name(app.case_name))


def _stems(text: str) -> set[str]:
    """Every number of a text, up to a hyphen: 232-4 gives 232 and 4."""
    return set(re.findall(r"\d+", unicodedata.normalize("NFKC", text)))


# ── the applicant: evidence, never a decision ────────────────────────────────

def _applicant_key(text: str) -> str:
    """An applicant for comparison, or "" when the text names nobody (blank, 未載明預定實施者, a stray digit)."""
    key = re.sub(r"\s+", "", unicodedata.normalize("NFKC", text or "")).replace("臺", "台")
    if "未載明" in key or not re.search(r"[^\W\d_]", key):
        return ""
    return re.sub(r"(股份)?有限公司$", "", key)


def compare_applicants(a: str, b: str) -> str:
    """"same", "different", or "unknown" when one of them names nobody."""
    a, b = _applicant_key(a), _applicant_key(b)
    return "unknown" if not a or not b else "same" if a == b else "different"


# ── against the projects ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class Placement:
    """`action`: unit (`project_id` holds it), person or pending. `fits` are the projects that a person must look at,
    or the one it is in. `known_as` are other numbers under which a project holds this exact name, and
    `applicant` compares with the implementer of the latest approval: both are evidence only."""

    action: str
    reason: str
    project_id: str = ""
    fits: tuple[str, ...] = ()
    known_as: tuple[str, ...] = ()
    applicant: str = "unknown"


class Places:
    """The emitted projects, as an application is compared with them."""

    def __init__(self, projects):
        self._units: dict[str, links.Unit] = {}
        self._near = defaultdict(list)          # (district, number before a hyphen) -> projects
        self._implementer: dict[str, str] = {}
        self._held = defaultdict(list)          # case_id -> [(project, the name it holds)]
        self._numbers = defaultdict(set)        # name -> {(case_id, project)}
        for p in projects:
            pid = p["project_id"]
            self._units[pid] = unit = identity.unit_of(p)
            for stem in {p.partition("-")[0] for p in unit.own_parcels} | _stems(unit.land_core.partition("地號")[0]):
                self._near[unit.land_core[:3], stem].append(pid)
            latest = max(p["nodes"], key=lambda n: n.get("date") or "")
            self._implementer[pid] = latest.get("implementer") or ""
            for cid, name in ((p.get("links") or {}).get("candidate_names") or {}).items():
                self._held[cid].append((pid, name))
                self._numbers[identity.normal_name(name)].add((cid, pid))

    def implementer(self, project_id: str) -> str:
        return self._implementer[project_id]

    def holders(self, app: Application) -> tuple[str, ...]:
        """The projects that hold this case. The number alone is not the case: 仁愛五480 holds 11510016, which is
        printed for a 信義區 case too."""
        core, own = _land_core(app), identity.normal_name(app.case_name)
        return tuple(pid for pid, name in self._held[app.case_id]
                     if identity.normal_name(name) == own
                     or (core and links.extract_landcore_from_case_name(name) == core))

    def _verdicts(self, case_name: str, district: str) -> dict[str, str]:
        """Only projects that share a number with the name are asked: each rule of the policy needs one."""
        near = dict.fromkeys(pid for stem in sorted(_stems(case_name)) for pid in self._near[district, stem])
        return {pid: links.membership_verdict(case_name, self._units[pid], "application").reason
                for pid in self._units if pid in near}

    def place(self, app: Application) -> Placement:
        if app.meeting_label:
            raise ValueError(f"{app.case_name} is a meeting and not a case")
        if len(app.names) > 1:
            fits = [pid for name in app.names for pid, reason in self._verdicts(
                land_name(name), links.extract_landcore_from_case_name(land_name(name))[:3]).items()
                if reason in ("land_core", "full_parcel")]
            return Placement("person", f"{app.case_id} is printed with two case names in {app.district}",
                             fits=tuple(dict.fromkeys([*fits, *self.holders(app)])))
        core = _land_core(app)
        if not core:
            return Placement("person", "the case name has no land core", fits=self.holders(app))
        verdicts = self._verdicts(land_name(app.case_name), core[:3])
        fits = tuple(pid for pid, reason in verdicts.items() if reason in ("land_core", "full_parcel"))
        if len(fits) == 1:
            (pid,) = fits
            known = tuple(sorted(cid for cid, holder in self._numbers[identity.normal_name(app.case_name)]
                                 if holder == pid and cid != app.case_id)) if pid not in self.holders(app) else ()
            applicant = compare_applicants(app.rows[-1].implementer, self._implementer[pid])
            if app.conflict:
                return Placement("person", f"{app.case_id} is printed for two cases", "", fits, known, applicant)
            return Placement("unit", verdicts[pid], pid, fits, known, applicant)
        if fits:
            return Placement("person", f"it fits {len(fits)} projects", fits=fits)
        if short := tuple(pid for pid, reason in verdicts.items() if reason == "short_parcel"):
            return Placement("person", "only the number before the hyphen fits", fits=short)
        if held := self.holders(app):
            return Placement("person", "a project holds this case, and its name does not fit the project", fits=held)
        return Placement("pending", "it fits no project")


# ── between the applications without a project ───────────────────────────────

@dataclass(frozen=True)
class PendingUnit:
    """Applications for one land core, in the order of their filing. The district page prints no date, so the
    order is that of `case_id`, whose first five digits are the year and the month. `uid` is the one that the ledger holds
    for the unit; `fits` are two or more of them that a unit without a uid can be."""

    members: tuple[Application, ...]
    uid: str = ""
    fits: tuple[str, ...] = ()

    @property
    def land_core(self) -> str:
        return _land_core(self.members[-1])

    name = land_core

    @property
    def applicant_changes(self) -> tuple[tuple[str, str], ...]:
        """(before, after) as printed. A filing that names nobody is passed over."""
        named = [a.rows[-1].implementer for a in self.members if _applicant_key(a.rows[-1].implementer)]
        return tuple((a, b) for a, b in zip(named, named[1:]) if compare_applicants(a, b) == "different")

    @property
    def two_applicants(self) -> bool:
        """Two applicants under review at once: a person decides whether this is one unit."""
        return len({_applicant_key(a.rows[-1].implementer) for a in self.members if a.under_review} - {""}) > 1


class _SameLand:
    """Things under a land core, found by a case name. A core can only fit one with the same first parcel."""

    def __init__(self):
        self._near = defaultdict(list)

    @staticmethod
    def _place(core: str) -> tuple[str, str]:
        return core[:3], links._parse_landcore_at_last_segment(core)[2]

    def add(self, core: str, thing) -> None:
        if core:
            self._near[self._place(core)].append((links.Unit(core), thing))

    def of(self, case_name: str) -> list:
        core = links.extract_landcore_from_case_name(case_name)
        return [thing for unit, thing in self._near[self._place(core)]
                if links.membership_verdict(case_name, unit, "application").accept] if core else []


def _uids_by_land(names: dict[str, tuple[str, ...]]) -> _SameLand:
    out = _SameLand()
    for uid, stated in names.items():
        for core in dict.fromkeys(links.extract_landcore_from_case_name(land_name(n)) for n in stated):
            out.add(core, uid)
    return out


def _ledger_land(state: identity.State) -> _SameLand:
    """Every uid under each land that the ledger states for it, in a case name or in an approval. A project can have another
    name now, and the gazette can have dropped it: then the land rule does not find it, and only its approvals say so."""
    out = _uids_by_land(identity.names_of(state))
    for m in state.assigned:
        if m[0] == "approval" and not m[1].startswith("cell:"):
            out.add(m[1], state.uid_of(m))
    return out


def _order(app: Application) -> tuple[str, str]:
    return app.case_id, app.district


def pending_units(apps, state: identity.State | None = None, waiting: dict[str, tuple[str, ...]] | None = None) -> list[PendingUnit]:
    """The units of the applications that fit no project. `waiting` (`identity.waiting`) holds the uids without a project.

    The applications of one uid are one unit, also with different land, because a person can have joined them. The others
    join by the land-core rule only: the unit has no parcels. They join a uid by every case name that the ledger holds
    for it, so a number that the city corrected stays in its unit. Land that fits two uids is never given to one of them."""
    named, of_uid, rest = _uids_by_land(waiting or {}), defaultdict(list), []
    groups: list[tuple[list[Application], set[str]]] = []
    near = _SameLand()
    for a in sorted(apps, key=_order):
        uid = (state.uid_of(a.member) or "") if waiting else ""
        fits = {uid} if uid in (waiting or {}) else set(named.of(land_name(a.case_name)))
        if len(fits) == 1:
            of_uid[min(fits)].append(a)
        else:
            rest.append((a, fits))
    for a, fits in rest:
        if found := near.of(land_name(a.case_name)):
            found[0][0].append(a)
            found[0][1].update(fits)
        else:
            groups.append(([a], fits))
            near.add(_land_core(a), groups[-1])
    units = [PendingUnit(tuple(g), fits=tuple(sorted(f))) for g, f in groups] + [PendingUnit(tuple(g), uid) for uid, g in of_uid.items()]
    return sorted(units, key=lambda u: _order(u.members[0]))


def possible_same(units) -> list[tuple[PendingUnit, PendingUnit]]:
    """(earlier, later) pairs that a person can join. The same applicant filed other land in the section after every
    case of the earlier unit had ended. Among held cases that meant one project in 21 of 287 pairs only."""
    sections = defaultdict(list)
    for u in units:
        sections[links._section_text(u.land_core)].append(u)
    out = []
    for near in sections.values():
        for early in near:
            if not all(a.ended for a in early.members):
                continue
            last = early.members[-1].case_id
            who = {_applicant_key(a.rows[-1].implementer) for a in early.members} - {""}
            out += [(early, late) for late in near if late is not early and any(
                a.under_review and a.case_id > last and _applicant_key(a.rows[-1].implementer) in who
                for a in late.members)]
    return out


# ── the applications of a draft for the identity ledger ─────────────────────

@dataclass(frozen=True)
class ApplicationReview:
    """An application that a person must decide for a unit, with the evidence that the rule does not use."""

    project_id: str
    case_id: str
    case_name: str
    status: str
    reason: str
    known_as: tuple[str, ...]
    applicant: str
    implementer: str
    applicant_agrees: str


@dataclass
class ApplicationDraft:
    entries: list[identity.Entry] = field(default_factory=list)
    review: list[ApplicationReview] = field(default_factory=list)


def _uids(projects, state: identity.State, made: identity.Draft | None = None) -> tuple[dict[str, str], set[str]]:
    """({project: its uid in the ledger, or the one that this draft gives it}, the uids on two projects)."""
    report = identity.compare(projects, state)
    uids = {**report.settled, **{pid: uid for pid, (uid, _) in report.partial.items()}}
    new = {m: e.project_uid for e in (made.entries if made else ()) for m in e.members}       # a new uid, or one that waited
    for p in projects:
        if found := {new[k] for n in p["nodes"] if (k := identity.approval(n)) in new}:
            uids.setdefault(p["project_id"], min(found))
    return uids, set(report.spread)


def _single_uids(projects, state: identity.State, made: identity.Draft | None = None) -> dict[str, str]:
    """As `_uids`, and a uid on two projects is none: an application cannot say which of them it belongs to."""
    uids, spread = _uids(projects, state, made)
    return {pid: uid for pid, uid in uids.items() if uid not in spread}


def _why_a_person(place: Placement) -> str:
    """The ledger is stricter than the dataset: an entry is durable, and the dataset is built again."""
    if place.action != "unit":
        return place.reason
    if place.reason != "land_core":
        return "it fits the unit by one of its parcels only"
    if place.known_as:
        return "the unit holds this exact name under " + "、".join(place.known_as)
    return ""


def draft_applications(apps, projects, state: identity.State, made: identity.Draft, only=None,
                       gazette_date: str = "") -> ApplicationDraft:
    """One entry per unit for the applications that the land core places in it. Append it after the entries of `made`,
    which can make the unit. An application with a uid is passed over while it names the same land, and a pending one
    belongs to no unit. When its uid stands on no project and the project has another one, the two units are one: a person
    merges them."""
    out, places, uids, all_uids = ApplicationDraft(), Places(projects), _single_uids(projects, state, made), _uids(projects, state, made)[0]
    on, sure, waiting = {uid: pid for pid, uid in uids.items()}, defaultdict(list), identity.waiting(projects, state)
    for a in sorted((a for a in apps if not a.meeting_label), key=_order):
        held, other = state.uid_of(a.member), other_case(a, state)
        if held and not other:
            place = places.place(a) if held in waiting else None
            pid = place.project_id if place and place.action == "unit" else ""
            if all_uids.get(pid, held) != held and (only is None or pid in only):
                who, builder = a.rows[-1].implementer, places.implementer(pid)
                out.review.append(ApplicationReview(
                    pid, a.case_id, a.case_name, a.status, f"it has the uid {held}, which stands on no project, and this project has {all_uids[pid]}: "
                    f"merge them with --project {pid} --uid {held}", place.known_as, who, builder, compare_applicants(who, builder)))
            continue
        place = places.place(a)
        pids = dict.fromkeys([*([on[held]] if held in on else ()), *place.fits])
        for pid in pids or ([""] if other else ()):         # "": the unit is on no single project, and the land fits none
            if only is not None and pid not in only:
                continue
            why = _why_a_person(place) or ("" if pid in uids else "the unit has no single uid")
            if other:
                why = f"the ledger holds this number in {held} as {other}" + (f"; {why}" if len(a.names) > 1 else "")
            if not why:
                sure[pid].append(a.member)
                continue
            who, builder = a.rows[-1].implementer, places.implementer(pid) if pid else ""
            known = place.known_as
            out.review.append(ApplicationReview(pid, a.case_id, a.case_name, a.status, why, known, who, builder,
                                                compare_applicants(who, builder)))
    out.entries = [identity.Entry("assign", uids[pid], tuple(members), evidence="land_core", gazette_date=gazette_date,
                                  why="the land core of the case name fits this project and no other")
                   for pid, members in sure.items()]
    return out


def _names_a_parcel(app: Application, project) -> bool:
    """Does the case name state the full number of a parcel that an approval of the project holds? This is the land rule
    without its parcel count (joined-application-notice, O15). It reads every approval and not only the own parcels: the reader
    dropped 546 from the latest approval of 學府516, and two cases of that unit name it."""
    unit = identity.unit_of(project)
    section = next(n["section"] for n in project["nodes"] if n["recno"] == project["anchor_recno"])
    held = [str(q) for n in project["nodes"] if n["recno"] in (project.get("member_recnos") or [n["recno"]]) and n["section"] == section
            for q in n.get("parcels") or ()]
    unit = links.Unit(unit.land_core, tuple(dict.fromkeys([*unit.own_parcels, *held])))
    return app.district == unit.land_core[:3] and links._names_a_full_own_parcel(unit, land_name(app.case_name))


def _own_counts_of(app: Application, project) -> set[int]:
    """The parcel counts in a case name that an approval of the project declared too. Such a case needs no notice about another count."""
    return set(links._name_counts(app.case_name)) & set(identity.unit_of(project).own_counts)


def sharing_parcel(app: Application, projects) -> tuple[str, ...]:
    """Every project with an approval that holds the parcel of the case name. 159 was one of 福和10-1 and of 福和165."""
    return tuple(p["project_id"] for p in projects if _names_a_parcel(app, p))


def draft_application_by_hand(apps, projects, state: identity.State, project_id: str, case_id: str,
                              gazette_date: str = "", strength: str = "") -> identity.Entry:
    """One application that a person decided for a unit, or the new name of one that the unit has already. The reason is
    empty, and an append refuses it so. `strength` joins a case that names a parcel of the unit with a count that the unit
    never declared; it says how much of the land was confirmed, and the page shows it."""
    project = next((p for p in projects if p["project_id"] == project_id), None)
    if project is None:
        raise identity.IdentityError(f"no project {project_id}")
    if strength and strength not in identity.JOIN_STRENGTHS:
        raise identity.IdentityError(f"{strength} is none of " + "、".join(identity.JOIN_STRENGTHS))
    uid = _single_uids(projects, state).get(project_id)
    if not uid:
        raise identity.IdentityError(f"{project_id} has no uid of its own: append its approvals first")
    places = Places(projects)
    printed = [a for a in apps if a.case_id == case_id and not a.meeting_label]
    renamed = {a.application_id for a in printed if state.uid_of(a.member) == uid and other_case(a, state)}
    found = [a for a in printed if a.application_id in renamed
             or (_names_a_parcel(a, project) if strength else project_id in places.place(a).fits)]
    if not found and strength and printed:
        raise identity.IdentityError(f"{case_id} names no parcel of an approval of {project_id}")
    if not found:
        raise identity.IdentityError(f"no application {case_id} fits {project_id}" + (
            ": it names a parcel of the project with another parcel count, and --strength joins such a case"
            if any(_names_a_parcel(a, project) and not _own_counts_of(a, project) for a in printed) else ""))
    if len(found) != 1:
        raise identity.IdentityError(f"{case_id} names {len(found)} cases that fit {project_id}")
    if len(found[0].names) > 1:
        raise identity.IdentityError(f"{case_id} is printed with two case names in {found[0].district}: " + "、".join(found[0].names))
    if (known := state.uid_of(found[0].member)) and found[0].application_id not in renamed:
        raise identity.IdentityError(f"{case_id} has the uid {known}" + (
            f", which stands on no project: merge the two units with --project {project_id} --uid {known}"
            if known in identity.waiting(projects, state) else ""))
    app = found[0]
    by_land = links.membership_verdict(land_name(app.case_name), identity.unit_of(project), "application").accept
    if strength and (by_land or places.place(app).action == "unit"):        # a notice about another count would be false
        raise identity.IdentityError(f"the land rule takes {case_id} for {project_id if by_land else places.place(app).project_id}"
                                     ": draft it without a strength")
    own = _own_counts_of(app, project) if _names_a_parcel(app, project) else set()
    if strength and own:                                                    # 永昌142-1: no land core, and the count of the unit
        raise identity.IdentityError(f"{case_id} declares {min(own)} parcels, as an approval of {project_id} does: a strength is for another count")
    before = state.evidence.get(identity.key(app.member), "")               # the city can correct the name of a joined case
    kept = before if before in identity.JOIN_STRENGTHS and not by_land and not own else "manual"
    return identity.Entry("assign", uid, (app.member,), evidence=strength or kept, gazette_date=gazette_date)


# ── the units without a project, in a draft for the identity ledger ─────────

@dataclass(frozen=True)
class UnitReview:
    """A unit without a project that a person must decide."""

    case_ids: tuple[str, ...]
    name: str
    reason: str


@dataclass
class UnitDraft:
    entries: list[identity.Entry] = field(default_factory=list)
    review: list[UnitReview] = field(default_factory=list)


def _pending(apps, projects, state: identity.State, waiting) -> tuple[list[PendingUnit], list[Application]]:
    """(the pending units, as the dataset makes them; the applications of a waiting uid whose number now names other land)."""
    places, open_, moved = Places(projects), [], []
    for a in sorted((a for a in apps if not a.meeting_label), key=_order):
        uid = state.uid_of(a.member)
        if uid and uid not in waiting:
            continue
        if other_case(a, state):
            moved.append(a)
        elif places.place(a).action == "pending":
            open_.append(a)
    return pending_units(open_, state, waiting), moved


def draft_units(apps, projects, state: identity.State, gazette_date: str = "") -> UnitDraft:
    """One entry for each unit without a project (uid-for-pending-units, O13): a new uid with every application, the closed
    ones too, when one of them is under review; the new applications only, when the unit has a uid. The ledger is durable, so
    a unit in doubt goes to a person: a second uid for one unit is what this draft must never make without a word."""
    out, waiting = UnitDraft(), identity.waiting(projects, state)
    units, moved = _pending(apps, projects, state, waiting)
    held = _ledger_land(state)
    for a in moved:
        uid = state.uid_of(a.member)
        out.review.append(UnitReview((a.case_id,), _land_core(a) or a.case_name, f"the ledger holds this number in {uid} as {other_case(a, state)}"))
    for u in units:
        new = [a for a in u.members if not state.uid_of(a.member)]
        if not new or not (u.uid or any(a.under_review for a in u.members)):
            continue
        others = sorted({uid for a in new for uid in held.of(land_name(a.case_name))} - {u.uid})
        twice = [a.case_id for a in new if a.conflict]
        why = (f"{'、'.join(twice)} is printed for two cases" if twice else "two applicants are under review at once" if u.two_applicants
               else f"the ledger holds its land in {'、'.join(others)}" if others else "")
        if why:
            out.review.append(UnitReview(tuple(a.case_id for a in u.members), u.name, why))
            continue
        out.entries.append(identity.Entry(
            "assign", u.uid or identity.new_uid(), tuple(a.member for a in new), new_unit=not u.uid, evidence="land_core", gazette_date=gazette_date,
            why="the case names state the same land, and it fits no project" if not u.uid else "the case name states the land of this unit, and it fits no project"))
    return out


def draft_unit_by_hand(apps, projects, state: identity.State, case_id: str, gazette_date: str = "", uid: str = "") -> identity.Entry:
    """One unit without a project that a person decided, named by one of its case numbers. The reason is empty, and an
    append refuses it so. `uid` is the unit that it belongs to, or "new" when the ledger holds its land and it is still
    another unit. Two units with a uid each become one by a merge."""
    waiting = identity.waiting(projects, state)
    units, moved = _pending(apps, projects, state, waiting)
    if again := [a for a in moved if a.case_id == case_id]:
        known = state.uid_of(again[0].member)
        if len(again) > 1 or len(again[0].names) > 1 or uid not in ("", known):
            raise identity.IdentityError(f"{case_id} has the uid {known}, and the page prints " + "、".join(n for a in again for n in a.names))
        return identity.Entry("assign", known, (again[0].member,), evidence="manual", gazette_date=gazette_date)
    found = [u for u in units if any(a.case_id == case_id for a in u.members)]
    if not found:
        raise identity.IdentityError(f"no pending unit holds {case_id}")
    if len(found) > 1:
        raise identity.IdentityError(f"{case_id} is printed for {len(found)} cases: " + "、".join(u.name for u in found))
    (u,) = found
    if uid not in ("", "new"):
        identity.check_waiting(uid, projects, state)
    if u.uid and uid not in ("", u.uid):
        if uid == "new":
            raise identity.IdentityError(f"{case_id} has the uid {u.uid}")
        return identity.Entry("merge", uid, from_uid=u.uid, evidence="manual", gazette_date=gazette_date)
    new = tuple(a.member for a in u.members if not state.uid_of(a.member))
    if not new:
        raise identity.IdentityError(f"{case_id} has the uid {u.uid}")
    land = _ledger_land(state)
    held = sorted({x for a in u.members for x in land.of(land_name(a.case_name))} - {u.uid})
    if held and not (uid or u.uid):
        raise identity.IdentityError(f"the ledger holds the land of {case_id} in {'、'.join(held)}: say which with --uid, or --uid new")
    into = u.uid or uid.removeprefix("new")
    return identity.Entry("assign", into or identity.new_uid(), new, new_unit=not into, evidence="manual", gazette_date=gazette_date)
