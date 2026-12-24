"""One application of the city's district pages, before it is approved. Pure decisions, no I/O.

openspec change application-identity (optimization board, O2). `case_id` is the city's lookup number
for a case and no key: the pages print four of them for two cases each, in two districts. The case
name is no key either: 316 names stand under two or more ids (why was not measured). Together
they are one value for each of the 3,670 rows of 2026-12-23
(`docs/portals/urotpe_district_pages.md` §4).

A conflict is flagged and never repaired: the city corrects its own id (O-D3). Which renewal unit an
application belongs to is a decision of the identity ledger (`urtpe/identity.py`).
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
    """`conflict` holds the other case names that are printed under this `case_id`. `held_as` holds
    the other ids under which a project has this exact name; it is evidence, for a conflict only."""

    application_id: str
    case_id: str
    case_name: str
    rows: tuple[DistrictRow, ...]
    conflict: tuple[str, ...] = ()
    held_as: tuple[str, ...] = ()

    @property
    def member(self) -> identity.Member:
        """Its name in the identity ledger."""
        return identity.application(self.case_id, self.case_name)

    @property
    def status(self) -> str:
        return self.rows[-1].status

    @property
    def under_review(self) -> bool:
        return not self.meeting_label and any(s in self.status for s in UNDER_REVIEW)

    @property
    def ended(self) -> bool:
        return any(s in self.status for s in ENDED)

    @property
    def meeting_label(self) -> bool:
        return identity.is_meeting_label(self.case_name)


def application_id(member: identity.Member) -> str:
    """Computed, not stored: a row is read again each time, and only the unit's uid must last."""
    return "a-" + hashlib.sha256("\n".join(member[1:]).encode("utf-8")).hexdigest()[:10]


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
        grouped.setdefault(identity.application(row.case_id, row.case_name), []).append(row)
    names = defaultdict(list)
    for member, found in grouped.items():
        names[member[1]].append(found[0].case_name)
    held, out, ids = _held_ids(projects), [], {}
    for member, found in grouped.items():
        aid, name = application_id(member), found[0].case_name
        if ids.setdefault(aid, member) != member:
            raise ValueError(f"{aid} names both {ids[aid][1:]} and {member[1:]}")
        others = tuple(n for n in names[member[1]] if n != name)
        out.append(Application(aid, member[1], name, tuple(found), others,
                               tuple(sorted(held[member[2]] - {member[1]})) if others else ()))
    return out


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
    are the case ids that its exact name stands under now, each with its uid or ""."""

    member: identity.Member
    uid: str
    names: tuple[str, ...]
    now_under: tuple[tuple[str, str], ...]


def lost(apps, state: identity.State) -> list[Lost]:
    """The city can correct a name, or the id of a conflict; whether it did is for a person to say.

    Both sides are needed: after a corrected conflict the old id names the OTHER case, and alone that
    reads as if 敦化449-12 had become 大同393 (pending-dataset, O6)."""
    printed = {a.member for a in apps}
    names, ids = defaultdict(list), defaultdict(list)
    for a in apps:
        names[a.case_id].append(a.case_name)
        ids[a.member[2]].append((a.case_id, state.uid_of(a.member) or ""))
    return [Lost(m, state.uid_of(m), tuple(names[m[1]]), tuple(sorted(ids[m[2]])))
            for m in state.assigned if m[0] == "application" and m not in printed]
