"""One application of the city's district pages, before it is approved. Pure decisions, no I/O.

openspec changes application-identity (optimization board, O2) and application-key (O14). `case_id` is the
city's lookup number for a case and no key: the pages print four of them for two cases each, in two
districts. The case name is no key either: 316 names stand under two or more ids (why was not
measured), and the city corrects names. The number and the district of the page that prints it are one
value for each of the 3,670 rows of 2026-12-24 (`docs/portals/urotpe_district_pages.md` §4).

A conflict is flagged and never repaired: the city corrects its own id (O-D3). Two names under one number
AND one district would be one key for two cases, so they are flagged too, and only a person reads them.
Which renewal unit an application belongs to is a decision of the identity ledger (`urtpe/identity.py`).
"""
from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from typing import NamedTuple

from urtpe import identity, links


#: The status phrases of a case that waits for a decision (`docs/portals/urotpe_district_pages.md` §5). A list and not
#: "no 核定": 申請報府核定中 is still before the approval. 業已辨理聽證 is the city's spelling.
UNDER_REVIEW = ("業已提出申請審查", "業申請幹事會審查", "業已辦理公開展覽", "業經幹事會審查", "業申請幹事會複審", "業經幹事會複審完竣",
                "業申請聽證", "業已辨理聽證", "業申請審議會審議", "業經審議會審議通過", "申請報府核定中")
#: Withdrawn, rejected, expired, revoked. 無 and 其他 state nothing.
ENDED = ("撤回", "駁回", "失效", "撤銷", "廢止")


class DistrictRow(NamedTuple):
    """The six published columns, as printed."""

    district: str
    case_id: str
    case_name: str
    place: str
    implementer: str
    status: str


@dataclass(frozen=True)
class Application:
    """`conflict` holds the case names that are printed under this `case_id` in another district. `held_as` holds
    the other ids under which a project has this exact name; it is evidence, for a conflict only."""

    application_id: str
    case_id: str
    district: str
    case_name: str
    rows: tuple[DistrictRow, ...]
    conflict: tuple[str, ...] = ()
    held_as: tuple[str, ...] = ()

    @property
    def member(self) -> identity.Member:
        """Its name in the identity ledger."""
        return identity.application(self.case_id, self.district, self.case_name)

    @property
    def names(self) -> tuple[str, ...]:
        """The different case names of its rows, as printed. With more than one it is unknown which case it is."""
        first: dict[str, str] = {}
        for r in self.rows:
            first.setdefault(identity.normal_name(r.case_name), r.case_name)
        return tuple(first.values())

    @property
    def status(self) -> str:
        return self.rows[-1].status

    @property
    def under_review(self) -> bool:
        """One row is enough: with two case names under one key, the other row must not hide a case under review."""
        return not self.meeting_label and any(s in r.status for r in self.rows for s in UNDER_REVIEW)

    @property
    def ended(self) -> bool:
        return all(any(s in r.status for s in ENDED) for r in self.rows)

    @property
    def meeting_label(self) -> bool:
        return all(map(identity.is_meeting_label, self.names))


def application_id(member: identity.Member) -> str:
    """Computed, not stored: a row is read again each time, and only the unit's uid must last."""
    return "a-" + hashlib.sha256("\n".join(identity.key(member)[1:]).encode("utf-8")).hexdigest()[:10]


def _held_ids(projects) -> dict[str, set[str]]:
    held = defaultdict(set)
    for p in projects:
        for cid, name in ((p.get("links") or {}).get("candidate_names") or {}).items():
            held[identity.normal_name(name)].add(cid)
    return held


def applications(rows, projects=()) -> list[Application]:
    """The applications of one reading, in the order of the pages. `projects` are the emitted ones."""
    grouped: dict[identity.Member, list[DistrictRow]] = {}
    for row in rows:
        grouped.setdefault(identity.key(identity.application(row.case_id, row.district, row.case_name)), []).append(row)
    names = defaultdict(dict)           # case_id -> {district: the names there}
    for (_kind, case_id, district), found in grouped.items():
        names[case_id][district] = tuple(dict.fromkeys(r.case_name for r in found))
    held, out, ids = _held_ids(projects), [], {}
    for key, found in grouped.items():
        _kind, case_id, district = key
        aid, name = application_id(key), found[0].case_name
        if ids.setdefault(aid, key) != key:
            raise ValueError(f"{aid} names both {ids[aid][1:]} and {key[1:]}")
        others = tuple(n for d, there in names[case_id].items() if d != district for n in there)
        out.append(Application(aid, case_id, district, name, tuple(found), others,
                               tuple(sorted(held[identity.normal_name(name)] - {case_id})) if others else ()))
    return out


def land_name(case_name: str) -> str:
    """A case name for a comparison of land. Three cases of 仁愛段四小段114 print 台北市, and then the district is
    not found (2026-12-24). The printed name stays in the record."""
    return case_name.replace("台北市", "臺北市")


def same_land(a: str, b: str) -> bool:
    """Do two names of one application state the same land? By the land core, as the pending units are joined: a new
    stage or another count is the same land, 232 and 232-4 are not. Without a land core only an equal name is."""
    if identity.normal_name(a) == identity.normal_name(b):
        return True
    core = links.extract_landcore_from_case_name(land_name(a))
    return bool(core) and links.membership_verdict(land_name(b), links.Unit(core), "application").accept


def other_case(app: Application, state: identity.State) -> str:
    """The case name of the ledger when the pages do not show that its entry still means this application, or "". The
    city can use a number again, and the uid must not move to the new case without a person (application-key, O14)."""
    held = state.names.get(identity.key(app.member), "")
    return held if held and not (len(app.names) == 1 and same_land(held, app.case_name)) else ""


@dataclass(frozen=True)
class Parts:
    """The applications of a reading, each in one group. Only the first two are applications of a
    project; a count that a reader sees must not hold the third (meeting-label-rows, O3)."""

    with_land: tuple[Application, ...]
    for_a_person: tuple[Application, ...]
    meeting_labels: tuple[Application, ...]

    def summary(self) -> str:
        return (f"{len(self.with_land) + len(self.for_a_person)} applications, {len(self.for_a_person)} of them "
                f"name no land core and wait for a person; {len(self.meeting_labels)} meeting labels are left out")


def part(apps) -> Parts:
    groups: tuple[list, list, list] = ([], [], [])
    for a in apps:
        groups[2 if a.meeting_label else 0 if links.extract_landcore_from_case_name(a.case_name) else 1].append(a)
    return Parts(*map(tuple, groups))


class Lost(NamedTuple):
    """An application of the ledger that no row prints. `names` stand under its case id now, and `now_under`
    are the applications that have its exact name now: (case id, district, uid or "")."""

    member: identity.Member
    uid: str
    names: tuple[str, ...]
    now_under: tuple[tuple[str, str, str], ...]


def lost(apps, state: identity.State) -> list[Lost]:
    """The city can correct the id of a conflict, or the district of a case; whether it did is for a person to say.

    Both sides are needed: after a corrected conflict the old id names the OTHER case, and alone that
    reads as if 敦化449-12 had become 大同393 (pending-dataset, O6)."""
    printed = {identity.key(a.member) for a in apps}
    names, ids = defaultdict(list), defaultdict(list)
    for a in apps:
        names[a.case_id] += a.names
        for name in a.names:
            ids[identity.normal_name(name)].append((a.case_id, a.district, state.uid_of(a.member) or ""))
    return [Lost((*m, state.names[m]), state.uid_of(m), tuple(names[m[1]]), tuple(sorted(ids[state.names[m]])))
            for m in state.assigned if m[0] == "application" and m not in printed]
