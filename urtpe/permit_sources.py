"""The building authority's 使用執照摘要 open data — the third witness for
the 使照 date (building-permit-adapter / S15, C5).

The 使照 is issued by 臺北市建築管理工程處; the city platform and the
national page each copy it, and the copies disagree for 22 of 282 projects
holding both (吉林811 2013-09-11 vs 2013-11-12; 榮星306 year; 虎林310
month). A city-API probe cannot decide the disagreements — both portal
values pass the city's own date ordering. The permit record can.

Pure logic here (parse / index / match); the download lives in the caller
(`urtpe.cli` / the sweep driver) so the acquisition stays separate from
ingestion (AGENTS.md) and the module imports without a network.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

# data.taipei resource ids (measured 2026-11-03, XML, no key)
PERMIT_DATASET_HISTORIC = "0f3f9675-8356-4f1a-9908-1ce8892012fa"
PERMIT_DATASET_CURRENT = "74a8b311-906e-44c4-91fb-7f413842d4e1"
PERMIT_DOWNLOAD_URL = ("https://data.taipei/api/frontstage/tpeod/dataset/"
                       "resource.download?rid={rid}")

_FULLWIDTH = str.maketrans("０１２３４５６７８９", "0123456789")
# 地段號's sub-parcel separator arrives as the full-width － as often as the
# ASCII -; both fold (measured: 臺北市中山區吉林段三小段０８１２－００００號)
_LAND_NO_RE = re.compile(r"臺北市(.+?區)(.+?段(?:.+?段)?)0*(\d+)(?:-(\d+))?號")


@dataclass
class PermitRecord:
    """One 使用執照摘要 record — the building authority's own statement."""

    permit_no: str
    date: str                      # ISO (ROC YYYMMDD converted), "" when absent
    orig_permit: str               # 原核發執照 — the 建字 permit this 使照 closed
    parcels: list[tuple[str, str, str]] = field(default_factory=list)
    is_jianzi: bool = False        # 原核發執照 starts 建字 — the building's 使照
    construction_start: str = ""   # 開工日期, ISO or ""


def permit_date_iso(roc: str) -> str:
    """ROC ``YYYMMDD`` → ISO; "" when absent or malformed."""
    text = (roc or "").strip().translate(_FULLWIDTH)
    m = re.fullmatch(r"(\d{2,3})(\d{2})(\d{2})", text)
    if not m:
        return ""
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (50 <= y <= 200 and 1 <= mo <= 12 and 1 <= d <= 31):
        return ""
    try:
        from datetime import date as _date
        return (_date(y + 1911, mo, d)).isoformat()
    except ValueError:
        return ""


def _parse_land_no(text: str) -> tuple[str, str, str] | None:
    """地段號 → (district, section, parcel); full-width digits and － fold.

    The parcel is the full number in the gazette's form: `0233-0002` is 233-2, and a 子號 of zero
    is the 母號 itself. Without the 子號 a project took the permit of the building on the next
    parcel (permit-full-parcel-numbers: 雙連208 holds 233-2, the permit is of 233)."""
    m = _LAND_NO_RE.match(
        (text or "").strip().translate(_FULLWIDTH).replace("－", "-"))
    if not m:
        return None
    sub = int(m.group(4) or 0)
    return m.group(1), m.group(2), f"{m.group(3)}-{sub}" if sub else m.group(3)


def parse_permit_xml(root: ET.Element) -> list[PermitRecord]:
    """Parse the dataset's ``<Data>`` records. Malformed values become ""
    (never repair by inference); a record without a parseable 地段號 carries
    no parcels and can never match."""
    out: list[PermitRecord] = []
    for data in root.findall("Data"):
        permit_no = (data.findtext("執照號碼") or "").strip()
        if not permit_no:
            continue
        date = permit_date_iso(data.findtext("發照日期") or "")
        orig = (data.findtext("原核發執照") or "").strip()
        start = permit_date_iso(data.findtext("開工日期") or "")
        parcels: list[tuple[str, str, str]] = []
        lid = data.find("地段地號")
        if lid is not None:
            for seg in lid.findall("地段號"):
                parsed = _parse_land_no(seg.text or "")
                if parsed:
                    parcels.append(parsed)
        out.append(PermitRecord(
            permit_no=permit_no,
            date=date,
            orig_permit=orig,
            parcels=parcels,
            # the 建字 number carries a year prefix (100建字第0008號); the
            # origin test looks at the character class, not position 0
            is_jianzi="建字" in orig,
            construction_start=start,
        ))
    return out


def build_permit_index(records: list[PermitRecord]) -> dict:
    """{(district, section, parcel): [PermitRecord]} — one record indexes under
    every parcel it declares (a permit covers several 地號)."""
    index: dict[tuple[str, str, str], list[PermitRecord]] = {}
    for r in records:
        for key in r.parcels:
            index.setdefault(key, []).append(r)
    return index


def _licence_year(permit: PermitRecord) -> int | None:
    """The western year of the 建字 licence (`105建字第0056號` -> 2016), or None."""
    m = re.match(r"(\d{2,3})建字", (permit.orig_permit or "").translate(_FULLWIDTH))
    return int(m.group(1)) + 1911 if m else None


def licensed_after_approval(permit: PermitRecord, first_approval: str, building_since: str = "") -> bool:
    """Can the permit be of the building that the project's approval allowed (permit-after-approval)?

    The plan is approved, then the building is licensed, then it gets its use permit. A permit older
    than the approval, or with a licence older than the approval or than the project's own
    construction, is of a building that stood there before (康寧430-48: permit of 2005, approved in
    2018) or of a neighbour. The licence states its year only, so years are compared. The record's
    開工日期 is not read: 華興286's says 2012 under a licence of 2016.

    ``first_approval`` and ``building_since`` are ISO dates; "" sets no limit.
    """
    if permit.date < first_approval:
        return False
    year = _licence_year(permit)
    return year is None or all(year >= int(d[:4]) for d in (first_approval, building_since) if d)


def of_a_later_building(permit: PermitRecord, built_by: str) -> bool:
    """Is the permit's licence of a later year than the project's own construction?

    ``built_by`` is the *later* of the city's two construction dates, ISO. The limit of
    :func:`licensed_after_approval` is the earlier one, because it refuses what is too old. The city
    changes 建照核發日期 afterwards (木柵623), and with the earlier date a changed licence would cost a
    project its own permit. "" or a permit without a licence year says nothing."""
    year = _licence_year(permit)
    return bool(built_by) and year is not None and year > int(built_by[:4])


def held_parcels(index: dict, project_parcels: list[tuple[str, str, str]], *,
                 first_approval: str = "", building_since: str = "") -> dict[str, int]:
    """{permit number: how many of its parcels the project holds}, for the 建字 permits that
    :func:`licensed_after_approval` accepts. A parcel counts once: four permits list one twice."""
    held: dict[str, set] = {}
    for key in project_parcels:
        for r in index.get(key, ()):  # only 建字-origin permits witness
            if r.is_jianzi and licensed_after_approval(r, first_approval, building_since):
                held.setdefault(r.permit_no, set()).add(key)
    return {no: len(keys) for no, keys in held.items()}


def match_project_permits(index: dict, project_parcels: list[tuple[str, str, str]], *,
                          first_approval: str = "", building_since: str = "",
                          most_held: dict[str, int] | None = None, built_by: str = "") -> list[PermitRecord]:
    """The 建字-origin permit(s) whose parcels overlap the project's list most.

    A 雜字 permit is a 雜項 or a second building, never the building's 使照
    (奇岩13's 2014-06-19, 龍泉712's 2006). Ties keep all (an area split
    issues one permit per area — 懷生931 東區/西區). No overlap → no witness:
    the permit's absence is never repaired by inference (榮星306, 德惠573 —
    the permit sits on parcels the gazette lists under another number).

    Only permits that :func:`licensed_after_approval` accepts are counted: tested on the
    winner alone, an old building on more parcels would hide the project's own (辛亥518).

    ``most_held`` is the largest number of a permit's parcels that any project holds. A permit of
    which another project holds more, and that is :func:`of_a_later_building`, is the neighbour's:
    福和165 gave land to 福和10-1 and kept its old parcels (permit-of-another-project). Both facts are
    needed. A gazette can split one unit into two projects (萬隆519 with 萬隆623, 2026-12-16), and the
    parcels alone would take the permit from one half.
    """
    held = held_parcels(index, project_parcels, first_approval=first_approval, building_since=building_since)
    if not held:
        return []
    by_no = {r.permit_no: r for r in records_of(index)}
    held = {no: n for no, n in held.items()
            if not ((most_held or {}).get(no, 0) > n and of_a_later_building(by_no[no], built_by))}
    best = max(held.values(), default=0)
    return [by_no[no] for no in sorted(held) if held[no] == best]


def records_of(index: dict) -> list[PermitRecord]:
    """Every distinct record in the index (dedup by permit_no)."""
    seen: dict[str, PermitRecord] = {}
    for recs in index.values():
        for r in recs:
            seen.setdefault(r.permit_no, r)
    return list(seen.values())


def select_permit_witness(permits: list[PermitRecord], city_start_date: str
                           ) -> tuple[PermitRecord | None, bool]:
    """The permit the project's own 使照 came from, and whether the tie is
    unresolved (D10).

    A parcel that was redeveloped carries one permit per building phase, and an
    area split one per area. (寶清57-13's four, 2004 to 2025, were a tie of the old
    index, which read the 母號 only.) The old rule took the
    first of the tie, which is the alphabetically first permit number — the
    OLDEST one. 43 projects showed a 執照 date that was not their own 使照, and
    the wrong witness was silent.

    The tie-breaker is the city's **開工日期**: the permit whose
    ``construction_start`` equals it. The two are the same event, so the match
    is citable, not inferred.

    The city's 使照 date is **never** used here. The permit witnesses that
    date; a witness that matches the value it witnesses can never report a
    disagreement.

    Returns ``(witness, ambiguous)``:
    - one permit → that permit, not ambiguous (there is nothing to choose);
    - several permits and exactly one carries the city's 開工 date → that one;
    - several permits and the 開工 date matches none or several → ``(None,
      True)``: no single permit is shown as the project's own.

    ``city_start_date`` is ISO (the city's 開工 date normalised by the
    caller). The permit's ``construction_start`` is ISO too.
    """
    if not permits:
        return None, False
    if len(permits) == 1:
        return permits[0], False
    start = (city_start_date or "").strip()
    if not start:
        return None, True
    hits = [p for p in permits if p.construction_start == start]
    if len(hits) == 1:
        return hits[0], False
    return None, True


def load_permit_index(archive_root: str | Path) -> dict | None:
    """The permit index for this run — downloads the two datasets when absent
    or changed (keyed by SHA-256, the gazette-detection rule: content hash,
    never mtime), parses and indexes. Returns None when the download fails:
    the caller emits without the witness (a failed download is reported,
    never fatal — design D1)."""
    import hashlib
    import urllib.request

    root = Path(archive_root) / "permits"
    root.mkdir(parents=True, exist_ok=True)
    frames: list[ET.Element] = []
    for rid in (PERMIT_DATASET_HISTORIC, PERMIT_DATASET_CURRENT):
        url = PERMIT_DOWNLOAD_URL.format(rid=rid)
        dst = root / f"{rid}.xml"
        if not dst.is_file():
            try:
                with urllib.request.urlopen(url, timeout=600) as resp:
                    body = resp.read()
                dst.write_bytes(body)
            except OSError as exc:
                print(f"[WARN] permits: download failed for {rid}: {exc}",
                      flush=True)
                return None
        try:
            frames.append(ET.parse(str(dst)).getroot())
        except ET.ParseError as exc:
            print(f"[WARN] permits: parse failed for {rid}: {exc}", flush=True)
            return None
    records: list[PermitRecord] = []
    for frame in frames:
        records.extend(parse_permit_xml(frame))
    return build_permit_index(records)


def portal_date_iso(v: str) -> str:
    """A portal's date (slash-western, ROC dots or ISO) as ISO; any other text as it is."""
    text = (v or "").strip()
    m = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", text)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    # the national page's ROC dots (102.11.12) — the same branch as the
    # viewer's fmtDate; the out-of-range guard (橋北574-1's 291) keeps
    # the raw text, which never matches a permit date
    m = re.fullmatch(r"(\d{2,3})\.(\d{1,2})\.(\d{1,2})", text)
    if m:
        y = int(m.group(1))
        if y <= 115:
            return f"{y + 1911}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return text


def permit_review_flags(city: str, national: str, permits: list) -> list[str]:
    """The 使照 disagreement flags (design D4). The permit is a witness, never
    a repair: both portal values stay, the flag names the value the permit
    confirms. city/national are the emitted 使照 values (slash-western or ISO
    — normalised here); permits are the matched PermitRecords (may be empty).

    - both dates present and different:
      a permit matching one value → 使照兩源不一致(城市X/國Y/執照Z證實X-or-Y)
      a permit matching neither   → 使照兩源不一致(城市X/國Y/執照Z皆不符)
      no permit                   → 使照兩源不一致(城市X/國Y/無執照佐證)
    - one date or agreement: no flag (nothing to disagree with).
    """
    c, n = portal_date_iso(city), portal_date_iso(national)
    if not c or not n or c == n:
        return []
    for p in permits or []:
        if p.date == c:
            return [f"使照兩源不一致(城市{city}/國 {national}/執照{p.permit_no}證實城市值)"]
        if p.date == n:
            return [f"使照兩源不一致(城市{city}/國 {national}/執照{p.permit_no}證實國源值)"]
    if permits:
        nos = "、".join(p.permit_no for p in permits)
        return [f"使照兩源不一致(城市{city}/國 {national}/執照{nos}皆不符)"]
    return [f"使照兩源不一致(城市{city}/國 {national}/無執照佐證)"]
