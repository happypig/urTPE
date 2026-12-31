from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Patch:
    """One application of a patch to one field of a record (patched-value-sidecar, board O11).

    Recorded where it happens, because only there are the printed value, the new one and the reason
    in one place. No emitter names the list, so it reaches neither the payload nor a TSV.
    """

    field: str  # as the emitted node names it: `case_name` and `date`, not `name` and `iso_date`
    original: object  # what the PDF gave for the field
    before: object  # what this patch replaced; an earlier patch can stand between the two
    new: object
    reason: str
    source: str  # "completion", "recovery", "auto_fix" or "ledger"
    date: str = ""  # empty: the ingest that applied it


@dataclass
class RawRecord:
    """One row as re-joined from the PDF, verbatim (no normalization)."""

    recno: int
    date: str
    district: str
    name: str
    land: str
    implementer: str
    planner: str
    parse_error: str = ""
    gazette_id: str = ""
    # The recovery pass's mark for a retained publisher-truncated row (in-memory
    # only: raw.tsv rides the mark in parse_error, no extra column — the
    # flag-less TSV bytes must not change).
    source_fault: str = ""
    # Provenance from a resolved recovery, threaded to the emitted node verbatim.
    recovery: dict = field(default_factory=dict)
    patches: list[Patch] = field(default_factory=list)


@dataclass
class CleanRecord:
    """A record after normalization and field derivation."""

    recno: int
    date: str
    iso_date: str
    ymd: tuple[int, int, int]
    district: str
    district_land: str
    name: str
    name_raw: str
    land: str
    section: str
    first_parcel: str
    parcels: list[str]
    aliases: dict[str, list[str]]
    land_count: Optional[int]
    orig_count: Optional[int]
    named_anchor: str
    area_section: str
    stage: str
    stage_index: int
    track: str
    implementer: str
    planner: str
    auto_fixes: list[str] = field(default_factory=list)
    review_flags: list[str] = field(default_factory=list)
    gazette_id: str = ""
    links: dict = field(default_factory=dict)
    stage_事業計畫: Optional[str] = None
    stage_權利變換: Optional[str] = None
    # The 地號 cell's own section, when it names one. The gazette's 案名 and
    # 地號 columns can disagree about which 段小段 a unit is in (河堤五小段 vs
    # 河堤段五小段), and the city indexes the 地號 column's form. The
    # `section` field stays the 案名's — it is the merge's grouping key — so
    # this field carries the cell's form for the link comparison
    # (bind-the-unplaced-by-searching-the-cell-section, design D3).
    section_land: str = ""
    # Provenance for a recovered publisher-truncated row (recovery pass); rides
    # into the emitted node. Never serialized into the TSVs (positional writers).
    recovery: dict = field(default_factory=dict)
    # national-badge-by-registration (2026-11-12): the resolved 國 binding,
    # computed at graph build and threaded through --from-js reloads (the D6
    # contract: a field the loader drops is lost on the next rebuild).
    national_badges: bool = False
    # joined-node-section-callouts (2026-11-13): the per-case implementation
    # snapshots on a joined node (2+ anchored cases), keyed by case id. Never
    # serialized into the TSVs.
    implementation_by_case: dict = field(default_factory=dict)
    # one-form-for-every-row (O19): the rewards of the cases of this approval, by case number. Only the
    # current approval holds it, because the page shows the rewards of that one only.
    rewards_by_case: dict = field(default_factory=dict)
    # The per-record implementation snapshot (links.py attach); optional.
    implementation: dict = field(default_factory=dict)
    # What the reader's completion, the recovery, the cleanser and the ledger changed on this
    # record, in that order.
    # Empty on a record that was loaded with --from-js: no PDF was read.
    patches: list[Patch] = field(default_factory=list)

    def parcel_set(self) -> set[str]:
        s = set(self.parcels)
        for p, als in self.aliases.items():
            s.add(p)
            s.update(als)
        return s


@dataclass
class Project:
    """A merged project family."""

    project_id: str
    anchor_recno: int
    members: list[CleanRecord]
    borderline: list[tuple[int, int, float]] = field(default_factory=list)


def make_record(
    recno: int,
    date: str,
    district: str,
    name: str,
    land: str,
    implementer: str,
    planner: str,
) -> CleanRecord:
    """Build a bare CleanRecord for unit tests, deriving a valid iso date."""

    from urtpe.cleanse import roc_to_iso

    iso, ymd = roc_to_iso(date)
    return CleanRecord(
        recno=recno,
        date=date,
        iso_date=iso or "",
        ymd=ymd or (0, 0, 0),
        district=district,
        district_land=district,
        name=name,
        name_raw=name,
        land=land,
        section="",
        first_parcel="",
        parcels=[],
        aliases={},
        land_count=None,
        orig_count=None,
        named_anchor="",
        area_section="",
        stage="",
        stage_index=-1,
        track="",
        implementer=implementer,
        planner=planner,
    )