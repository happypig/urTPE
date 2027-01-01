"""The building authority's 使用執照摘要 open data — the third witness for
the 使照 date (building-permit-adapter / S15, C5).

The 使照 is issued by 臺北市建築管理工程處; the city platform and the
national page each copy it, and the copies disagree for 22 of 282 projects
holding both (吉林811 2013-09-11 vs 2013-11-12; 榮星306 year; 虎林310
month). A city-API probe cannot decide the disagreements — both portal
values pass the city's own date ordering. The permit record can.

Pure logic (parse / index / match / what a pair of files holds) comes first, then
the two files and their download. The module imports without a network. Only the
gazette cycle replaces a held file (`scripts/renew_permit_files.py`).
"""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from contextlib import nullcontext
from dataclasses import dataclass, field
from http.client import HTTPException
from pathlib import Path
from typing import Callable
from urllib.parse import unquote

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


#: One letter in two forms. The files write 犂和段 in 17 permits, and the gazette and the city's platform write 犁和段. NFKC keeps
#: the two apart. A new pair needs a case that was looked at (permit-section-names D1).
_ONE_LETTER = str.maketrans("犂", "犁")


def section_name(text: str) -> str:
    """The name of a section as the two sources are compared. The files and the keys of a project both go through this."""
    return (text or "").strip().translate(_ONE_LETTER)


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
    return m.group(1), section_name(m.group(2)), f"{m.group(3)}-{sub}" if sub else m.group(3)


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
    issues one permit per area — 懷生931 東區/西區). No overlap → no witness from
    the parcels (榮星306, 德惠573 — the permit sits on parcels the gazette lists
    under another number); `links._attach_own_permits` then asks
    the building licences of the project.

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


def select_permit_lead(permits: list[PermitRecord], city_permit_date: str, city_start_date: str,
                       witness: PermitRecord | None = None) -> PermitRecord | None:
    """The lead among the project's **own** use permits (several-use-permits, board step 8z part 2,
    design D4): the one the page, the graph card and the dashboard read.

    In this order: the permit whose day equals the city's 使照核發日期 when exactly one does (懷生931:
    105使字第0086號, not the 104使字第8588號 of another building that the parcels chose); else the one
    whose 開工日期 equals the city's 開工日期 when exactly one does (the citable D10 rule, extended to
    the own permits); else the witness the parcel match chose; else none — the records alone show
    (萬隆463: two permits share the city's day).

    The lead is not the witness of the disagreement flag: a lead named by the city's own 使照 date
    could not disagree with that date by construction, so `links._flag_permit` reads every own
    permit (design D5). ``city_permit_date`` and ``city_start_date`` are ISO, from the milestone
    source map; the caller orders the permits by day.
    """
    if not permits:
        return None
    if len(permits) == 1:
        return permits[0]
    day = (city_permit_date or "").strip()
    hits = [p for p in permits if day and p.date == day]
    if len(hits) == 1:
        return hits[0]
    start = (city_start_date or "").strip()
    hits = [p for p in permits if start and p.construction_start == start]
    if len(hits) == 1:
        return hits[0]
    return witness if witness in permits else None


# --- the two files (openspec permit-files-renewed, board step 8n) ----------------------------------------
#
# The files were of 2026-11-04 and nothing replaced them, so 玉泉40 had no permit although the authority printed it. The
# danger of a newer file is the change of the year: a current file that starts again with 2027, while the file of the past
# years ends in 2025, would take the permits of 2026 away.

#: How many permit numbers a report names. The count is always complete.
REPORT_LIMIT = 100


def permit_records(body: bytes) -> list[PermitRecord]:
    """The permits of an answer of data.taipei. ValueError when it is no permit file: an error page, a document that breaks
    off, or one without a permit."""
    try:
        records = parse_permit_xml(ET.fromstring(body))
    except ET.ParseError as exc:
        raise ValueError("no readable document: %s" % exc) from exc
    if not records:
        raise ValueError("the document holds no use permit")
    return records


@dataclass(frozen=True)
class FilePair:
    """Two files of data.taipei that belong together: the past years, and the current year, which starts again in January."""

    folder: str                                  # in the archive root
    past: str                                    # the dataset, and the name of the file
    current: str
    read: Callable[[bytes], list]                # the records of an answer; ValueError when it is no such file
    fields: tuple[str, ...]                      # what a record says; the first one is its number
    noun: str


PERMIT_FILES = FilePair("permits", PERMIT_DATASET_HISTORIC, PERMIT_DATASET_CURRENT, permit_records,
                        ("permit_no", "date", "orig_permit", "parcels", "construction_start"), "permit")


def held_facts(*files: list, pair: FilePair = PERMIT_FILES) -> set[tuple[str, str]]:
    """What the files say, as (number, field): the number, and each field that is filled.

    Numbers alone are not enough. When the publisher changes the form of a field, every number stays, the parcels read
    empty, and each project would lose its permit."""
    return {(getattr(r, pair.fields[0]), name) for records in files for r in records for name in pair.fields if getattr(r, name)}


def same_past_file(disposition: str | None, length: str | None, size: int, records: list) -> bool:
    """Is the served file of the past years the held one? The header states the length and, in the file name, the years
    (``Taipei02_90年至114年.xml``); the held file states its last year by its newest entry. Every doubt says no, and then the file
    is loaded: a fault here costs a download and never a permit (past-years-file-unchanged)."""
    name = unquote(disposition or "")
    try:
        name = name.encode("latin-1").decode("utf-8")       # http.client reads raw bytes of a header as latin-1
    except UnicodeError:
        pass
    years = {int(y) for y in re.findall(r"至\s*(\d{2,3})\s*年", name)}
    newest = max((r.date for r in records if re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.date or "")), default="")
    return bool(newest) and years == {int(newest[:4]) - 1911} and (length or "").strip() == str(size)


def fetch_permit_file(rid: str, unless: Callable[[str | None, str | None], bool] | None = None) -> bytes | None:
    """One request to data.taipei. The time limit is the one of a single read, not of the whole download. ``unless`` gets the
    Content-Disposition and the Content-Length; when it says yes, the body is not read and the answer is None."""
    import urllib.request

    with urllib.request.urlopen(PERMIT_DOWNLOAD_URL.format(rid=rid), timeout=120) as resp:
        if unless and unless(resp.headers.get("Content-Disposition"), resp.headers.get("Content-Length")):
            return None
        return resp.read()


def _place(path: Path, body: bytes) -> None:
    """Write beside the file, then replace it in one step: a write that breaks off keeps the old file."""
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_bytes(body)
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


def renew_permit_files(archive_root: str | Path, *, pair: FilePair = PERMIT_FILES, fetch=None, accept_loss=(), write: bool = False,
                       lock=None) -> dict:
    """Ask for newer files of a pair and replace the held ones when no held permit (or licence) is lost.

    Returns ``status`` (``renewed``, ``unchanged``, ``refused`` or ``failed``), ``cause``, ``new`` (how many numbers
    are new), ``numbers`` (at most :data:`REPORT_LIMIT` of them) and ``newest`` (the day of the newest record). It raises
    only what ``lock`` raises: a context manager that is held for the replacement and not for the download.

    The file of the past years has 68 MB (licences: 91 MB) and changes once a year, so it is asked for only when the pair would
    lose a fact without it, and its body is not read when the header shows the held one (:func:`same_past_file`). It takes its place first: a stop between the two leaves more than before, and never less."""
    fetch = fetch or fetch_permit_file
    folder = Path(archive_root) / pair.folder
    paths = {rid: folder / f"{rid}.xml" for rid in (pair.past, pair.current)}
    out = {"status": "failed", "cause": "", "new": 0, "numbers": [], "newest": ""}
    bodies, held = {}, {}
    for rid, path in paths.items():
        try:
            bodies[rid] = path.read_bytes()
            held[rid] = pair.read(bodies[rid])
        except (FileNotFoundError, ValueError):   # absent or damaged: it holds nothing, and a good one replaces it
            held[rid] = []
        except OSError as exc:
            # Another program has it open, for example. Its permits are there: read as absent, they would lose their
            # protection, and a current file that starts again would replace it with the word `renewed`.
            return {**out, "cause": "the held file %s: %s: %s" % (path.name, type(exc).__name__, exc)}
    accepted = set(accept_loss)
    must_stay = {f for f in held_facts(*held.values(), pair=pair) if f[0] not in accepted}
    asked: dict[str, bytes] = {}
    found, same = dict(held), False

    def ask(rid: str, name: str, *unless) -> str:
        try:
            body = fetch(rid, *unless)
            if body is not None:                # None: the held file is the answer
                asked[rid] = body
                found[rid] = pair.read(body)
        except Exception as exc:  # noqa: BLE001 - whatever failed, the held files stay
            return "the file of the %s: %s: %s" % (name, type(exc).__name__, exc)
        return ""

    out["cause"] = ask(pair.current, "current year")
    if not out["cause"] and (not held[pair.past] or must_stay - held_facts(*found.values(), pair=pair)):
        looked = [lambda name, length: same_past_file(name, length, len(bodies[pair.past]), held[pair.past])] if held[pair.past] else []
        out["cause"] = ask(pair.past, "past years", *looked)
        same = not out["cause"] and pair.past not in asked
    if out["cause"]:
        return out

    lost = sorted({no for no, _ in must_stay - held_facts(*found.values(), pair=pair)})
    if lost:
        out["status"] = "refused"
        out["cause"] = "the new files lack %d held %ss or a field of them: %s%s" % (
            len(lost), pair.noun, ", ".join(lost[:5]), " ..." if len(lost) > 5 else "") + (
            "; the file of the past years did not change" if same else "")
        return out

    before, after = ({getattr(r, pair.fields[0]) for records in files.values() for r in records} for files in (held, found))
    new = sorted(after - before)
    out.update(new=len(new), numbers=new[:REPORT_LIMIT],
               newest=max(r.date for records in found.values() for r in records))
    changed = [rid for rid in paths if rid in asked and asked[rid] != bodies.get(rid)]     # past years first
    if changed and write:
        try:
            with lock or nullcontext():
                folder.mkdir(parents=True, exist_ok=True)
                for rid in changed:
                    _place(paths[rid], asked[rid])
        except OSError as exc:                 # Windows refuses to replace a file that another program has open
            return {**out, "cause": "%s: %s" % (type(exc).__name__, exc), "new": 0, "numbers": [], "newest": ""}
    out["status"] = "renewed" if changed else "unchanged"
    return out


def load_permit_index(archive_root: str | Path) -> dict | None:
    """The permit index for this run, from the two held files. It asks data.taipei only for a file that is absent, and
    keeps the answer only when it is a permit file.

    A held file is never replaced here: every rebuild calls this, and a newer file changes the payload. The gazette cycle
    replaces the files (:func:`renew_permit_files`), because it publishes the payload in the same run. Returns None when a
    file is missing or cannot be read: the caller emits without the witness (reported, never fatal, design D1)."""
    root = Path(archive_root) / "permits"
    root.mkdir(parents=True, exist_ok=True)
    records: list[PermitRecord] = []
    for rid in (PERMIT_DATASET_HISTORIC, PERMIT_DATASET_CURRENT):
        dst = root / f"{rid}.xml"
        try:
            if dst.is_file():
                records.extend(permit_records(dst.read_bytes()))
            else:
                body = fetch_permit_file(rid)
                records.extend(permit_records(body))
                _place(dst, body)
        except (OSError, HTTPException, ValueError) as exc:
            print(f"[WARN] permits: no file for {rid}: {type(exc).__name__}: {exc}", flush=True)
            return None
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
    """The 使照 disagreement flags (design D4; several-use-permits D5: one flag per confirming
    permit). The permit is a witness, never a repair: both portal values stay, the flag names the
    value the permit confirms. city/national are the emitted 使照 values (slash-western or ISO
    — normalised here); permits are the project's own PermitRecords (may be empty), in the order
    of their days.

    - both dates present and different:
      each permit matching one value → one flag 使照兩源不一致(城市X/國Y/執照Z證實X-or-Y) per
        permit — 懷生931: 105使字第0011號 confirms the national value, 105使字第0086號 the city's
      every permit matching neither   → 使照兩源不一致(城市X/國Y/執照Z皆不符)
      no permit                       → 使照兩源不一致(城市X/國Y/無執照佐證)
    - one date or agreement: no flag (nothing to disagree with).
    """
    c, n = portal_date_iso(city), portal_date_iso(national)
    if not c or not n or c == n:
        return []
    flags = []
    for p in permits or []:
        if p.date == c:
            flags.append(f"使照兩源不一致(城市{city}/國 {national}/執照{p.permit_no}證實城市值)")
        elif p.date == n:
            flags.append(f"使照兩源不一致(城市{city}/國 {national}/執照{p.permit_no}證實國源值)")
    if flags:
        return flags
    if permits:
        nos = "、".join(p.permit_no for p in permits)
        return [f"使照兩源不一致(城市{city}/國 {national}/執照{nos}皆不符)"]
    return [f"使照兩源不一致(城市{city}/國 {national}/無執照佐證)"]
