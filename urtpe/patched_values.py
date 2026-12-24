"""What the gazette printed where the payload shows a patched value. Pure: records in, a document out.

openspec change patched-value-sidecar (optimization board, O11 part 1, decision O-D7). Three steps
change a value between the PDF and the payload: the API recovery, the cleanser's `auto_fixes` and
the field corrections of the ledger. Each puts a `Patch` on the record, and this module names them
for a reader of the payload. Only an ingest of a PDF can make the document (`urtpe/cli.py`).

The key is the land core of the 案名 and the approval date, **both as the emitted node shows them**,
so that a reader makes it from a node with `identity.approval`. 德惠813-1 is printed with 2017-05-10
and corrected to 2018-05-10: its key has the corrected day, and the printed one is an original. The
correction ledger matches before the patch, so its own key has the printed day.

Not covered: a 地號 cell that the reader completes from another archived gazette. The cut cell is
gone before a record exists (18 cells in the payload of 2026-11-25, none since 2026-12-09).
"""
from __future__ import annotations

from collections import Counter

from urtpe import identity
from urtpe.models import CleanRecord

FILENAME = "patched_values.json"
COVERS = ("recovery", "auto_fix", "ledger")


def _key(record: CleanRecord) -> tuple[str, str]:
    return identity.approval({"case_name": record.name, "land": record.land, "date": record.iso_date})[1:]


def build(records: list[CleanRecord], meta: dict) -> dict:
    """The document of one ingest. `generated_at` is the one of its payload, and a rebuild keeps it
    there, so a reader can see that the two belong together."""
    holders = Counter(_key(r) for r in records)
    entries = []
    for r in records:
        land_core, iso_date = key = _key(r)
        # Two approvals of one unit on one day share a key (two pairs on 2026-12-17): the count
        # tells a reader that the 案名 must decide.
        name = {"land_core": land_core, "iso_date": iso_date, "case_name": r.name, "key_records": holders[key]}
        originals: dict[str, object] = {}
        for p in r.patches:
            original = originals.setdefault(p.field, p.original)
            if p.before != p.new:
                entries.append({**name, "field": p.field, "original": original, "original_recorded": True,
                                "new": p.new, "reason": p.reason, "source": p.source,
                                "date": p.date or meta.get("generated_at", "")})
        # A fix that a later rule notes without its change. Never filled from another field: an
        # empty original is a known one (an empty cell), so "not recorded" needs its own mark.
        known = {p.reason for p in r.patches if p.source == "auto_fix"}
        entries += [{**name, "field": None, "original": None, "original_recorded": False, "new": None,
                     "reason": note, "source": "auto_fix", "date": meta.get("generated_at", "")}
                    for note in r.auto_fixes if note not in known]
    return {
        "schema_version": 1,
        "generated_at": meta.get("generated_at", ""),
        "gazette_id": meta.get("gazette_id", ""),
        "published_date": meta.get("published_date", ""),
        "covers": list(COVERS),
        "entries": entries,
    }
