"""The building authority's 建造執照摘要 open data: the licence of each building of a project (openspec building-licence-numbers,
board step 8v).

The page named a row of the gazette beside 建照核發日期, and that row number changes with each gazette. The number of the licence
does not. The city's date takes no part in the choice: a licence that is found by the date can never disagree with it, and in six
projects the date is the one of the second building (榮星53).

Pure logic first, then the two held files. The files have the form of the use permits (`urtpe/permit_sources.py`), so the parser of a
lot, the names of the sections and the renewal come from there. This module asks nobody: the past years have 91 MB, and a newer
file changes the payload, so only the gazette cycle renews them (`scripts/renew_permit_files.py --files licences`).
"""

from __future__ import annotations

import io
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from urtpe.permit_sources import FilePair, _parse_land_no, permit_date_iso

#: A licence for a building that did not exist: the only kind that the parcels alone can give. 增建, 修建 and 改建 are works on a
#: building that stands, mostly the old one.
NEW_BUILDING = "新建"


@dataclass
class LicenceRecord:
    """One licence. No field of the files says that a licence was cancelled."""

    licence_no: str
    date: str                      # ISO, "" when absent
    kind: str                      # 建造類別
    parcels: list[tuple[str, str, str]] = field(default_factory=list)
    site: float | None = None      # 其他基地面積 + 騎樓基地面積, m² (board step 40: pairs the building with its area)


@dataclass(frozen=True)
class LicenceIndex:
    by_number: dict[str, LicenceRecord]
    by_parcel: dict[tuple[str, str, str], list[LicenceRecord]]


def _parcel(text: str) -> tuple[str, str, str] | None:
    """A lot of a licence. In 20 licences of 信義區 the letter 犂 is lost, and the section reads ？和段. Each of the 14 use permits
    that name one of them writes 犂和段, so the letter comes from a record of the same authority and is no guess (design D4). No
    other lost letter is read."""
    lot = _parse_land_no(text)
    if lot and lot[0] == "信義區" and lot[1].startswith("？和段"):
        return lot[0], "犁" + lot[1][1:], lot[2]
    return lot


def licence_records(source: bytes | Path) -> list[LicenceRecord]:
    """The licences of a file or of an answer of data.taipei. ValueError when it is no licence file.

    One record after the other: as a whole document the past years need 393 MB, and this way 19 MB."""
    records = []
    try:
        for _, el in ET.iterparse(io.BytesIO(source) if isinstance(source, bytes) else source):
            if el.tag != "Data":
                continue
            number = (el.findtext("執照號碼") or "").strip()
            if number and "建字" in number:           # a file of the use permits has the same form
                try:
                    site = round(float(el.findtext("其他基地面積") or "") + float(el.findtext("騎樓基地面積") or ""), 2)
                except ValueError:
                    site = None
                records.append(LicenceRecord(number, permit_date_iso(el.findtext("發照日期") or ""), (el.findtext("建造類別") or "").strip(),
                                             [p for lot in el.iterfind("地段地號/地段號") if (p := _parcel(lot.text or ""))], site))
            el.clear()
    except ET.ParseError as exc:
        raise ValueError("no readable document: %s" % exc) from exc
    if not records:
        raise ValueError("the document holds no building licence")
    return records


def build_licence_index(records: list[LicenceRecord]) -> LicenceIndex:
    by_parcel: dict[tuple[str, str, str], list[LicenceRecord]] = {}
    for r in records:
        for key in dict.fromkeys(r.parcels):
            by_parcel.setdefault(key, []).append(r)
    return LicenceIndex({r.licence_no: r for r in records}, by_parcel)


def project_licences(index: LicenceIndex, parcels: list[tuple[str, str, str]], *, first_approval: str = "",
                     named: list[str] | tuple[str, ...] = (), used: frozenset[str] | set[str] = frozenset()) -> list[dict]:
    """The licences of a project's buildings, in the order of their days: ``no``, ``date``, ``by`` and, when there is one,
    ``replaces``.

    ``named``: the licences that the project's own use permits name. ``used``: those that any use permit names.

    By its parcels a project gets a licence for a new building, issued after its first approval, when it holds at least half of the
    licence's parcels. The licences of a neighbour stand at a third or less (敦化703, 福和165, 南港274)."""
    held = set(parcels)
    ways = {no: "permit" for no in named if no in index.by_number}
    for key in parcels:
        for r in index.by_parcel.get(key, ()):
            if r.kind == NEW_BUILDING and r.date and r.date >= first_approval and 2 * len(held & set(r.parcels)) >= len(set(r.parcels)):
                ways.setdefault(r.licence_no, "parcels")

    found = sorted((index.by_number[no] for no in ways), key=lambda r: (r.date, r.licence_no))
    replaces: dict[str, list[str]] = {}
    for old in found:
        # The same parcels, a later day, and nobody ever got a use permit under the older one: that building was never built
        # (正義187: the construction did not start in time). The next one that was built names it, or else the latest one, so a
        # chain of three has one entry.
        later = [r.licence_no for r in found if r.date > old.date and set(r.parcels) == set(old.parcels)]
        if later and old.licence_no not in used:
            replaces.setdefault(next((no for no in later if no in used), later[-1]), []).append(old.licence_no)
    gone = {no for olds in replaces.values() for no in olds}
    return [{"no": r.licence_no, "date": r.date, "by": ways[r.licence_no], **({"replaces": replaces[r.licence_no]} if r.licence_no in replaces else {})}
            for r in found if r.licence_no not in gone]


# --- the two held files ------------------------------------------------------------------------------------

#: The past years are updated once a year (2026-02-23), the current year each month (measured 2026-12-30, XML, no key).
LICENCE_FILES = FilePair("licences", "2d9396af-863b-496a-9893-0d2f2a8d8b71", "43624c8e-c768-4b3c-93c4-595f5af7a9cb", licence_records,
                         ("licence_no", "date", "kind", "parcels"), "licence")


def load_licence_index(archive_root: str | Path) -> LicenceIndex | None:
    """The index from the two held files, or None when one is absent or cannot be read. It never asks data.taipei for a file and
    makes no folder: the caller then keeps the numbers that the payload holds."""
    records: list[LicenceRecord] = []
    for rid in (LICENCE_FILES.past, LICENCE_FILES.current):
        try:
            records += licence_records(Path(archive_root) / LICENCE_FILES.folder / f"{rid}.xml")
        except (OSError, ValueError) as exc:
            print(f"[WARN] licences: no file for {rid}: {type(exc).__name__}: {exc}", flush=True)
            return None
    return build_licence_index(records)
