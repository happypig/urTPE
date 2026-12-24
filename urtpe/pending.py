"""Where does an application of the district pages belong? Pure decisions, no I/O.

openspec change application-to-unit (optimization board, O5). An application is placed in a unit by its land,
through `links.membership_verdict`, and by nothing else. `case_id` is printed for two cases four times, and the
applicant changed in 121 of 925 steps between two filings (measured 2026-12-24). What the land does not decide
is a person's: the identity ledger (`urtpe/identity.py`) holds that decision.

An application that fits no project is pending. Pending applications with one land core are one pending unit,
which has no durable identity: its members are the `application_id`s.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass

from urtpe import identity, links
from urtpe.applications import Application


def _land_name(app: Application) -> str:
    """The case name for a comparison of land. Three cases of 仁愛段四小段114 print 台北市, and then the district is
    not found (2026-12-24). The printed name stays in the record."""
    return app.case_name.replace("台北市", "臺北市")


def _land_core(app: Application) -> str:
    return links.extract_landcore_from_case_name(_land_name(app))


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
        core = _land_core(app)
        return tuple(pid for pid, name in self._held[app.case_id]
                     if identity.normal_name(name) == app.member[2]
                     or (core and links.extract_landcore_from_case_name(name) == core))

    def _verdicts(self, case_name: str, district: str) -> dict[str, str]:
        """Only projects that share a number with the name are asked: each rule of the policy needs one."""
        near = dict.fromkeys(pid for stem in sorted(_stems(case_name)) for pid in self._near[district, stem])
        return {pid: links.membership_verdict(case_name, self._units[pid], "application").reason
                for pid in self._units if pid in near}

    def place(self, app: Application) -> Placement:
        if app.meeting_label:
            raise ValueError(f"{app.case_name} is a meeting and not a case")
        core = _land_core(app)
        if not core:
            return Placement("person", "the case name has no land core", fits=self.holders(app))
        verdicts = self._verdicts(_land_name(app), core[:3])
        fits = tuple(pid for pid, reason in verdicts.items() if reason in ("land_core", "full_parcel"))
        if len(fits) == 1:
            (pid,) = fits
            known = tuple(sorted(cid for cid, holder in self._numbers[app.member[2]]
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
    order is that of `case_id`, whose first five digits are the year and the month."""

    members: tuple[Application, ...]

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


def pending_units(apps) -> list[PendingUnit]:
    """The units of the applications that fit no project, joined by the land-core rule only: the unit has no parcels."""
    groups: list[list[Application]] = []
    near = defaultdict(list)                    # a land core can only fit one with the same first parcel
    for a in sorted(apps, key=lambda a: (a.case_id, a.member[2])):
        core = _land_core(a)
        for unit, group in near[core[:3], links._parse_landcore_at_last_segment(core)[2]]:
            if links.membership_verdict(_land_name(a), unit, "application").accept:
                group.append(a)
                break
        else:
            group = [a]
            groups.append(group)
            near[core[:3], links._parse_landcore_at_last_segment(core)[2]].append((links.Unit(core), group))
    return [PendingUnit(tuple(g)) for g in groups]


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
