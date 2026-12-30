"""Append-only ledger of manual data corrections.

Replaces dated one-off scripts that patch emitted output in place. Those patches
are lost or silently reverted by the next rebuild, and keying them on 編號 makes
them position-dependent: 編號 is a coordinate within one publication, so a patch
written against 編號 621 lands on a different row once approvals are prepended.

Entries here are keyed on content — the land core of the 案名 plus the printed approval
date (`_finder`) — so a correction travels with its case across publications. Entries are
only ever appended; fixing a wrong correction means appending one that supersedes it,
which keeps the history.

A line that cannot be read stops every reader (stop-on-unreadable-ledger-line). To
go on without it loses a correction, and when the line superseded another entry, it
brings the wrong value back. Only a person can repair the line.
"""

from __future__ import annotations

import datetime as dt
import functools
import json
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from urtpe.models import Patch

# Kept beside the gazette archive, outside the git working tree, for the same
# reason: it is operational history that must outlive any single checkout.
# Overridable by URTPE_LEDGER so a test run cannot append to the live ledger.
DEFAULT_LEDGER_PATH = Path(
    os.environ.get("URTPE_LEDGER")
    or Path(__file__).resolve().parents[2] / "urtpe-gazettes" / "corrections.jsonl"
)

# The land core of the 案名 for each line of the ledger that holds the text of a cell: the 15 lines before 2026-12-30.
# A new line states the land core itself and needs no name here (scripts/ledger_land_cores_20261230.py, stable-ledger-key).
LAND_CORES_PATH = Path(__file__).resolve().with_name("ledger_land_cores.json")      # five test files import urtpe through tests/..

# Fields a correction may set on a CleanRecord.
CORRECTABLE_FIELDS = (
    "track", "stage", "stage_index", "area_section", "implementer", "planner",
    "section", "first_parcel", "land_count", "named_anchor", "name",
    # ledger-date-correction: the ISO approval date. The entry is keyed on the
    # PRINTED day (so it keeps matching on every rebuild); the printed `date`
    # text is never touched, and `ymd` follows the corrected value in apply().
    # First use: recno 986 (德惠段813-1), printed 2017/5/10 for an approval the
    # city dates 2018/05/10.
    "iso_date",
)

# What an ingest keeps of the ledger beside `projects.json` (unmatched-ledger-warning).
OUTCOME_FILENAME = "ledger_outcome.json"

# The emitted node has two of them under another name (patched-value-sidecar).
NODE_FIELD = {"name": "case_name", "iso_date": "date"}

_ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass
class Correction:
    """One manual correction."""

    match_land_core: str
    match_iso_date: str
    field: str
    to: object
    why: str
    by: str
    at: str = ""
    gazette_id: str = ""
    supersedes: str | None = None
    # Removal acceptances let reconciliation proceed when the city has genuinely
    # dropped a record, instead of aborting forever.
    accept_removal: bool = False
    # Merge confirmation (D5, ledger-confirm-merge): names a SECOND record by its
    # content key and states the two belong to one project family, whatever the
    # similarity score. Changes no field of either record — it answers a §6.8
    # merge-candidate flag, it does not invent data.
    confirm_merge: bool = False
    with_land_core: str = ""
    with_iso_date: str = ""

    def __post_init__(self) -> None:
        if not self.at:
            self.at = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        if self.confirm_merge:
            if not self.with_land_core or not self.with_iso_date:
                raise ValueError(
                    "a confirm_merge entry must name the second record "
                    "(with_land_core + with_iso_date)")
            # A confirmation relates two records and sets nothing; its `field`
            # stays empty the way an accept_removal's does.
            return
        if self.field and self.field not in CORRECTABLE_FIELDS and not self.accept_removal:
            raise ValueError(
                f"{self.field!r} is not correctable; expected one of {CORRECTABLE_FIELDS}")
        if self.field == "iso_date":
            # Refuse a typo when the line is written, not on the next rebuild:
            # a calendar day in ISO form, nothing else (no slashes, no ROC form).
            value = self.to if isinstance(self.to, str) else ""
            try:
                if not _ISO_DAY.match(value):
                    raise ValueError
                dt.date.fromisoformat(value)
            except ValueError:
                raise ValueError(
                    f"iso_date correction must be a calendar day as YYYY-MM-DD, got {self.to!r}") from None

    @property
    def key(self) -> tuple[str, str]:
        return (self.match_land_core, self.match_iso_date)

    @property
    def with_key(self) -> tuple[str, str]:
        return (self.with_land_core, self.with_iso_date)

    @property
    def keys(self) -> list[tuple[str, str]]:
        """The records that the entry names: two for a confirmed merge."""
        return [self.key, self.with_key] if self.confirm_merge else [self.key]

    def describe(self) -> str:
        if self.confirm_merge:
            return (f"confirm merge {self.match_land_core} @ {self.match_iso_date} "
                    f"with {self.with_land_core} @ {self.with_iso_date} ({self.why})")
        if self.accept_removal:
            return f"accept removal of {self.match_land_core} @ {self.match_iso_date} ({self.why})"
        return f"{self.match_land_core} @ {self.match_iso_date}: {self.field} -> {self.to!r} ({self.why})"


@dataclass
class LedgerOutcome:
    """What applying the ledger did, for the run report."""

    applied: list[str] = field(default_factory=list)
    unmatched: list[str] = field(default_factory=list)
    # The same entries as data, for the status page: `unmatched` is the text of the run report.
    unmatched_entries: list[dict] = field(default_factory=list)
    superseded: list[str] = field(default_factory=list)
    # Recno pairs a confirmed merge resolved to (both keys matched exactly one
    # record each); merge() unions these before scoring (D5, ledger-confirm-merge).
    confirmed_pairs: list[tuple[int, int]] = field(default_factory=list)

    def report(self) -> str:
        lines = [f"manual corrections applied: {len(self.applied)}"]
        # Name every applied entry: a correction that turns out wrong affects
        # every run until superseded, so the report is where a person sees what
        # moved (and a confirmation names both of its keys).
        for a in self.applied:
            lines.append(f"  - applied: {a}")
        lines.append(f"unmatched corrections: {len(self.unmatched)}")
        for u in self.unmatched:
            lines.append(f"  - unmatched: {u}")
        for s in self.superseded:
            lines.append(f"  - superseded: {s}")
        return "\n".join(lines)


def outcome_document(outcome: LedgerOutcome | None, meta: dict) -> dict:
    """What the ledger did at one ingest of a PDF; None when the ledger was switched off.

    The ingest prints the same, but nobody reads the output of a night that ended well: 萬隆519 was
    two projects from 2026-12-16 to 2026-12-23. `generated_at` is the one of the payload. Only
    `urtpe/cli.py` writes this: the release-diff report applies the ledger to every old gazette,
    where an entry without a row is no fault.
    """
    applied = outcome is not None
    outcome = outcome or LedgerOutcome()
    return {
        "schema_version": 1,
        "generated_at": meta.get("generated_at", ""),
        "gazette_id": meta.get("gazette_id", ""),
        "published_date": meta.get("published_date", ""),
        "ledger_applied": applied,
        "applied": len(outcome.applied),
        "superseded": len(outcome.superseded),
        "unmatched": outcome.unmatched_entries,
    }


def normalize_land(land: str) -> str:
    """Collapse a 地號 cell to a comparable form.

    Line wrapping and punctuation vary between publications of the same parcel list;
    stripping whitespace and the list separators makes two prints of one cell
    comparable without altering either.
    """
    if not land:
        return ""
    text = re.sub(r"\s+", "", land)
    return re.sub(r"[、,，]", "", text)


class UnreadableLedgerError(Exception):
    """The ledger has lines that cannot be read. The message is one line, and all numbers come first: the record of the
    cycle cuts a long reason."""

    def __init__(self, path: Path | str, faults: list[tuple[int, str]]):
        self.faults = faults
        super().__init__("line%s %s of the correction ledger %s cannot be read: %s" % (
            "s" if len(faults) > 1 else "", ", ".join(str(number) for number, _ in faults), path,
            "; ".join("%d (%s)" % (number, " ".join(why.split())) for number, why in faults)))


# What an entry holds beside `to`, which may be of any type. A wrong type would fail later and without a line number,
# and the text "false" would count as a true flag.
_TEXTS = ("match_land_core", "match_iso_date", "field", "why", "by", "at", "gazette_id", "with_land_core", "with_iso_date")
_FLAGS = ("accept_removal", "confirm_merge")


def _entry_of(line: bytes) -> Correction:
    data = json.loads(line.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("it is not an object")
    if data.get("at", "") is None:
        del data["at"]
    for names, kind, word in ((_TEXTS, str, "a text"), (_FLAGS, bool, "true or false")):
        for name in names:
            if name in data and not isinstance(data[name], kind):
                raise ValueError(f"{name} must be {word}, got {data[name]!r}")
    if not isinstance(data.get("supersedes"), (str, type(None))):
        raise ValueError(f"supersedes must be a text or null, got {data['supersedes']!r}")
    return Correction(**data)


def read_ledger(path: Path | str) -> tuple[list[Correction], list[tuple[int, str]]]:
    """The entries, oldest first, and the number and the reason of each line that cannot be read. READ ONLY.

    The file is split at the line feed only: `append` writes a character such as U+2028 inside a text as it is, and
    `str.splitlines` would cut the entry there. The numbers count blank lines too, as an editor does."""
    path = Path(path)
    entries: list[Correction] = []
    faults: list[tuple[int, str]] = []
    if not path.exists():
        return entries, faults
    for number, line in enumerate(path.read_bytes().split(b"\n"), 1):
        if not line.strip():
            continue
        try:
            entries.append(_entry_of(line))
        except json.JSONDecodeError as exc:         # its text names "line 1", a second and wrong number
            faults.append((number, f"character {exc.colno}: {exc.msg}"))
        except (TypeError, ValueError) as exc:      # bad UTF-8 is a ValueError
            faults.append((number, str(exc)))
    return entries, faults


class CorrectionLedger:
    """An append-only JSONL file of :class:`Correction` entries."""

    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path is not None else DEFAULT_LEDGER_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, correction: Correction) -> None:
        """Append one entry on a line of its own. Never changes existing lines."""
        # a hand edit can leave the last line without its end, and two entries on one line are none
        torn = self.path.exists() and self.path.read_bytes()[-1:] not in (b"", b"\n")
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(("\n" if torn else "") + json.dumps(asdict(correction), ensure_ascii=False) + "\n")

    def entries(self) -> list[Correction]:
        """Every entry, oldest first. Raises `UnreadableLedgerError` when a line cannot be read."""
        entries, faults = read_ledger(self.path)
        if faults:
            raise UnreadableLedgerError(self.path, faults)
        return entries

    def effective(self) -> list[Correction]:
        """Entries that are not superseded by a later one."""
        superseded = {e.supersedes for e in self.entries() if e.supersedes}
        return [e for e in self.entries() if e.describe() not in superseded]

    def accepted_removals(self) -> set[tuple[str, str]]:
        """Land-core/date pairs whose removal from the list has been verified."""
        return {e.key for e in self.effective() if e.accept_removal}

    def apply(self, records) -> LedgerOutcome:
        """Apply every effective entry to ``records`` in place.

        ``records`` are ``CleanRecord`` objects, as the cleansing step gives them. An entry
        is applied only when each of its keys fits exactly one record (`_finder`). One that
        fits none, or two and more, is reported and changes nothing: never fatal, because a
        correction for a record that has not been republished yet is normal, and never
        guessed. A field correction was set on every record that matched until 2026-12-30.

        A ``confirm_merge`` entry sets no field: the recno pair of its two records lands on
        ``LedgerOutcome.confirmed_pairs`` for ``merge()`` to union (D5).
        """
        outcome = LedgerOutcome()
        entries = self.effective()
        if not entries:
            return outcome

        # Before the first correction is set: an entry can change the 案名 or the date.
        find = _finder(records)
        plan = [(entry, [find(key) for key in entry.keys]) for entry in entries if not entry.accept_removal]

        def not_applied(entry: Correction, found: list[list], why: str = "") -> None:
            outcome.unmatched.append(entry.describe() + (f" [{why}]" if why else ""))
            outcome.unmatched_entries.append({
                "kind": "confirm_merge" if entry.confirm_merge else "correction",
                "field": entry.field, "to": entry.to, "why": entry.why, "at": entry.at,
                "keys": [{"land": land, "iso_date": iso, "rows": len(rows)} for (land, iso), rows in zip(entry.keys, found)]})

        to_set: dict[int, list[Correction]] = {}
        lost: list[tuple[Correction, list[list]]] = []
        for entry, found in plan:
            if entry.confirm_merge:
                continue
            if len(found[0]) == 1 and hasattr(found[0][0], entry.field):
                to_set.setdefault(id(found[0][0]), []).append(entry)
            else:
                lost.append((entry, found))

        for rec in records:
            for entry in to_set.get(id(rec), ()):
                before = getattr(rec, entry.field)
                setattr(rec, entry.field, entry.to)
                if hasattr(rec, "patches"):
                    # The record was just read from the PDF, so the replaced value is in hand on
                    # every ingest, also for an entry written long ago: a person never supplies it.
                    # The cleanser normalises a 案名 without a note; `name_raw` has the printed one.
                    original = rec.name_raw if entry.field == "name" else before
                    rec.patches.append(Patch(NODE_FIELD.get(entry.field, entry.field), original, before,
                                             entry.to, entry.why, "ledger", entry.at))
                if entry.field == "iso_date" and hasattr(rec, "ymd"):
                    # merge picks the anchor and graph orders members on ymd
                    # (urtpe/merge.py:185, urtpe/graph.py:12), so the tuple
                    # must follow the corrected day or the two views disagree.
                    rec.ymd = tuple(int(part) for part in entry.to.split("-"))
                outcome.applied.append(entry.describe())

        for entry, found in plan:
            if not entry.confirm_merge:
                continue
            counts = [len(rows) for rows in found]
            if counts == [1, 1]:
                a, b = (rows[0].recno for rows in found)
                outcome.confirmed_pairs.append((min(a, b), max(a, b)))
                outcome.applied.append(entry.describe())
            else:
                not_applied(entry, found, "ambiguous: matches %d and %d records" % tuple(counts) if max(counts) > 1
                            else "a named record matches no record in this gazette")

        for entry, found in lost:
            not_applied(entry, found, f"ambiguous: matches {len(found[0])} records" if len(found[0]) > 1 else "")

        # Report the history: every entry a later one superseded (they are in
        # the file, but effective() dropped them — they applied nothing here).
        superseded_describes = {e.supersedes for e in self.entries() if e.supersedes}
        for entry in self.entries():
            if entry.describe() in superseded_describes:
                outcome.superseded.append(entry.describe())
        return outcome


def _land_core(name: str) -> str:
    from urtpe import links          # it loads the browser adapter, and most readers of the ledger need no key

    return links.extract_landcore_from_case_name(name)


@functools.cache
def _named_cells() -> dict[tuple[str, str], str]:
    return {(n["land"], n["iso_date"]): n["land_core"] for n in json.loads(LAND_CORES_PATH.read_text(encoding="utf-8"))}


def _finder(records):
    """`find(key)` gives the records that a key of an entry names. The names of the records are read here, once.

    A record is named by the land core of its 案名 and its printed date. Only a record without a land core (10 of 1,459)
    is named by its cell. The text of a cell is no name: it changed for 17 approvals in nine ingests, where another source
    completed it, and 萬隆519 with 萬隆623 was two projects for that reason (stable-ledger-key).

    The entry states the land core, or it is one of the lines in `LAND_CORES_PATH`. Any other text is matched as a cell. No
    land core is computed from a cell: the first parcel of a cell can be another one than the parcel of the 案名."""
    by_core: dict[tuple[str, str], list] = {}
    by_cell: dict[tuple[str, str], list] = {}
    without_core: dict[tuple[str, str], list] = {}
    for rec in records:
        iso = getattr(rec, "iso_date", "") or ""
        cell, core = normalize_land(getattr(rec, "land", "")), _land_core(getattr(rec, "name", ""))
        by_cell.setdefault((cell, iso), []).append(rec)
        if core:
            by_core.setdefault((core, iso), []).append(rec)
        else:
            without_core.setdefault((cell, iso), []).append(rec)

    def find(key: tuple[str, str]) -> list:
        land, iso = normalize_land(key[0]), key[1]
        core = _named_cells().get((land, iso)) or (land if _land_core(land) == land else "")
        if not core:
            return by_cell.get((land, iso), [])
        return by_core.get((core, iso), []) + without_core.get((land, iso), [])

    return find


def key_from_raw(record) -> tuple[str, str]:
    """Cell and date of a RawRecord or extracted dict: how reconcile compares two gazettes, and what an accepted removal names."""
    from urtpe.extract import to_iso

    land = record.get("land", "") if isinstance(record, dict) else getattr(record, "land", "")
    date = record.get("date", "") if isinstance(record, dict) else getattr(record, "date", "")
    iso = to_iso(date)[0] or ""
    return (normalize_land(land), iso)