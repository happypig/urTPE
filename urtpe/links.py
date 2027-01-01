"""Official link discovery adapter: crawls national portal and Taipei platform,
joins by land-identity core, scrapes timelines, and attaches to projects."""

from __future__ import annotations

import asyncio
import copy
import html.parser
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from itertools import combinations
from pathlib import Path
from typing import Optional

from urtpe import answers
from urtpe.answers import APPROVAL_FIELDS as _APPROVAL_FIELDS
from urtpe.answers import TERMINAL_SCHEDULES
from urtpe.building_licences import project_licences
from urtpe.models import CleanRecord, Project
from urtpe.permit_sources import (
    build_permit_index,
    held_parcels,
    match_project_permits,
    portal_date_iso,
    parse_permit_xml,
    permit_review_flags,
    records_of,
    section_name,
    select_permit_lead,
    select_permit_witness,
)
from urtpe.taipei_playwright import TaipeiPlaywrightSearcher, TaipeiSearchResult


# ──────────────────────────────────────────────────────────────────────────────
# HTML Parsing (stdlib html.parser)
# ──────────────────────────────────────────────────────────────────────────────

class SearchResultParser(html.parser.HTMLParser):
    """Parse national portal search results to extract view IDs."""

    def __init__(self):
        super().__init__()
        self.in_result_row = False
        self.in_link = False
        self.link_href = ""
        self.view_ids = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "tr":
            self.in_result_row = True
        elif tag == "a" and self.in_result_row:
            href = attrs_dict.get("href", "")
            if "/view/" in href:
                self.in_link = True
                self.link_href = href

    def handle_endtag(self, tag):
        if tag == "tr":
            self.in_result_row = False
        elif tag == "a" and self.in_link:
            self.in_link = False
            m = re.search(r"/view/(\d+)", self.link_href)
            if m:
                self.view_ids.append(m.group(1))
            self.link_href = ""


class ListPageParser(html.parser.HTMLParser):
    """Parse national portal list pages to extract all case entries."""

    def __init__(self):
        super().__init__()
        self.entries = []
        self.has_next_page = False
        self._in_table = False
        self._in_row = False
        self._in_cell = False
        self._current_cell = 0
        self._row_data = {}
        self._cell_buffer = ""

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "table":
            self._in_table = True
        elif tag == "tr" and self._in_table:
            self._in_row = True
            self._current_cell = 0
            self._row_data = {}
        elif tag == "td" and self._in_row:
            self._in_cell = True
            self._cell_buffer = ""
        elif tag == "a" and self._in_row and self._in_cell:
            href = attrs_dict.get("href", "")
            if "/view/" in href:
                m = re.search(r"/view/(\d+)", href)
                if m:
                    self._row_data["view_id"] = m.group(1)
        elif tag == "a" and not self._in_table:
            href = attrs_dict.get("href", "")
            if "page=" in href:
                self.has_next_page = True

    def handle_endtag(self, tag):
        if tag == "table":
            self._in_table = False
        elif tag == "tr" and self._in_row:
            self._in_row = False
            if "view_id" in self._row_data:
                self.entries.append(self._row_data)
        elif tag == "td" and self._in_cell:
            self._in_cell = False
            text = self._cell_buffer.strip()
            if text:
                if self._current_cell == 0:
                    pass
                elif self._current_cell == 1:
                    self._row_data["approval_date"] = text
                elif self._current_cell == 2:
                    self._row_data["title"] = text
                elif self._current_cell == 3:
                    self._row_data["implementer"] = text
                elif self._current_cell == 4:
                    self._row_data["method"] = text
            self._current_cell += 1
            self._cell_buffer = ""

    def handle_data(self, data):
        if self._in_cell:
            self._cell_buffer += data


class ViewPageParser(html.parser.HTMLParser):
    """Parse national portal view page for 縣市政府案件連結 and 推動歷程.

    推動歷程 lives in a 項目/日期-headed table. Older portal builds rendered it
    inside display:none boxes (handled by the legacy text path); the current
    site serves it as visible static rows, so row-level parsing is the
    primary path.
    """

    ROC_DATE_RE = re.compile(r"^\d{2,3}(?:\.\d{2}){2}$")

    def __init__(self):
        super().__init__()
        self.case_ids = []
        self.tuidui_history = {}
        self._in_data_table = False
        self._in_hidden_table = False
        self._in_td = False
        self._tds = []
        self._current_table_text = ""
        self._in_milestone_table = False
        self._cell_active = False
        self._cell_buf = ""
        self._row_tds: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "div":
            cls = attrs_dict.get("class", "")
            style = attrs_dict.get("style", "")
            if "data_table_box" in cls:
                self._in_data_table = True
                self._tds = []
                self._current_table_text = ""
                self._in_hidden_table = "display:none" in style.replace(" ", "")
        elif tag == "table":
            self._in_milestone_table = False
        elif tag == "tr":
            self._row_tds = []
        elif tag == "a" and self._in_data_table:
            href = attrs_dict.get("href", "")
            if "case_id=" in href:
                m = re.search(r"case_id=(\d+)", href)
                if m:
                    self.case_ids.append(m.group(1))
        elif tag in ("td", "th"):
            self._cell_active = True
            self._cell_buf = ""
            if self._in_data_table:
                self._in_td = True

    def handle_endtag(self, tag):
        if tag == "div" and self._in_data_table:
            self._in_data_table = False
            if self._in_hidden_table:
                self._process_tuidui_table()
            self._tds = []
            self._in_hidden_table = False
            self._current_table_text = ""
        elif tag == "table":
            self._in_milestone_table = False
        elif tag == "tr":
            self._process_row()
        elif tag in ("td", "th"):
            if self._cell_active:
                text = self._cell_buf.strip()
                if text:
                    self._row_tds.append(text)
            self._cell_active = False
            self._in_td = False

    def handle_data(self, data):
        if self._cell_active:
            self._cell_buf += data
        if self._in_data_table:
            self._current_table_text += data
            if self._in_td:
                text = data.strip()
                if text:
                    self._tds.append(text)

    def _process_row(self):
        if not self._row_tds:
            return
        cells = self._row_tds
        self._row_tds = []
        if len(cells) == 2 and cells[0] == "項目" and cells[1] == "日期":
            self._in_milestone_table = True
            return
        if not self._in_milestone_table or len(cells) < 2:
            return
        label, value = cells[0], cells[1]
        if label == "備註" or not value:
            return
        if self.ROC_DATE_RE.match(value) and label not in self.tuidui_history:
            self.tuidui_history[label] = value

    def _process_tuidui_table(self):
        text = self._current_table_text
        pattern = r"(事業計畫申請日期|事業計畫核定日期|權利變換計畫申請日期|權利變換計畫核定日期|概要申請日期|概要核定日期)\s+([\d\.]+)"
        for match in re.finditer(pattern, text):
            label, value = match.groups()
            self.tuidui_history[label] = value


class TaipeiCaseParser(html.parser.HTMLParser):
    """Parse Taipei platform case page for 階段辦理過程."""

    def __init__(self):
        super().__init__()
        self.in_data2 = False
        self.stages = {}
        self._buffer = ""

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "div" and attrs_dict.get("id") == "data2":
            self.in_data2 = True

    def handle_endtag(self, tag):
        if tag == "div" and self.in_data2:
            self.in_data2 = False
            self._flush_buffer()

    def handle_data(self, data):
        if not self.in_data2:
            return
        self._buffer += data + "\n"

    def _flush_buffer(self):
        if not self._buffer:
            return
        text = self._buffer.strip()
        for line in text.split("\n"):
            line = line.strip()
            if not line:
                continue
            date_match = re.search(r"(\d{4}/\d{2}/\d{2}|\d{3}\.\d{2}\.\d{2})$", line)
            if date_match:
                date = date_match.group(1)
                label = line[:date_match.start()].strip()
                if label:
                    self.stages[label] = date
        self._buffer = ""


# ──────────────────────────────────────────────────────────────────────────────
# Core Discovery Logic
# ──────────────────────────────────────────────────────────────────────────────

SEARCH_URL = "https://twur.nlma.gov.tw/zh/urban/rebuild/0"
VIEW_URL_BASE = "https://twur.nlma.gov.tw/zh/urban/rebuild/view/"
TAIPEI_CASE_URL_BASE = "https://gis.uro.taipei/r_progress_detail.aspx?case_id="

# Browser-like headers to avoid WAF blocking
BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}


@dataclass
class DiscoveryResult:
    """Result of discovering links for one project."""
    project_id: str
    land_core: str
    twur_view_id: Optional[str] = None
    twur_url: str = ""
    city_case_ids: list[str] = field(default_factory=list)
    national_milestones: dict[str, str] = field(default_factory=dict)
    taipei_milestones: dict[str, str] = field(default_factory=dict)
    # Per-case milestone timelines: {case_id: {label: date}} — retained so node
    # links can be anchored by 核定日期 instead of list position.
    case_milestones: dict[str, dict[str, str]] = field(default_factory=dict)
    # Label → winning case_id from the stage merge (the latest date wins), so slot
    # provenance (建照核發日期 included) is provable at the viewer.
    milestones_source: dict[str, str] = field(default_factory=dict)
    # Per-case 執行階段 (third.ashx) / 獎勵資料 (fourth.ashx) payloads.
    implementation: dict[str, dict[str, str]] = field(default_factory=dict)
    rewards: dict[str, dict[str, str]] = field(default_factory=dict)
    # §6.8 fragment evidence: {case_id: case_name} — cases the platform
    # returned for this family's parcel search but the name guard rejected.
    search_rejected: dict[str, str] = field(default_factory=dict)
    # Harvested candidate names {case_id: case_name} — kept candidates from the
    # platform search response; enables landcore similarity and virtual-node
    # stage/track derivation for orphans without a PDF record.
    candidate_names: dict[str, str] = field(default_factory=dict)
    # Per-case schedule from the search response (已核准/已駁回/自行撤回/已失效/
    # 審查中/施工中) — explains each case's state and why a project whose cases
    # were all rejected/withdrawn/lapsed has no national-portal page (§6.14).
    case_schedules: dict[str, str] = field(default_factory=dict)
    # Case_ids extracted from this project's own national view page 相關連結 —
    # identity-verified by the portal itself, exempt from the landcore
    # similarity gate in ghost creation (parcel-less case names score 0.0).
    view_verified_case_ids: list[str] = field(default_factory=list)
    # supersede-headerless-cases-and-discover-new-ids D3: the case header
    # (基本資料 目前辦理情形, get_project168_top NAME) the last refresh read per
    # case, so the offline selector can see a 無 case; and {old: new} for a case
    # the city re-filed under a new id (11211211 → 11409026).
    case_headers: dict[str, str] = field(default_factory=dict)
    superseded_by: dict[str, str] = field(default_factory=dict)
    # §8 viewer-UX (reject-foreign-view-cases): the header row's CASE_NAME —
    # the city's own case name, distinct from the NAME state field — persisted
    # per case, so the view-verified verification and the offer step can decide
    # offline after the run.
    case_case_names: dict[str, str] = field(default_factory=dict)
    # §8: view-verified ids the city's own case name rejected
    # {case_id: {reason, shape, label_ok, city_ok}} — named, never dropped
    # silently (the truncated-records rule).
    view_rejected: dict[str, dict] = field(default_factory=dict)
    # §8: rejected ids this project ADOPTED from their wrong holder
    # {case_id: source_project_id} — the offer step's provenance record.
    adopted_from_view: dict[str, str] = field(default_factory=dict)
    # label-by-own-name (C10): the national page's own 案名 — the <title>'s
    # project name. The portal names the project by its first 擬訂 case; the
    # viewer labels 國 with it (452 of 632 projects showed the wrong name under
    # the current-node rule). Parsed from the cached view.html, no request.
    twur_name: str = ""
    # section8-gate-anchor-parcel-drift D2: the unit's own parcels (its 地號
    # cell). The §8 gate needs them to tell a case of this unit that the 案名
    # starts at another parcel (華中247: cell starts 247, 案名 names 201-2、352,
    # land cores score 0.45) from a foreign case. Six scripts call
    # refresh_project and only one passes the parcel list in its search key, so
    # the cache is the one place every call path reaches. Empty = no evidence:
    # the land-core rule alone decides, as before.
    own_parcels: list[str] = field(default_factory=list)
    # unit-sibling-id-walk: ids the unit-level sibling walk probed and did not
    # add, {case_id: "none" | "other_unit"}. A later walk issues no request for
    # a recorded id. A failed request is never recorded. Append-only; the gate
    # and the viewer do not read it.
    sibling_probed: dict[str, str] = field(default_factory=dict)
    # unit-count-rule: the parcel counts the unit declared at every approval (each
    # record's land_count and orig_count), sorted distinct. The §8 gate's
    # own-parcel form needs them: a case names the unit's parcel and a count, and
    # the count must be one the unit had at SOME approval (F7). Required input,
    # like own_parcels: discovery writes it on both paths, the backfill covers old
    # caches, and an empty list is a named report state (view_gate_no_counts).
    own_counts: list[int] = field(default_factory=list)
    # remove-foreign-cases: cases this project held and lost to the project they belong to,
    # {case_id: {name, owner, removed}}. Every join site treats a recorded id as known, or
    # the first-parcel search would add 大龍265-7's six neighbour cases again each night.
    foreign_cases: dict[str, dict] = field(default_factory=dict)
    status: str = "unresolved"  # resolved, unresolved, multi-case, error
    error: str = ""


def build_land_core_key(record: CleanRecord) -> str:
    """Build land-identity core key from a CleanRecord.
    Uses district + section + first_parcel + land_count (or orig_count).
    Format: {district}{section}{first_parcel}地號等{count}筆"""
    parts = []
    if record.district_land:
        parts.append(record.district_land)
    if record.section:
        parts.append(record.section)
    core = "".join(parts)
    if record.first_parcel:
        core += record.first_parcel
    count = record.land_count or record.orig_count
    if count:
        core += f"地號等{count}筆"
    return core


# ── who answered (last-asked-record) ────────────────────────────────────────
# "No exception" is not "answered": a stored page is returned without a request, the city adapters read a block page
# as "no data", and a test double opens no connection. So the two functions that open a connection
# (`fetch_url`, `_post_taipei_api`) count the answers, and an adapter counts a reply that is no answer of the
# service. The adapters keep their signatures and their return values.

class Heard:
    """What the portals said while a block of code asked them. An empty answer is an answer."""

    def __init__(self):
        self.answered = self.missed = 0

    @property
    def complete(self) -> bool:
        return self.answered > 0 and not self.missed


_LISTENERS: list[Heard] = []


@contextmanager
def listening(heard: Heard):
    """Count the requests of this block in ``heard``. Of two nested blocks, the inner one counts."""
    _LISTENERS.append(heard)
    try:
        yield heard
    finally:
        _LISTENERS.pop()


def count_answer(answered: bool) -> None:
    """For the code that reads a reply: ``False`` when it is a block page and no answer of the service."""
    if _LISTENERS:
        if answered:
            _LISTENERS[-1].answered += 1
        else:
            _LISTENERS[-1].missed += 1


def _note_answers(cache_dir, project_id: str, heard: dict[str, Heard], since: str, left_out=()) -> None:
    """Write the time of every source that answered completely. Call it after the cache is saved."""
    answers.note(resolve_cache_dir(Path(cache_dir), project_id),
                 [s for s, h in heard.items() if h.complete and s not in left_out], since)


_PACE: Optional[dict] = None


@contextmanager
def paced(seconds: float, clock=time.monotonic, sleep=None):
    """Keep ``seconds`` between the end of one request and the start of the next one, to either portal. It works where
    the connection is opened, so it covers a retry and every form of a search (last-asked-record D6)."""
    global _PACE
    before, _PACE = _PACE, {"seconds": seconds, "clock": clock, "sleep": sleep or time.sleep, "last": None, "paused": 0.0}
    try:
        yield
    finally:
        _PACE = before


@contextmanager
def _one_request():
    pace = _PACE
    if pace and pace["last"] is not None:
        wait = pace["last"] + pace["seconds"] - pace["clock"]()
        if wait > 0:
            pace["sleep"](wait)
            pace["paused"] += wait
    try:
        yield
    finally:
        if pace:
            pace["last"] = pace["clock"]()


def _paused() -> float:
    """The seconds that ``paced`` waited so far. A limit on the city's time must not count them."""
    return _PACE["paused"] if _PACE else 0.0


def _url_copy(cache_dir: Path, url: str) -> Path:
    return Path(cache_dir) / (re.sub(r"[^a-zA-Z0-9]", "_", url) + ".html")


def fetch_url(url: str, cache_dir: Optional[Path] = None, fresh: bool = False, max_retries: int = 3) -> str:
    """Fetch URL with optional caching and retry with exponential backoff."""
    if cache_dir:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_file = _url_copy(cache_dir, url)
        if not fresh and cache_file.exists():
            return cache_file.read_text(encoding="utf-8")

    last_exception = None
    for attempt in range(max_retries + 1):
        try:
            req = urllib.request.Request(url, headers=BROWSER_HEADERS)
            with _one_request(), urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                # Handle gzip/deflate compression (servers honour our
                # Accept-Encoding header and may reply compressed).
                if raw[:2] == b"\x1f\x8b":  # gzip magic bytes
                    import gzip
                    import io
                    raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
                elif raw[:1] == b"\x1f" or resp.headers.get("Content-Encoding") == "deflate":
                    import zlib
                    raw = zlib.decompress(raw)
                html = raw.decode("utf-8", errors="replace")

            if cache_dir:
                cache_file.write_text(html, encoding="utf-8")
            count_answer(True)
            return html

        except (ConnectionResetError, TimeoutError, urllib.error.URLError, OSError) as e:
            last_exception = e
            if attempt < max_retries:
                wait_time = 2 ** attempt  # 1s, 2s, 4s
                time.sleep(wait_time)
            else:
                count_answer(False)
                raise

    raise last_exception


def extract_view_id_from_search(html: str) -> Optional[str]:
    """Parse search results HTML, return view_id if unique hit, else None."""
    parser = SearchResultParser()
    parser.feed(html)
    if len(parser.view_ids) == 1:
        return parser.view_ids[0]
    return None


def extract_case_ids_from_view(html: str) -> list[str]:
    """Parse view page HTML for 縣市政府案件連結 case_ids."""
    parser = ViewPageParser()
    parser.feed(html)
    return parser.case_ids


def extract_tuidui_history_from_view(html: str) -> dict[str, str]:
    """Parse view page for 推動歷程 timeline."""
    parser = ViewPageParser()
    parser.feed(html)
    return parser.tuidui_history


def extract_taipei_stage_process(html: str) -> dict[str, str]:
    """Parse Taipei case page for 階段辦理過程."""
    parser = TaipeiCaseParser()
    parser.feed(html)
    return parser.stages


# Fallback mapping file path — the single definition (P2.3): urtpe/cli.py imports
# this constant rather than hardcoding a second copy. Resolved from the repository
# root, not the CWD, so a clone in any working directory finds the tracked file.
FALLBACK_MAPPING_FILE = Path(__file__).resolve().parents[1] / "data" / "taipei_case_ids.json"


def load_fallback_mapping() -> dict:
    """Load fallback case_id mappings from JSON file."""
    try:
        return json.loads(FALLBACK_MAPPING_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def build_portal_index(cache_dir: Path, fresh: bool = False) -> list[dict]:
    """Crawl all list pages and build the portal index.
    Returns list of index entries: {core, view_id, title, implementer, approval_date}."""
    index_file = cache_dir / "portal_index.json"
    if not fresh and index_file.exists():
        previous = load_portal_index(cache_dir)
        if previous:
            print(f"[INFO] portal index cached: {len(previous)} entries",
                  file=sys.stderr)
        return previous

    index_entries = []
    previous_size = 0
    if index_file.exists():
        try:
            previous_size = len(json.loads(index_file.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            previous_size = 0
    page = 1
    base_url = "https://twur.nlma.gov.tw/zh/urban/rebuild/0"

    while True:
        params = {"city_id": "2", "page": str(page)}
        url = f"{base_url}?{urllib.parse.urlencode(params)}"
        try:
            html = fetch_url(url, cache_dir, fresh)
        except Exception as e:
            break

        parser = ListPageParser()
        parser.feed(html)

        if not parser.entries:
            break

        for entry in parser.entries:
            title = entry.get("title", "")
            from urtpe.cleanse import parse_name_id
            district, section, parcel, count = parse_name_id(title)
            if district and section and parcel:
                core_parts = [district, section]
                core = "".join(core_parts)
                core += parcel
                if count:
                    core += f"地號等{count}筆"
            else:
                core = title.replace("擬訂", "").replace("臺北市", "").replace("土地都市更新事業計畫及權利變換計畫案", "").replace("土地都市更新事業計畫案", "").replace("土地都市更新權利變換計畫案", "").strip()

            index_entries.append({
                "core": core,
                "view_id": entry["view_id"],
                "title": entry["title"],
                "implementer": entry.get("implementer", ""),
                "approval_date": entry.get("approval_date", ""),
            })

        if not parser.has_next_page:
            break

        page += 1
        time.sleep(0.5)

    save_portal_index(cache_dir, index_entries)
    # Completeness signal (P3.3): a WAF-shortened crawl silently saves a smaller
    # index — the only reachability path for the older identities. A big drop is
    # reported loudly; the caller decides whether to proceed.
    if previous_size and len(index_entries) < previous_size * 0.8:
        print(f"[WARN] portal index shrank: {len(index_entries)} entries vs "
              f"{previous_size} before — the crawl was likely cut short (WAF). "
              f"Re-run --fresh or investigate before trusting portal joins.",
              file=sys.stderr)
    return index_entries


def load_portal_index(cache_dir: Path) -> list[dict]:
    """Load portal index from JSON file."""
    index_file = cache_dir / "portal_index.json"
    try:
        return json.loads(index_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def save_portal_index(cache_dir: Path, index: list[dict]) -> None:
    """Save portal index to JSON file."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    index_file = cache_dir / "portal_index.json"
    index_file.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")


def lookup_in_portal_index(core: str, index: list[dict]) -> Optional[str]:
    """Look up a land core in the portal index.
    Returns view_id if unique match, None if 0 or >1 matches."""
    matches = [e for e in index if e["core"] == core]
    if len(matches) == 1:
        return matches[0]["view_id"]
    return None


def build_index_multimap(index: list[dict]) -> dict[str, list[dict]]:
    multimap: dict[str, list[dict]] = {}
    for entry in index:
        multimap.setdefault(entry["core"], []).append(entry)
    return multimap


def _sorted_orphan_nodes(nodes: list[dict]) -> list[dict]:
    """Publish orphan nodes in a total order rather than the order they arrived in.

    The list is built by iterating an unordered collection of case ids, so its order
    tracked the concurrent Taipei fetches: two consecutive `--from-js --links` runs emitted
    the same cases swapped, in 97 projects. Pinning PYTHONHASHSEED did not fix it, so the
    driver is fetch completion order rather than string hashing.

    Sorting by `case_id` makes the order total without changing what is emitted. Python's
    sort is stable, so equal keys keep their arrival order rather than shuffling.
    """
    return sorted(nodes or [], key=lambda n: str(n.get("case_id") or ""))


def discover_project_links(
    project: Project,
    cache_dir: Optional[Path] = None,
    fresh: bool = False,
    delay: float = 1.0,
    portal_index: Optional[list[dict]] = None,
    use_playwright: bool = False,
    parcel_budget: Optional["ParcelSearchBudget"] = None,
    held: Optional["HeldCases"] = None,
) -> DiscoveryResult:
    """Discover official links for a single project.

    Taipei-first flow: search the Taipei platform's JSON API by
    section + parcel (works for every project, no national portal needed),
    then fetch milestone timelines per case_id via the same API.
    National portal is only used as a supplementary source for 推動歷程.

    With ``parcel_budget`` the unit's other parcels are asked too, within its limits
    (refresh-searches-every-parcel); without one, only the first parcel is asked.
    """
    # Build land core from anchor record
    anchor = next(r for r in project.members if r.recno == project.anchor_recno)
    land_core = build_land_core_key(anchor)

    # Check per-project cache first
    if cache_dir and not fresh:
        cached = load_project_cache(cache_dir, project.project_id)
        if cached:
            # label-by-own-name: caches written before twur_name existed carry
            # the page on disk — parse it (no request) so the 國 label has the
            # portal's own name on the next emit.
            if not cached.twur_name and cached.twur_view_id:
                _vh = resolve_cache_dir(cache_dir, project.project_id) / "view.html"
                if _vh.is_file():
                    try:
                        cached.twur_name = parse_view_title(_vh.read_text(encoding="utf-8"))
                        if cached.twur_name:
                            save_project_cache(cache_dir, project.project_id, cached)
                    except OSError:
                        pass
            # F3: the anchor's parcel list is the payload's, and the cache's copy
            # can be missing (a cache older than the field) or stale (the anchor
            # changed with a new approval). Follow the anchor; write only on change.
            anchor_parcels = own_parcels_of(anchor, project.members)
            counts = own_counts_of(project)
            moved = False
            if anchor_parcels and cached.own_parcels != anchor_parcels:
                cached.own_parcels = anchor_parcels
                moved = True
            if counts and cached.own_counts != counts:
                cached.own_counts = counts      # unit-count-rule: same follow-the-payload rule
                moved = True
            if moved:
                # The time of result.json means "when the cases were last read"
                # (cache_is_stale_for, the status page), and nothing was read here.
                rf = resolve_cache_dir(cache_dir, project.project_id) / "result.json"
                stat = rf.stat() if rf.is_file() else None
                save_project_cache(cache_dir, project.project_id, cached)
                if stat and rf.is_file():
                    os.utime(rf, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            return cached

    # B3 (Batch B): a fresh re-discovery starts from a bare DiscoveryResult, so
    # saving it would silently wipe the fields only refresh_project writes
    # (case_headers, superseded_by, case_case_names, view_rejected,
    # adopted_from_view). Carry them forward from the prior cache: they are the
    # refresh's evidence, and dropping them would make one --fresh run erase
    # what the last refresh read (628 of 726 caches lack case_headers; a fresh
    # run would also have emptied the 99 that hold them). The refresh's own
    # re-derivation is what may clear these, not discovery.
    prior = None
    if cache_dir and fresh:
        prior = load_project_cache(cache_dir, project.project_id)

    result = DiscoveryResult(project_id=project.project_id, land_core=land_core,
                             own_parcels=own_parcels_of(anchor, project.members),
                             own_counts=own_counts_of(project))
    if prior is not None:
        result.case_headers = dict(prior.case_headers)
        result.superseded_by = dict(prior.superseded_by)
        result.case_case_names = dict(prior.case_case_names)
        result.view_rejected = {k: dict(v) for k, v in prior.view_rejected.items()}
        result.adopted_from_view = dict(prior.adopted_from_view)
        result.foreign_cases = {k: dict(v) for k, v in prior.foreign_cases.items()}

    # last-asked-record: who answered. First discovery reads no headers.
    since = answers.now_iso()
    heard = {s: Heard() for s in ("search", "dates", "permits", "national_page")}

    # ── Step 1: Taipei platform search by section + parcel ──────────────────
    city_entries: list[dict] = []
    dropped_by_guard: dict[str, str] = {}
    more_parcels: Optional[tuple] = None      # (report, record) of the additional searches
    if anchor.section and anchor.first_parcel:
        extra_sections: list[str] = []
        try:
            time.sleep(delay)
            # bind-the-unplaced-by-searching-the-cell-section: the 地號 cell's
            # section is a further form to ask for — the gazette's 案名 and 地號
            # columns can disagree about which 段小段 a unit is in, and the
            # city indexes the 地號 column's form (河堤五小段 vs 河堤段五小段).
            cell_section = getattr(anchor, "section_land", "") or ""
            if cell_section and cell_section != anchor.section:
                extra_sections.append(cell_section)
            with listening(heard["search"]):
                try:
                    city_entries = search_taipei_cases_api(
                        anchor.section, anchor.first_parcel, dropped_out=dropped_by_guard,
                        # The anchor's own 案名 is what corroborates a parcel-less case name; without
                        # it a named-area unit like 崇仁新村 can never be corroborated and both of
                        # its Taipei cases stay rejected.
                        anchor_name=anchor.name,
                        extra_sections=extra_sections,
                        # F3: the refresh passes the unit's parcels to this same guard;
                        # discovery must too, or one predicate gives two answers.
                        own_parcels=own_parcels_of(anchor, project.members),
                        # D11: the own-parcel form adopts the count rule; the gate
                        # already reads these same counts.
                        own_counts=own_counts_of(project),
                        land_core=land_core,
                    )
                except TypeError:
                    # an adapter that does not take the extra forms (a test double)
                    city_entries = search_taipei_cases_api(
                        anchor.section, anchor.first_parcel, dropped_out=dropped_by_guard,
                        anchor_name=anchor.name,
                    )
        except Exception as e:
            result.error = f"Taipei search failed: {e}"
        if parcel_budget is not None and not result.error:
            more_parcels = _search_more_parcels(
                cache_dir, project.project_id, result, section=anchor.section,
                parcels=result.own_parcels, budget=parcel_budget, anchor_name=anchor.name,
                extra_sections=extra_sections, held=held, known={e["case_id"] for e in city_entries},
                ignore=set(dropped_by_guard), delay=delay)
            city_entries = [*city_entries, *more_parcels[0]["found"]]
    city_entries, _ = _without_foreign(result, city_entries)
    if prior is not None:           # a rejected case does not come back by a new discovery either
        left = cases_that_left(prior)
        city_entries = [e for e in city_entries if e.get("case_id") not in left or e.get("case_id") not in prior.view_rejected]
    result.search_rejected = dropped_by_guard
    result.candidate_names = {
        e["case_id"]: e.get("case_name", "")
        for e in city_entries
        if e.get("case_id")
    }
    result.case_schedules = {
        e["case_id"]: e.get("schedule", "")
        for e in city_entries
        if e.get("case_id") and e.get("schedule")
    }

    city_ids = [e["case_id"] for e in city_entries]
    result.city_case_ids = city_ids

    # ── Step 2: milestones per case_id via JSON API ─────────────────────────
    all_taipei_milestones: dict[str, str] = {}
    milestones_source: dict[str, str] = {}
    case_names: list[str] = []
    found_more = {f["case_id"] for f in more_parcels[0]["found"]} if more_parcels else set()
    for cid in list(city_ids):
        time.sleep(delay)
        try:
            with listening(heard["dates"]):
                ms = fetch_taipei_milestones_api(cid)
            merge_stage_milestones(all_taipei_milestones, milestones_source, cid, ms)
            result.case_milestones[cid] = ms
            for e in city_entries:
                if e["case_id"] == cid and e.get("case_name"):
                    case_names.append(e["case_name"])
                    break
        except Exception as e:
            if cid in found_more:
                _withdraw_found_case(result, cid, anchor.section, more_parcels,
                                     parcel_budget, e)
                continue
            result.error = f"Taipei milestones {cid} failed: {e}"
        # 執行階段 (third.ashx) — only the completed case carries values
        time.sleep(delay)
        try:
            with listening(heard["permits"]):
                result.implementation[cid] = fetch_taipei_implementation_api(cid)
        except Exception as e:
            result.error = f"{result.error}; " if result.error else ""
            result.error += f"Taipei implementation {cid} failed: {e}"
        # 獎勵資料 (fourth.ashx)
        time.sleep(delay)
        try:
            result.rewards[cid] = fetch_taipei_rewards_api(cid)
        except Exception as e:
            result.error = f"{result.error}; " if result.error else ""
            result.error += f"Taipei rewards {cid} failed: {e}"
    result.taipei_milestones = all_taipei_milestones
    result.milestones_source = milestones_source

    # ── Step 3 (supplementary): national portal for view URL + 推動歷程 ──────
    national_milestones = {}
    view_html = ""
    view_id = None
    if portal_index:
        view_id = lookup_in_portal_index(land_core, portal_index)
        if not view_id:
            fb_entry = load_fallback_mapping().get(land_core, {})
            view_id = fb_entry.get("view_id")
    if not view_id and cache_dir:
        # Last link in the chain: a human-verified record. Read here, during discovery,
        # rather than from `load_project_cache` -- that function can only see a record
        # from inside its `result.json` branch, so on an empty cache (every fresh clone,
        # since `.link_cache/` is not version-controlled) the table was never consulted and
        # the committed dataset could not be rebuilt. Returning a synthetic result from the
        # cache read instead would satisfy the link and leave every other field empty.
        entry = load_twur_overrides(cache_dir).get(project.project_id)
        view_id = entry.get("twur_view_id") if entry else None
    if view_id:
        result.twur_view_id = view_id
        result.twur_url = f"{VIEW_URL_BASE}{view_id}"
        try:
            time.sleep(delay)
            with listening(heard["national_page"]):
                view_html = fetch_view_page(view_id, cache_dir, fresh)
            national_milestones = extract_tuidui_history_from_view(view_html)
            result.twur_name = parse_view_title(view_html)
            with listening(heard["dates"]):
                _absorb_view_case_ids(project, result, view_html, delay,
                                      all_taipei_milestones, milestones_source)
        except Exception as e:
            if result.error:
                result.error += "; "
            result.error += f"View page fetch failed: {e}"
            view_html = ""
    result.national_milestones = national_milestones

    # Determine final status based on what we actually obtained. Read the result's own
    # case ids, not the Step 1 local: ids absorbed from the view page count, or an
    # overridden project reads "unresolved" while carrying both its links and milestones.
    found_ids = result.city_case_ids
    if found_ids and all_taipei_milestones:
        result.status = "resolved"
    elif found_ids:
        result.status = "resolved_no_city"
    else:
        result.status = "unresolved"

    # Save to cache
    if cache_dir:
        save_project_cache(cache_dir, project.project_id, result, view_html=view_html)
        if more_parcels and more_parcels[0]["asked"]:
            save_parcel_record(cache_dir, project.project_id, more_parcels[1])
        # the permits of a case that only the national page names are not read above
        _note_answers(cache_dir, project.project_id, heard, since,
                      left_out=() if set(result.city_case_ids) <= set(result.implementation) else ("permits",))
    if held is not None:
        for cid in result.city_case_ids:
            held.add(cid, project.project_id)

    return result


def parse_view_title(view_html: str) -> str:
    """The national page's own 案名 — the <title>'s project name before the
    "-都更查詢" suffix (label-by-own-name; the portal names the project by its
    first 擬訂 case). Empty when the page has no parseable title."""
    m = re.search(r"<title>(.*?)-都更查詢", view_html or "")
    return m.group(1).strip() if m else ""


def _absorb_view_case_ids(project, result: "DiscoveryResult", view_html: str, delay: float,
                          all_taipei_milestones: dict, milestones_source: dict) -> None:
    """Take the city case ids off the national view page and resolve their milestones.

    The view page lists the project's own cases under 縣市政府案件連結. For a project whose
    parcel the city API cannot match -- the parcel the city prints differs from the one in the
    gazette -- that block is the only place the case id is written down at all.

    `extract_case_ids_from_view` and the `view_verified_case_ids` field both existed, and
    `attach_links_to_projects` already skips its similarity gate for view-verified ids, but
    nothing ever populated the field: the extractor was called from tests and nowhere else.
    So a project reached this way kept an empty `city_case_ids` while the page named its case,
    and rendered a national-portal link with no city link beside it.

    The ids are marked view-verified rather than merely added, because a parcel-less case name
    scores 0.0 against the project's land core and would otherwise be rejected as unrelated.
    """
    ids = [c for c in extract_case_ids_from_view(view_html) if c]
    if not ids:
        return
    result.view_verified_case_ids = list(ids)
    # S3a (Batch C residual): an id a previous refresh rejected (§8) must not be
    # re-fetched on every later absorb — its milestones sit in case_milestones
    # where no node, orphan, edge or badge reads them (measured: 10202065,
    # 09608220, 09511211, 09807161). Skip them here; the §8 gate below drops
    # any stale entry.
    rejected = set(getattr(result, "view_rejected", {}) or {})
    rejected |= set(getattr(result, "foreign_cases", None) or {})
    ids = [c for c in ids if c not in rejected]
    known = list(result.city_case_ids)
    fresh_ids = [c for c in ids if c not in known]
    if fresh_ids:
        result.city_case_ids = known + fresh_ids
    for cid in fresh_ids:
        # The refresh asks for the cases that have an entry here, and this absorb skips a known id. Without the entry, a
        # request that fails now is never made again, and the project counts as complete (last-asked-record).
        result.case_milestones.setdefault(cid, {})
        time.sleep(delay)
        try:
            ms = fetch_taipei_milestones_api(cid)
            merge_stage_milestones(all_taipei_milestones, milestones_source, cid, ms)
            result.case_milestones[cid] = ms
        except Exception as e:
            if result.error:
                result.error += "; "
            result.error += f"View-page milestone {cid} failed: {e}"


def view_page_date(view_html: str) -> str:
    """The page's own 資料更新日期 (本專案資料最後更新於 YYY.MM.DD); "" when absent."""
    m = re.search(r"最後更新於\s*([0-9]{2,3}\.[0-9]{1,2}\.[0-9]{1,2})", view_html or "")
    return m.group(1) if m else ""


def is_view_page(view_html: str) -> bool:
    """A page of a project, and no block page: all 682 stored pages have both parts (2026-12-24)."""
    return bool(parse_view_title(view_html) and view_page_date(view_html))


def fetch_view_page(view_id: str, cache_dir: Optional[Path] = None, fresh: bool = False) -> str:
    """The stored copy of a national page, or the live page when there is none (or with ``fresh``). A block page is
    returned and never stored: a stored one would read as the page for ever, and nobody would ask again."""
    url = f"{VIEW_URL_BASE}{view_id}"
    copy_file = _url_copy(cache_dir, url) if cache_dir else None
    if copy_file and not fresh and copy_file.exists():
        return copy_file.read_text(encoding="utf-8")
    view_html = fetch_url(url, None, True)
    if not is_view_page(view_html):
        count_answer(False)
    elif copy_file:
        copy_file.parent.mkdir(parents=True, exist_ok=True)
        copy_file.write_text(view_html, encoding="utf-8")
    return view_html


def fetch_portal_title_search(title: str, city_id: str = "2",
                              cache_dir: Optional[Path] = None,
                              fresh: bool = False) -> list[dict]:
    """The national portal's own title search — the THIRD id source.

    The city's parcel search does not index every approved case. The 懷生段
    一小段928 case (10002141) is indexed by no parcel search under any
    section form the gazette prints, yet the portal's
    `?title=<段小段>&city_id=2` search finds it.

    Each result carries the unit's view id and the case ids the page's
    相關連結 block names. An empty result is not a failure — the portal's
    WAF resets connections, and the caller treats every id it returns as a
    CANDIDATE that the case's own header must confirm.

    The title is the 段小段, URL-encoded: a Chinese section in a raw URL
    raises UnicodeEncodeError under ASCII.
    """
    import urllib.parse
    params = {"title": title, "city_id": str(city_id)}
    url = f"{SEARCH_URL}?{urllib.parse.urlencode(params)}"
    try:
        html = fetch_url(url, cache_dir, fresh)
    except Exception:
        return []
    if not parse_view_title(html):      # an empty result list has the title too
        count_answer(False)
    parser = ListPageParser()
    parser.feed(html)
    out: list[dict] = []
    for entry in parser.entries:
        view_id = entry.get("view_id")
        if not view_id:
            continue
        title_text = entry.get("title", "")
        try:
            view_html = fetch_view_page(view_id, cache_dir, fresh)
        except Exception:
            view_html = ""
        case_ids = extract_case_ids_from_view(view_html) if view_html else []
        milestones = extract_tuidui_history_from_view(view_html) if view_html else {}
        out.append({"view_id": view_id, "title": title_text,
                    "case_ids": case_ids, "milestones": milestones})
    return out


def fetch_taipei_case(case_id: str, cache_dir: Optional[Path] = None, fresh: bool = False) -> str:
    url = f"{TAIPEI_CASE_URL_BASE}{case_id}"
    return fetch_url(url, cache_dir, fresh)


# ──────────────────────────────────────────────────────────────────────────────
# Taipei platform JSON API (ashx endpoints — fast, no HTML parsing)
# ──────────────────────────────────────────────────────────────────────────────

TAIPEI_SEARCH_API = "https://gis.uro.taipei/ashx/Get_updcase_list.ashx"
TAIPEI_TOP_API = "https://gis.uro.taipei/ashx/get_project168_top.ashx"
TAIPEI_STAGE_API = "https://gis.uro.taipei/ashx/Get_project168_second.ashx"
TAIPEI_THIRD_API = "https://gis.uro.taipei/ashx/Get_project168_third.ashx"
TAIPEI_FOURTH_API = "https://gis.uro.taipei/ashx/Get_project168_fourth.ashx"
# D9c-2a: the 168 fast-track programme's own case list. It names case ids the
# parcel search does not index (10708311, 11412011 — live probe 2026-11-05),
# so it is the pipeline's second id source.
TAIPEI_168_LIST_API = "https://gis.uro.taipei/ashx/Get_project168.ashx"

# Twin-bridge ghost gate: an orphan with no name and no attribution still
# anchors when its per-case milestone record shares at least this many exact
# (label, date) pairs with cases already anchored to the same unit — shared
# process history as the stand-in for landcore similarity until case_name
# harvesting lands.
TWIN_BRIDGE_MIN_SHARED_DATES = 3

# Milestone field mapping from Get_project168_second.ashx JSON keys
STAGE_FIELD_MAP = [
    ("Plan_Open_Date", "計畫公聽會日期"),
    ("Plan_Open_Date2", "權變公聽會日期"),
    ("outline_open_date", "概要公聽會日期"),
    ("Plan_App_Date", "申請計畫日期"),
    ("Plan_App_Date2", "申請權變日期"),
    ("outline_app_date", "申請概要日期"),
    ("outline_ok_date", "概要核准日期"),
    ("Show_Bull_Date", "公告公展日期"),
    ("Show_Bull_Date2", "權變公告公展日期"),
    ("Show_Open_Date", "公展公聽會日期"),
    ("Show_Open_Date2", "權變公展公聽會日期"),
    ("jud_ok_date", "審議通過日期"),
    ("jud_ok_date0", "概要審議會通過日期"),
    ("jud_ok_date2", "權變審議通過日期"),
    ("Stew_App_Date", "申請幹事會日期"),
    ("Stew_App_Date2", "權變申請幹事會日期"),
    ("Stew_Hold_Date", "召開幹事會日期"),
    ("Stew_Hold_Date2", "權變召開幹事會日期"),
    ("Review_app_date", "申請幹事複審日期"),
    ("Review_app_date2", "權變申請幹事複審日期"),
    ("Review_hold_date", "召開幹事複審日期"),
    ("Review_hold_date2", "權變召開幹事複審日期"),
    ("App_Hear_Date", "申請聽證日期"),
    ("App_Hear_Date2", "權變申請聽證日期"),
    ("Hold_Hear_Date", "召開聽證日期"),
    ("Hold_Hear_Date2", "權變召開聽證日期"),
    ("comm_hold_date0", "概要召開審議會日期"),
    ("comm_hold_date", "召開審議會日期"),
    ("comm_hold_date2", "權變召開審議會日期"),
    ("App_Chk_Date", "申請核定日期"),
    ("App_Chk_Date2", "權變申請核定日期"),
    ("Uro_Chk_Date", "核定日期"),
    ("Uro_Chk_Date2", "權變核定日期"),
    ("Blic_Date", "建照核發日期"),
]


LAST_TAIPEI_API_ERROR = ""


def _post_taipei_api(url: str, params: dict, max_retries: int = 3) -> str:
    """POST to a Taipei ashx endpoint and return the decoded body."""
    global LAST_TAIPEI_API_ERROR
    last_exc = None
    for attempt in range(max_retries + 1):
        try:
            data = urllib.parse.urlencode(params).encode("utf-8")
            req = urllib.request.Request(url, data=data, headers=BROWSER_HEADERS)
            with _one_request(), urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                if raw[:2] == b"\x1f\x8b":  # gzip
                    import gzip
                    import io
                    raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
                count_answer(True)
                return raw.decode("utf-8", errors="replace")
        except (ConnectionResetError, TimeoutError, urllib.error.URLError, OSError) as e:
            last_exc = e
            if attempt < max_retries:
                time.sleep(2 ** attempt)
            else:
                LAST_TAIPEI_API_ERROR = "%s: %s" % (type(e).__name__, e)
                count_answer(False)
                raise
    raise last_exc


def search_taipei_cases_api(section: str, parcel: str, dropped_out: Optional[dict] = None,
                            anchor_name: str = "",
                            extra_sections: Optional[list] = None,
                            own_parcels: Optional[list] = None,
                            own_counts: Optional[list] = None,
                            land_core: str = "") -> list[dict]:
    """Search Taipei platform cases by land section + parcel.

    Args:
        section: 地段小段 name (e.g. 玉泉段二小段).
        parcel: first parcel number, may contain '-' (e.g. '263-19' or '40').
        dropped_out: optional dict filled with the guard-rejected entries
            ({case_id: case_name}) — cross-family pollution kept out of the
            result but retained as fragment-detection evidence (§6.8).
        anchor_name: the gazette record's own 案名, used only to corroborate a
            case whose name declares no 地號 at all (see `_corroborated_area`).
        extra_sections: further section forms to try after the first form
            returns nothing — the 地號 cell's section, which is the form the
            city indexes when the gazette's 案名 and 地號 columns disagree
            (河堤五小段 vs 河堤段五小段, design D4).
        own_parcels: the unit's own parcel list — a case naming any of them
            is the same unit's case, so the guard keeps it (design D4) — since
            D11 only when the name's declared count also passes the count rule.
        own_counts: the unit's counts at every approval; the count rule reads
            them plus the land-core count.
        land_core: the unit's land core; supplies the fallback count when
            ``own_counts`` is empty (the gate's narrower rule).

    Returns list of {case_id, case_name, schedule} dicts whose case_name
    carries the searched parcel (§6.7 guard shape) or is a corroborated named-area case.
    """
    return _search_taipei_raw(section, parcel, guard=True, dropped_out=dropped_out,
                              anchor_name=anchor_name,
                              extra_sections=extra_sections,
                              own_parcels=own_parcels,
                              own_counts=own_counts, land_core=land_core)


def search_taipei_cases_for_node(section: str, parcel: str,
                                 extra_sections: Optional[list] = None,
                                 strict: bool = False, anchor_name: str = "") -> list[dict]:
    """The all-parcel search's raw form (resolve-recno-case step 4, design D5).

    The §6.7 name guard keys on the SEARCHED parcel, but a case found under a
    non-first parcel is declared under the node's own first parcel (南港566's
    plan case 10006032 hides under parcel 567 while its name says 566) — the
    guard would drop exactly the cases this step exists to find. The node's
    own 案名 comparison in `resolve_node_cases` is the acceptance test instead.

    ``strict`` raises ValueError on a body that is not a case list. The caller that
    REMEMBERS the answer needs it (refresh-searches-every-parcel D5): a block page read
    as "no case" would mark the parcel as answered for good. The platform's own "no
    case" is an empty body with status 200 (measured 2026-12-23), so that stays [].
    """
    return _search_taipei_raw(section, parcel, guard=False, anchor_name=anchor_name,
                              extra_sections=extra_sections, strict=strict)


def _section_form_alternatives(section: str) -> list[str]:
    """The section's other spelling: the 小段 under a 段 name that CARRIES
    its trailing 段.

    The gazette prints 吳興一小段 where the city indexes 吳興段一小段, and
    the gazette prints 河堤五小段 where the city indexes 河堤段五小段. The
    comparison reads both forms (design D2); the search must ask for the
    other one too, or the case is never reached (design D4).

    Only the direction the city actually takes is offered: a gazette name
    that already carries a 段 (臨沂段三小段) keeps it, so no alternative is
    needed and no request is spent. A gazette name without one (吳興一小段)
    may need it, so the name with the 段 is tried after the name without.
    """
    section = str(section or "").strip()
    if not section:
        return []
    m = _SECTION_SUFFIX_RE.match(section)
    if not m:
        return []
    name, suffix = m.group(1), m.group(2)
    if not name or name.endswith("段"):
        return []
    # the name must read as a 段 name on its own (吳興 does)
    if not re.fullmatch(r"[一-鿿]{1,3}", name):
        return []
    return [name + "段" + suffix]


def section_forms(section: str, anchor_name: str = "", extra_sections=()) -> list[str]:
    """Every section text that a unit is known under, in the order that the search asks for them.

    The gazette's 案名 and 地號 columns can disagree about the 段小段 (玉成733: 二小段 and 一小段), and the
    city can spell either in another way. The search guard and the removal of foreign cases read this
    same list (guard-compares-section D3): with another one, a night could admit a unit's own case
    under the cell's section and then record it as foreign."""
    extras = [e for e in (str(x or "").strip() for x in extra_sections or ()) if e]
    return list(dict.fromkeys([*_section_variants(section, anchor_name), *extras,
                               *(alt for s in (section, *extras) for alt in _section_form_alternatives(s))]))


# A 段 name directly before parcels with 地號. A road is none: 木新路三段95巷 states no parcel.
_LAND_SECTION = re.compile(r"([^\d區及、,()]+段(?:[一二三四五六七八九十]+小段)?)"
                           r"(?=\d+(?:-\d+)?(?:[、,]\d+(?:-\d+)?)*地號)")


def stands_in_another_section(case_name: str, sections) -> bool:
    """Does the name state a land section, and none of ``sections``? (guard-compares-section)

    Of the 16 cases that the city gave for 文林段四小段176, two have the number 176 in 振興段四小段. A name
    without a land section, or a unit without a known one, gives no evidence: False. Of the sections of
    a name one is enough, because a unit can lie in two."""
    import unicodedata
    text = normalize_parcel_token(re.sub(r"\s+", "", unicodedata.normalize("NFKC", case_name or "")))
    stated = _LAND_SECTION.findall(text)
    return bool(stated and sections) and not any(
        landcore_sections_match(a, b) for a in stated for b in sections)


def _search_taipei_raw(section: str, parcel: str, guard: bool = True,
                       dropped_out: Optional[dict] = None,
                       anchor_name: str = "",
                       extra_sections: Optional[list] = None,
                       own_parcels: Optional[list] = None,
                       own_counts: Optional[list] = None,
                       land_core: str = "", strict: bool = False) -> list[dict]:
    def _query(sec: str, p: str) -> list:
        if "-" in p:
            mono, _, suno = p.partition("-")
        else:
            mono, suno = p, "0"
        body = _post_taipei_api(TAIPEI_SEARCH_API, {
            "qitem": "qland",
            "sectstr": sec,
            "monobuf": mono,
            "sunobuf": suno or "0",
        })
        try:
            rows = json.loads(body)
        except json.JSONDecodeError:
            rows = None if body.strip() else []
        if not isinstance(rows, list):
            count_answer(False)
            if strict:
                raise ValueError(f"not a case list: {body.strip()[:60]!r}")
        return [] if rows is None else rows

    # Both halves of the key drift from what the city prints, so an empty answer is retried
    # across the small cross-product of the two known variants: printed parcel vs its
    # pre-subdivision stem, printed section vs the same section without its place name.
    # Bounded to three retries and only on an empty body -- an unmatchable project must not
    # fan out into a sweep against a WAF-fronted endpoint.
    #
    # The 地號 cell's section is a further form (design D4): the gazette's 案名
    # and 地號 columns can disagree about which 段小段 the unit is in, and the
    # city indexes the 地號 column's form. The extra forms are tried only after
    # the 案名's form returns nothing, so the request count does not grow for
    # the projects whose 案名 is already right.
    #
    # The section FORM also matters: the gazette prints 吳興一小段 where the
    # city indexes 吳興段一小段 — the same 小段 under a 段 name with or
    # without its trailing 段. Both sides of that pair are tried, so a unit
    # whose section the city spells with the 段 is still reached.
    stem = parcel.partition("-")[0]
    sections = section_forms(section, anchor_name, extra_sections)
    parcels = [parcel] if stem == parcel else [parcel, stem]

    # The forms are tried in order, and the walk CONTINUES while a form
    # yields nothing that survives the guard: a body of another unit's cases
    # is not an answer, and stopping there would hide the unit's own case
    # behind the 案名's form (萬華段一小段 returns five cases of other units;
    # the wanted one lives under the 地號 cell's form, 萬大段一小段).
    # The walk still stops at the first form that yields a kept case, so a
    # project whose 案名 is right spends no extra request.
    results = []
    dropped: dict[str, str] = {}
    seen: set[str] = set()
    for sec in sections:
        entries: list = []
        for p in parcels:
            entries = _query(sec, p)
            if entries:
                break
        for e in entries:
            details = e.get("details", "")
            m = re.search(r"case_id=(\d+)", details)
            if not m or "r_progress_detail.aspx" not in details:
                continue
            cid = m.group(1)
            if cid in seen:
                continue
            seen.add(cid)
            case_name = e.get("case_name", "")
            if guard and not membership_verdict(
                    case_name,
                    Unit(land_core, tuple(own_parcels or ()),
                         tuple(own_counts or ()), anchor_name, tuple(sections)),
                    "search_guard", searched_parcel=parcel).accept:
                dropped[cid] = case_name
                continue
            results.append({
                "case_id": cid,
                "case_name": case_name,
                "schedule": e.get("schedule", ""),
            })
        if results:
            break
    if dropped_out is not None:
        dropped_out.update(dropped)
    return results


# Full-width → ASCII digit folding for parcel notation drift (§16.1 rule)
_FULLWIDTH_DIGITS = str.maketrans("０１２３４５６７８９", "0123456789")


def normalize_parcel_token(token: str) -> str:
    """Normalize parcel notation only: full-width→ASCII digits, 之→-."""
    return (token or "").translate(_FULLWIDTH_DIGITS).replace("之", "-")


def derive_stage_from_case_name(name: str) -> str:
    """Derive the approval stage (擬訂 / 變更 / 變更(第N次)) from a case name."""
    n = (name or "").strip()
    if not n:
        return ""
    if n.startswith("擬訂"):
        return "擬訂"
    m = re.match(r"^變更(?:\s*[（(]?第([一二三四五六七八九十百\d]+)次[）)]?)?", n)
    if m:
        return f"變更(第{m.group(1)}次)" if m.group(1) else "變更"
    return ""


def derive_track_from_case_name(name: str) -> str:
    """Derive 事業種類 from a case name using the TRACK vocabulary."""
    n = name or ""
    if "事業概要" in n:
        return "事業概要"
    # The city shortens 事業概要 to 概要 in some case names
    # (南港531-4's 09406102: …土地都市更新概要案). 概要 alone is still the
    # 事業概要 track — a ghost with an empty track renders no row (the
    # viewer's virtual-node filter), so the short form must map too.
    if "概要" in n:
        return "事業概要"
    has_plan = "事業計畫" in n
    has_rw = "權利變換" in n
    if has_plan and has_rw:
        return "事業計畫、權利變換"
    if has_rw:
        return "權利變換"
    if has_plan:
        return "事業計畫"
    if "都市更新計畫" in n:
        return "都市更新計畫"
    return ""


def extract_landcore_from_case_name(name: str) -> str:
    """Extract landcore from a case name, skipping prefixes like '擬訂臺北市'.

    The landcore format is: {district}{section}{first_parcel}地號等{count}筆
    e.g., "文山區木柵段三小段623地號等39筆" (段小段) or
    "松山區民生段140-9地號等3筆" (single-段 sections — village/older units;
    rejecting them silently dropped every orphan of the family, §6.14).

    parse-listed-parcel-names (Batch C, C4): three measured city shapes the
    single regex missed dropped 8 real cases at the orphan gate silently:
    a 、-list before 地號 (華中247 `201-2、352地號等26筆` — the land core keys
    on the first parcel), an `(原NNN)` suffix inside the parcel or the count
    (`105(原90)地號等13筆(原24筆)`), and spaces before 地號/筆 (`1-1 地號等11
    筆`). Compatibility characters are NFKC-normalised first (U+F963 北 after
    臺 breaks the 臺北市 split — Appendix A). Names that still yield no land
    core are reported at the orphan gate, never repaired by inference.
    """
    import unicodedata
    name = unicodedata.normalize("NFKC", name or "")
    # Spaces between the parcel/count and 地號/筆 (奇岩1-1: `1-1 地號等11 筆`);
    # removed only where a digit meets the keyword, not from the whole name.
    name = re.sub(r"(?<=\d) +(?=(?:地號|筆))", "", name)
    # `(原NNN)` inside the parcel or the count — the gazette cleanser strips
    # the same shape chunk-wise (check-declared-parcel-counts).
    name = re.sub(r"\(原\d+\)", "", name)
    patterns = [
        # The 、-list keeps its first parcel: `201-2、352地號等26筆` matches,
        # then the list tail is cut below (identity keys on the first parcel).
        re.compile(r"([一-鿿]+區[一-鿿]+?段(?:[一-鿿]+?段)?\d+(?:-\d+)?(?:、\d+(?:-\d+)?)*地號等?\d*筆?)"),
        re.compile(r"([一-鿿]+區[一-鿿]+段[一-鿿]+段\d+地號等\d+筆)"),
    ]
    for pattern in patterns:
        for candidate in ((name.split("臺北市", 1)[1] if "臺北市" in name else ""), name):
            if not candidate:
                continue
            m = pattern.search(candidate)
            if m:
                lc = m.group(1)
                # first parcel only — the land core keys on it
                lc = re.sub(r"(?<=\d)(?:、\d+(?:-\d+)?)+(?=地號)", "", lc)
                return lc
    return ""


def _parse_landcore(lc: str) -> tuple[str, str, str, str]:
    """Parse landcore string into (district, section, first_parcel, land_count)."""
    district = section = first_parcel = land_count = ""

    m = re.match(r"(.+?區)", lc)
    if m:
        district = m.group(1)
        rest = lc[len(m.group(1)):]
    else:
        rest = lc

    m = re.match(r"(.+?段)", rest)
    if m:
        section = m.group(1)
        rest = rest[len(m.group(1)):]

    m = re.match(r"(.+?)地號", rest)
    if m:
        first_parcel = m.group(1)
        rest = rest[len(m.group(1)) + 2:]

    m = re.search(r"等(\d+)筆", lc)
    if m:
        land_count = m.group(1)

    return district, section, first_parcel, land_count


def _parse_landcore_at_last_segment(lc: str) -> tuple[str, str, str, str]:
    """The same core, read with the section cut at its LAST 段.

    河堤段五小段399地號等3筆 reads as the section 河堤段五小段 with parcel 399
    under this rule, and as the section 河堤段 with parcel 五小段399 under
    `_parse_landcore`'s. The two sides of a comparison may print the same 段
    小段 differently (the gazette says 河堤五小段, the city says 河堤段五小段),
    so the comparison reads both and pairs every reading of one side with
    every reading of the other (design D1)."""
    district = section = first_parcel = land_count = ""

    m = re.match(r"(.+?區)", lc)
    if m:
        district = m.group(1)
        rest = lc[len(district):]
    else:
        rest = lc

    m = re.match(r"(.+?)地號", rest)
    if m:
        head = m.group(1)
        i = head.rfind("段")
        if i >= 0:
            section = head[:i + 1]
            first_parcel = head[i + 1:]
        else:
            first_parcel = head

    m = re.search(r"等(\d+)筆", lc)
    if m:
        land_count = m.group(1)

    return district, section, first_parcel, land_count


def parse_landcore_variants(lc: str) -> list[tuple[str, str, str, str]]:
    """A core's readings: the section cut at its first 段 and at its last.

    The first reading is the pipeline's own (`_parse_landcore`). The second
    reads a 段小段 as one section name. A pair matches if any pairing of the
    two sides' readings matches, so the comparison stays a superset of the
    present one (design D1)."""
    readings = [_parse_landcore(lc)]
    last = _parse_landcore_at_last_segment(lc)
    if last != readings[0]:
        readings.append(last)
    return readings


# a section's 小段 suffix: 一小段, 二小段, ... 六小段, 小段
_SECTION_SUFFIX_RE = re.compile(r"^(.*?)([一二三四五六七八九十]?小段)$")


def landcore_sections_match(a: str, b: str) -> bool:
    """Two sections name the same unit.

    They match when they carry the same 小段 suffix and the same 段 name,
    with a trailing 段 optional on either side. The gazette prints 吳興一小段
    where the city prints 吳興段一小段, and 河堤五小段 where the city prints
    河堤段五小段 (design D2)."""
    if not a or not b:
        return False
    if a == b:
        return True
    ma = _SECTION_SUFFIX_RE.match(a)
    mb = _SECTION_SUFFIX_RE.match(b)
    if not ma or not mb:
        return False
    if ma.group(2) != mb.group(2):
        return False
    name_a, name_b = ma.group(1), mb.group(1)
    if name_a == name_b:
        return True
    return name_a == name_b + "段" or name_b == name_a + "段"


def compute_landcore_similarity(a: str, b: str,
                                 node_parcels: tuple | list | None = None) -> float:
    """Compute similarity between two landcore strings.

    Uses the same weighted logic as merge.py's score function:
    - section match: 0.35
    - first parcel match: 0.20
    - parcel Jaccard: 0.30
    - land count match: 0.10

    The score and its four weights are unchanged. Two of the parts are wider
    than before, and each widening is measured to add bindings and lose none
    (design D2):

    - the **section** part scores 1.0 when the two sections name the same
      小段 and the same 段, with a trailing 段 optional on either side;
    - the **parcel** part scores 1.0 when the city's parcel equals the node's
      first parcel **or is one of the node's own parcels** (the 吳興街二期
      unit's first parcel is 163-2; the city declares 247).

    Each core is read twice — the section cut at its first 段 and at its last
    — and every pairing of the two sides' readings is scored. The best
    pairing wins, so the comparison stays a superset of the present one.

    Returns similarity in [0.0, 1.0]. Returns 0.0 if the districts differ.
    """
    node_parcels = tuple(node_parcels or ())
    best = 0.0
    for a_district, a_section, a_parcel, a_count in parse_landcore_variants(a):
        for b_district, b_section, b_parcel, b_count in parse_landcore_variants(b):
            if not (a_district and b_district and a_district == b_district):
                continue
            if not landcore_sections_match(a_section, b_section):
                continue

            # First parcel score (weight 0.20)
            fp = 0.0
            if a_parcel and b_parcel:
                if a_parcel == b_parcel:
                    fp = 1.0
                elif node_parcels and b_parcel in node_parcels:
                    # the city's parcel is one of the node's OWN parcels
                    fp = 1.0
                elif (b_parcel in a_parcel) or (a_parcel in b_parcel):
                    fp = 0.95  # renumbering alias
                elif a_parcel in b_parcel or b_parcel in a_parcel:
                    fp = 0.7

            # Land count score (weight 0.10)
            cnt = 0.0
            if a_count and b_count and a_count == b_count:
                cnt = 1.0

            # Parcel Jaccard (weight 0.30) - simplified since we only have first parcel
            jac = 1.0 if fp == 1.0 else 0.0

            score = 0.35 + 0.2 * fp + 0.3 * jac + 0.1 * cnt
            if score > best:
                best = score
    return best


# ── §8 viewer-UX (reject-foreign-view-cases): view-verified ownership gate ───


def _link_threshold() -> float:
    """The merge similarity threshold, imported lazily: merge.py and links.py
    stay import-order independent."""
    from urtpe.merge import LINK_THRESHOLD
    return LINK_THRESHOLD


_UNIT_ID = re.compile(r"^(.+?區)-([^-]+)-(\d[\d-]*地號等\d+筆)$")


def expected_land_core_of_project_id(project_id: str) -> str:
    """The land core a unit's project id spells, or "" when it is not a unit id.

    A project id is the slug of its unit's land core (`{district}-{section}-
    {first parcel}地號等{count}筆`), so the core is the id's three parts joined.
    A `-N` twin, `未解析-N` and an id with an unknown count (`地號等?筆`) are not
    unit ids. One definition for the refresh and scripts/repair_land_cores.py
    (gate-reads-project-land-core, docs/inspections/inspection-batchF.md F5)."""
    m = _UNIT_ID.match(project_id or "")
    return "".join(m.groups()) if m else ""


def own_counts_of(project) -> list[int]:
    """The parcel counts a unit declared at every approval: each member record's
    land_count and orig_count, positive, distinct, sorted (unit-count-rule)."""
    counts = set()
    for rec in getattr(project, "members", None) or ():
        for attr in ("land_count", "orig_count"):
            v = getattr(rec, attr, None)
            if isinstance(v, int) and v > 0:
                counts.add(v)
    return sorted(counts)


_NAME_TOKENS = re.compile(
    r"(?P<section>[^\d區及、,()]+段(?:[一二三四五六七八九十]+小段)?)(?=\d)"
    r"|(?P<former>\(原)|(?P<close>\))"
    r"|(?P<parcels>\d+(?:-\d+)?(?:[、,]\d+(?:-\d+)?)*)(?=地號)")


def former_parcels_of_name(case_name: str, section: str) -> list[str]:
    """The parcels a 案名 states after 原 in the unit's own section. Pure.

    A unit renamed after a parcel merger reads `623地號1筆(原519地號等23筆)`, and the
    city's older cases keep the old name (former-parcels-are-own, board M6 fix 1). The
    section in force is the last one stated before the parcel: 中正44's 原224-1 follows
    臨沂段二小段 and is not a parcel of 中正段一小段. `(原35筆)` is a count: only digits in
    front of 地號 are read."""
    import unicodedata
    text = re.sub(r"\s+", "", unicodedata.normalize("NFKC", case_name or ""))
    out: list[str] = []
    here, in_former = "", False
    for m in _NAME_TOKENS.finditer(text):
        if m["section"]:
            here = m["section"]
        elif m["former"]:
            in_former = True
        elif m["close"]:
            in_former = False
        elif in_former and section and here == section:
            out += [p for p in re.split("[、,]", m["parcels"]) if p not in out]
    return out


def own_parcel_list(first_parcel, cell_parcels, case_name: str, section: str, approvals=()) -> list[str]:
    """The unit's own parcels: first_parcel, the other parcels of its 地號 cell in cell
    order, the former parcels its 案名 states, then the first parcel of each of its
    ``approvals`` (section, first parcel, cell parcels). The former ones are last, so the
    first-parcel search does not change and the additional searches ask one of them
    first (``spread_order``).

    Of an earlier approval the FIRST parcel only (former-approval-parcels D1): the city names
    a case by it. 福和165 also had 10-1 in 2007, and 10-1 is a neighbour today with a count that
    165 had too. The approval's own cell must hold it: 385 of 木柵389 is a misprint. Sorted,
    because the order of the records differs between a PDF run and a --from-js run."""
    renamed = {str(first) for sec, first, cell in approvals
               if first and sec == section and str(first) in {str(p) for p in cell or ()}}
    parcels = [str(first_parcel or ""), *(str(p) for p in cell_parcels or []),
               *former_parcels_of_name(case_name, section), *sorted(renamed)]
    return list(dict.fromkeys(p for p in parcels if p))


def own_parcels_of(record, members=()) -> list[str]:
    """:func:`own_parcel_list` of a unit's latest record and of all its ``members``.

    One definition for every writer (discovery, the backfill, the search key and
    the live pin). The cell's own order differs from this in 40 payload projects,
    and a second order flipped their caches on a re-emit (F3 live pin)."""
    return own_parcel_list(getattr(record, "first_parcel", ""), getattr(record, "parcels", None),
                           getattr(record, "name", "") or "", getattr(record, "section", "") or "",
                           [(getattr(m, "section", ""), getattr(m, "first_parcel", ""), getattr(m, "parcels", None))
                            for m in members or ()])


def own_parcels_of_node(anchor: dict, project: dict) -> list[str]:
    """:func:`own_parcels_of` for an emitted project. Only the nodes that ``member_recnos`` names
    are approvals: a node made from a wrongly held city case would prove itself (D6)."""
    nodes = project.get("nodes") or ()
    members = project.get("member_recnos") or [n.get("recno") for n in nodes]
    return own_parcel_list(anchor.get("first_parcel"), anchor.get("parcels"), anchor.get("case_name") or "",
                           anchor.get("section") or "",
                           [(n.get("section"), n.get("first_parcel"), n.get("parcels")) for n in nodes
                            if n.get("recno") in members])


def _section_text(land_core: str) -> str:
    """The district + 段/小段 text of a land core: everything before the first
    digit (`萬華區華中段一小段201-2地號等26筆` -> `萬華區華中段一小段`)."""
    return re.sub(r"\d.*$", "", land_core or "")


def _names_an_own_parcel_in_the_own_section(own_land_core: str, city_name: str,
                                            city_lc: str, own_parcels) -> bool:
    """section8-gate-anchor-parcel-drift D1: the case is the unit's own although
    its land core differs, when its name declares the SAME district+section and
    one of the unit's OWN parcels.

    The gazette prints two parcel lists for one unit and they can start at
    different parcels (華中247: the 地號 cell starts 247, the 案名 names
    201-2、352), so the land core, which keys on the first parcel, scores 0.45.
    The parcel test is the one the city search already trusts
    (``_case_name_carries_parcel``, own_parcels). The section test was new here; the
    search has one of its own since 2026-12-25 (``stands_in_another_section``), because the
    city's answer does not keep to the section of the query. The parcel test cannot be
    dropped either: 09611231 is a case of 中南段二小段859, and the unit 861 has
    the same section and the same count. (Until 2026-12-24 this named 09608220 as
    foreign. It is 犁和102's own case under its former parcel 165; the test
    refuses it because the latest 地號 cell does not list 165. Board, M7.)
    """
    parcels = [str(p) for p in (own_parcels or ()) if str(p)]
    if not parcels or not city_lc:
        return False
    if _section_text(city_lc) != _section_text(own_land_core):
        return False
    return _case_name_carries_parcel(city_name, parcels[0], parcels)


def _land_core_count(land_core: str):
    """The declared parcel count of a land core (`…地號等N筆`), or None."""
    m = re.search(r"等(\d+)筆", land_core or "")
    return int(m.group(1)) if m else None


def _name_counts(case_name: str) -> list[int]:
    """The counts a case name declares: its `等N筆` and every `(原N筆)`."""
    import unicodedata
    n = unicodedata.normalize("NFKC", case_name or "")
    n = re.sub(r"(?<=\d) +(?=(?:地號|筆))", "", n)
    out = []
    cur = re.search(r"等(\d+)筆", n)
    if cur:
        out.append(int(cur.group(1)))
    out += [int(x) for x in re.findall(r"\(原(\d+)筆\)", n)]
    return out


def unit_accepts_case_name(own_land_core: str, case_name: str, own_parcels,
                           own_counts=()) -> bool:
    """unit-sibling-id-walk D1 + unit-count-rule: does the city's own case name
    belong to the unit?

    One predicate for the §8 gate, the sibling walk and the admission command
    (docs/inspections/inspection-batchF.md F1 phase 1 starts here). True when the name's land
    core equals the unit's or scores at least LINK_THRESHOLD, or the name declares
    the unit's own district+section and one of its own parcels (anchor-parcel
    drift) AND passes the count rule.

    The count rule (F7, decided by the user 2026-11-15): the name's declared count
    (`等N筆`), or one of its `(原N筆)`, equals the unit's count at ANY approval,
    that is a member of ``own_counts`` or the unit's own land-core count. It guards
    the own-parcel form only; a land-core match needs no count. With no
    ``own_counts`` the land-core count is the only count: the narrower rule, never
    a silent widening (the caller names that state in its report).

    A name with no land core (missing, or parcel-less like 崇仁新村) is False: the
    gate keeps such a name on no-evidence grounds in its own branch BEFORE it calls
    this, but a walk or an admission needs evidence FOR the unit.
    """
    return bool(_unit_membership_reason(own_land_core, case_name, own_parcels, own_counts))


def _count_rule_passes(case_name: str, own_counts, land_core: str) -> bool:
    """unit-count-rule (F7, decided by the user 2026-11-15): does the name declare
    a count the unit held at ANY approval? The name's `等N筆`, or one of its
    `(原N筆)`, must equal a member of ``own_counts`` or the unit's own land-core
    count. With no ``own_counts`` the land-core count is the only count: the
    narrower rule, never a silent widening (the caller names that state in its
    report). Shared by the §8 gate and, since D11 (2026-11-15 decision), the
    search guard's own-parcel form."""
    counts = {int(c) for c in (own_counts or ()) if c}
    core_count = _land_core_count(land_core)
    if core_count is not None:
        counts.add(core_count)
    return any(c in counts for c in _name_counts(case_name))


def _unit_membership_reason(own_land_core: str, case_name: str, own_parcels,
                            own_counts=()) -> str:
    """The rule that accepted a name for a unit: "land_core", "own_parcel", or ""
    when none did. The body of ``unit_accepts_case_name``, split out so
    ``membership_verdict`` can name the rule (F1 phase 1)."""
    name = (case_name or "").strip()
    city_lc = extract_landcore_from_case_name(name) if name else ""
    if not city_lc:
        return ""
    if (city_lc == own_land_core
            or compute_landcore_similarity(own_land_core, city_lc) >= _link_threshold()):
        return "land_core"
    if not _names_an_own_parcel_in_the_own_section(own_land_core, name, city_lc,
                                                   own_parcels):
        return ""
    return "own_parcel" if _count_rule_passes(name, own_counts, own_land_core) else ""


@dataclass(frozen=True)
class Unit:
    """What a membership decision knows about a unit (F1 phase 1)."""
    land_core: str
    own_parcels: tuple = ()
    own_counts: tuple = ()
    anchor_name: str = ""
    sections: tuple = ()        # section_forms(); empty: only the land core's section is known


@dataclass(frozen=True)
class Verdict:
    """A membership decision and the rule behind it."""
    accept: bool
    reason: str


MEMBERSHIP_POLICIES = ("search_guard", "gate", "offer", "node_tier3", "application")


def _names_a_full_own_parcel(unit: Unit, case_name: str) -> bool:
    """Does the name state one of the unit's parcels by its full number, in the unit's own section?

    The gate also reads 232-4 as 232, and so 文德232 fitted its neighbour 文德231-3 (11511010, 2026-12-24).
    A name can go on in a second section (信義段二小段133地號等12筆及信義段三小段4地號), whose parcels are others."""
    import unicodedata
    text = re.sub(r"\s+", "", unicodedata.normalize("NFKC", case_name or ""))
    own = re.sub(r"^.*?區", "", _section_text(unit.land_core))
    marks = [m for m in _NAME_TOKENS.finditer(text) if m["section"]]
    ends = [m.start() for m in marks[1:]] + [len(text)]
    stretches = [text[m.end():end] for m, end in zip(marks, ends) if re.sub(r"^.*區", "", m["section"]) == own]
    return any(_parcel_rule(s, p) == "exact" for s in stretches for p in unit.own_parcels)


def _sections_of(unit: Unit) -> tuple:
    return unit.sections or tuple(filter(None, [re.sub(r"^.*?區", "", _section_text(unit.land_core))]))


def membership_verdict(case_name: str, unit: Unit, policy: str, *,
                       searched_parcel=None, node_name: str = "",
                       node_landcore: str = "", node_parcels=None,
                       alt_landcores=None) -> Verdict:
    """F1 phase 1 (docs/inspections/inspection-batchF.md): does this case belong to this unit?

    One function, named policies. Each name-based site calls it with its own
    CURRENT rule, so the refactor changes no verdict (tests/test_membership_verdict.py
    pins every site over frozen inputs). Unifying two policies is F1 phase 2, one
    user decision at a time.

    * ``search_guard`` (S1, the city parcel search): the name carries the searched
      parcel (``exact``), the pre-subdivision stem (``stem``: also admits a larger
      neighbour's cases, F8) or one of the unit's own parcels (``own_parcel``, which
      since D11 also needs the count rule: a failing count reads
      ``count_refused``), or the anchor name corroborates a parcel-less name
      (``corroborated_area``); otherwise ``dropped``. None of the three parcel forms
      passes a name that stands in another section (``other_section``,
      guard-compares-section, 2026-12-25).
    * ``gate`` (S2, the §8 view-page gate, and since 2026-12-23 S5, the orphan
      place: S5-2, orphan-branch-gate-rule): ``unit_accepts_case_name`` with the
      unit's own parcels and counts: ``land_core`` or ``own_parcel``, else ``refused``.
    * ``offer`` (S3): the name's land core against the unit's at LINK_THRESHOLD,
      with no parcel list: ``land_core``, else ``no_land_core`` or
      ``below_threshold``. The user keeps it as it is (S3-1, 2026-12-23).
    * ``application`` (application-to-unit, 2026-12-24): an application of the district pages, and the doubt check
      of the identity draft. ``land_core``, or ``full_parcel``: the gate's own-parcel form with the full parcel
      number. ``short_parcel`` refuses what the gate takes by the number before the hyphen; a person can look.
    * ``node_tier3`` (S4): equal stage and kind and a land core at 0.85 against a
      node's: ``tier3``, else ``refused``.

    S6 (shared dates) and S7 (shared area words) rest on different evidence and are
    not case-name decisions; they are not policies here.
    """
    if policy == "search_guard":
        own = tuple(unit.own_parcels or ())
        parcel = searched_parcel if searched_parcel is not None else (own[0] if own else "")
        rule = _parcel_rule(case_name, parcel, own)
        # A parcel number names a place only together with its section: 振興段四小段176 is
        # not 文林段四小段176, and the city returns both for the one.
        if rule and stands_in_another_section(case_name, _sections_of(unit)):
            return Verdict(False, "other_section")
        # D11 (user decision 2026-11-15, d11-search-guard-count-rule): the
        # own-parcel form adopts the gate's count rule. A name that declares an
        # own parcel with a count the unit never declared is a neighbour's case
        # (the 54 measured pairs, e.g. 正義段三小段418's neighbour 419等9筆), and a
        # fresh discovery would otherwise re-admit the 46 held-by-no-project
        # pairs D2 left out. The exact form (the searched parcel itself) and the
        # stem form (F8) keep their behaviour.
        if rule == "own_parcel" and not _count_rule_passes(case_name, unit.own_counts,
                                                           unit.land_core):
            return Verdict(False, "count_refused")
        if rule:
            return Verdict(True, rule)
        if _corroborated_area(unit.anchor_name, case_name):
            return Verdict(True, "corroborated_area")
        return Verdict(False, "dropped")
    if policy == "gate":
        rule = _unit_membership_reason(unit.land_core, case_name, unit.own_parcels,
                                       unit.own_counts)
        return Verdict(bool(rule), rule or "refused")
    if policy == "offer":
        lc = extract_landcore_from_case_name(case_name or "")
        if not lc:
            return Verdict(False, "no_land_core")
        if (lc == unit.land_core
                or compute_landcore_similarity(unit.land_core, lc) >= _link_threshold()):
            return Verdict(True, "land_core")
        return Verdict(False, "below_threshold")
    if policy == "application":
        rule = _unit_membership_reason(unit.land_core, case_name, unit.own_parcels, unit.own_counts)
        if rule == "own_parcel":
            rule = "full_parcel" if _names_a_full_own_parcel(unit, case_name) else "short_parcel"
        return Verdict(rule in ("land_core", "full_parcel"), rule or "refused")
    if policy == "node_tier3":
        ok = _tier3_names_match(node_name, case_name, node_landcore,
                                node_parcels=node_parcels, alt_landcores=alt_landcores)
        return Verdict(ok, "tier3" if ok else "refused")
    raise ValueError(f"unknown membership policy: {policy!r}")


class ViewVerifiedDecision:
    """Outcome of the §8 decision pass over one cache's view-verified ids.

    kept / rejected / not_confirmed / label_errors are parallel views of the
    same id list: kept ids stay view-verified, rejected ids carry their reason
    ({reason, shape, label_ok, city_ok}), not_confirmed ids had no city name
    available (missing header = no evidence — the header_has_no_state rule),
    and label_errors are row-4 accepts whose 相關連結 label named another
    project.
    """

    def __init__(self):
        self.kept: list[str] = []
        self.rejected: dict[str, dict] = {}
        self.not_confirmed: list[str] = []
        self.label_errors: list[str] = []


def verify_view_verified_ids(own_land_core: str, ids: list[str],
                             city_names: dict, labels: dict,
                             own_parcels=(), own_counts=()) -> ViewVerifiedDecision:
    """§8 decision 1 (docs/viewer/viewer-UX.md §8): the city's own case name decides.

    | label (check 1) | city name (check 2) | result | reason |
    | --- | --- | --- | --- |
    | match | match | accept | — |
    | no match | no match | reject | label and city name name another project (shape A) |
    | match | no match | reject | label is right, id is wrong (shape B) |
    | no match | match | accept | — (the label error is logged) |

    The label and the city name are compared by land core at
    merge.LINK_THRESHOLD (extract_landcore_from_case_name +
    compute_landcore_similarity). A
    parcel-less name (崇仁新村 — no 地號) is not decidable by land core and
    does NOT reject. A missing city name is no evidence and does NOT reject;
    with a mismatching label the id is reported as "label not confirmed" — the
    label alone never rejects.

    A name whose land core does not match is still kept when it declares the
    unit's own district+section and one of ``own_parcels`` (anchor-parcel
    drift, section8-gate-anchor-parcel-drift). Without ``own_parcels`` the
    land-core rule alone decides.
    """
    out = ViewVerifiedDecision()
    for cid in ids:
        city_name = (city_names.get(cid) or "").strip()
        label = (labels.get(cid) or "").strip()
        city_lc = extract_landcore_from_case_name(city_name) if city_name else ""
        label_lc = extract_landcore_from_case_name(label) if label else ""
        # land cores equal by string identity also count as a match: both sides
        # are built the same way (build_land_core_key format), so equality is
        # the 1.0 case of compute_landcore_similarity.
        threshold = _link_threshold()
        label_ok = (label_lc == own_land_core
                    or compute_landcore_similarity(own_land_core, label_lc) >= threshold)
        if not city_lc:
            # No city name at all (missing header), or a parcel-less city name
            # (崇仁新村 — no 地號): neither is evidence of a foreign unit.
            # §8 open question 3 default + the parcel-less rule. The label
            # alone never rejects.
            out.kept.append(cid)
            if not label_ok:
                out.not_confirmed.append(cid)
            continue
        city_ok = unit_accepts_case_name(own_land_core, city_name, own_parcels,
                                         own_counts)
        if city_ok:
            out.kept.append(cid)
            if not label_ok:
                out.label_errors.append(cid)
        else:
            out.rejected[cid] = {
                "reason": ("label and city name name another project (shape A)"
                           if not label_ok else
                           "label is right, id is wrong (shape B)"),
                "shape": "A" if not label_ok else "B",
                "label_ok": label_ok,
                "city_ok": city_ok,
            }
    return out


def offer_rejected_ids(cache_dir: Path, rejected: dict[str, dict[str, str]], project_ids, *,
                       outside_out: Optional[dict] = None,
                       ambiguous_out: Optional[dict] = None) -> list[tuple[str, str, str]]:
    """§8 decision 2 (docs/viewer/viewer-UX.md §8): offer a rejected id to its own project.

    ``rejected`` maps {source_project_id: {case_id: city_case_name}}. For each
    rejected id, the land core of its city case name is matched against the
    stored ``land_core`` of the payload's projects (``project_ids``) at
    LINK_THRESHOLD:
    - exactly one other project matches → append the id to that cache's
      ``city_case_ids`` (append-only: the positional fallback binds by index),
      record ``adopted_from_view[cid] = source_project_id`` on the target,
      fetch its milestones when absent, and report the move;
    - zero matches → no move (the id stays only in ``view_rejected``);
    - more than one → no guess, the same rule data/project_aliases.json
      applies to ambiguous pairs. Nothing is written: ``view_rejected`` is in the
      payload, so ``ambiguous_out`` gets {(source, case_id): [the projects that fit]}.
      The source is one of them when its own former identity fits (09611281, 萬隆623).

    offer-pool-payload-only: a folder of no payload project (52 of 733 on
    2026-12-24) never receives an id. As the former identity of a payload project
    it still counts as that project when the owner is ambiguous: on that day
    10303242 (519地號等23筆) fitted 萬隆519地號等56筆 and the former text of 萬隆623,
    two projects of the payload, although the ledger confirms that they are one unit.
    When only such folders match, nothing is written and ``outside_out`` gets
    {(source, case_id): {folder: the project whose former identity it is, or ""}}.

    Matching uses the land core, never 編號 or project_id (both churn).
    Returns the moves as (source, target, case_id).
    """
    cache_dir = Path(cache_dir)
    owner_of = {resolve_cache_dir(cache_dir, pid).name: pid for pid in project_ids}
    payload = set(owner_of.values())
    renamed_to = {_project_cache_dir(cache_dir, former).name: pid
                  for pid, names in load_alias_table(cache_dir).items() if pid in payload for former in names}
    cores: dict[str, str] = {}
    for entry in sorted(cache_dir.iterdir()):
        rf = entry / "result.json"
        if not rf.is_file():
            continue
        try:
            data = json.loads(rf.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("land_core"):
            cores[entry.name] = data["land_core"]

    moves: list[tuple[str, str, str]] = []
    for src_pid, cases in rejected.items():
        src_folder = resolve_cache_dir(cache_dir, src_pid).name
        for cid, city_name in cases.items():
            lc = extract_landcore_from_case_name(city_name or "")
            if not lc:
                continue  # parcel-less name: not decidable, no offer
            hits = [folder for folder, core in cores.items()
                    if folder != src_folder
                    and membership_verdict(city_name or "", Unit(core), "offer").accept]
            if not any(folder in owner_of for folder in hits):
                if hits and outside_out is not None:
                    outside_out[(src_pid, cid)] = {f: renamed_to.get(f, "") for f in hits}
                continue
            fitting = {owner_of.get(f) or renamed_to.get(f) for f in hits} - {None}
            if len(fitting) != 1:  # ambiguous: never guess
                if ambiguous_out is not None:
                    ambiguous_out[(src_pid, cid)] = sorted(fitting)
                continue
            target_pid = fitting.pop()
            target = load_project_cache(cache_dir, target_pid)
            if target is None:
                continue
            if cid in target.foreign_cases:
                continue
            changed = False
            if cid not in target.city_case_ids:
                target.city_case_ids.append(cid)
                changed = True
                if cid not in target.case_milestones:
                    try:
                        ms = fetch_taipei_milestones_api(cid)
                        if ms:
                            target.case_milestones[cid] = ms
                            changed = True
                    except Exception:
                        pass  # a failed fetch leaves the id appended; the
                        # next refresh re-reads it like any other case
            if target.adopted_from_view.get(cid) != src_pid:
                target.adopted_from_view[cid] = src_pid
                changed = True
            # the source keeps the rejection recorded: the audit trail lives on
            # both caches (§8 design 3 — view_rejected on the source,
            # adopted_from_view on the target). The refresh pass writes it in
            # the normal flow; this backfill covers a direct offer call.
            source = load_project_cache(cache_dir, src_pid)
            if source is not None and cid not in source.view_rejected:
                source.view_rejected[cid] = {
                    "reason": "moved to its own project (adopted_from_view)",
                    "shape": "offer",
                    "adopted_by": target_pid,
                }
                save_project_cache(cache_dir, src_pid, source)
            if changed:
                # into the folder it was read from: a new one would hide the old one's other files
                save_project_cache(cache_dir, resolve_cache_dir(cache_dir, target_pid).name, target)
            moves.append((src_pid, target_pid, cid))
    return moves


def _case_name_carries_parcel(case_name: str, parcel: str,
                               own_parcels: tuple | list | None = None) -> bool:
    """True when the case's own name declares the searched parcel.

    The name is the platform's per-case unit declaration (§6.7 evidence), so a
    name lacking the parcel marks a foreign/sibling case. Comparisons are
    notation-normalized (之 ↔ -, full-width ↔ ASCII):
    - exact form: the full parcel as a standalone token (115 keeps 115地號 /
      115等18筆 / 115、… lists; rejects 115-3, 2115, 1151);
    - legacy mono form: when searching <mono>-<suno>, an older approval naming
      the pre-subdivision stem (<mono>地號/<mono>等…) still counts.

    bind-the-unplaced-by-searching-the-cell-section: a case that declares
    ANY of the unit's OWN parcels is kept too. The city indexes a case under
    whichever parcel it lists first, and the search finds it under that
    parcel while its name declares another of the unit's parcels (臨沂段
    三小段412's case 10305021 is indexed under 414 and names 412). The rule
    still drops a case of a DIFFERENT unit — the parcels it accepts are the
    unit's own.
    """
    return bool(_parcel_rule(case_name, parcel, own_parcels))


def _parcel_rule(case_name: str, parcel: str, own_parcels=None) -> str:
    """The parcel rule that admits a case name, as a name: "exact", "stem",
    "own_parcel", or "" when none does. ``_case_name_carries_parcel`` is
    ``bool(_parcel_rule(...))``; the order is the rule's own (F1 phase 1 splits
    S1 into its sub-rules; the legacy stem rule is pinned on its own, F8)."""
    name = normalize_parcel_token(case_name)
    parcel_n = normalize_parcel_token(str(parcel or ""))
    if not name or not parcel_n:
        return ""

    # A count is not a parcel: 等21筆, 21筆 and 等12(原13)筆 name no parcel 21, 12 or 13. The
    # unit 雅祥6 owns a parcel 21 and declares 21 parcels, so a neighbour's 228-5地號等21筆
    # passed the parcel test and the count rule through one number (11510012, 2026-12-23).
    def _token_hit(token: str, declared_only: bool) -> bool:
        pattern = rf"(?<![0-9.\-等]){re.escape(token)}"
        pattern += r"[地等]" if declared_only else r"(?![0-9\-]|\s*[)）]?\s*筆)"
        return re.search(pattern, name) is not None

    if _token_hit(parcel_n, declared_only=False):
        return "exact"
    mono = parcel_n.partition("-")[0]
    if mono != parcel_n and mono and _token_hit(mono, declared_only=True):
        return "stem"
    for own in (own_parcels or ()):
        own_n = normalize_parcel_token(str(own or ""))
        if not own_n:
            continue
        if _token_hit(own_n, declared_only=False):
            return "own_parcel"
        own_mono = own_n.partition("-")[0]
        if own_mono != own_n and own_mono and _token_hit(own_mono, declared_only=True):
            return "own_parcel"
    return ""


# A 地號 / 等N筆 declaration anywhere in a case name. Its absence is what makes a
# name "parcel-less" — the 崇仁新村 case names say nothing about parcels at all.
_PARCEL_DECLARED = re.compile(r"[0-9０-９]+\s*[地等]")

# Tokens that identify a place rather than a parcel. 段 marks a section name, 市/區 a
# district; matching only on those would corroborate every case in the same 段, which is
# the pollution §6.7 exists to keep out.
_NOT_AREA = ("段", "市", "區")

# Case-name boilerplate. Every 都市更新 case name ends in some of these, so a longest-common-
# run over two case names finds 更新事業計畫 before it finds anything about the place -- and
# '更新事業計畫' corroborates every project in Taipei. A run lying inside any of these is
# not evidence of a shared place.
_GENERIC_CASE_WORDS = (
    "都市更新", "更新事業", "事業計畫", "權利變換", "土地", "重建", "區段", "概要",
    "計畫", "變更", "擬訂", "臺北市", "臺北縣", "新北市", "都計畫", "都更", "公展",
    "都審", "開工", "使照", "竣工", "實施", "權利", "面積", "容積", "建築物", "住宅",
)


def _declares_parcel(case_name: str) -> bool:
    return bool(_PARCEL_DECLARED.search(normalize_parcel_token(case_name)))


def _is_generic(run: str) -> bool:
    return any(g in run or run in g for g in _GENERIC_CASE_WORDS)


def _place_candidates(name: str, min_len: int = 2) -> list[str]:
    """Strip plan boilerplate and section/district text, leaving place-name runs.

    Comparing two case names directly is hopeless: every 都市更新 case name ends in the same
    words, so a longest-common-run finds '更新事業計畫' — or a 4-char slice across a word
    boundary like '新事業計' — before anything about the place, and that corroborates every
    project in Taipei. Masking the boilerplate first is what makes the comparison mean
    something; filtering matches afterwards cannot, because the leak is a fragment.
    """
    s = normalize_parcel_token(name)
    for word in sorted(_GENERIC_CASE_WORDS, key=len, reverse=True):
        s = s.replace(word, "\x00")
    s = s.replace("段", "\x00").replace("市", "\x00").replace("區", "\x00")
    return [p for p in s.split("\x00") if len(p) >= min_len]


def _shared_place_run(a: str, c: str, min_len: int = 3) -> str:
    """The longest run of place-name text two names share, after boilerplate is masked out."""
    best = ""
    for pa in _place_candidates(a):
        if len(pa) <= len(best) or len(pa) < min_len:
            continue
        for pc in _place_candidates(c):
            run = pa if pa in pc else ""
            if len(run) > len(best):
                best = run
    return best


def _corroborated_area(anchor_name: str, case_name: str, min_len: int = 3) -> bool:
    """True when two names share a run of text that names a place.

    The §6.7 guard reads a name with no 地號 as a foreign case. That is wrong for a unit
    named for a place — 崇仁新村's cases declare no parcel precisely because the unit has
    no parcel-numbered name. So a parcel-less name is admitted only when it shares a
    place-name run with the gazette record, which is what makes it the *same* unit rather
    than a neighbour.

    Deliberately biased toward rejection: the run must be at least `min_len` characters and
    must not consist of section or district text, so two 更新單元 in one 段 that share only
    a district stay apart. A genuine unit whose area name is shorter stays rejected and is
    named in `search_rejected`, to be recorded by hand.
    """
    if not anchor_name or not case_name or _declares_parcel(case_name):
        # A name that declares a parcel of its own is never rescued: a conflicting 地號 is
        # positive evidence of a specific different unit, whatever area text it shares.
        return False
    return bool(_shared_place_run(anchor_name, case_name))


def _section_variants(section: str, anchor_name: str) -> list[str]:
    """The section as printed, then the same section without a leading place name.

    The gazette prints 崇仁新村青年段一小段 while the city's index holds 青年段一小段. Both
    halves of the key drift, and the section half is the one that actually blocks the
    search: with the prefix left on, every parcel variant returns an empty body, so the
    stem retry recovers nothing.

    The prefix is identified from the same shared place run used for corroboration rather
    than by guessing at 段 boundaries, which are not recoverable from the text (青年段一小段
    and 仁新村青年段一小段 are both suffix-段 strings). A section that is already a whole
    段-name yields no place run and therefore no extra request.
    """
    out = [section]
    run = _shared_place_run(anchor_name, section)
    if run and section.startswith(run):
        trimmed = section[len(run):]
        # A trimmed name that still opens on 段 is not a section name, it is the tail of one
        # (玉泉段二小段 → 段二小段), so it would only spend a request.
        if trimmed and not trimmed.startswith("段"):
            out.append(trimmed)
    return out


def fetch_taipei_milestones_api(case_id: str, strict: bool = False) -> dict[str, str]:
    """Fetch 階段辦理過程 milestones via Get_project168_second.ashx. ``strict`` raises on a
    body that is not JSON; an empty body stays "no dates"."""
    body = _post_taipei_api(TAIPEI_STAGE_API, {"case_id": case_id})
    try:
        rows = json.loads(body)
    except json.JSONDecodeError:
        if body.strip():
            count_answer(False)
            if strict:
                raise _not_an_answer(body) from None
        return {}
    if not isinstance(rows, list) or not rows:
        return {}

    milestones: dict[str, str] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        for field, label in STAGE_FIELD_MAP:
            val = row.get(field, "")
            if val and label not in milestones:
                # Normalise ISO datetimes (2020-11-17T00:00:00) to dates
                if "T" in str(val):
                    val = str(val).split("T")[0]
                milestones[label] = str(val)
    return milestones


def fetch_taipei_payload_api(url: str, case_id: str) -> dict[str, str]:
    """POST case_id to a payload endpoint (third/fourth.ashx) and return the row's
    non-empty fields as a plain dict. Empty/malformed bodies yield {}."""
    body = _post_taipei_api(url, {"case_id": case_id})
    try:
        rows = json.loads(body)
    except json.JSONDecodeError:
        if body.strip():
            count_answer(False)
        return {}
    row = rows[0] if isinstance(rows, list) and rows else (rows if isinstance(rows, dict) else {})
    if not isinstance(row, dict):
        return {}
    return {k: str(v) for k, v in row.items() if v not in ("", None) and str(v).strip() != ""}


def fetch_taipei_implementation_api(case_id: str) -> dict[str, str]:
    """Fetch 執行階段 payload via Get_project168_third.ashx (non-empty fields only)."""
    return fetch_taipei_payload_api(TAIPEI_THIRD_API, case_id)


def fetch_taipei_rewards_api(case_id: str) -> dict[str, str]:
    """Fetch 獎勵資料 payload via Get_project168_fourth.ashx (non-empty fields only)."""
    return fetch_taipei_payload_api(TAIPEI_FOURTH_API, case_id)


def fetch_taipei_168_list_api(page_size: int = 0) -> list[dict]:
    """The 168 fast-track programme's case list (D9c-2a's second id source).

    The list is the city's own register of the programme's cases, and it names
    ids the parcel search does not index (10708311, 11412011 — live probe
    2026-11-05). Each row carries the case id and the city's own case name
    (``T_name``), so a caller can SCOPE the list to a project's unit before
    spending a header request on it.

    **One request.** The endpoint's paging is broken: with ``pageSize=50`` each
    page advances by exactly ONE row (measured 2026-11-06 — page 0 starts at
    `09503232`, page 1 at `09503233`, page 2 at `09504081`), so a paged walk
    gathers 90 of the 466 rows in 40 requests. Asking for the whole list in one
    request (``pageSize=466``, the row count the endpoint itself reports in
    ``TotalCount``) returns all 466. The list grew since — ``TotalCount`` is
    read from the first row, and the request uses it.

    A failed request yields an empty list: the caller treats every id as a
    candidate, so an empty list costs recall, never correctness.
    """
    rows_out: list[dict] = []
    seen: set[str] = set()
    page = 0
    size = page_size
    global LAST_TAIPEI_API_ERROR
    LAST_TAIPEI_API_ERROR = ""   # per-call: an earlier call's cause must not mislabel this one
    while True:
        try:
            body = _post_taipei_api(TAIPEI_168_LIST_API, {
                "type": "project168",
                "pageIndex": str(page),
                "pageSize": str(size or 50),
            })
            rows = json.loads(body)
        except Exception as exc:
            # every page failed or every body was unparseable: the poller reads
            # this cause from its failure row (the 12-03~05 2026 empty-list
            # failures recorded nothing but the coarse message)
            LAST_TAIPEI_API_ERROR = "%s: %s" % (type(exc).__name__, exc)
            break
        if not isinstance(rows, list) or not rows:
            break
        before = len(rows_out)
        for row in rows:
            if not isinstance(row, dict):
                continue
            cid = str(row.get("case_id") or "").strip()
            if cid and cid not in seen:
                seen.add(cid)
                rows_out.append(row)
        if not size:
            # ask for the whole list in one request, using the count the
            # endpoint reports
            total = rows[0].get("TotalCount")
            if isinstance(total, int) and total > len(rows):
                size = total
                rows_out = []
                seen = set()
                continue
        if len(rows) < (size or 50):
            break
        if len(rows_out) == before:
            break          # the pages stopped advancing
        page += 1
        if page > 40:
            break
    return rows_out


class CaseList168:
    """The 168 list, once for all projects of a run: ``refresh_project(fetch_list=CaseList168())``.

    One download is three requests, and each project used to make its own (309 of the 1,116 requests of a gazette
    night). An empty list is the known failure of the service (2026-12-04 to 12-06), so it is not kept as the answer:
    the next project asks again, three times at most in a run."""

    def __init__(self, attempts: int = 3):
        self.attempts, self.asked, self.rows = attempts, 0, []

    def __call__(self) -> list[dict]:
        if not self.rows and self.asked < self.attempts:
            self.asked += 1
            self.rows = fetch_taipei_168_list_api()
        return self.rows

    def summary(self) -> str:
        return f"168 list: {f'{len(self.rows)} rows' if self.rows else 'not read'}, asked {self.asked} time(s)"


_MEMO_DATE_RE = re.compile(r"(\d{4})/(\d{1,2})/(\d{1,2})")


def _memo_date(memo: str) -> str:
    """The 核定公告 date in a 168 list row's MEMO, as ISO ("" when absent)."""
    m = _MEMO_DATE_RE.search(memo or "")
    if not m:
        return ""
    return "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3)))


def memo_date_source(rows: list[dict] | None = None):
    """``case_id -> 核定公告 date`` from the 168 list (D9f-2).

    The 核定公告 date is the day the city **announced** an approval, which is a
    **different date** from the 核定日期 (measured 2026-11-06: the two agree in
    99 of the 109 joinable rows and differ in 10, by weeks or months). It is
    therefore a **second confirmation**, never the source of a recovered date —
    and it is empty for every case where the publication's date and the
    platform's date disagree, so it cannot settle those either.

    The rows are read once and cached for the run: the list is one request
    (see :func:`fetch_taipei_168_list_api`).
    """
    cache: dict[str, str] = {}

    def source(case_id: str) -> str:
        if not cache:
            for r in (rows if rows is not None else fetch_taipei_168_list_api()):
                cid = str((r or {}).get("case_id") or "")
                d = _memo_date(str((r or {}).get("MEMO") or ""))
                if cid and d:
                    cache[cid] = d
        return cache.get(case_id, "")

    return source


def _project_cache_dir(cache_dir: Path, project_id: str) -> Path:
    safe_id = re.sub(r"[^\w\-]", "_", project_id)
    return cache_dir / safe_id


_ALIAS_CACHE: dict[str, dict[str, tuple[str, ...]]] = {}


def load_alias_table(cache_dir: Path) -> dict[str, tuple[str, ...]]:
    """Return current -> its former project_ids, for cache migration.

    A project's identity is the land-core slug of its newest approval, so it changes
    whenever that approval's parcel description or district is corrected. The cache
    directories are named on the former identity; resolving through this table keeps
    the ~28 hours of portal work already done instead of orphaning it. Built by
    ``scripts/build_project_aliases.py``, which pairs identities on member content
    and refuses ambiguous pairs.

    A project can have more than one former name (萬隆623: 519地號等23筆 and, since the join of 2026-12-27, 519地號等56筆).
    The last line of the file stands first: it is the one name that was read while the table held one for each project.
    """
    root = Path(cache_dir)
    if root in _ALIAS_CACHE:
        return _ALIAS_CACHE[root]
    table: dict[str, tuple[str, ...]] = {}
    for candidate in (root.parent / "project_aliases.json", root / "project_aliases.json"):
        if candidate.exists():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
                for old, new in (data.get("aliases") or {}).items():
                    table[new] = (old, *table.get(new, ()))
            except (json.JSONDecodeError, OSError, AttributeError):
                table = {}
            break
    _ALIAS_CACHE[root] = table
    return table


_OVERRIDE_CACHE: dict = {}

# Evidence every recorded link must carry. A view id alone is an assertion nobody can
# audit, and the failure it produces -- another project's milestones attached to this one
# -- is invisible downstream. The "reason" field specifically exists so that a future
# reader does not "fix" the underlying miss by loosening the parcel matcher.
_OVERRIDE_EVIDENCE = ("twur_url", "portal_title", "verified_on", "reason")


def load_twur_overrides(cache_dir: Path) -> dict[str, dict]:
    """Return project_id -> recorded portal link, for projects discovery could not match.

    Tracked configuration rather than derived data, exactly as
    `data/project_aliases.json` is: a per-project cache write would satisfy today's
    dataset and nothing else, and the next `--fresh` run would drop it with no record
    that it had ever been found. Records lacking evidence are dropped and reported.
    """
    root = Path(cache_dir)
    if root in _OVERRIDE_CACHE:
        return _OVERRIDE_CACHE[root]
    table: dict[str, dict] = {}
    for candidate in (root.parent / "twur_overrides.json", root / "twur_overrides.json"):
        if candidate.exists():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
                for pid, entry in (data.get("overrides") or {}).items():
                    if not entry.get("twur_view_id"):
                        print(f"[WARN] twur override for {pid} names no view id; ignored",
                              file=sys.stderr)
                        continue
                    missing = [f for f in _OVERRIDE_EVIDENCE if not entry.get(f)]
                    if missing:
                        print(f"[WARN] twur override for {pid} lacks {', '.join(missing)}; "
                              f"ignored -- an unattributed link cannot be audited",
                              file=sys.stderr)
                        continue
                    table[pid] = entry
            except (json.JSONDecodeError, OSError, AttributeError):
                table = {}
            break
    _OVERRIDE_CACHE[root] = table
    return table


def unattached_overrides(cache_dir: Path, known_project_ids) -> list[str]:
    """Recorded links whose project is not in the dataset.

    An identity churn would silently stop the record applying; surfacing it keeps the
    table honest instead of leaving a stale entry nobody notices.
    """
    known = set(known_project_ids)
    orphans = [pid for pid in load_twur_overrides(cache_dir) if pid not in known]
    for pid in orphans:
        print(f"[WARN] twur override names a project not in the dataset: {pid}")
    return orphans


def resolve_cache_dir(cache_dir: Path, project_id: str) -> Path:
    """The cache directory for ``project_id``, or the first of its former names that has one."""
    direct = _project_cache_dir(cache_dir, project_id)
    if direct.exists():
        return direct
    for former in load_alias_table(cache_dir).get(project_id, ()):
        aliased = _project_cache_dir(cache_dir, former)
        if aliased.exists():
            return aliased
    return direct


def load_project_cache(cache_dir: Path, project_id: str) -> Optional[DiscoveryResult]:
    project_cache = resolve_cache_dir(cache_dir, project_id)
    result_file = project_cache / "result.json"
    if result_file.exists():
        try:
            data = json.loads(result_file.read_text(encoding="utf-8"))
            result = DiscoveryResult(**data)
        except (json.JSONDecodeError, TypeError):
            result = None
        if result is not None:
            # D9c-2a: a stub and a richer ALIASED directory are MERGED, not
            # shadowed. `resolve_cache_dir` returns the current directory
            # whenever it exists, so a stub at the current id left the richer
            # directory unreadable — and the loss was silent: two nodes kept
            # the flag 節點未能對應平台案件 although the case and its
            # milestones were in the cache all along (南港566's 10708311,
            # 核定 2019-11-20, and 10006032, 核定 2016-02-25).
            #
            # The current directory's content wins a conflict (it is the newer
            # reading, written under the current identity), and its identity
            # fields are never overwritten.
            _merge_aliased_cache(cache_dir, project_id, project_cache, result)
            # Gap-fill only. A recorded link is a human assertion about a project discovery
            # could not resolve; letting it displace a real discovery result would mean one
            # careless record silently rewrites what the portal actually returned.
            if not result.twur_view_id:
                entry = load_twur_overrides(cache_dir).get(project_id)
                if entry:
                    result.twur_view_id = entry["twur_view_id"]
                    result.twur_url = entry.get("twur_url", "")
            return result
    return None


def _merge_aliased_cache(cache_dir: Path, project_id: str, project_cache: Path,
                         result: "DiscoveryResult") -> list[str]:
    """Union the case ids and milestones of each aliased directory into the
    current one. Returns what was added (empty when nothing was).

    The aliased directory is the project's FORMER identity (the alias table
    pairs the two on member content), so the ids it holds are this project's
    cases. The current directory's own content wins a conflict: it was
    written under the current identity and is the newer reading. The
    identity fields (`project_id`, `land_core`) are never overwritten — the
    current id is the one the dataset holds.
    """
    return [cid for former in load_alias_table(cache_dir).get(project_id, ())
            for cid in _merge_former_cache(cache_dir, project_id, project_cache, result, former)]


def _merge_former_cache(cache_dir: Path, project_id: str, project_cache: Path,
                        result: "DiscoveryResult", former: str) -> list[str]:
    """``_merge_aliased_cache`` for one former name."""
    aliased = _project_cache_dir(cache_dir, former)
    if not aliased.exists() or aliased == project_cache:
        return []
    result_file = aliased / "result.json"
    if not result_file.is_file():
        return []
    try:
        data = json.loads(result_file.read_text(encoding="utf-8"))
        other = DiscoveryResult(**data)
    except (json.JSONDecodeError, TypeError, OSError):
        return []

    added: list[str] = []
    for cid, rec in (other.foreign_cases or {}).items():
        if cid not in result.city_case_ids:
            result.foreign_cases.setdefault(cid, dict(rec))
    left = cases_that_left(result)
    known = set(result.city_case_ids) | left
    for cid in other.city_case_ids:
        if cid not in known:
            result.city_case_ids.append(cid)
            known.add(cid)
            added.append(cid)
    for cid, ms in (other.case_milestones or {}).items():
        if cid not in result.case_milestones and cid not in left:
            result.case_milestones[cid] = dict(ms or {})
            if cid not in added:
                added.append(cid)
    # the schedules and headers the merged ids need, so the resolver can
    # read them offline
    for cid in added:
        if cid in (other.case_schedules or {}) and cid not in result.case_schedules:
            result.case_schedules[cid] = other.case_schedules[cid]
        if cid in (other.case_headers or {}) and cid not in result.case_headers:
            result.case_headers[cid] = other.case_headers[cid]
        if cid in (other.case_case_names or {}) and cid not in result.case_case_names:
            result.case_case_names[cid] = other.case_case_names[cid]
        if cid in (other.candidate_names or {}) and cid not in result.candidate_names:
            result.candidate_names[cid] = other.candidate_names[cid]
    if added:
        print(f"[INFO] cache merge: {project_id} gained {len(added)} id(s) from "
              f"the aliased directory {former}: {', '.join(added)}")
        try:
            save_project_cache(Path(cache_dir), project_id, result)
        except OSError:
            pass
    return added


def save_project_cache(cache_dir: Path, project_id: str, result: DiscoveryResult, view_html: str = "") -> None:
    project_cache = _project_cache_dir(cache_dir, project_id)
    project_cache.mkdir(parents=True, exist_ok=True)

    result_file = project_cache / "result.json"
    result_file.write_text(json.dumps(asdict(result), ensure_ascii=False, indent=2), encoding="utf-8")

    if view_html:
        view_file = project_cache / "view.html"
        view_file.write_text(view_html, encoding="utf-8")

    # Taipei case pages are cached by fetch_url automatically


def cache_is_stale_for(cache_dir: Path, project_id: str, gazette_date: str) -> bool:
    """Whether a project cache was last written before ``gazette_date``.

    The signal is the cache file's mtime, not a stored field: no project cache
    carries a publication date (measured 2026-11-02 on all 726), so a check
    phrased on one would be inert in production. A cache whose milestones were
    captured before an approval was published cannot know that approval — the
    refresh-awaiting-approval-caches change; see also
    ``cached_cases_awaiting_approval`` for the targeted selector.
    """
    rf = resolve_cache_dir(Path(cache_dir), project_id) / "result.json"
    if not rf.exists():
        return False
    try:
        import datetime as _dt
        written = _dt.date.fromtimestamp(rf.stat().st_mtime)
        published = _dt.date.fromisoformat(str(gazette_date)[:10])
    except (ValueError, OSError):
        return False
    return written < published


# The moment a case is in between applying for approval and receiving it. A cache
# holding such a case was written before the approval existed, so re-fetching it is
# the only way the new 核定日期 can reach the payload.
#
# fix-row-order-tiebreak-and-view-badges D2: the application signal covers every
# application track, not only approval applications — 北投區-關渡段二小段-303's
# 11505020 carried only 申請計畫日期/申請權變日期 while the API already held its
# 核定日期 2026/09/30, so the narrow list skipped the cache and node 5 stayed on
# the positional fallback (the wrong badge + the inverted row).
_APPLICATION_FIELDS = (
    "申請核定日期", "權變申請核定日期",
    "申請計畫日期", "申請權變日期", "申請概要核准日期",
)


def cached_cases_awaiting_approval(case_milestones: dict | None,
                                   case_schedules: dict | None = None,
                                   case_headers: dict | None = None,
                                   superseded_by: dict | None = None) -> bool:
    """Whether any cached case carries an approval application and no approval.

    Pure, offline: computable from the cache alone, so the refresh pass can
    select its candidates without a single API call. A case whose cached status
    is terminal (自行撤回 / 已駁回 / 已失效) does not count: it was closed without
    approval and will never gain an approval date, yet it made 85 of 176
    projects candidates on 2026-11-02 (refresh-case-status D5).
    """
    schedules = case_schedules or {}
    headers = case_headers or {}
    replaced = superseded_by or {}
    for cid, ms in (case_milestones or {}).items():
        if not isinstance(ms, dict):
            continue
        if schedules.get(cid) in TERMINAL_SCHEDULES:
            continue
        # supersede D5: a re-filed case (header 無, or recorded as superseded)
        # carries an application and no approval forever.
        if cid in replaced or str(headers.get(cid, "x")).strip() in ("", "無"):
            continue
        approved = any(ms.get(f) for f in _APPROVAL_FIELDS)
        applied = any(ms.get(f) for f in _APPLICATION_FIELDS)
        if applied and not approved:
            return True
    return False


def header_has_no_state(header: dict | None) -> bool:
    """A header row that exists and whose NAME is 無 or empty. A missing row
    ({} / None) is no evidence and is NOT this."""
    return bool(header) and str(header.get("NAME", "")).strip() in ("", "無")


def state_of_header(header: dict | None) -> str:
    """Map a case header's 目前辦理情形 (NAME) to a per-case badge state.

    Returns "無" when NAME reads 無, "NA" when NAME is empty, or "" when the row
    is missing or reads anything else. header_has_no_state keeps the broader
    no-state notion (無 and empty) for the supersede trigger; this helper splits
    them so the viewer badge can label each honestly.
    """
    if not header:
        return ""
    name = str(header.get("NAME", "")).strip()
    if name == "無":
        return "無"
    if name == "":
        return "NA"
    return ""


SUPERSEDE_MIN_LABELS = 3


def find_superseding_case(cid: str, case_milestones: dict,
                          header_names: dict) -> tuple[str, str, list[str]]:
    """The case the city re-filed ``cid`` as, or why none. Pure.

    A successor has the identical header case name, a numerically greater id,
    and the same date for every application date ``cid`` carries (the five
    ``_APPLICATION_FIELDS``; at least one required). ``cid`` must also carry at
    least SUPERSEDE_MIN_LABELS dated labels. Other dates may differ: a re-filed
    case restates its filing and re-runs later steps
    (match-superseding-case-on-application-dates, the maintainer's decision
    2026-11-02 — 雅祥227-4's 11009142 → 11510001 held its exhibition again;
    吉林705-3's 10410012 → 11503012 records another 召開幹事會日期). The strict
    every-date rule (supersede D2) refused both.

    Returns ``(succ, "", differs)`` for exactly one candidate, where ``differs``
    lists ``cid``'s dated labels the successor does not share (so the looser
    match stays auditable); ``("", "none", [])`` or ``("", "ambiguous", [])``
    otherwise. Measured: 11211211 → 11409026 and 10806141 → 11510017 differ in
    nothing.
    """
    own = {k: v for k, v in (case_milestones.get(cid) or {}).items() if v}
    applied = {k: own[k] for k in _APPLICATION_FIELDS if own.get(k)}
    name = (header_names.get(cid) or "").strip()
    if len(own) < SUPERSEDE_MIN_LABELS or not applied or not name:
        return "", "none", []
    try:
        own_no = int(cid)
    except ValueError:
        return "", "none", []
    hits = []
    for other, ms in case_milestones.items():
        if other == cid or (header_names.get(other) or "").strip() != name:
            continue
        try:
            if int(other) <= own_no:
                continue
        except ValueError:
            continue
        ms = ms or {}
        if all(ms.get(k) == v for k, v in applied.items()):
            hits.append(other)
    if len(hits) == 1:
        succ_ms = case_milestones.get(hits[0]) or {}
        return hits[0], "", [k for k, v in own.items() if succ_ms.get(k) != v]
    return "", ("ambiguous" if hits else "none"), []

def _not_an_answer(body: str) -> ValueError:
    """For the ``strict`` adapters: a block page is a failed read, not an empty answer."""
    return ValueError(f"not an answer of the case server: {body.strip()[:60]!r}")


def fetch_taipei_case_header_api(case_id: str, strict: bool = False) -> dict:
    """Fetch the 基本資料 case header row via get_project168_top.ashx ({} if none).

    Its ``NAME`` is the platform's 目前辦理情形; measured identical to the data1
    辦理進度 (Get_project168_First ``name_progress_no``) on all 13 cases checked
    2026-11-02, so one call per case suffices. ``strict`` raises ValueError on a body that is
    not JSON (find-new-cases D9); an unknown number answers ``[]``, which stays {}."""
    body = _post_taipei_api(TAIPEI_TOP_API, {"case_id": case_id})
    try:
        rows = json.loads(body)
    except json.JSONDecodeError:
        count_answer(False)
        if strict:
            raise _not_an_answer(body) from None
        return {}
    row = rows[0] if isinstance(rows, list) and rows else rows
    return row if isinstance(row, dict) else {}


def refresh_project(cache_dir: Path, project_id: str, fetch=None,
                    fetch_status=None, search=None, search_key=None,
                    fetch_implementation=None, fetch_rewards=None,
                    fetch_list=None, fetch_portal=None, search_extra=None,
                    parcel_budget=None, held=None, permit_budget=None, fresh_page=False) -> dict:
    """Re-fetch the milestones and status of a cache's cases, in place.

    Thin driver over the platform adapters: ``fetch(case_id) -> {label: date}``
    (default :func:`fetch_taipei_milestones_api`), ``fetch_status(case_id) ->
    header row`` (default :func:`fetch_taipei_case_header_api`) and
    ``search(section, parcel, dropped_out=, anchor_name=)`` (default
    :func:`search_taipei_cases_api`). The status and search adapters default on
    only when ``fetch`` does too — the production call — so a caller injecting a
    milestone fetcher alone stays offline (refresh-case-status D4, supersede D4).
    Every other cached field is preserved, and the report names each change so
    the effect is auditable.

    A non-empty milestone reply REPLACES the case's milestones: the old
    ``{**before, **fetched}`` merge kept dates the city withdrew forever
    (光華段四小段-282 11408032's 申請核定日期). A withdrawn approval date is the one
    exception — it decides the node binding, so it is kept and reported as a
    conflict rather than dropped silently. An empty reply changes nothing.

    supersede-headerless-cases-and-discover-new-ids: before the per-case pass the
    parcel search discovery used is repeated with ``search_key = (section,
    first_parcel, anchor_name)``, and every case id it returns that the cache
    lacks is APPENDED to ``city_case_ids`` — never re-ordered, the positional
    fallback binds by index — because a case filed after the cache was written
    was otherwise invisible (虎林段四小段-38's 11510017). After the pass, a case
    whose header reads 無 is matched to the case the city re-filed it as
    (:func:`find_superseding_case`).

    D7: after the per-case pass the merged milestone projection is re-derived
    from the cases, so it cannot drift from them.

    D8: ``fetch_implementation`` and ``fetch_rewards`` re-fetch the execution
    and rewards layers for every live approved case that has no entry. They
    default on only when ``fetch`` does too — the production call — so an
    offline caller stays offline.

    D13: a case whose header row AND milestones are both empty is labelled 無.
    The id and the cached data stay; no removal is claimed.

    D9c-2a: ``fetch_list`` is the SECOND id source — the city's 168
    fast-track list, which names case ids the parcel search does not index.
    Each id it returns is confirmed by that case's own header before it
    enters the project's case list.

    bind-the-unplaced-by-searching-the-cell-section: ``fetch_portal`` is the
    THIRD id source — the national portal's own title search, which finds a
    unit the parcel search does not index at all (懷生段一小段928's case
    10002141). It is asked only when the parcel search and the 168 list both
    return nothing, so it runs for the projects that need it and not for all
    of them. Each id it names is confirmed by that case's own header before it
    enters the project's case list, and the id is APPENDED — never inserted —
    so the existing ids keep their positions (the positional fallback binds
    by index).

    refresh-searches-every-parcel: ``search_key`` may name every parcel and the 地號
    cell's section (``anchor_search_key``). The first parcel is asked as before, and its
    failure fails the project. The others are asked only with a ``parcel_budget``, within
    its limits, through ``search_extra(section, parcel)``; a case found only there joins on
    the unit rule and never when ``held`` names another holder. A failure THERE is reported
    in ``report["parcel_search"]`` and does not fail the project, nor does a failed read of
    a case found there: the daily cycle stops at the first failed step.

    last-asked-record: every source that answered completely gets a time in the project's record
    (``urtpe/answers.py``), and ``report["not_answered"]`` names the others that were asked. The
    permit data of a case that can still change is read again, within ``permit_budget``. With
    ``fresh_page`` the linked national page is asked again and not read from its stored copy; a reply
    that is no such page changes nothing and is an error of the project.
    """
    if fetch is None:
        fetch = fetch_taipei_milestones_api
        if fetch_status is None:
            fetch_status = fetch_taipei_case_header_api
        if search is None:
            search = search_taipei_cases_api
        if fetch_implementation is None:
            fetch_implementation = fetch_taipei_implementation_api
        if fetch_rewards is None:
            fetch_rewards = fetch_taipei_rewards_api
        if fetch_list is None:
            fetch_list = fetch_taipei_168_list_api
        if search_extra is None:
            def search_extra(section, parcel):
                return search_taipei_cases_for_node(section, parcel, strict=True)
    since = answers.now_iso()
    heard = {s: Heard() for s in answers.SOURCES}
    cached = load_project_cache(Path(cache_dir), project_id)
    report: dict = {"project_id": project_id, "updated": [], "still_awaiting": [],
                    "closed": [], "status_changes": [], "removed": [],
                    "conflicts": [], "added": [], "superseded": [],
                    "no_successor": [], "ambiguous": [], "not_searched": False,
                    "view_rejected_ids": [], "view_label_errors": [],
                    "view_not_confirmed": [], "labelled_wu": [],
                    "implementation_refetched": [], "payload_sizes": [],
                    "unconfirmed": [], "view_rejection_lifted": [],
                    "view_gate_no_parcels": [], "view_gate_no_counts": [],
                    "land_core_healed": [], "parcel_search": {}, "foreign_skipped": [],
                    # last-asked-record: the sources that were asked and did not answer every request
                    "not_answered": [],
                    "permit_changes": [], "permits_kept": [], "permits_reread": 0, "permits_left_out": 0,
                    "permits_finished": 0, "headers_read": 0,
                    "page": "", "page_changes": [], "page_added": [],       # page: "", stored, read
                    "error": ""}
    if cached is None:
        report["error"] = "no cache"
        return report
    changed = False
    report_error = ""

    # ── the unit's land core (gate-reads-project-land-core) ─────────────────
    # The §8 gate and the re-decision compare a city name with cached.land_core.
    # 市府220-2's copy read 中正區 for two months and refused a correct case. The
    # project id spells the core, so a core that contradicts a unit id is healed
    # here, before either decision reads it, and named in the report. An id that
    # is not a unit id (a -N twin, 未解析-N) keeps the cache's own core.
    expected_core = expected_land_core_of_project_id(project_id)
    if expected_core and cached.land_core != expected_core:
        report["land_core_healed"] = [cached.land_core, expected_core]
        cached.land_core = expected_core
        changed = True

    # ── the unit's own parcels (section8-gate-anchor-parcel-drift D2) ───────
    # A key that carries the parcel list is the freshest reading; it
    # overwrites the cache's. A key without one (three of the six callers) or
    # no key at all leaves the cache's own list in place, so the §8 gate gives
    # the same answer on every call path.
    if search_key and len(search_key) > 3 and search_key[3]:
        first = str(search_key[1] or "")
        key_parcels = ([first] if first else []) + [
            str(x) for x in search_key[3] if str(x) and str(x) != first]
        if key_parcels and key_parcels != cached.own_parcels:
            cached.own_parcels = key_parcels
            changed = True

    # ── the parcel search, before anything is read or written ───────────────
    search_status: dict[str, str] = {}
    found_under: dict[str, str] = {}          # case id -> the additional parcel it is under
    more_parcels: Optional[tuple] = None
    if search and search_key and all(search_key[:2]):
        section, parcel, anchor_name = (list(search_key) + [""])[:3]
        # The guard knows EVERY parcel of the unit: the city's name can declare
        # another one than the gazette prints first (臨沂段三小段412's case is
        # indexed under 414, 復興段一小段3's under 7).
        unit_parcels = [parcel]
        for extra in (search_key[3] if len(search_key) > 3 else ()) or ():
            extra = str(extra or "").strip()
            if extra and extra not in unit_parcels:
                unit_parcels.append(extra)
        # the 地號 cell's section, when it differs from the 案名's
        extra_sections = []
        cell_section = str(search_key[4] if len(search_key) > 4 else "" or "")
        if cell_section and cell_section != section:
            extra_sections.append(cell_section)
        dropped: dict[str, str] = {}
        try:
            with listening(heard["search"]):
                try:
                    entries = search(section, parcel, dropped_out=dropped,
                                     anchor_name=anchor_name or "",
                                     extra_sections=extra_sections,
                                     own_parcels=unit_parcels,
                                     # D11: the guard's own-parcel form reads the
                                     # cache's counts and its healed land core.
                                     own_counts=cached.own_counts,
                                     land_core=cached.land_core) or []
                except TypeError:
                    # an adapter that does not take the extra forms
                    entries = search(section, parcel, dropped_out=dropped,
                                     anchor_name=anchor_name or "") or []
        except Exception as exc:  # a failed search is a failure, not "nothing new"
            report["error"] = f"search: {type(exc).__name__}: {exc}"
            return report
        if parcel_budget is not None and search_extra is not None:
            more_parcels = _search_more_parcels(
                cache_dir, project_id, cached, section=section, parcels=unit_parcels,
                budget=parcel_budget, anchor_name=anchor_name or "",
                extra_sections=extra_sections, held=held, search=search_extra,
                known={str(e.get("case_id") or "") for e in entries}, ignore=set(dropped))
            report["parcel_search"] = more_parcels[0]
            found_under = {f["case_id"]: f["parcel"] for f in more_parcels[0]["found"]}
            entries = [*entries, *more_parcels[0]["found"]]
        recorded = set(cached.foreign_cases)
        entries, report["foreign_skipped"] = _without_foreign(cached, entries)
        changed = changed or set(cached.foreign_cases) != recorded
        # A rejected case waits for a person or for the re-decision below, also when the search returns it
        # with a name that fits now (rejected-case-leaves-every-layer D5).
        known = set(cached.city_case_ids) | set(cached.case_milestones) | cases_that_left(cached)
        for e in entries:
            cid = str(e.get("case_id") or "")
            if not cid or cid in known:
                continue
            known.add(cid)
            cached.city_case_ids.append(cid)
            cached.case_milestones[cid] = {}
            if e.get("case_name"):
                cached.candidate_names[cid] = e["case_name"]
            if e.get("schedule"):
                cached.case_schedules[cid] = e["schedule"]
                search_status[cid] = e["schedule"]
            else:
                search_status[cid] = ""
            changed = True
    elif search:
        report["not_searched"] = True

    # ── the SECOND id source: the 168 list, scoped and confirmed ───────────
    # D9c-2a: the city's parcel search does not index every approved case
    # (10708311, 11412011 — live probe 2026-11-05), so a project whose case
    # the search cannot reach keeps the flag 節點未能對應平台案件 forever.
    # The 168 list names those ids. It is a register of cases, not of one
    # project's cases, so an id from it is a CANDIDATE: it enters the case
    # list only when the case's own header confirms it (a row with a 案名).
    # An empty header is not a confirmation — one empty response is no
    # evidence, the same rule the 無 label follows.
    #
    # The list is SCOPED by the project's own section first, so a refresh
    # spends a header request only on the ids that name its section. The
    # section comes from the search key the refresh already has.
    if fetch_list is not None and search_key and all(search_key[:2]):
        section = str(search_key[0] or "")
        try:
            list_rows = list(fetch_list() or [])
        except Exception as exc:  # a failed list is a failure, not "nothing"
            report["error"] = f"168 list: {type(exc).__name__}: {exc}"
            return report
        known = set(cached.city_case_ids) | set(cached.case_milestones) | cases_that_left(cached)
        for row in list_rows:
            cid = str((row or {}).get("case_id") or "").strip()
            if not cid or cid in known:
                continue
            case_name = str((row or {}).get("T_name") or "").strip()
            # the scope is the section AND the parcel, ADJACENT — the city
            # writes 玉成段二小段166地號. A section alone names 504 projects
            # (中山段一小段 appears in many), and the parcel alone names 246
            # (the same number in many sections).
            parcel = str(search_key[1] or "")
            if not (section and parcel):
                continue
            if not re.search(re.escape(section) + r"\s*" + re.escape(parcel)
                             + r"(?:地號|$)", case_name):
                continue          # the list names another unit's case
            try:
                header = fetch_status(cid) if fetch_status else None
            except Exception as exc:
                report["error"] = f"{cid}: header {type(exc).__name__}: {exc}"
                return report
            if not header or not str(header.get("CASE_NAME", "") or "").strip():
                report["unconfirmed"].append(cid)
                continue
            known.add(cid)
            cached.city_case_ids.append(cid)
            cached.case_milestones[cid] = {}
            cached.case_case_names[cid] = str(header.get("CASE_NAME", "")).strip()
            name = str(header.get("NAME", "")).strip()
            if name:
                cached.case_headers[cid] = dict(header)
            changed = True
            report["added"].append({"case_id": cid, "schedule": "",
                                    "name": name,
                                    "source": "168 list (header-confirmed)"})

    # ── the per-case pass ──────────────────────────────────────────────────
    header_names: dict[str, str] = {}
    headers_read: set[str] = set()         # an emptied case answers with no name
    no_state: set[str] = set()
    labelled_wu: list[str] = []

    def _take_back(cid: str, exc: Exception) -> None:
        """A failed read of a case found under an additional parcel is not a failure of the
        project: the case leaves the cache and this report."""
        _withdraw_found_case(cached, cid, section, more_parcels, parcel_budget,
                             f"{type(exc).__name__}: {exc}")
        del found_under[cid]
        search_status.pop(cid, None)
        header_names.pop(cid, None)
        no_state.discard(cid)
        for kind in ("added", "updated", "status_changes", "removed", "conflicts"):
            report[kind] = [x for x in report[kind] if x["case_id"] != cid]

    # rejected-case-leaves-every-layer D4: a case that left is not asked again. The pass of 2026-11-06 asked about three
    # rejected cases that had kept their dates, and wrote the figures of 吉林603 into 大安557. What such a case left behind
    # stays for `remove_foreign_cases`: a night that removed it here would be held back (`nightly.explain`).
    left = cases_that_left(cached)
    for cid in [c for c in cached.case_milestones if c not in left]:
        before = cached.case_milestones.get(cid) or {}
        misses = heard["dates"].missed + heard["headers"].missed
        try:
            with listening(heard["dates"]):
                fetched = {k: v for k, v in (fetch(cid) or {}).items() if v}
            with listening(heard["headers"]):
                header = fetch_status(cid) if fetch_status else None
            headers_read.add(cid)
            if (cid in found_under and fetch_status
                    and not str((header or {}).get("CASE_NAME") or "").strip()):
                # the adapter reads a block page as {}; 3 of 2,035 held cases have no
                # header name, all of them 無 (measured 2026-12-23)
                raise LookupError("its header names no case")
        except Exception as exc:  # a source failure leaves the cache untouched
            if cid in found_under:
                _take_back(cid, exc)
                continue
            report["error"] = f"{cid}: {type(exc).__name__}: {exc}"
            return report
        # D13: the city moved a case to a new id and emptied the old one
        # (青年130's 11501041 → 11510008; 虎林38's 11410001 → 11502012). One
        # empty response is no evidence — the request may have failed — but TWO
        # empty sources in the same refresh is the measured shape. The case
        # keeps its id, its cached data and its place in the case list; the
        # label claims no removal, it only says the case is now 無.
        #
        # The rule is unconditional: the LIVE read decides, not what the cache
        # held. A case whose cached milestones are already empty (虎林38's
        # 11410001) is exactly the shape the rule is for — the city emptied it
        # and the cache never learned.
        #
        # A block page reads as "empty" in both adapters and is no evidence (last-asked-record).
        if not fetched and not header and misses == heard["dates"].missed + heard["headers"].missed:
            was = cached.case_schedules.get(cid, "")
            if was != "無":
                cached.case_schedules[cid] = "無"
                labelled_wu.append(cid)
                report["status_changes"].append(
                    {"case_id": cid, "was": was, "now": "無",
                     "name": "header and milestones both empty"})
                changed = True

        if fetched:
            new = dict(fetched)
            for label, was in before.items():
                if label in new or not was:
                    continue
                if label in _APPROVAL_FIELDS:
                    new[label] = was
                    report["conflicts"].append(
                        {"case_id": cid, "label": label, "was": was})
                else:
                    report["removed"].append(
                        {"case_id": cid, "label": label, "was": was})
        else:
            new = dict(before)
        if new != before:
            changed = True
        cached.case_milestones[cid] = new
        old_ok = next((before.get(f) for f in _APPROVAL_FIELDS if before.get(f)), "")
        new_ok = next((new.get(f) for f in _APPROVAL_FIELDS if new.get(f)), "")
        if new_ok and new_ok != old_ok:
            report["updated"].append({"case_id": cid, "核定日期": new_ok, "was": old_ok})
        if header:  # a missing row ({} / None) is no evidence
            name = str(header.get("NAME", "")).strip()
            case_name = str(header.get("CASE_NAME", "") or "").strip()
            header_names[cid] = case_name
            # resolve-recno-case D4: store the header's own approval dates
            # beside the NAME — data2 sometimes copies another case's date
            # (玉泉11's 09504263, 吉林705's 09307104), the header is the
            # second source the node resolver reads offline. Legacy caches
            # carry a bare NAME string; a new write upgrades the entry to the
            # dict shape when the header carries dates.
            hdr_dates = {}
            if header.get("uro_chk_date"):
                hdr_dates["uro_chk_date"] = str(header["uro_chk_date"])
            if header.get("uro_chk_date2"):
                hdr_dates["uro_chk_date2"] = str(header["uro_chk_date2"])
            new_entry = dict(case_header_entry(cached.case_headers, cid))
            new_entry["NAME"] = name
            new_entry.update(hdr_dates)
            wanted = (new_entry["uro_chk_date" if "uro_chk_date" in new_entry
                      else "NAME"] if not hdr_dates and len(new_entry) == 1
                      else None)
            if wanted is not None:
                # no dates on this header and no prior dates: keep the legacy
                # bare-string shape so unchanged caches stay byte-stable
                if cached.case_headers.get(cid) != name:
                    cached.case_headers[cid] = name
                    changed = True
            else:
                if cached.case_headers.get(cid) != new_entry:
                    cached.case_headers[cid] = new_entry
                    changed = True
            # §8: persist the city's own case name beside the state, so the
            # view-verified verification and the offer step decide offline.
            if cached.case_case_names.get(cid) != case_name:
                cached.case_case_names[cid] = case_name
                changed = True
            header_state = state_of_header(header)
            if header_state:
                no_state.add(cid)
            was_status = cached.case_schedules.get(cid, "")
            status = refreshed_schedule(was_status, schedule_from_top(header), new,
                                        header_state=header_state)
            if status != was_status:
                report["status_changes"].append(
                    {"case_id": cid, "was": was_status, "now": status, "name": name})
                if status:
                    cached.case_schedules[cid] = status
                else:
                    cached.case_schedules.pop(cid, None)
                changed = True
        if cid in search_status:
            report["added"].append({"case_id": cid,
                                    "schedule": cached.case_schedules.get(cid, ""),
                                    "name": cached.case_headers.get(cid, ""),
                                    **({"parcel": found_under[cid]}
                                       if cid in found_under else {})})

    # ── the implementation layer: re-fetch the cases that lack it ───────────
    # D8: the refresh never fetched data3/data4, so a project whose payload
    # was empty stayed empty forever (文山區-實踐段二小段-641's case 09009032
    # holds 開工 2004/09/24 and 使照 2007/10/31 at the live endpoint, and the
    # cache holds neither). The selection is PER CASE: a project whose payload
    # holds entries for other cases still needs the missing one (青年130 holds
    # entries for two of its three cases, and the third carries the dates).
    #
    # last-asked-record: a held entry is read again while the case can still change. On
    # 2026-12-24, 334 cases were under construction with no 使照, and no job asked again.
    permit_budget = permit_budget or RereadBudget()
    for cid in [c for c in cached.case_milestones if c not in left]:
        status, ms = cached.case_schedules.get(cid, ""), cached.case_milestones.get(cid)
        if not answers.approved_and_live(status, ms):
            continue
        if cached.implementation.get(cid):
            if not answers.permit_can_change(status, ms, cached.implementation[cid]):
                report["permits_finished"] += 1
            elif fetch_implementation:
                changed = _read_permit_again(cached, cid, fetch_implementation, permit_budget,
                                             heard["permits"], report) or changed
            continue
        before_impl = len(cached.implementation.get(cid) or {})
        try:
            with listening(heard["permits"]):
                impl = fetch_implementation(cid) if fetch_implementation else {}
        except Exception as exc:  # a failed fetch leaves the cache untouched
            if cid in found_under:
                _take_back(cid, exc)
                continue
            report["error"] = f"{cid}: implementation {type(exc).__name__}: {exc}"
            return report
        if impl:
            cached.implementation[cid] = impl
            changed = True
        try:
            rew = fetch_rewards(cid) if fetch_rewards else {}
        except Exception as exc:
            if cid in found_under:
                _take_back(cid, exc)
                continue
            report["error"] = f"{cid}: rewards {type(exc).__name__}: {exc}"
            return report
        if rew:
            cached.rewards[cid] = rew
            changed = True
        report["implementation_refetched"].append(
            {"case_id": cid, "implementation_keys": len(impl),
             "reward_keys": len(rew), "before_keys": before_impl})
        # the before/after size of the PROJECT payload, so a shrink is visible
        # (雅祥227: the 無 case's 26-key payload gives way to the live
        # sibling's 1-key payload — a real shrink, named in the report)
        report["payload_sizes"].append({
            "case_id": cid,
            "implementation_keys": len(impl),
            "reward_keys": len(rew),
        })

    # ── the twin pass: which case did the city re-file a 無 case as? ─────────
    for cid in sorted(no_state):
        succ, why, differs = find_superseding_case(
            cid, {c: ms for c, ms in cached.case_milestones.items() if c not in left}, header_names)
        if succ:
            if cached.superseded_by.get(cid) != succ:
                cached.superseded_by[cid] = succ
                changed = True
            report["superseded"].append({"case_id": cid, "by": succ,
                                         "differs": differs})
        elif why == "ambiguous":
            report["ambiguous"].append(cid)
        elif any((cached.case_milestones.get(cid) or {}).get(f) for f in _APPLICATION_FIELDS):
            report["no_successor"].append(cid)

    # ── classification ──────────────────────────────────────────────────────
    for cid in [c for c in cached.case_milestones if c not in left]:
        new = cached.case_milestones[cid]
        new_ok = next((new.get(f) for f in _APPROVAL_FIELDS if new.get(f)), "")
        if new_ok or not any(new.get(f) for f in _APPLICATION_FIELDS):
            continue
        if cid in no_state or cid in cached.superseded_by:
            continue  # reported as superseded / no_successor / ambiguous
        if cached.case_schedules.get(cid, "") in TERMINAL_SCHEDULES:
            report["closed"].append(cid)
        else:
            report["still_awaiting"].append(cid)

    # fix-row-order-tiebreak-and-view-badges D3: re-run the national view-page
    # absorb so a backfilled cache gains view_verified_case_ids (and any case id
    # the page names that the parcel search missed). Once per project — it ran
    # once per case before supersede-headerless-cases (§36 residual).
    # section8-gate-anchor-parcel-drift D3: a rejection the gate wrote under an
    # older rule stands only while the current rule still rejects the id. Re-
    # decide each gate-written (shape A/B) rejection whose city name is held,
    # BEFORE the absorb: the absorb skips ids in view_rejected (S3a), so a
    # lifted id is re-added with its milestones and the merge below no longer
    # drops it. Offer-step records (shape "offer") are not the gate's and
    # stand. An id the rule still rejects keeps its record and is not fetched.
    for cid, rec in list(cached.view_rejected.items()):
        if (rec or {}).get("shape") not in ("A", "B"):
            continue
        held_name = (cached.case_case_names.get(cid) or "").strip()
        if not held_name:
            continue  # no evidence to change the record
        again = verify_view_verified_ids(
            own_land_core=cached.land_core, ids=[cid],
            city_names={cid: held_name}, labels={},
            own_parcels=cached.own_parcels, own_counts=cached.own_counts)
        if cid in again.kept:
            del cached.view_rejected[cid]
            report["view_rejection_lifted"].append(cid)
            changed = True

    live_page = ""
    view_id = cached.twur_view_id or ""
    if not view_id and cached.twur_url:
        m = re.search(r"view/(\d+)", cached.twur_url)
        view_id = m.group(1) if m else ""
    if view_id and not cached.twur_name:
        # label-by-own-name: the cache predates twur_name — parse the cached
        # view.html (re-parse, no request) before/instead of a re-fetch.
        _vh = resolve_cache_dir(Path(cache_dir), project_id) / "view.html"
        if _vh.is_file():
            try:
                parsed = parse_view_title(_vh.read_text(encoding="utf-8"))
                if parsed:
                    cached.twur_name = parsed
                    changed = True
            except OSError:
                pass
    if view_id:
        try:
            with listening(heard["national_page"]):
                view_html = fetch_view_page(view_id, None if fresh_page else Path(cache_dir))
            if fresh_page:
                if not is_view_page(view_html):
                    raise ValueError(f"not a page of a project: {view_html.strip()[:60]!r}")
                live_page = view_html
                changed = _take_page_dates(cached, view_html, report) or changed
            report["page"] = "read" if heard["national_page"].complete else "stored"
            held_ids = set(cached.city_case_ids)
            prior_verified = list(cached.view_verified_case_ids)
            parsed = parse_view_title(view_html)
            if parsed and parsed != cached.twur_name:
                cached.twur_name = parsed
                changed = True
            with listening(heard["dates"]):
                _absorb_view_case_ids(None, cached, view_html, 0.0, {}, {})
            report["page_added"] = [c for c in cached.city_case_ids if c not in held_ids]
            # Merge, never replace: the absorb overwrites the list with the page
            # order, and an already-complete cache must not lose or reorder its
            # entries (test_refresh_view_absorb pins this). S3a: a previously
            # rejected id (§8) is not re-added by the merge — its rejection
            # stands until the offer step moves it to its owner.
            cached.view_verified_case_ids = prior_verified + [
                c for c in cached.view_verified_case_ids
                if c not in prior_verified and c not in cached.view_rejected]
        except Exception as exc:
            report_error = f"view absorb: {type(exc).__name__}: {exc}"

    # ── §8 viewer-UX (reject-foreign-view-cases): the view-verified gate ─────
    # The 相關連結 assertion was treated as unconditional, so case ids of OTHER
    # projects entered the cache as view-verified and rendered as nameless 孤
    # anchors carrying the other project's 建照 / 開工 dates (§8; board B7+B8).
    # The city's own case name decides (§8 decision 1). Runs on every cache
    # holding view-verified ids — the defect does not depend on the awaiting
    # state (中山254 holds none). A rejected id is named in view_rejected,
    # never dropped silently; the driver's offer step moves it to its own
    # project afterwards (the refresh's unit is one project's cache).
    if cached.view_verified_case_ids:
        # S3a: a previously rejected id is not re-decided — the gate only sees
        # evidence from this run (labels + city names), and with none it would
        # "keep" the id on no-evidence grounds, undoing the recorded rejection
        # (10202065 shape). The offer step or a future full re-verify revisits it.
        cached.view_verified_case_ids = [
            c for c in cached.view_verified_case_ids if c not in cached.view_rejected]
        labels: dict[str, str] = {}
        view_html_path = Path(cache_dir) / resolve_cache_dir(Path(cache_dir), project_id).name / "view.html"
        try:
            if live_page or view_html_path.is_file():
                labels = _view_labels_for(live_page or view_html_path.read_text(encoding="utf-8"),
                                          cached.view_verified_case_ids)
        except OSError:
            labels = {}
        if not cached.own_parcels:
            # F3 (docs/inspections/inspection-batchF.md): an empty list silently meant "use
            # the land-core rule alone". The verdict stays; the silence goes.
            report["view_gate_no_parcels"] = list(cached.view_verified_case_ids)
        if not cached.own_counts:
            # unit-count-rule: no counts means the land core's own count is the
            # only count (the narrower rule). The verdict stands; the state is named.
            report["view_gate_no_counts"] = list(cached.view_verified_case_ids)
        decision = verify_view_verified_ids(
            own_land_core=cached.land_core,
            ids=cached.view_verified_case_ids,
            city_names=cached.case_case_names,
            labels=labels,
            own_parcels=cached.own_parcels,
            own_counts=cached.own_counts,
        )
        if decision.rejected:
            cached.view_verified_case_ids = list(decision.kept)
            for cid, rec in decision.rejected.items():
                cached.view_rejected[cid] = rec
                # A rejected id must not keep anything in this project: not its
                # place in the case list (the offer step re-adds it on the owning
                # project's cache), not its dates (S3a), and not the figures that
                # this same run read above, before the city's name decided
                # (rejected-case-leaves-every-layer: 犁和89 showed the site of
                # 寶清353-2 for eight weeks). Only the name stays, for the
                # re-decision and for the offer.
                _drop_case(cached, cid, keep_name=True)
                changed = True
            report["view_rejected_ids"] = sorted(decision.rejected)
        if decision.label_errors:
            report["view_label_errors"] = list(decision.label_errors)
        if decision.not_confirmed:
            report["view_not_confirmed"] = list(decision.not_confirmed)

    # ── the THIRD id source: the portal's title search, confirmed ──────────
    # bind-the-unplaced-by-searching-the-cell-section: a unit the city's
    # parcel search does not index AT ALL keeps the flag
    # 節點未能對應平台案件 forever. The 懷生段一小段928 case (10002141) is
    # indexed by no parcel search under any section form the gazette prints;
    # the national portal's own `?title=` search finds it, and the page's
    # 相關連結 names the id.
    #
    # The portal's page is a register of cases, not of one project's cases,
    # so an id from it is a CANDIDATE: it enters the case list only when the
    # case's own header confirms it (a row with a 案名). The same rule the
    # 168 list follows, for the same reason.
    #
    # It runs AFTER the view absorb and its §8 gate, because the absorb adds
    # the page's ids to the case list on the page's own word — no header
    # confirmation. The header confirmation is the last word here: an id the
    # absorb added without one is removed and named as unconfirmed.
    #
    # It is asked only when the parcel search and the 168 list both returned
    # nothing, so it runs for the projects that need it and not for all of
    # them.
    if (fetch_portal is not None and search_key and all(search_key[:2])
            and not cached.city_case_ids):
        section = str(search_key[0] or "")
        parcel = str(search_key[1] or "")
        try:
            with listening(heard["national_search"]):
                portal_rows = list(fetch_portal(section) or [])
        except Exception as exc:  # a failed search is a failure, not "nothing"
            report["error"] = f"portal title search: {type(exc).__name__}: {exc}"
            return report
        if portal_rows:
            known = set(cached.city_case_ids) | set(cached.case_milestones) | cases_that_left(cached)
            portal_ids: list[str] = []
            for row in portal_rows:
                view_id = str((row or {}).get("view_id") or "").strip()
                title = str((row or {}).get("title") or "")
                # The portal's title search returns EVERY unit in the 段小段,
                # not the one asked for: 臨沂段三小段's page names four units
                # (412, 318, 370, …). A row of another unit is not this
                # project's case, so the row is SCOPED by the unit's own
                # parcel — the same scope the 168 list uses, for the same
                # reason (a list is a register of cases, not of one
                # project's cases).
                if parcel and not re.search(re.escape(parcel) + r"(?:地號|$)", title):
                    continue
                if view_id:
                    cached.twur_view_id = view_id
                    cached.twur_url = f"{VIEW_URL_BASE}{view_id}"
                    milestones = (row or {}).get("milestones") or {}
                    if milestones:
                        for label, value in milestones.items():
                            cached.national_milestones.setdefault(label, value)
                for cid in ((row or {}).get("case_ids") or ()):
                    cid = str(cid or "").strip()
                    if cid and cid not in portal_ids:
                        portal_ids.append(cid)
            for cid in portal_ids:
                if cid in known and cid in cached.city_case_ids:
                    # the absorb already added it — it still needs the header's
                    # confirmation, or it is named as unconfirmed and removed
                    try:
                        header = fetch_status(cid) if fetch_status else None
                    except Exception as exc:
                        report["error"] = f"{cid}: header {type(exc).__name__}: {exc}"
                        return report
                    if header and str(header.get("CASE_NAME", "") or "").strip():
                        cached.case_case_names[cid] = str(header["CASE_NAME"]).strip()
                        name = str(header.get("NAME", "")).strip()
                        if name:
                            cached.case_headers[cid] = dict(header)
                        changed = True
                        continue
                    cached.city_case_ids.remove(cid)
                    cached.case_milestones.pop(cid, None)
                    report["unconfirmed"].append(cid)
                    changed = True
                    continue
                if cid in known:
                    continue
                try:
                    header = fetch_status(cid) if fetch_status else None
                except Exception as exc:
                    report["error"] = f"{cid}: header {type(exc).__name__}: {exc}"
                    return report
                if not header or not str(header.get("CASE_NAME", "") or "").strip():
                    report["unconfirmed"].append(cid)
                    continue
                # APPENDED, never inserted: the existing ids keep their
                # positions (the positional fallback binds by index).
                cached.city_case_ids.append(cid)
                cached.case_milestones[cid] = {}
                cached.case_case_names[cid] = str(header.get("CASE_NAME", "")).strip()
                name = str(header.get("NAME", "")).strip()
                if name:
                    cached.case_headers[cid] = dict(header)
                changed = True
                report["added"].append({"case_id": cid, "schedule": "",
                                        "name": name,
                                        "source": "portal title search (header-confirmed)"})

    # ── D7: re-derive the merged milestone projection ───────────────────────
    # The projection is written ONLY by the discovery path, so the refresh's
    # per-case writes to case_milestones left the two apart: 85 of the 719
    # caches that hold per-case milestones diverged (D7b), 14 projects emitted
    # no construction date a case actually holds (寶清599's 建照 2006/05/12 sat
    # in the cache and never reached the payload).
    #
    # The re-derivation projects the cases EXACTLY (the decided rule): a label
    # no case carries any more leaves the projection, because the city
    # withdrew or re-dated it. The per-case withdrawn-approval conflict rule
    # is a different layer and is unchanged — it keeps a withdrawn approval
    # date on the CASE, because that date decides the node binding.
    #
    # It runs LAST, so it sees every case id the refresh added: the search
    # step's appended ids and the view absorb's ids.
    merged, merged_source = merged_case_dates(cached.city_case_ids, cached.case_milestones)
    if merged != cached.taipei_milestones or merged_source != cached.milestones_source:
        changed = True
    cached.taipei_milestones = merged
    cached.milestones_source = merged_source

    # every case the refresh labelled 無, named (a label that vanished
    # silently would read as a complete dataset)
    report["labelled_wu"] = list(labelled_wu)

    if changed or report["updated"] or cached.view_verified_case_ids or live_page:
        save_project_cache(Path(cache_dir), project_id, cached, view_html=live_page)
        if live_page:       # the copy by address too, or the next refresh reads the old page
            _url_copy(cache_dir, f"{VIEW_URL_BASE}{view_id}").write_text(live_page, encoding="utf-8")
    if more_parcels and more_parcels[0]["asked"]:
        save_parcel_record(cache_dir, project_id, more_parcels[1])
    if held is not None:
        for cid in found_under:
            held.add(cid, project_id)
    report["not_answered"] = [s for s, h in heard.items() if h.missed]
    report["headers_read"] = len(headers_read)
    # The header and the permit of a case that the national page or the title search added are read by the next refresh.
    _note_answers(cache_dir, project_id, heard, since,
                  left_out=() if set(cached.city_case_ids) <= headers_read else ("headers", "permits"))
    report["error"] = report_error
    return report


def _take_page_dates(cached, view_html: str, report: dict) -> bool:
    """Put the 推動歷程 of a live national page in place of the held one. True when a date differs. A page without any
    date keeps the held ones. The page's own date is no signal: on 2026-12-13 it had moved on 27 of 30 pages, and the
    data on one."""
    was, now = cached.national_milestones or {}, extract_tuidui_history_from_view(view_html)
    if not now or now == was:
        return False
    report["page_changes"] = [{"label": k, "was": was.get(k, ""), "now": now.get(k, "")}
                              for k in dict.fromkeys([*was, *now]) if was.get(k) != now.get(k)]
    cached.national_milestones = now
    return True


class RereadBudget:
    """The limits that the second readings of one run share (last-asked-record D4). The refresh is a step of the
    gazette cycle, and one stalled request can take 127 s. The time of answered readings counts too."""

    def __init__(self, max_failures: int = 3, max_seconds: Optional[float] = None, clock=time.monotonic):
        self.max_failures, self.max_seconds, self.clock = max_failures, max_seconds, clock
        self.asked = self.failed = self.left_out = 0
        self.seconds = 0.0

    def is_open(self) -> bool:
        return self.failed < self.max_failures and (self.max_seconds is None or self.seconds < self.max_seconds)

    def summary(self) -> str:
        return f"held permits: {self.asked} read again, {self.failed} failed, {self.left_out} left out"


def _read_permit_again(cached, cid: str, fetch, budget: RereadBudget, heard: Heard, report: dict) -> bool:
    """Read the held 開工 and 使照 data of a case once more. True when the entry changed.

    The entry only goes when an answer with data replaces it. A failure is reported and never fails the project: the
    cache lost nothing, and the gazette cycle stops at the first step that ends with an error."""
    if not budget.is_open():
        budget.left_out += 1
        report["permits_left_out"] += 1
        heard.missed += 1
        return False
    budget.asked += 1
    report["permits_reread"] += 1
    misses, new, why, started = heard.missed, {}, "empty answer", budget.clock() - _paused()
    try:
        with listening(heard):
            new = fetch(cid) or {}
        failed = heard.missed > misses
        why = "not an answer of the case server" if failed else why
    except Exception as exc:
        failed, why = True, f"{type(exc).__name__}: {exc}"
        heard.missed = misses + 1
    budget.seconds += budget.clock() - _paused() - started
    budget.failed += failed
    was = cached.implementation[cid]
    if not new:
        report["permits_kept"].append({"case_id": cid, "why": why})
    if not new or new == was:
        return False
    cached.implementation[cid] = new
    report["permit_changes"] += [{"case_id": cid, "label": label, "was": was.get(key, ""), "now": new.get(key, "")}
                                 for key, label in IMPLEMENTATION_MILESTONE_FIELDS if was.get(key, "") != new.get(key, "")]
    return True


def _view_labels_for(view_html: str, ids: list[str]) -> dict[str, str]:
    """{case_id: 相關連結 label} for the given ids from a view page.

    The label is the anchor text of the r_progress_detail link — the other
    project's name in the §8 defect shapes, compared only for the reason text
    (§8 decision 1: the city's own case name decides).
    """
    out: dict[str, str] = {}
    for cid in ids:
        m = re.search(r"case_id=" + re.escape(cid) + r"[^>]*>([^<]*)<", view_html)
        if m:
            out[cid] = m.group(1).strip()
    return out


def _iso_date(s: str) -> str:
    """Normalize a date cell to zero-padded ISO-ish form ('' if empty).

    '2016/07/05', '2016-07-05', and the PDF's own unpadded print '2016/8/23' all
    become '2016-08-23'. The padding matters: the per-node case matcher compares
    these strings against case-milestone dates, and before this fix
    '2016/8/23' -> '2016-8-23' never equalled '2016-08-23', so the matcher missed
    and the attach fell through to the positional fallback — measured as 484
    date-matchable nodes bound to the wrong case (1,164 of 1,442 raw rows carry an
    unpadded date). ROC cells ('115/8/27') keep their own year form; only the
    month and day pad, because the ROC->ISO year conversion is the caller's job.
    The case header's approval dates arrive as ISO datetimes
    ('2023-12-28T00:00:00' — 犁和302's 10203253 uro_chk_date2); the T-time is
    cut here so the resolver's date comparison sees the date (resolve-recno-case
    task 3.3: 21 nodes unresolved because of this exact shape).
    """
    text = s.strip().replace("/", "-") if s else ""
    if "T" in text:
        text = text.split("T", 1)[0]
    m = re.fullmatch(r"(\d{2,4})-(\d{1,2})-(\d{1,2})", text)
    if not m:
        return text
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"


def _shift_iso_date(iso: str, days: int) -> str:
    """Return iso shifted by N days ('' if unparseable)."""
    try:
        from datetime import date, timedelta
        y, m, d = (int(x) for x in iso.split("-"))
        return (date(y, m, d) + timedelta(days=days)).isoformat()
    except (ValueError, AttributeError):
        return ""


# third.ashx date fields surfaced as project milestones (design D3)
IMPLEMENTATION_MILESTONE_FIELDS = [
    ("Eng_Start_Date", "開工日期"),
    ("Ulic_Date", "使照核發日期"),
    ("Report_Date", "成果報備日期"),
]


def select_best_payload(payloads: dict[str, dict],
                        excluded: set[str] | None = None) -> tuple[str, dict, list[str]]:
    """Pick the best-populated payload whole (never field-merged) per design D5.

    Returns (case_id, payload, review_flags). Empty/absent payloads are ignored;
    conflicting values across multiple carriers surface review flags.

    ``excluded`` names the cases that must not be ranked (:func:`cases_not_for_card`).
    A case recorded as 無 (D13) is one: its payload is a stale copy, because the city
    moved the case to a new id and emptied the old one, so the copy holds values the
    live case no longer has. The exclusion applies even when the excluded payload is larger
    than the live one (雅祥227: 26 keys vs 1) — a near-empty live payload is
    the live answer, and the refresh report names the shrink.
    """
    skip = set(excluded or ())
    candidates = {cid: p for cid, p in (payloads or {}).items()
                  if p and cid not in skip}
    if not candidates:
        return "", {}, []
    best_cid = max(candidates, key=lambda cid: len(candidates[cid]))
    flags: list[str] = []
    # the conflict flags name EVERY carrier, including an excluded one: the
    # disagreement is real and reporting it is the honest reading. They follow the
    # order of the payloads, so a case that is excluded later moves no other flag.
    flags.extend(_payload_conflicts(payloads, best_cid))
    return best_cid, candidates[best_cid], flags


def _payload_conflicts(payloads: dict[str, dict], chosen: str) -> list[str]:
    """One flag for each field in which another payload differs from the chosen one."""
    others = [cid for cid, p in payloads.items() if p and cid != chosen]
    return [f"payload {key} conflicts across cases: {chosen}={val} vs {other}={payloads[other][key]}"
            for key, val in payloads[chosen].items()
            for other in others if key in payloads[other] and payloads[other][key] != val]


_SITE_RE = re.compile(r"([A-Za-z][0-9]?)基地")
_AREA_LETTER_RES = (re.compile(r"[-(（]\s*([A-E北南東西])區\s*[）)]?\s*$"),
                    re.compile(r"[-(（]\s*([A-E北南東西])區(?=[^區]*$)"))
WHOLE_UNIT = "整個單元"
_AREA_TOLERANCE = 0.03   # m²; the city prints two decimals


def area_of_case(name: str) -> str:
    """The area of the unit that a case name states: 'A區', 'A1基地', '甲區段', '成功段住宅棟'; '' for none. Pure.

    The viewer's `casePartKey` without its brackets (split-unit-figures D1): one area has one name on the badge of
    a node and on a column of the card. A 基地 name comes first, because 木柵623 wrote `-A區(A1基地)` in 2019 and
    `(甲區段)(A1基地)` in 2026. A name that joins areas reads 'A1、B基地', and that is no area of its own."""
    name = str(name or "")
    _, found, tail = name.rpartition("案")
    tail = tail if found else ""
    sites = list(dict.fromkeys(_SITE_RE.findall(tail)))
    if sites:
        return "、".join(sites) + "基地"
    for pattern in _AREA_LETTER_RES:
        if m := pattern.search(name):
            return m.group(1) + "區"
    if m := re.search(r"([甲乙丙丁戊])區段", tail):
        return m.group(1) + "區段"
    rest = re.sub(r"[(（](?:原[^)）]*|[^)）]*圖冊[^)）]*)[)）]", "", tail)
    m = re.match(r"^[-(（]([^()（）]+)[)）]?$", rest)
    return m.group(1).replace("區域", "", 1) if m else ""


def name_without_area(name: str) -> str:
    """The case name without the area that it states: '…案-A區' reads '…案'. Pure.

    The viewer's `withoutPart` (one-form-for-every-row D8). A note in brackets stays, because it is no area: the 圖冊,
    or the land of before, '(原9地號等9筆土地)'."""
    name = str(name or "")
    head, found, tail = name.rpartition("案")
    if not found or not area_of_case(name):
        return name
    return head + found + "".join(g for g in re.findall(r"[(（][^()（）]*[)）]", tail) if g[1] == "原" or "圖冊" in g)


def _square_metres(payload: dict, *fields: str) -> float:
    total = 0.0
    for f in fields:
        try:
            total += float(payload.get(f) or 0)
        except (TypeError, ValueError):
            pass
    return total


def unit_figures(payloads: dict[str, dict], names: dict[str, str], case_milestones: dict | None,
                 excluded: set[str] | None = None) -> dict:
    """The figures of a unit whose areas are cases of their own; {} for fewer than two areas. Pure.

    - ``whole``: the case whose record states the whole unit, '' when the city has none. Its 基地面積 is the sum of
      two or more different areas, one record of any date for each. The name decides nothing: 玉成166's whole
      figures stand under -A區 and -B區. Tie: newest approval, most fields, highest number.
    - ``areas``: [{area, case_id, approved}], the newest record of each area that does not repeat the whole.
    - ``base_area``: {value, of}, the figure of the project list and what it belongs to. It is a sum only when a
      record of the city confirms it (D6): 中正446-1's five areas add up to 22,547 m² on 13,578 m² of land.

    A caller of `select_best_payload` that needs the dates or the rewards keeps that function (D3)."""
    skip = set(excluded or ())
    held = {cid: p for cid, p in (payloads or {}).items() if p and cid not in skip}
    area = {cid: area_of_case((names or {}).get(cid, "")) for cid in held}
    base = {cid: _square_metres(p, "Base_Area") for cid, p in held.items()}
    labels = sorted({a for a in area.values() if a and "、" not in a})
    if len(labels) < 2:
        return {}
    approved = {cid: max((_case_date(((case_milestones or {}).get(cid) or {}).get(k)) for k in _APPROVAL_FIELDS),
                         default="") for cid in held}
    newest = lambda cids: max(cids, key=lambda cid: (approved[cid], len(held[cid]), cid), default="")

    # every sum of one record for each of two or more areas
    sums = {(0.0, 0)}
    for a in labels:
        values = {base[cid] for cid in held if area[cid] == a and base[cid]}
        sums |= {(round(s + v, 2), min(n + 1, 2)) for s, n in sums for v in values}
    proven = [s for s, n in sums if n == 2]
    whole = newest(cid for cid in held if base[cid] and any(abs(base[cid] - s) <= _AREA_TOLERANCE for s in proven))

    columns = []
    for a in labels:
        own = [cid for cid in held if area[cid] == a and not (whole and abs(base[cid] - base[whole]) <= _AREA_TOLERANCE)]
        if own:
            columns.append((a, newest([cid for cid in own if base[cid]] or own)))

    stated = [(a, base[cid]) for a, cid in columns if base[cid]]
    total = round(sum(v for _, v in stated), 2)
    shown = select_best_payload(held)[0]
    if whole:
        of = next(([a for a, _ in some] for n in range(len(stated), 1, -1) for some in combinations(stated, n)
                   if abs(sum(v for _, v in some) - base[whole]) <= _AREA_TOLERANCE), [WHOLE_UNIT])
        value = held[whole]["Base_Area"]
    elif len(stated) == len(columns) and any(
            abs(_square_metres(p, "Private_Area", "State_Area", "Muni_Area") - total) <= _AREA_TOLERANCE for p in held.values()):
        value, of = str(total), [a for a, _ in stated]
    else:
        # The case names an area, but its figure can be the unit's: every area states it (蘭雅52), or a record without
        # an area does and the area's own record states another one (懷生931, where 東區 held the unit's in 2010).
        same = lambda v: abs(v - base[shown]) <= _AREA_TOLERANCE
        now = dict(columns).get(area[shown], shown)
        unit = not area[shown] or (len(stated) == len(columns) and all(same(v) for _, v in stated)) or (
            not same(base[now]) and any(same(base[cid]) for cid in held if not area[cid]))
        value = held[shown if unit or not base[now] else now].get("Base_Area")
        of = [WHOLE_UNIT if unit else area[shown]]
    return {"whole": whole,
            "areas": [{"area": a, "case_id": cid, "approved": approved[cid]} for a, cid in columns],
            "base_area": {"value": value, "of": of} if value else {}}


def cases_not_for_card(payloads: dict, schedules: dict | None) -> set[str]:
    """The cases that must not supply a project card (implementation or rewards). Pure.

    - 無 (D13): always; its payload is a stale copy.
    - Not approved — 審查中 or a terminal status: only when another case has a payload of
      this kind (approved-case-supplies-card, the user's choice of 2026-12-23). The city
      fills in an application early, and the pick by number of fields then replaced
      文德232's approved F 4,965.93 with 1,104.19 of an application under review.

    A case without a status keeps its place beside the approved ones: many are old
    approved cases whose status the search did not return. Any payload counts as figures,
    one field included, as a near-empty live payload does against a 無 case."""
    schedules = schedules or {}
    wu = {cid for cid, s in schedules.items() if s == "無"}
    held = {cid for cid, p in (payloads or {}).items() if p and cid not in wu}
    unapproved = {cid for cid in held if schedules.get(cid) in _UNAPPROVED_SCHEDULES}
    return wu | (unapproved if held - unapproved else set())


# dates-follow-plan-case (C8a, user rule 2026-11-04): the city keeps 建照
# (data2) and 開工/使照 (data3) on the first 擬訂 plan case. select_best_payload's
# key-count pick drops them when a later case carries more statistics (measured:
# 9 of the 13 "national-only 使照" projects, 德惠573 09710240 holds 開工 2012/07/13
# + 使照 2015/07/13 never emitted).
_PLAN_CASE_RE = re.compile(r"^擬訂.*都市更新(事業計畫|事業計畫及權利變換計畫)案")


def pick_implementation_payload(payloads: dict, candidate_names: dict | None = None,
                                excluded: set[str] | None = None):
    """Dates follow the 擬訂 plan case; statistics keep the one-payload rule.

    Returns (dates, per-date source, statistics case_id, flags):
    - dates: {label: value} union over the 擬訂 plan-case payloads, in
      implementation_milestones label space;
    - source: {label: case_id} provenance per date;
    - statistics case_id: select_best_payload's D5 pick (unchanged consumers);
    - flags: a field no plan case carries falls back to the D5 payload and is
      flagged; differing values for one field on 2+ plan cases conflict-flag.
    An area split is several plan cases (-A區/-B區/…): each carries its own
    building's dates, so the union is the intended reading, not a merge.

    ``excluded`` names the cases recorded as 無 (D13). The exclusion covers
    BOTH layers: the key-count pick and this plan-case date collection. A 無
    case's payload is a stale copy, so it must supply neither a statistic nor
    a date.
    """
    names = candidate_names or {}
    skip = set(excluded or ())
    plan_cids = [cid for cid, p in (payloads or {}).items() if p
                 and cid not in skip
                 and _PLAN_CASE_RE.match(names.get(cid, "") or "")]
    best_cid, best_payload, d5_flags = select_best_payload(payloads, excluded=skip)
    flags = list(d5_flags)
    dates: dict[str, str] = {}
    source: dict[str, str] = {}
    if plan_cids:
        for cid in plan_cids:
            for label, value in implementation_milestones(payloads[cid]).items():
                if label in dates and dates[label] != value:
                    flags.append(f"payload {label} conflicts across plan cases: "
                                 f"{source[label]}={dates[label]} vs {cid}={value}")
                    continue
                if label in dates:
                    # D4a (2026-11-05): an equal value keeps the FIRST plan
                    # case's credit (榮星53's 使照 2007/11/29 on both areas).
                    continue
                dates[label] = value
                source[label] = cid
        # a field no plan case carries falls back to the D5 payload, flagged
        for label, value in implementation_milestones(best_payload or {}).items():
            if label not in dates:
                dates[label] = value
                source[label] = best_cid
                flags.append(f"payload {label} not on any 擬訂 plan case; "
                             f"taken from {best_cid} (D5 fallback)")
    else:
        # no plan case in the payloads at all: D5 for everything, flagged once
        for label, value in implementation_milestones(best_payload or {}).items():
            dates[label] = value
            source[label] = best_cid
            flags.append(f"payload {label} not on any 擬訂 plan case; "
                         f"taken from {best_cid} (D5 fallback)")
    return dates, source, best_cid, flags


def implementation_milestones(payload: dict) -> dict[str, str]:
    """Extract the third.ashx date fields as labelled milestones (non-empty only)."""
    return {
        label: payload[field]
        for field, label in IMPLEMENTATION_MILESTONE_FIELDS
        if payload.get(field)
    }


def merge_stage_milestones(
    all_ms: dict[str, str], source: dict[str, str], cid: str, ms: dict[str, str]
) -> None:
    """Merge one case's stage milestones, recording which case won each label
    so slot provenance stays provable at the viewer.

    The LATEST date wins, whatever the order of the cases (keep-latest-case-date).
    Until 2026-12-23 the last case read won, and the list is in the order the cases
    were found: 560 dates in 111 projects were older than one an own case held
    (吉林898 showed 核定 2023/10/18, its gazette 2026-03-10). D4a (2026-11-05): an
    EQUAL date keeps the first case's credit — two plan cases sharing one
    printed date (榮星53's 建照) are one event, and the later read must not
    steal the provenance."""
    for label, v in ms.items():
        if v and (label not in all_ms or _case_date(v) > _case_date(all_ms[label])):
            all_ms[label] = v
            source[label] = cid


def _case_date(value: str) -> str:
    """A case date in a form that compares as a date; '' for a value that is not one, so
    it never displaces a date."""
    iso = _iso_date(str(value or ""))
    return iso if re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso) else ""


def merged_case_dates(case_ids, case_milestones: dict,
                      credit: Optional[dict] = None) -> tuple[dict[str, str], dict[str, str]]:
    """({label: date}, {label: case id}): the project's merged dates, from its own cases only.

    ``case_ids`` is the project's case list. A case outside it (a rejected one kept its
    dates in the cache until rejected-case-leaves-every-layer) does not count, and a stored merge is not an input: the city
    withdraws and re-dates (光華282), and a comparison with the old value would keep it.

    ``credit`` is the recorded source map of an emitted payload. A payload sorts its case
    ids, so "the first case read" is lost there (245 credits, 58 projects): a recorded
    credit stays as long as that case holds the winning date (design D4)."""
    dates: dict[str, str] = {}
    source: dict[str, str] = {}
    for cid in case_ids:
        merge_stage_milestones(dates, source, cid, case_milestones.get(cid) or {})
    for label, cid in (credit or {}).items():
        if label in dates and cid in case_ids and (
                case_milestones.get(cid) or {}).get(label) == dates[label]:
            source[label] = cid
    return dates, source


# --- one-stage-for-each-unit (board step 35, O25, decision O-D28) ---------------------------------
# One stage per unit, calculated here once and read by both pages. A Python port of the
# old viewer/dashboard.js rule (it equalled the real dashboard on all 681 projects of the
# payload of 2027-01-01), with the two additions of O-D28: a licence of the unit is a 建照
# when the city states no date, and a split unit shows the state of its current areas,
# because no field links a licence to an area and a parcel-matched permit can name
# yesterday's building on tomorrow's land (大龍265). The stage never reads the merged unit
# dates, so the inversions of design D6 cannot reach it.

_STAGE_FINISHED = ("已完工", "完成成果備查")


def _stage_day(value, asof=None):
    """A comparable (y, m, d) for one payload date — ISO, slash-western or ROC — else None.

    The same guards as the dashboard's old parser: a day that does not exist reads as no
    date (2026/2/30), so does a year before 1995 and a day after the gazette's own 統計至
    (`published_date`): a use permit dated after the gazette neither completes the unit
    nor moves its last activity.
    """
    if not value:
        return None
    text = str(value).strip()
    m = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$", text)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.match(r"^(\d{2,3})\.(\d{1,2})\.(\d{1,2})$", text)
        if not m:
            return None
        y, mo, d = 1911 + int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        import datetime as _dt
        day = _dt.date(y, mo, d)
    except ValueError:
        return None
    if y < 1995 or (asof is not None and (y, mo, d) > asof):
        return None
    return (y, mo, d)


def _stage_keep(days):
    return [d for d in days if d is not None]


def _stage_min(days):
    days = _stage_keep(days)
    return min(days) if days else None


def _stage_max(days):
    days = _stage_keep(days)
    return max(days) if days else None


def _single_area_stage(links: dict, implementation: dict, asof=None) -> str:
    """The stage of a unit that is not split into areas: the measured dashboard rule, with the licence step."""
    _day = lambda v: _stage_day(v, asof)
    cm = list((links.get("case_milestones") or {}).values())
    shown = links.get("milestones_taipei") or {}
    national = links.get("milestones_national") or {}

    def all_of(label):
        return _stage_keep(_day(c.get(label)) for c in cm)

    permit = _stage_min(all_of("建照核發日期"))
    starts = all_of("開工日期") + _stage_keep([
        _day(implementation.get("Eng_Start_Date")), _day(shown.get("開工日期"))])
    start = _stage_min(starts)
    portals = all_of("使照核發日期") + _stage_keep([
        _day(implementation.get("Ulic_Date")), _day(shown.get("使照核發日期"))])
    national_day = _day(national.get("使用核發日期"))
    # the agreed-portals guard: two independent records outweigh a permit matched by parcel
    agreed = national_day is not None and len(portals) > 0 and all(d == national_day for d in portals)
    pr = links.get("permit") or {}
    own_days = []
    for x in (pr.get("permits") or []):
        if not isinstance(x, dict):
            continue
        if x.get("by") == "parcels" and agreed:
            continue
        own_days.append(_day(x.get("date")))
    comps = portals + _stage_keep([national_day] + (own_days if own_days else ([] if agreed else [_day(pr.get("date"))])))
    # a licence is a building: complete only when each of them has a use permit (step 8z part 2)
    closed = [x.get("licence") for x in (pr.get("permits") or []) if isinstance(x, dict) and x.get("licence")]
    licence_nos = [x.get("no") for x in (links.get("licences") or []) if isinstance(x, dict)]
    open_building = len(closed) > 0 and any(no not in closed for no in licence_nos)
    comp = None if open_building else _stage_max(comps)
    if comp is not None:
        return "已完工"
    if start is not None:
        return "施工中"
    if permit is not None or links.get("licences"):
        return "已領建照未開工"
    return "已核定未領建照"


def unit_stage(project: dict) -> str:
    """The one stage of a unit: 已完工 / 施工中 / 已領建照未開工 / 已核定未領建照.

    A split unit (two or more records in ``implementation_by_area``) reads the state of its
    current areas: any case of the unit that reads 施工中 is a live site (the city's word,
    also when it belongs to an older case: 大龍265's 10908271); otherwise 已完工 only when
    every area's own case reads a finished word; otherwise the areas stand at their own
    word (懷生16). The permits and licences of a split unit do not decide its stage.

    A single-area unit keeps the use permit as the harder fact: an old 施工中 word of a
    case does not block it (長春764, the O24 review).
    """
    links = project.get("links") or {}
    implementation = project.get("implementation") or {}
    asof = _stage_day(project.get("published_date")) if project.get("published_date") else None
    ib = project.get("implementation_by_area") or {}
    areas = list(ib.values()) if isinstance(ib, dict) else list(ib)
    areas = [a for a in areas if isinstance(a, dict) and a.get("area")]
    if len(areas) >= 2:
        schedules = links.get("case_schedules") or {}
        if any(w == "施工中" for w in schedules.values()):
            return "施工中"
        if all(schedules.get(a.get("case_id")) in _STAGE_FINISHED for a in areas):
            return "已完工"
        return "已核定未領建照"
    return _single_area_stage(links, implementation, asof)


def stage_note(project: dict) -> list[str]:
    """A start date that stands before the building permit of the same case: kept, never
    corrected (the user's word, O25 design D6). The three pairs that mix two areas (木柵623,
    吉林508, 萬慶6) name no note here — the pairing of the merged dates belongs to step 40 —
    so the note fires only when both dates are the city's own dates of one case
    (仁愛687 `10411031`, 敦化1 `09308061`).
    """
    links = project.get("links") or {}
    asof = _stage_day(project.get("published_date")) if project.get("published_date") else None
    shown = links.get("milestones_taipei") or {}
    source = links.get("milestones_source") or {}
    start = _stage_day(shown.get("開工日期"), asof)
    permit = _stage_day(shown.get("建照核發日期"), asof)
    if start is None or permit is None or start >= permit:
        return []
    case = source.get("開工日期") or ""
    if case:
        if source.get("建照核發日期") != case:
            return []  # the permit comes from another case: two areas, step 40 owns the pairing
    else:
        # no recorded source: exactly one case must hold both dates
        holders = [cid for cid, ms in (links.get("case_milestones") or {}).items()
                   if _stage_day(ms.get("開工日期"), asof) == start and _stage_day(ms.get("建照核發日期"), asof) == permit]
        if len(holders) != 1:
            return []
        case = holders[0]
    fmt = lambda d: "%04d-%02d-%02d" % d
    return ["the start %s stands before the building permit %s of case %s" % (fmt(start), fmt(permit), case)]


def schedule_from_top(top_row: dict) -> str:
    """Map a get_project168_top.ashx row (phase/NAME) to the search-response
    schedule vocabulary — for cases discovered outside the parcel search
    (view-page 相關連結, curated exceptions) where no schedule was returned."""
    name = str((top_row or {}).get("NAME", ""))
    if "駁回" in name:
        return "已駁回"
    if "撤回" in name:
        return "自行撤回"
    if "失效" in name:
        return "已失效"
    # revoke-dead-schedule (2026-11-10): the platform marks a withdrawn-by-
    # government approval with 業經本府撤銷核准. The word is 核准, not 核定,
    # and holds neither 撤回 nor 駁回 nor 失效, so it fell through every branch
    # and derived "" — the case rendered stateless and the refresh re-selected
    # it forever. 7 corpus cases (中山57 09801092/09801094, 正義315 10410211,
    # 臨沂396 10601181, 溫泉559 09504082, 辛亥277 10010091, 美仁800 09707196);
    # a revoked approval is never gazetted (inspection-batchD §D9a).
    if "撤銷" in name:
        return "已撤銷"
    # refresh-case-status-and-drop-withdrawn-fields D1: a case WAITING for
    # approval (…申請報府核定中) contains 核定 too, so this must precede the
    # approved test — otherwise an in-review case reads 已核准, whose badge the
    # viewer omits (中正段一小段-68 10406283; the city's search list says 審查中).
    if "核定中" in name:
        return "審查中"
    if "核定" in name:
        return "已核准"
    if "審查" in name or "審議" in name:
        return "審查中"
    # finished-case-status (board 8i): the building stands. Until 2026-12-25 every 備查 read 施工中 and 已完工
    # derived nothing, so 557 of 563 finished cases had the wrong status or none. Another form of 備查
    # (申請成果備查) would be a request and no result.
    for word in answers.FINISHED_SCHEDULES:
        if word in name:
            return word
    if "施工" in name or "備查" in name:
        return "施工中"
    return ""


# Case statuses that close a case without approval: it never gains an approval
# date, so the awaiting-approval refresh must not keep re-selecting it
# (TERMINAL_SCHEDULES, urtpe/answers.py).
_UNAPPROVED_SCHEDULES = ("審查中", *TERMINAL_SCHEDULES)
# The city's search list writes an approved case as 已核准 or 已核定 (cache,
# 2026-11-02: 739 / 14); stages after approval are more specific than either.
_APPROVED_FAMILY = ("已核准", "已核定")
_LATER_THAN_APPROVED = ("施工中", "已完工", "完成成果備查")


def refreshed_schedule(cached: str, derived: str, milestones: dict | None,
                       no_state: bool = False, header_state: str = "") -> str:
    """The status a refreshed case should carry (refresh-case-status D2). Pure.

    ``derived`` is :func:`schedule_from_top` of the case header the refresh just
    read. The header is the platform's current per-case word, so a terminal /
    in-review / construction reading wins. An "approved" header never
    downgrades a later stage the search list already recorded (施工中 beats a
    bare 業經本府核定). A header that reads 無 or empty states the case has no
    current state: the viewer labels it [無] / [NA] instead of showing 審查中.
    (The stand-alone rule was once reversed to silence 立農163-2's 11211211; that
    decision is now overridden — see docs/viewer/viewer-UX.md §7 decision 2.)
    """
    cached = cached or ""
    if header_state == "無":
        return "無"
    if header_state == "NA":
        return "NA"
    if no_state:
        # supersede-headerless-cases D1: header exists and reads 無 or empty.
        # Keeping a cached 審查中 put a chip on an approved unit; clear those,
        # keep terminal/later statuses (withdrawn stays withdrawn).
        return "" if cached in ("審查中",) + _APPROVED_FAMILY else cached
    if derived and derived != "已核准":
        return derived
    if derived == "已核准":
        if cached in _APPROVED_FAMILY or cached in _LATER_THAN_APPROVED:
            return cached
        return derived
    ms = milestones or {}
    if cached in _APPROVED_FAMILY and not any(ms.get(f) for f in _APPROVAL_FIELDS):
        return ""
    return cached


def _ghost_node_date(own_milestones: dict, track: str = "") -> str:
    """Ghost/virtual node date — the case's OWN approval, in track order.

    D2a (inspection-batchD, user decision 2026-11-05): a 概要-track case falls
    through 核定日期 → 權變核定日期 → 概要核准日期 (its own approval); a
    plan-track case stops at 核定日期 → 權變核定日期. The city echoes the
    family's 概要核准 into every descendant case's 階段辦理過程 (吉林717's
    triple all carried 2007/01/30), so reading it on a plan case dates the
    ghost with a sibling's approval — a fabricated event. An undated ghost
    renders (未核定), the honest label."""
    labels = ("核定日期", "權變核定日期")
    if track == "事業概要":
        labels = labels + ("概要核准日期",)
    for label in labels:
        iso = _iso_date(own_milestones.get(label, ""))
        if iso:
            return iso
    return ""


def _match_case_by_date(member_date: str, disc) -> str:
    """Find the city case whose 核定日期/權變核定日期 equals the node's date
    (exact first, then ±1 day). Returns case_id or ''. Accepts ISO
    ('2008-01-02'), slash-Gregorian ('2008/01/02') and ROC ('97/1/2') dates —
    the PDF pipeline passes raw ROC gazette dates."""
    if not member_date or not getattr(disc, "case_milestones", None):
        return ""
    target = _iso_date(member_date)
    if not re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", target or ""):
        from urtpe.cleanse import roc_to_iso

        iso, _ = roc_to_iso(member_date)
        target = _iso_date(iso or "")
    candidates: dict[str, set[str]] = {}
    for cid, ms in disc.case_milestones.items():
        dates: set[str] = set()
        # 概要核准日期 is the approval milestone of the 事業概要 track — a 概要
        # case has no 核定日期, so omitting it silently degrades 概要-node
        # anchoring to the positional fallback (§6.14 延吉段727 shape).
        for label in ("核定日期", "權變核定日期", "概要核准日期"):
            iso = _iso_date(ms.get(label, ""))
            if iso:
                dates.add(iso)
        if dates:
            candidates[cid] = dates
    # exact match
    hits = [cid for cid, dates in candidates.items() if target in dates]
    if len(hits) == 1:
        return hits[0]
    # ±1 day tolerance (gazette vs committee date drift)
    near = {target, _shift_iso_date(target, 1), _shift_iso_date(target, -1)}
    hits = [cid for cid, dates in candidates.items() if dates & near]
    if len(hits) == 1:
        return hits[0]
    return ""


# ── resolve-recno-case (S10, C6): the 4-step node-case resolver ─────────────
# The positional fallback (city_case_ids[0/1] by track) bound 71 nodes on 51
# projects to a case the node's own date refutes (measured 2026-11-04). The
# user's rule: every recno has a corresponding city case — find it, never
# guess by position.

_DEAD_SCHEDULES = ("自行撤回", "已駁回", "已失效", "已撤銷")
# Area suffix on a city case name: -A區 / 北區 / (A區段) / (FridA區段)-like
# parenthesised 區段 tags. Distinct suffixes across live same-name matches =
# an area split (吉林508 -A區/-B區, 榮星53 北區/南區 — user rule 2026-11-03).
_AREA_SUFFIX_RE = re.compile(r"-?[A-Z北南東西甲乙]區(?:段)?(?:\([^)]*\))?|\([^)]*區段\)")
# What the tail of a name holds beside the part: a 圖冊 note, a former count or parcel, the
# city's 核定公告 mark. None of them names a part of the unit.
_TAIL_NOTE_RE = re.compile(r"\([^)]*圖冊[^)]*\)|\(原[^)]*\)|_?核_?定公告_?")
_PLAN_TYPE_RE = re.compile(r"\(含釐正圖冊\)|暨.*釐正圖冊|釐正圖冊")
_STAGE_WITH_ORDINAL_RE = re.compile(r"^(擬訂|擬定|變更(?:\(第[一二三四五六七八九十百\d]+次\))?)")
# 康寧626's header approves 10 days after the gazette row; measured as the
# only drift case, so the bound is the observation, not a tunable threshold.
_HEADER_DRIFT_DAYS = 10


def node_name_key(name: str) -> str:
    """Tier 1: the 案名 with spaces ignored. The gazette's own stage typo
    變(第二次)更 — the ordinal INSIDE the word (玉泉11 recno 1180) — folds
    to the city's 變更(第二次) form here, so every tier sees one spelling."""
    s = re.sub(r"\s", "", name or "")
    return re.sub(r"變\((第[一二三四五六七八九十百\d]+次)\)更", r"變更(\1)", s)


def node_name_loose(name: str) -> str:
    """Tier 2: count-noise and stage-spelling normalisation.

    Strips 等, `(原N筆)`, a trailing 案, the area suffix and 核定公告_;
    folds 擬定→擬訂, 案及→及, 土地更新→土地都市更新 (the city drops 都市),
    權利變換案→權利變換計畫案. The gazette's own stage typo 變(第二次)更
    (the ordinal INSIDE the word — 玉泉11 recno 1180) folds to 變更(第二次),
    the city's form."""
    s = node_name_key(name)
    s = s.replace("擬定", "擬訂").replace("案及", "及").replace("土地更新", "土地都市更新")
    s = _AREA_SUFFIX_RE.sub("", s)
    s = re.sub(r"\(原[^)]*\)|等|核定公告_?$", "", s)
    s = s.replace("權利變換案", "權利變換計畫案")
    return re.sub(r"案$", "", s)


def node_stage_kind(name: str) -> tuple[str, str]:
    """Tier 3: (stage-with-ordinal, plan type 概/事/權), 釐正圖冊 tags removed."""
    s = node_name_key(name)
    m = _STAGE_WITH_ORDINAL_RE.match(s)
    stage = m.group(1).replace("擬定", "擬訂") if m else ""
    s = _PLAN_TYPE_RE.sub("", s)
    kind = (("概" if "概要" in s else "") +
            ("事" if "事業計畫" in s else "") +
            ("權" if "權利變換" in s else ""))
    return stage, kind


def _kind_matches(node_kind: str, case_kind: str) -> bool:
    """Tier-3 plan-type comparison. The gazette prints one stage word for a
    combined-track approval, so a node named 事業計畫 (東湖34 r73) matches a
    case named 事業計畫及權利變換計畫 (11502008) — the node's kind is a
    subset of the case's. A case with fewer tracks than the node never
    matches (a bare 事業計畫 case is not a 權變 node's case)."""
    return all(k in case_kind for k in (node_kind or ""))


def _tier3_names_match(node_name: str, case_name: str, node_landcore: str = "",
                       node_parcels: tuple | list | None = None,
                       alt_landcores: tuple | list | None = None) -> bool:
    """Tier 3: equal stage-with-ordinal + the kind subset + the same unit —
    the stage+kind pair alone is NOT a match (變更+權 describes half the
    corpus). The land core decides: the node's core comes from its 案名 or
    (the gazette's abbreviated form, 中正河堤段 without the 區) from the
    record's own fields; the case's from its city name. Both parse →
    similarity ≥ 0.85; either is parcel-less (崇仁新村) or unparseable → no
    tier-3 match from the name alone (the case stays an orphan;
    view-verified or twin-bridge evidence binds it instead).

    bind-the-unplaced-by-searching-the-cell-section: the comparison is
    offered ALTERNATIVE cores — the record's own core built with the 地號
    cell's section (the form the city indexes when the 案名 and the cell
    disagree) — and the node's own parcel set, so a case the city declares
    under another parcel of the same unit still matches. A pair matches if
    any alternative matches; the widened rule is a superset of the present
    one (design D1, D2)."""
    cs, ck = node_stage_kind(case_name)
    ns, nk = node_stage_kind(node_name)
    if not (cs and cs == ns and _kind_matches(nk, ck)):
        return False
    lc_case = extract_landcore_from_case_name(case_name)
    if not lc_case:
        return False
    cores = []
    lc_node = extract_landcore_from_case_name(node_name) or node_landcore
    if lc_node:
        cores.append(lc_node)
    for alt in (alt_landcores or ()):
        if alt:
            cores.append(alt)
    for core in cores:
        if compute_landcore_similarity(core, lc_case,
                                       node_parcels=node_parcels) >= 0.85:
            return True
    return False


def _node_area_suffix(name: str) -> str:
    """The part of the unit a name states, "" when it states none.

    match-part-labelled-cases D1: the text after the last 案, whatever its words. The city
    changed them three times (-A區, (A區段), then (甲區段)(A1基地) and (成功段區域住宅棟)), and a
    list of spellings left the two newest rows without a case. D2: a few names print the part
    before 土地 (47筆-A區(段)土地都市更新); the old pattern still reads those."""
    s = node_name_key(name)
    _, found, tail = s.rpartition("案")
    tail = _TAIL_NOTE_RE.sub("", tail) if found else ""
    if tail[:1] in ("-", "("):
        return tail
    m = _AREA_SUFFIX_RE.search(s)
    return m.group(0) if m else ""


def _record_landcore(member) -> str:
    """The record's land core from its own fields — the gazette's abbreviated
    案名 (中正河堤段, no 區) does not parse, but the record's district_land /
    section / first_parcel / land_count carry the same identity. Delegates to
    build_land_core_key when the member is a CleanRecord; the SimpleNamespace
    test doubles get the same shape inline. Empty when the record carries no
    parcel."""
    if hasattr(member, "district_land") and hasattr(member, "land_count"):
        try:
            core = build_land_core_key(member)
            return core if getattr(member, "first_parcel", "") else ""
        except Exception:
            pass
    district = getattr(member, "district_land", "") or getattr(member, "district", "") or ""
    section = getattr(member, "section", "") or ""
    parcel = getattr(member, "first_parcel", "") or ""
    count = getattr(member, "land_count", None)
    core = f"{district}{section}{parcel}"
    if count:
        core += f"地號等{count}筆"
    return core if parcel else ""


def _node_tier3(node_name: str, case_name: str, node_landcore: str = "",
                node_parcels=None, alt_landcores=None) -> bool:
    """The S4 policy (``node_tier3``) of ``membership_verdict`` for a node and a
    case name: the one call the three S4 sites share (F1 phase 1)."""
    return membership_verdict(case_name, Unit(""), "node_tier3", node_name=node_name,
                              node_landcore=node_landcore, node_parcels=node_parcels,
                              alt_landcores=alt_landcores).accept


def _probe_name_ok(case_name: str, node_name: str, node_landcore: str = "",
                   node_parcels: tuple | list | None = None,
                   alt_landcores: tuple | list | None = None) -> bool:
    """The probe's name test beyond the loose equality: the tier-3 rule —
    equal stage-with-ordinal, the kind subset and the land core (the board's
    S12 correction: case ids are a city-wide daily serial, so a same-day
    sibling may belong to another project — 10203252 = 中山111)."""
    return _node_tier3(node_name, case_name, node_landcore,
                       node_parcels=node_parcels, alt_landcores=alt_landcores)


def _cell_landcore(member) -> str:
    """The record's land core built with the 地號 cell's OWN section.

    The gazette's 案名 and 地號 columns can disagree about which 段小段 a unit
    is in (河堤五小段 vs 河堤段五小段, 萬華段一小段 vs 萬大段一小段), and the
    city indexes the 地號 column's form. This core is offered to the
    comparison as an ALTERNATIVE to the 案名's — the record's `section` field
    itself stays the 案名's, because it is the merge's grouping key (design
    D3).

    A member that carries no `section_land` field (a test double, or a
    payload from before the field existed) gets the cell's section read from
    its own 地號 cell, by the cleanser's own parse."""
    district = getattr(member, "district_land", "") or getattr(member, "district", "") or ""
    section = getattr(member, "section_land", "") or ""
    if not section:
        from urtpe.cleanse import cell_section
        section = cell_section(getattr(member, "land", "") or "")
    parcel = getattr(member, "first_parcel", "") or ""
    if not (district and section and parcel):
        return ""
    count = getattr(member, "land_count", None)
    core = f"{district}{section}{parcel}"
    if count:
        core += f"地號等{count}筆"
    return core


def _node_parcels(member) -> tuple:
    """The node's own parcel set, so the city's declared parcel may be one of
    them and not only the first (the 吳興街二期 unit's first parcel is
    163-2; the city declares 247)."""
    parcels = getattr(member, "parcels", None) or ()
    return tuple(str(p) for p in parcels if p)


def case_header_entry(headers: dict, cid: str) -> dict:
    """Read one case_headers entry in either shape.

    resolve-recno-case D4: new writes store {NAME, uro_chk_date, uro_chk_date2};
    caches written before that carry the bare NAME string. A string reads as
    {NAME: <string>} with no header dates."""
    v = (headers or {}).get(cid)
    if isinstance(v, dict):
        return v
    if isinstance(v, str) and v:
        return {"NAME": v}
    return {}


def header_name(headers: dict, cid: str) -> str:
    """The case header's NAME (the 目前辦理情形), either shape."""
    return str(case_header_entry(headers, cid).get("NAME", "") or "").strip()


def header_approval_dates(headers: dict, cid: str) -> dict[str, str]:
    """{label: date} from the header's uro_chk_date/uro_chk_date2 — the city's
    own approval dates for the case. data2 sometimes copies another case's
    date (玉泉11's 09504263, 吉林705's 09307104); the header is the second
    source. Legacy string entries carry none."""
    entry = case_header_entry(headers, cid)
    out = {}
    if entry.get("uro_chk_date"):
        out["核定日期"] = str(entry["uro_chk_date"])
    if entry.get("uro_chk_date2"):
        out["權變核定日期"] = str(entry["uro_chk_date2"])
    return out


def filter_live_cases(cids: list[str], disc, names: tuple[str, ...] = ()) -> list[str]:
    """The cases a node's name may bind: terminal schedules out; a 無 case
    yields to an approved same-name sibling (東湖34: 11302181 → 11502008,
    the user's resolution 2026-11-04). Two+ live non-無 cases stay ambiguous —
    the caller decides (one = bind, distinct area suffixes = split, otherwise
    no bind); the approved-preference must not collapse them silently."""
    schedules = getattr(disc, "case_schedules", None) or {}
    live = [c for c in cids if schedules.get(c) not in _DEAD_SCHEDULES]
    if len(live) > 1:
        ms = getattr(disc, "case_milestones", None) or {}
        no_state = [c for c in live if schedules.get(c) == "無"]
        if no_state and len(no_state) < len(live):
            # a 無 case yields to live siblings that carry a state
            live = [c for c in live if c not in no_state]
    return live


def _name_tier_hits(names: dict, node_name: str,
                    node_landcore: str = "",
                    node_parcels: tuple | list | None = None,
                    alt_landcores: tuple | list | None = None) -> list[tuple[str, list[str]]]:
    """[(tier, case_ids)] — the cached cases matching the node's 案名, tier by
    tier. Every tier runs over all cached candidate names. Tier 3 matches on
    (stage-with-ordinal, plan type) with the kind-subset rule and the
    land-core check: the gazette prints one stage word for a combined-track
    approval, so a node named 事業計畫 matches a case named
    事業計畫及權利變換計畫 (東湖34 r73 → 11502008; 吉林705 r1311 → 09307101) —
    but only on the same unit (the 崇仁新村 cross-family shape must not
    match)."""
    tiers = (
        ("1 exact", node_name_key),
        ("2 loose", node_name_loose),
        ("3 stage+kind", None),
    )
    out = []
    for label, fn in tiers:
        if fn is None:
            hits = [cid for cid, n in names.items() if n
                    and membership_verdict(n, Unit(""), "node_tier3",
                                           node_name=node_name,
                                           node_landcore=node_landcore,
                                           node_parcels=node_parcels,
                                           alt_landcores=alt_landcores).accept]
        else:
            want = fn(node_name)
            hits = [cid for cid, n in names.items() if n and fn(n) == want]
        out.append((label, hits))
    return out


def _bind_from_name_step(node_name: str, live: list[str], names: dict,
                         approved_that_day=()) -> list[str]:
    """The name step's binding: one live case binds; distinct non-empty part
    labels on every live match bind all (the area-split rule). When some of the parts were
    approved on the row's date (``approved_that_day``), only those bind: a later application
    for another part of the same stage is not this row's (match-part-labelled-cases D3)."""
    if len(live) == 1:
        return [live[0]]
    suffixes = {_node_area_suffix(names.get(c, "")) for c in live}
    if len(live) >= 2 and "" not in suffixes and len(suffixes) == len(live):
        return sorted([c for c in live if c in approved_that_day] or live)
    return []


def sibling_candidates(disc, held_elsewhere=()) -> list[str]:
    """unit-sibling-id-walk D3: the ids the walk would probe for one cache.

    City case ids are a filing day's 7-digit stem plus one digit, so a unit's
    cases sit in the stems it already holds. For each stem take the lowest and
    highest held last digit (`city_case_ids`, `view_verified_case_ids` and
    `view_rejected` all count as held evidence of the stem) and return each id
    strictly between them that is not held, not held elsewhere and not already
    probed. Nothing outside a stem's held range, and no other stem, is a
    candidate (F4's measured lower bound).
    """
    held = {str(c) for c in (getattr(disc, "city_case_ids", None) or [])}
    held |= {str(c) for c in (getattr(disc, "view_verified_case_ids", None) or [])}
    held |= {str(c) for c in (getattr(disc, "view_rejected", None) or {})}
    skip = held | {str(c) for c in held_elsewhere} \
        | set(getattr(disc, "sibling_probed", None) or {}) \
        | set(getattr(disc, "foreign_cases", None) or {})
    digits: dict[str, list[int]] = {}
    for cid in held:
        if len(cid) == 8 and cid.isdigit():
            digits.setdefault(cid[:7], []).append(int(cid[7]))
    out = []
    for stem in sorted(digits):
        lo, hi = min(digits[stem]), max(digits[stem])
        for d in range(lo + 1, hi):
            cid = f"{stem}{d}"
            if cid not in skip:
                out.append(cid)
    return out


def _join_unit_case(disc, cid: str, name: str, row: dict, milestones: dict) -> None:
    """Join one probed case to ``disc`` in place, append-only: the one join the
    sibling walk and the admission command (unit-count-rule) both use."""
    disc.city_case_ids = list(getattr(disc, "city_case_ids", None) or []) + [cid]
    disc.candidate_names[cid] = name
    disc.case_case_names[cid] = name
    disc.case_milestones[cid] = milestones
    hdr = {"NAME": str(row.get("NAME", "") or "")}
    for key in ("uro_chk_date", "uro_chk_date2"):
        if row.get(key):
            hdr[key] = str(row[key])
    disc.case_headers[cid] = hdr


def walk_unit_siblings(disc, own_land_core: str, own_parcels, *, held_elsewhere=(),
                       fetch_header=None, fetch_milestones=None, sleep=None,
                       delay: float = 1.0, max_requests=None) -> dict:
    """unit-sibling-id-walk D3/D4: find a unit's sibling cases by id stem.

    Probes each ``sibling_candidates`` id by its case header and joins a case to
    ``disc`` in place, append-only, only when its own case name passes
    ``unit_accepts_case_name`` with the unit's ``own_counts``. An id that does
    not join is recorded in ``disc.sibling_probed`` ("none": the header names no
    case; "other_unit": it names a case the unit does not own), so no later run
    repeats the request. A failed request (header or milestones) is reported in
    ``errors`` and NOT recorded, so the next run tries it again. A joined case
    always has its milestones: a milestone failure keeps the id out.

    The adapters default to the live ones, as in ``resolve_node_cases``; the
    emission path never calls this (design D7): only the driver script does.
    Returns ``{added, none, other_unit, errors, skipped_held_elsewhere,
    requests, capped, names}`` (``names``: the case name of each probed id that
    had one, so a refused id is named once in the driver's report).
    """
    if fetch_header is None:
        fetch_header = fetch_taipei_case_header_api
    if fetch_milestones is None:
        fetch_milestones = fetch_taipei_milestones_api
    if sleep is None:
        sleep = time.sleep
    elsewhere = {str(c) for c in held_elsewhere}
    report: dict = {"added": [], "none": [], "other_unit": [], "errors": [],
                    "skipped_held_elsewhere": [], "requests": 0, "capped": False,
                    "names": {}}
    probed = disc.sibling_probed if isinstance(
        getattr(disc, "sibling_probed", None), dict) else {}
    disc.sibling_probed = probed
    for cid in sibling_candidates(disc):
        if cid in elsewhere:
            report["skipped_held_elsewhere"].append(cid)
            continue
        if max_requests is not None and report["requests"] >= max_requests:
            report["capped"] = True
            break
        sleep(delay)
        report["requests"] += 1
        try:
            row = fetch_header(cid) or {}
        except Exception:
            report["errors"].append(cid)
            continue
        name = str(row.get("CASE_NAME", "") or "").strip()
        if not name:
            probed[cid] = "none"
            report["none"].append(cid)
            continue
        report["names"][cid] = name
        if not unit_accepts_case_name(own_land_core, name, own_parcels,
                                      getattr(disc, "own_counts", None) or ()):
            probed[cid] = "other_unit"
            report["other_unit"].append(cid)
            continue
        try:
            ms = fetch_milestones(cid) or {}
        except Exception:
            report["errors"].append(cid)
            continue
        _join_unit_case(disc, cid, name, row, ms)
        report["added"].append(cid)
    return report


# ── refresh-searches-every-parcel: a unit's additional parcels ───────────────
#
# The city lists a case under some parcels of a unit and not under others: 懷生16's A區
# cases are listed under 44, 45 and 45-2 only, 萬隆463's B區 plan under 466, 471 and 500
# only (docs/portals/urotpe_api.md 10.13). A search of the first parcel alone never sees
# them. A search of every parcel at once is about 10,500 requests over the corpus and up
# to 137 for one unit, so the other parcels are asked over successive runs: a few per
# project, in an order that spreads over the unit, with a record of what was answered.

EXTRA_PARCELS_PER_RUN = 2      # design D3
DISCOVERY_MAX_SECONDS = 120    # design D6: first discovery runs in the cycle's 900 s ingest
PARCEL_RECORD = "parcel_search.json"


def anchor_search_key(project: dict) -> Optional[tuple]:
    """(section, first parcel, anchor 案名, every parcel, cell section) of one emitted
    project, or None when its anchor names no section or parcel.

    One builder for every driver (design D1, D7): three scripts built three different
    keys, and the two standing ones left the parcels out. The first parcel is first in the
    list, the order the emission writes to ``own_parcels``."""
    from urtpe.cleanse import cell_section
    anchor = next((n for n in project.get("nodes") or []
                   if n.get("recno") == project.get("anchor_recno")), None)
    if not (anchor and anchor.get("section") and anchor.get("first_parcel")):
        return None
    first = str(anchor["first_parcel"])
    return (anchor["section"], first, anchor.get("case_name") or "", own_parcels_of_node(anchor, project),
            cell_section(anchor.get("land") or "") or "")


def spread_order(parcels) -> list[str]:
    """The unit's parcels in the order to ask them: first, last, then the middle of the
    widest gap (the leftmost one on a tie).

    Neighbouring parcels usually sit in one zone and return the same cases. Over 17
    multi-zone units the first two parcels of this order return 111 of their 112 cases,
    the first two of the gazette's order 104 (measured 2026-12-23, design D2)."""
    parcels = list(dict.fromkeys(str(p) for p in parcels if str(p)))
    if len(parcels) < 3:
        return parcels
    order, taken = [0, len(parcels) - 1], [0, len(parcels) - 1]
    while len(order) < len(parcels):
        lo, hi = max(zip(taken, taken[1:]), key=lambda gap: (gap[1] - gap[0], -gap[0]))
        mid = lo + (hi - lo) // 2
        order.append(mid)
        taken = sorted([*taken, mid])
    return [parcels[i] for i in order]


def additional_parcels_to_ask(parcels, record: dict, section: str, *,
                              limit: Optional[int] = EXTRA_PARCELS_PER_RUN,
                              repeat_answered: bool = True, skip=()) -> list[str]:
    """The additional parcels (all but the first) to ask next. Pure.

    A parcel that was never answered comes first, in ``spread_order``. After those come
    the answered ones, oldest answer first, because a new case can be filed under any
    zone; ``repeat_answered=False`` leaves them out (the catch-up command)."""
    answered = record.get("answered") or {}
    rest = [p for p in spread_order(parcels)[1:] if p not in skip]
    never = [p for p in rest if f"{section} {p}" not in answered]
    again = sorted((p for p in rest if f"{section} {p}" in answered),
                   key=lambda p: answered[f"{section} {p}"]) if repeat_answered else []
    return (never + again)[:limit]


class ParcelSearchBudget:
    """The limits one run's additional searches share (design D6).

    The refresh is a step of the daily cycle, which has a time limit and stops at the first
    non-zero exit, and the platform stalls at times. Failures are counted in total and not
    in a row: a platform that fails every other request would never trip a row limit. The
    time of answered searches counts too: one that answers at the fourth attempt takes 97 s
    and is no failure, and 150 of those are four hours."""

    def __init__(self, per_project: Optional[int] = EXTRA_PARCELS_PER_RUN,
                 max_searches: Optional[int] = None, max_failures: Optional[int] = 3,
                 max_seconds: Optional[float] = None, clock=time.monotonic):
        self.per_project = per_project
        self.max_searches = max_searches
        self.max_failures = max_failures
        self.max_seconds = max_seconds
        self.clock = clock
        self.asked = self.failed = self.unanswered = self.found = 0
        self.projects_without = 0
        self.seconds = 0.0
        self.closed_by = ""

    def time_is_up(self) -> bool:
        return self.max_seconds is not None and self.seconds >= self.max_seconds

    def is_open(self) -> bool:
        if not self.closed_by:
            if self.max_failures is not None and self.failed >= self.max_failures:
                self.closed_by = "failures"
            elif self.time_is_up():
                self.closed_by = "time"
            elif self.max_searches is not None and self.asked >= self.max_searches:
                self.closed_by = "searches"
        return not self.closed_by

    def summary(self) -> str:
        line = (f"additional parcels: {self.asked} asked, {self.unanswered} not answered, "
                f"{self.found} case(s) found")
        why = {"failures": f"{self.failed} failed search(es)",
               "time": f"{self.seconds:.0f} s",
               "searches": f"{self.asked} searches"}.get(self.closed_by)
        if why:
            line += f"; stopped after {why}"
        if self.projects_without:
            line += f", {self.projects_without} project(s) without additional searches"
        return line


class HeldCases:
    """{case id: the payload projects that hold it}, read from the caches at first use.

    Only the projects given count as holders, so a stranded cache directory cannot keep a
    case from its unit. Lazy, because a rebuild over cached projects never asks."""

    def __init__(self, cache_dir, project_ids):
        self._cache_dir = Path(cache_dir)
        self._project_ids = list(project_ids)
        self._owners: Optional[dict[str, set[str]]] = None

    def _load(self) -> dict[str, set[str]]:
        if self._owners is None:
            self._owners = {}
            for pid in self._project_ids:
                try:
                    data = json.loads((resolve_cache_dir(self._cache_dir, pid) / "result.json")
                                      .read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                for cid in data.get("city_case_ids") or []:
                    self._owners.setdefault(str(cid), set()).add(pid)
        return self._owners

    def others(self, cid: str, project_id: str) -> list[str]:
        return sorted(self._load().get(str(cid), set()) - {project_id})

    def add(self, cid: str, project_id: str) -> None:
        self._load().setdefault(str(cid), set()).add(project_id)


def load_parcel_record(cache_dir, project_id: str) -> dict:
    """What the additional searches of a project were answered (design D5):
    {"answered": {"<section> <parcel>": date}, "refused": {case id: {name, parcel}}}.

    Its own file, not a field of result.json: that file's last-write time is read as "when
    the cases were last read" (``cache_is_stale_for``, the status page), and a search that
    finds nothing must not make a cache look fresh. A missing or unreadable record reads as
    "never asked", which costs searches and never a case."""
    empty: dict = {"answered": {}, "refused": {}}
    try:
        data = json.loads((resolve_cache_dir(Path(cache_dir), project_id) / PARCEL_RECORD)
                          .read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return empty
    if not isinstance(data, dict):
        return empty
    record = {key: data.get(key, {}) for key in empty}
    return record if all(isinstance(v, dict) for v in record.values()) else empty


def save_parcel_record(cache_dir, project_id: str, record: dict) -> None:
    """Write the record beside the project's cache. It never creates the directory: one
    without a result.json would shadow the aliased directory (D9c-2a)."""
    directory = resolve_cache_dir(Path(cache_dir), project_id)
    if directory.is_dir():
        (directory / PARCEL_RECORD).write_text(
            json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")


def note_parcel_answers(record: dict, section: str, report: dict, today: str) -> dict:
    """Add one ``search_additional_parcels`` report to a record, in place. An unanswered
    parcel is not noted, so a later run asks it again."""
    for parcel in report["answered"]:
        record["answered"][f"{section} {parcel}"] = today
    record["refused"].update(report["refused"])
    for found in report["found"]:
        record["refused"].pop(found["case_id"], None)
    return record


def search_additional_parcels(disc, section: str, ask, *, budget: ParcelSearchBudget,
                              project_id: str = "", anchor_name: str = "",
                              extra_sections=(), held=None,
                              search=None, known=(), ignore=(), sleep=None,
                              delay: float = 0.0) -> dict:
    """Ask the city for the parcels in ``ask`` and decide what they return.

    A case joins on ``unit_accepts_case_name`` alone (design D4). The search guard also
    keeps a name that carries the searched parcel or its stem without a count: tolerable for
    one parcel, wrong for 138 (it would admit 中正446-1's neighbour 21地號等25筆). ``known``
    are the ids the first-parcel search kept, ``ignore`` those its guard dropped; both keep
    that verdict. ``held`` answers ``others(case id, project id)`` (``HeldCases``).
    ``project_id`` is the payload's id: a cache in an aliased directory names the former one.

    Nothing is joined or written here: the refresh re-reads every case after the search and
    the command must not, so each caller joins ``found`` in its own way. A section form is
    asked after the one before it returned no case of the unit: 萬大519-2's own case lies
    behind five foreign cases of the 案名's form. A failed search is reported, never raised.

    Returns ``{asked, answered, unanswered, not_asked, found, refused, held_elsewhere,
    view_rejected}``."""
    report: dict = {"asked": [], "answered": [], "unanswered": [], "not_asked": [],
                    "found": [], "refused": {}, "held_elsewhere": {}, "view_rejected": []}
    ask = list(ask)
    if not ask:
        return report
    if not budget.is_open():
        budget.projects_without += 1
        report["not_asked"] = ask
        return report
    if search is None:
        def search(section_form, parcel):
            return search_taipei_cases_for_node(section_form, parcel, strict=True)
    if sleep is None:
        sleep = time.sleep
    forms = list(dict.fromkeys([*_section_variants(section, anchor_name),
                                *(str(s).strip() for s in extra_sections if str(s).strip())]))
    mine = {str(c) for c in (*disc.city_case_ids, *disc.case_milestones, *known)}
    project_id = project_id or disc.project_id
    # First discovery builds the land core from the 地號 cell, and a cell that prints no
    # district gives a core the unit rule can never match. The project id spells the core
    # (gate-reads-project-land-core), as the refresh reads it.
    land_core = expected_land_core_of_project_id(project_id) or disc.land_core

    def _belongs(row: dict, parcel: str) -> bool:
        """Sort one returned case into the report. True when it is a case of the unit."""
        cid, name = str(row.get("case_id") or ""), row.get("case_name") or ""
        if not cid or cid in ignore:
            return False
        if cid in mine:
            return True
        if not unit_accepts_case_name(land_core, name, disc.own_parcels, disc.own_counts):
            report["refused"][cid] = {"name": name, "parcel": parcel}
            return False
        others = held.others(cid, project_id) if held is not None else []
        if cid in disc.view_rejected:
            if cid not in report["view_rejected"]:
                report["view_rejected"].append(cid)
        elif others:
            report["held_elsewhere"][cid] = {"name": name, "parcel": parcel, "holders": others}
        else:
            mine.add(cid)
            budget.found += 1
            report["found"].append({"case_id": cid, "case_name": name,
                                    "schedule": row.get("schedule") or "", "parcel": parcel})
        return True

    for i, parcel in enumerate(ask):
        if not budget.is_open():
            report["not_asked"] += ask[i:]
            break
        budget.asked += 1
        report["asked"].append(parcel)
        outcome, entry = "answered", parcel
        for n, form in enumerate(forms):
            if n and budget.time_is_up():
                outcome = "not_asked"           # half a parcel is not an answer
                break
            started = budget.clock() - _paused()
            try:
                if delay:
                    sleep(delay)
                rows = search(form, parcel) or []
            except Exception as exc:
                budget.failed += 1
                outcome = "unanswered"
                entry = {"parcel": parcel, "error": f"{type(exc).__name__}: {exc}"}
                break
            finally:
                budget.seconds += budget.clock() - _paused() - started
            if any([_belongs(row, parcel) for row in rows]):
                break
        budget.unanswered += outcome != "answered"
        report[outcome].append(entry)
    return report


def _search_more_parcels(cache_dir, project_id: str, disc, *, section, parcels, budget,
                         today="", **kw) -> tuple:
    """(report, record) of one project's additional searches, for the refresh and first
    discovery. The caller saves the record AFTER the cache: a found case that was never
    saved must be found again, and a noted answer would hide it until every other parcel
    had been asked a second time."""
    import datetime as _dt
    record = load_parcel_record(cache_dir, project_id) if cache_dir else {
        "answered": {}, "refused": {}}
    report = search_additional_parcels(
        disc, section, additional_parcels_to_ask(parcels, record, section,
                                                 limit=budget.per_project),
        budget=budget, project_id=project_id, **kw)
    return report, note_parcel_answers(record, section, report,
                                       today or _dt.date.today().isoformat())


def _withdraw_found_case(disc, cid: str, section: str, more_parcels: tuple,
                         budget: ParcelSearchBudget, error) -> None:
    """Take back a case found under an additional parcel whose own reads failed.

    Those reads follow the search and stall with it, so a failure there must not fail the
    project either (the daily cycle stops at the first failed step). A case joins whole or
    not at all: it leaves every field, and its parcel counts as not answered, so a later
    run finds it again."""
    report, record = more_parcels
    found = next(f for f in report["found"] if f["case_id"] == cid)
    parcel = found["parcel"]
    report["found"].remove(found)
    if parcel in report["answered"]:
        report["answered"].remove(parcel)
        budget.unanswered += 1
    report["unanswered"].append({"parcel": parcel, "error": f"{cid}: {error}"})
    record["answered"].pop(f"{section} {parcel}", None)
    budget.failed += 1
    budget.found -= 1
    _drop_case(disc, cid)


#: The per-case layers of a cache. The city's own name of a case is the last one, because a rejection keeps it.
CASE_LAYERS = ("case_milestones", "candidate_names", "case_schedules", "case_headers", "implementation", "rewards", "case_case_names")


def _drop_case(disc: DiscoveryResult, cid: str, keep_name: bool = False) -> None:
    """Take one case out of the case list and out of every per-case layer. ``keep_name`` leaves the city's own name,
    which the re-decision of a rejection and the offer to the owner read."""
    if cid in disc.city_case_ids:
        disc.city_case_ids.remove(cid)
    for layer in CASE_LAYERS[:-1] if keep_name else CASE_LAYERS:
        getattr(disc, layer).pop(cid, None)


def cases_that_left(disc) -> set[str]:
    """The cases with a record of leaving that the project does not hold (rejected-case-leaves-every-layer D1). A record
    alone is not enough: 犁和102 held `09608220` and its rejection until a refresh lifted the record."""
    return (set(disc.view_rejected) | set(disc.foreign_cases)) - set(disc.city_case_ids)


def leftover_data(disc) -> dict[str, list[str]]:
    """{case id: layers}: the data that a case which left still has in the cache. Pure.

    A case outside the list WITHOUT a record is not named: an empty case list would then empty a cache."""
    found = {}
    for cid in sorted(cases_that_left(disc)):
        layers = [n for n in CASE_LAYERS if cid in getattr(disc, n) and not (n == "case_case_names" and cid in disc.view_rejected)]
        if layers:
            found[cid] = sorted(layers)
    return found


# ── remove-foreign-cases (board step 5j, F8 option C) ───────────────────────

def _fits_unit(disc, case_name: str) -> bool:
    return bool(case_name) and unit_accepts_case_name(disc.land_core, case_name,
                                                      disc.own_parcels, disc.own_counts)


def foreign_holdings(discs: dict[str, DiscoveryResult], search_keys: Optional[dict] = None) -> list[dict]:
    """The cases a project holds that are not its own. Pure.

    The name must fail the unit rule here, and this project's national page must not name the
    case (it names three of 萬隆623). Then one of two proofs is needed:

    - another of ``discs`` holds the case and the name passes the unit rule there (remove-foreign-cases
      D1). An older signal without the two name tests would have removed 4 right holdings of 13 (board
      M12);
    - the name stands in another section (guard-compares-section). The place of the case can have no
      approval yet, so no project holds it: 振興段四小段176, held by 文林段四小段176. ``owner`` is then "".

    A project without a parcel list, or a case that no store names, is not decided: a missing name is
    no evidence. ``search_keys`` is {project_id: :func:`anchor_search_key`}. The cache does not hold the
    section of the 地號 cell, so a project without a key gets the first proof only.

    Returns ``[{case_id, holder, owner, name}]`` in the order of ``discs``.
    """
    sections = {pid: section_forms(key[0], key[2], key[4:5]) for pid, key in (search_keys or {}).items() if key}
    names = {pid: {**{c: n for c, n in (d.search_rejected or {}).items() if str(n or "").strip()},
                   **emission_case_names(d)} for pid, d in discs.items()}
    holders: dict[str, list[str]] = {}
    for pid, d in discs.items():
        for cid in d.city_case_ids:
            holders.setdefault(cid, []).append(pid)
    found = []
    for pid, d in discs.items():
        if not d.own_parcels:
            continue
        for cid in d.city_case_ids:
            if cid in (d.view_verified_case_ids or []):
                continue
            name = names[pid].get(cid) or ""
            elsewhere = stands_in_another_section(name, sections.get(pid))
            if len(holders[cid]) < 2 and not elsewhere:
                continue
            if not name or _fits_unit(d, name):
                continue
            owner = next((o for o in holders[cid]
                          if o != pid and _fits_unit(discs[o], names[o].get(cid) or name)), "")
            if owner or elsewhere:
                found.append({"case_id": cid, "holder": pid, "owner": owner, "name": name})
    return found


def foreign_reason(owner: str) -> str:
    """Why a case left, for a report line. An empty owner: nobody holds the case yet."""
    return f"is a case of {owner}" if owner else "stands in another section"


def _without_foreign(disc: DiscoveryResult, entries: list[dict]) -> tuple[list[dict], list[str]]:
    """The entries of a search without the cases recorded as foreign, and the ids left out.

    A recorded case whose name now fits the unit is let through and its record goes
    (design D3): the city renames a case when an amendment changes the unit's parcels."""
    kept, skipped = [], []
    for e in entries:
        cid = str(e.get("case_id") or "")
        if cid in disc.foreign_cases:
            if not _fits_unit(disc, e.get("case_name") or ""):
                skipped.append(cid)
                continue
            del disc.foreign_cases[cid]
        kept.append(e)
    return kept, skipped


def remove_foreign_cases(cache_dir, project_ids, *, search_keys: Optional[dict] = None, apply: bool = True,
                         limit: Optional[int] = None, backup_dir=None, today: str = "") -> dict:
    """Apply :func:`foreign_holdings` to the caches of ``project_ids``, offline.

    Every caller gives ``search_keys``: without them a case of another section stays.
    Only the payload's projects are read, so a stranded directory of an older identity is
    neither a holder nor an owner. More than ``limit`` selected cases are a fault of the rule
    or of the parcel lists and not a finding: nothing is removed and ``over_limit`` is set.
    The caller holds the lock. A written file keeps its last-write time, which means "when
    the cases were last read" (design D6). Returns ``{selected, removed, over_limit, leftovers, leftovers_removed}``.

    ``leftovers`` ({case_id, holder, layers}) is data of a case that already left and has its record
    (rejected-case-leaves-every-layer D6). The limit protects against a wrong decision, and here nothing is decided, so
    it does not count them. They get no ``foreign_cases`` entry, which would stop a later lift."""
    files, discs = {}, {}
    for pid in project_ids:
        rf = resolve_cache_dir(Path(cache_dir), pid) / "result.json"
        try:
            discs[pid] = DiscoveryResult(**json.loads(rf.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            continue
        files[pid] = rf
    selected = foreign_holdings(discs, search_keys)
    leftovers = [{"case_id": cid, "holder": pid, "layers": layers}
                 for pid, disc in discs.items() for cid, layers in leftover_data(disc).items()]
    report = {"selected": selected, "removed": [], "leftovers": leftovers, "leftovers_removed": [],
              "over_limit": limit is not None and len(selected) > limit}
    if not apply:
        return report
    today = today or time.strftime("%Y-%m-%d")
    foreign = [] if report["over_limit"] else selected
    for pid in dict.fromkeys(f["holder"] for f in (*foreign, *leftovers)):
        disc, rf = discs[pid], files[pid]
        for f in (f for f in leftovers if f["holder"] == pid):
            _drop_case(disc, f["case_id"], keep_name=f["case_id"] in disc.view_rejected)
            report["leftovers_removed"].append(f)
        for f in (f for f in foreign if f["holder"] == pid):
            _drop_case(disc, f["case_id"])
            disc.foreign_cases[f["case_id"]] = {"name": f["name"], "owner": f["owner"], "removed": today}
            report["removed"].append(f)
        disc.taipei_milestones, disc.milestones_source = merged_case_dates(
            disc.city_case_ids, disc.case_milestones)
        stat = rf.stat()
        if backup_dir is not None:
            dest = Path(backup_dir) / rf.parent.name / rf.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rf, dest)
        rf.write_text(json.dumps(asdict(disc), ensure_ascii=False, indent=2), encoding="utf-8")
        os.utime(rf, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    return report


def finished_status_changes(data: dict) -> list[dict]:
    """The finished cases of one cache (its ``result.json``) whose status is not the word of their held header. Pure.

    A case that reads 無 was emptied by the city after the header was read, and a closing status names an end
    without a building, so both stay (finished-case-status D4)."""
    held = data.get("case_schedules") or {}
    out = []
    for cid in data.get("case_headers") or {}:
        header = header_name(data["case_headers"], cid)
        was, now = held.get(cid, ""), schedule_from_top({"NAME": header})
        if now in answers.FINISHED_SCHEDULES and now != was and was != "無" and was not in TERMINAL_SCHEDULES:
            out.append({"case_id": cid, "was": was, "now": now, "header": header})
    return out


def correct_finished_statuses(cache_dir, project_ids, *, apply: bool = True, backup_dir=None) -> dict:
    """Give the finished cases of ``project_ids`` the word of their held header, offline.

    Only the projects of the payload are read, as :func:`remove_foreign_cases` does, and the file keeps its
    last-write time ("when the cases were last read"). The file is changed as it stands and not through
    :class:`DiscoveryResult`, so no other field can move. The caller holds the lock.
    Returns ``{selected, unread}``."""
    report = {"selected": [], "unread": []}
    for pid in project_ids:
        rf = resolve_cache_dir(Path(cache_dir), pid) / "result.json"
        try:
            data = json.loads(rf.read_text(encoding="utf-8"))
            found = finished_status_changes(data)
        except (OSError, ValueError, AttributeError) as exc:
            report["unread"].append({"project": pid, "error": f"{type(exc).__name__}: {exc}"})
            continue
        report["selected"] += [{"project": pid, **f} for f in found]
        if not (apply and found):
            continue
        stat = rf.stat()
        if backup_dir is not None:
            dest = Path(backup_dir) / rf.parent.name / rf.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rf, dest)
        data["case_schedules"] = {**(data.get("case_schedules") or {}), **{f["case_id"]: f["now"] for f in found}}
        part = rf.with_name(rf.name + ".part")          # a stop between the two steps must not damage the cache
        part.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(part, rf)
        os.utime(rf, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    return report


def live_case_adapters() -> dict:
    """{layer: adapter} of the city's per-case endpoints, for :func:`join_case`."""
    return {"header": fetch_taipei_case_header_api, "milestones": fetch_taipei_milestones_api,
            "implementation": fetch_taipei_implementation_api, "rewards": fetch_taipei_rewards_api}


def join_case(disc: DiscoveryResult, found: dict, fetch: dict) -> None:
    """Join one found case with every layer a refresh would read. `fetch` is
    {layer: adapter}; an adapter that raises leaves `disc` untouched.

    A header without a 案名 is a failed read, not an empty one: the adapter reads a block
    page as {}, and no refresh selects these projects, so an empty case would stay."""
    cid = found["case_id"]
    header = fetch["header"](cid) or {}
    if not str(header.get("CASE_NAME") or "").strip():
        raise LookupError("its header names no case")
    milestones = {k: v for k, v in (fetch["milestones"](cid) or {}).items() if v}
    implementation = fetch["implementation"](cid) or {}
    rewards = fetch["rewards"](cid) or {}
    _join_unit_case(disc, cid, found["case_name"], header, milestones)
    status = refreshed_schedule(found["schedule"], schedule_from_top(header), milestones,
                                header_state=state_of_header(header))
    if status:
        disc.case_schedules[cid] = status
    if implementation:
        disc.implementation[cid] = implementation
    if rewards:
        disc.rewards[cid] = rewards
    # The merged projection is what the emission reads (D7: derived from the cases).
    disc.taipei_milestones, disc.milestones_source = merged_case_dates(
        disc.city_case_ids, disc.case_milestones)


def admit_named_case(disc: DiscoveryResult, cid: str, *, held: Optional[HeldCases],
                     fetch: Optional[dict] = None) -> str:
    """Join a case that another source names for this project: a person, or a city table.

    玉成253-1's `10405042` and `10405044` are returned by no parcel search under any of the
    unit's 16 parcels. The case's own header decides: it must name a case that fits the unit
    rule. Returns "" when the case joined, else the reason; ``disc`` is then unchanged."""
    fetch = fetch or live_case_adapters()
    if cid in disc.city_case_ids:
        return "the project holds it already"
    if cid in disc.foreign_cases:
        owner = disc.foreign_cases[cid].get("owner", "")
        return f"recorded as foreign, owner {owner}" if owner else "recorded as foreign: it stands in another section"
    if cid in disc.view_rejected:
        return "rejected by the project's own view gate"
    others = held.others(cid, disc.project_id) if held is not None else []
    if others:
        return f"held by {', '.join(others)}"
    try:
        name = str((fetch["header"](cid) or {}).get("CASE_NAME") or "").strip()
        if not name:
            return "its header names no case"
        if not _fits_unit(disc, name):
            return f"its header names another unit: {name}"
        join_case(disc, {"case_id": cid, "case_name": name, "schedule": ""}, fetch)
    except Exception as exc:  # a stall: the case stays out, whole
        return f"not read ({type(exc).__name__}: {exc})"
    if held is not None:
        held.add(cid, disc.project_id)
    return ""


def resolve_node_cases(member, disc, fetch_header=None, fetch_milestones=None,
                       search=None, sleep=None, probe_headers=None,
                       probe_bases=None) -> list[str]:
    """Bind a date-unmatched node to its city case(s) — the 4 steps, in order.

    Returns the case ids to append to node.links.taipei ([] = nothing found).

    Offline by default (design D7): with no adapters injected the resolver
    reads only what the caches carry — candidate_names, case_milestones,
    case_headers (the header's uro_chk_date/uro_chk_date2) and the
    ``probe_headers`` memo. The live probe (step 2) and the all-parcel search
    (step 4) run only when the caller injects the adapters — the sweep driver
    and the tests; the emission-side attach never issues a request.

    ``probe_headers`` is {case_id: header row} — the ids earlier probing runs
    read (the finds persist in the caches, so later runs re-derive nothing).
    Every accepted find joins the cache in place (append-only) so a second
    run skips the probing.
    """
    live_probe = fetch_header is not None or fetch_milestones is not None \
        or search is not None or bool(probe_headers)
    if fetch_header is None:
        fetch_header = fetch_taipei_case_header_api
    if fetch_milestones is None:
        fetch_milestones = fetch_taipei_milestones_api
    if search is None:
        def search(section, parcel, dropped_out=None, anchor_name="",
                   extra_sections=None):
            # the all-parcel step's own acceptance is the node's 案名 + date;
            # the §6.7 searched-parcel guard would drop exactly the cases this
            # step exists to find (南港566's plan case hides under parcel 567
            # while its name declares 566), so step 4 uses the raw form
            return search_taipei_cases_for_node(section, parcel,
                                                extra_sections=extra_sections)
    if sleep is None:
        sleep = time.sleep
    memo = probe_headers or {}

    def _header(cid: str) -> dict:
        row = memo.get(cid)
        if row:  # a memo row with content is the evidence; empty = no evidence
            return row or {}
        if not live_probe:
            return {}
        try:
            return fetch_header(cid) or {}
        except Exception:
            return {}

    def _milestones(cid: str) -> dict:
        if not live_probe:
            return {}
        try:
            return fetch_milestones(cid) or {}
        except Exception:
            return {}

    names = getattr(disc, "candidate_names", None) or {}
    schedules = getattr(disc, "case_schedules", None) or {}
    ms = getattr(disc, "case_milestones", None) or {}
    headers = getattr(disc, "case_headers", None) or {}
    node_name = getattr(member, "name", "") or ""
    # the record's own land core (the gazette's abbreviated 案名, 中正河堤段
    # without the 區, does not parse): district(_land) + section + first
    # parcel + count, the build_land_core_key form
    node_landcore = extract_landcore_from_case_name(node_name) or _record_landcore(member)
    # bind-the-unplaced-by-searching-the-cell-section: the comparison is also
    # offered the record's own core built with the 地號 cell's section (the
    # form the city indexes when the 案名 and the cell disagree), and the
    # node's own parcel set (so a case the city declares under another
    # parcel of the same unit still matches).
    node_parcels = _node_parcels(member)
    alt_landcores = tuple(c for c in (_cell_landcore(member),) if c)

    # ── step 2 pre-pass: the memo's uncached ids probe BEFORE the name step ─
    # The name step binds a single cached hit and returns — a split sibling
    # named only on the national page (玉成166's 10203262, the memo's seed)
    # would never be probed. When the memo names ids the cache lacks, the
    # probe runs first (the memo seeds its bases) and the name step is
    # SKIPPED for this call: the probe's own acceptance (name + date +
    # land core) decides, and its area-split walk binds every sibling.
    # ``probe_bases`` marks the re-entrant call.
    uncached_memo = [c for c in memo if c not in set(
        getattr(disc, "city_case_ids", None) or [])]
    if uncached_memo and live_probe and not probe_bases:
        pre = resolve_node_cases(
            member, disc, fetch_header=fetch_header,
            fetch_milestones=fetch_milestones, search=search,
            sleep=sleep, probe_headers=memo, probe_bases=uncached_memo)
        return pre

    target = _iso_date(getattr(member, "date", "") or "")
    if not re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", target or ""):
        # the PDF pipeline passes raw ROC gazette dates (115/8/11); normalise
        # the same way _match_case_by_date does
        from urtpe.cleanse import roc_to_iso

        iso, _ = roc_to_iso(getattr(member, "date", "") or "")
        target = _iso_date(iso or "")
    approved_that_day = {
        cid for cid in getattr(disc, "city_case_ids", None) or []
        if target and target in {_iso_date(str(d)) for d in (
            *((ms.get(cid) or {}).get(label) or "" for label in _APPROVAL_FIELDS),
            *header_approval_dates(headers, cid).values())}}

    # ── step 1: the 案名 over cached cases ──────────────────────────────────
    # (skipped on a probe_bases call — the probe decided above; falling
    # through would bind a single cached hit before the siblings are read)
    # a 無 case yields to an approved same-name sibling: the sibling may live
    # at a later tier (東湖34's 11502008 names 及權利變換計畫, so tiers 1–2
    # hit only the 無 case 11302181) — pre-compute the widest (tier-3) hit
    # set so the yield check sees it before binding a lone 無 case.
    if not probe_bases:
        tiers = _name_tier_hits(names, node_name, node_landcore,
                                node_parcels=node_parcels,
                                alt_landcores=alt_landcores)
        widest = sorted(set(tiers[-1][1])) if tiers else []
        for _tier, hits in tiers:
            live = filter_live_cases(hits, disc)
            if not live:
                continue
            if len(live) == 1 and (schedules.get(live[0]) == "無") and widest:
                wider = filter_live_cases(widest, disc)
                if wider and wider != live:
                    live = wider
            bound = _bind_from_name_step(node_name, live, names, approved_that_day)
            if bound:
                return bound

    # ── step 3 first over the cache: the header as a second approval source ─
    # (step 2 runs live network probes; the offline header check is free, so
    # it runs before any request). A probe_bases call skips it: the probe's
    # acceptance decides, and an exact date on one cached case would bind
    # before the split sibling is read (玉成166's 10203261 vs 10203262).
    if not probe_bases:
        stage_kind = node_stage_kind(node_name)
        exact_hits: list[str] = []
        for cid in getattr(disc, "city_case_ids", None) or []:
            hdr_dates = header_approval_dates(headers, cid)
            if not hdr_dates:
                # the header may be silent while the milestones carry the
                # approval (康寧626's 09712204: 核定 2016/11/12 in data2, the
                # node 10 days later) — the same bounded drift applies there
                own_ms = ms.get(cid) or {}
                for label in _APPROVAL_FIELDS:
                    if own_ms.get(label):
                        hdr_dates[label] = str(own_ms[label])
            for label, hdr_date in hdr_dates.items():
                iso = _iso_date(hdr_date)
                if not iso:
                    continue
                if iso == target:
                    # an exact header/milestone date is a candidate; two+ cases
                    # sharing it need the name to separate them (both cases of a
                    # same-day approval carry the same 核定日期 — the date
                    # matcher's own uniqueness rule)
                    exact_hits.append(cid)
                    continue
                shifted = _shift_iso_date(iso, _HEADER_DRIFT_DAYS)
                shifted_back = _shift_iso_date(iso, -_HEADER_DRIFT_DAYS)
                if shifted and shifted_back and shifted_back <= target <= shifted:
                    # bounded drift binds only on an equal stage-with-ordinal
                    if node_stage_kind(names.get(cid, ""))[0] == stage_kind[0] and stage_kind[0]:
                        return [cid]
        if len(exact_hits) == 1:
            return [exact_hits[0]]
        if len(exact_hits) > 1:
            # the name separates a same-day tie: the tier-3 rule (stage + kind
            # subset + land core) over the candidates
            named = [c for c in exact_hits
                     if names.get(c) and _node_tier3(
                         node_name, names[c], node_landcore,
                         node_parcels=node_parcels,
                         alt_landcores=alt_landcores)]
            if len(named) == 1:
                return [named[0]]
            # an area split: distinct area suffixes on every named candidate
            live = filter_live_cases(named or exact_hits, disc)
            bound = _bind_from_name_step(node_name, live, names)
            if bound:
                return bound

    # ── step 2: the same-day id probe ───────────────────────────────────────
    # Case ids are a city-wide daily serial (ROC filing date + one digit), so
    # a same-day id is a candidate only: accept on CASE_NAME matching the
    # node's 案名 AND the header approval date matching the node's date.
    # Offline (no memo, no adapters) this walks the memo only — production
    # attach reads the caches' persisted finds and issues no request.
    known = set(getattr(disc, "city_case_ids", None) or [])
    known |= set(getattr(disc, "view_verified_case_ids", None) or [])
    known |= set(getattr(disc, "foreign_cases", None) or {})
    # 10 ids share a filing day's first 7 digits; the node's own date implies
    # no filing day offline, so the probe walks every known id's batch — and
    # every memo id's batch (玉成166's A區/B區 cases 10203261/2 are named only
    # on its own national page, so their batch exists in no cached id).
    bases = sorted({c[:7] for c in known if len(c) >= 8}
                   | {c[:7] for c in memo if len(c) >= 8}
                   | {c[:7] for c in (probe_bases or []) if len(c) >= 8})
    probe_names: dict[str, str] = {}
    probe_dates: dict[str, dict[str, str]] = {}
    # the memo is pre-read: a persisted find needs no request. A memo row
    # without a CASE_NAME (the sweep's view-page seed carries none) stays a
    # probe candidate — the loop below fetches its header live.
    for cid, row in memo.items():
        top = row or {}
        case_name = str(top.get("CASE_NAME", "") or "").strip()
        if not case_name:
            continue
        probe_names[cid] = case_name
        hdr_dates = {}
        if top.get("uro_chk_date"):
            hdr_dates["核定日期"] = str(top["uro_chk_date"])
        if top.get("uro_chk_date2"):
            hdr_dates["權變核定日期"] = str(top["uro_chk_date2"])
        if hdr_dates:
            probe_dates[cid] = hdr_dates
    for b in bases:
        for k in range(10):
            cid = f"{b}{k}"
            if cid in known or cid in probe_names:
                continue
            if not live_probe:
                break
            sleep(0.001)
            top = _header(cid)
            case_name = str(top.get("CASE_NAME", "") or "").strip()
            if not case_name:
                continue
            probe_names[cid] = case_name
            hdr_dates = {}
            if top.get("uro_chk_date"):
                hdr_dates["核定日期"] = str(top["uro_chk_date"])
            if top.get("uro_chk_date2"):
                hdr_dates["權變核定日期"] = str(top["uro_chk_date2"])
            if hdr_dates:
                probe_dates[cid] = hdr_dates
        # a candidate accepted on name AND date ends the probe. A KNOWN id is
        # never a probe candidate (it is already in the cache), but its
        # probed header — read from the memo or live — still persists its
        # dates when it carries the node's date: the offline header step
        # decides on it (玉泉11's 09504263 header approves 2013-08-20 while
        # data2 copies the 2008 plan-case date; 東湖34's 11502008, 康寧626's
        # 09712204 — the sweeps skipped known ids and the header never
        # reached the cache).
        for cid, cname in sorted(probe_names.items()):
            date_known = any(_iso_date(v) == target
                             for v in probe_dates.get(cid, {}).values())
            if cid in known:
                if date_known:
                    hdr = dict(case_header_entry(headers, cid))
                    for lbl, v in probe_dates.get(cid, {}).items():
                        hdr.setdefault("uro_chk_date" if lbl == "核定日期" else "uro_chk_date2", v)
                    if hdr and hdr != case_header_entry(headers, cid):
                        disc.case_headers[cid] = hdr
                continue
            date_ok = any(_iso_date(v) == target
                          for v in probe_dates.get(cid, {}).values())
            name_ok = (node_name_loose(cname) == node_name_loose(node_name)
                       or _probe_name_ok(cname, node_name, node_landcore,
                                         node_parcels=node_parcels,
                                         alt_landcores=alt_landcores))
            if not date_ok and name_ok:
                # a 概要 case carries its approval (概要核准日期) in the
                # milestones, not the header — 陽明291's 10903311 (NAME 事業
                # 概要階段─業經本府核准, header dates empty). Fetch the
                # milestones for a name-matching candidate with no header date.
                fetched = _milestones(cid)
                if fetched:
                    disc.case_milestones.setdefault(cid, fetched)
                    date_ok = any(_iso_date(str(fetched.get(lbl, "") or "")) == target
                                  for lbl in _APPROVAL_FIELDS)
            if not (date_ok and name_ok):
                # a dated header read this run persists even when the name
                # does not loose-match: the header is evidence about the case
                # (康寧626's 09712204 carries its approval only in the header,
                # and its name adds 及變更權利變換計畫案 to the gazette's 案名) —
                # the offline header step decides on the next pass, and the
                # probe is not repeated. Not a binding: no id, name or
                # milestone is written here.
                if date_ok:
                    hdr = dict(case_header_entry(headers, cid))
                    for lbl, v in probe_dates.get(cid, {}).items():
                        hdr.setdefault("uro_chk_date" if lbl == "核定日期" else "uro_chk_date2", v)
                    if hdr and hdr != case_header_entry(headers, cid):
                        disc.case_headers[cid] = hdr
                continue
            # accept: join the cache in place. The area-split rule applies to
            # the probe too: keep walking this base's batch and bind every
            # same-name same-date sibling carrying a distinct area suffix
            # (玉成166's A區/B區 pair, one gazette row).
            disc.city_case_ids = list(getattr(disc, "city_case_ids", None) or []) + [cid]
            disc.candidate_names[cid] = cname
            fetched = _milestones(cid)
            if fetched:
                disc.case_milestones[cid] = fetched
            hdr = dict(case_header_entry(headers, cid))
            hdr.setdefault("NAME", "")
            for lbl, v in probe_dates.get(cid, {}).items():
                hdr.setdefault("uro_chk_date" if lbl == "核定日期" else "uro_chk_date2", v)
            disc.case_headers[cid] = hdr
            bound = [cid]
            if _node_area_suffix(cname):
                for cid2, cname2 in sorted(probe_names.items()):
                    if cid2 == cid or cid2 in known or cid2 in bound:
                        continue
                    if not any(_iso_date(v) == target
                               for v in probe_dates.get(cid2, {}).values()):
                        continue
                    if node_name_loose(cname2) != node_name_loose(node_name):
                        continue
                    if _node_area_suffix(cname2) == _node_area_suffix(cname):
                        continue
                    disc.city_case_ids.append(cid2)
                    disc.candidate_names[cid2] = cname2
                    fetched2 = _milestones(cid2)
                    if fetched2:
                        disc.case_milestones[cid2] = fetched2
                    hdr2 = dict(case_header_entry(headers, cid2))
                    hdr2.setdefault("NAME", "")
                    for lbl, v in probe_dates.get(cid2, {}).items():
                        hdr2.setdefault("uro_chk_date" if lbl == "核定日期" else "uro_chk_date2", v)
                    disc.case_headers[cid2] = hdr2
                    bound.append(cid2)
            return bound

    # ── step 4: the parcel search on every parcel of the node ───────────────
    if not live_probe:
        return []
    section = getattr(member, "section", "") or ""
    # bind-the-unplaced-by-searching-the-cell-section: the 地號 cell's section
    # is a further form to ask for — the gazette's 案名 and 地號 columns can
    # disagree, and the city indexes the 地號 column's form (河堤五小段 vs
    # 河堤段五小段). The step-4 search adapter takes the extra forms.
    extra_sections = []
    cell_section = getattr(member, "section_land", "") or ""
    if not cell_section:
        from urtpe.cleanse import cell_section as _parse_cell_section
        cell_section = _parse_cell_section(getattr(member, "land", "") or "")
    if cell_section and cell_section != section:
        extra_sections.append(cell_section)
    parcels = list(getattr(member, "parcels", None) or [])
    for parcel in parcels:
        try:
            entries = search(section, parcel, extra_sections=extra_sections) or []
        except TypeError:
            # an adapter that does not take the extra forms (a test double, or
            # the sweep driver's own signature) — the 案名's form alone
            try:
                entries = search(section, parcel) or []
            except Exception:
                entries = []
        except Exception:
            entries = []
        for e in entries:
            cid = str(e.get("case_id") or "")
            if not cid or cid in known or cid in probe_names:
                continue
            cname = str(e.get("case_name", "") or "")
            if not (node_name_loose(cname) == node_name_loose(node_name)
                    or _probe_name_ok(cname, node_name, node_landcore,
                                      node_parcels=node_parcels,
                                      alt_landcores=alt_landcores)):
                continue
            # acceptance needs the approval date: read the header first
            top = _header(cid)
            date_ok = any(_iso_date(str(top.get(f, "") or "")) == target
                          for f in ("uro_chk_date", "uro_chk_date2"))
            fetched = {}
            if not date_ok:
                # the milestones may carry the approval the header omits (a
                # 概要 case's 概要核准日期, or a data2 gap)
                fetched = _milestones(cid)
                date_ok = any(_iso_date(str(fetched.get(lbl, "") or "")) == target
                              for lbl in _APPROVAL_FIELDS)
            if not date_ok:
                continue
            disc.city_case_ids = list(getattr(disc, "city_case_ids", None) or []) + [cid]
            disc.candidate_names[cid] = cname or str(top.get("CASE_NAME", "") or "")
            if not fetched:
                fetched = _milestones(cid)
            if fetched:
                disc.case_milestones[cid] = fetched
            hdr = dict(case_header_entry(headers, cid))
            hdr.setdefault("NAME", str(top.get("NAME", "") or ""))
            if top.get("uro_chk_date"):
                hdr["uro_chk_date"] = str(top["uro_chk_date"])
            if top.get("uro_chk_date2"):
                hdr["uro_chk_date2"] = str(top["uro_chk_date2"])
            disc.case_headers[cid] = hdr
            return [cid]

    return []


# 2.6: the unplaced-node flag. A node every resolver step misses is named on
# its record — never silently unbound (the truncated-records rule).
_UNPLACED_FLAG = "節點未能對應平台案件(案名:{name}, 日期:{date})"
_ORPHAN_FLAGS = ("孤兒案件名稱無法解析地段地號(", "孤兒案件未達相似度門檻(")


def _flag_date(value: str) -> str:
    """The date a review flag quotes, in one shape.

    The node's own date reaches this flag in whatever form the pipeline
    currently holds: slash-western from the PDF (97/1/2), ISO from a
    --from-js rebuild. The flag text then changed between runs, so the
    duplicate collapse (which is by exact text) stopped working and a node
    carried the same finding twice, in two spellings — 15 nodes after the
    D7 re-emit. The flag quotes a normalised date so the text is a function
    of the node, not of the run.
    """
    text = (value or "").strip()
    m = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", text)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.fullmatch(r"(\d{2,3})/(\d{1,2})/(\d{1,2})", text)
    if m:
        from urtpe.cleanse import roc_to_iso
        iso, _ymd = roc_to_iso(text)
        if iso:
            return iso
    return text


def _is_parcel_less_name(case_name: str) -> bool:
    """A settlement-named unit (崇仁新村) carries no 地號 by design; its
    extraction returning "" is the parcel-less rule, not a parse failure
    (orphan-case-anchoring §2 scenario; C4 counts it separately)."""
    return bool(case_name) and "地號" not in case_name and "號等" not in case_name


def detect_fragment_families(
    projects: list[Project], discovered: dict
) -> dict[str, tuple[str, int]]:
    """Detect §6.8 fragment families after node anchoring.

    A family is a merge candidate iff EVERY discovered case it keeps surfaces
    in exactly ONE other family's platform search — either kept there (shared
    first-parcel shapes: count drift 懷生段249 中正區↔大安區) or guard-rejected
    there (anchor-parcel changed: 南港段一小段101地號等41筆 → 19-1). The search
    scope is the corpus-wide evidence the per-node case linkage draws from;
    families whose cases surface across multiple other families (R13 street-
    block noise) or nowhere stay unflagged, per spec.

    Returns {fragment_project_id: (target_project_id, case_count)}.
    """
    surfaced_by_case: dict[str, set[str]] = {}
    kept_by_pid: dict[str, set[str]] = {}

    def _kept_and_rejected(disc) -> tuple[set, set]:
        if isinstance(disc, dict):
            # Same shape the attach shim accepts: {"taipei": [...], ...}
            return set(disc.get("taipei") or []), set((disc.get("search_rejected") or {}).keys())
        return (
            set(getattr(disc, "city_case_ids", None) or []),
            set((getattr(disc, "search_rejected", None) or {}).keys()),
        )

    for project in projects:
        disc = discovered.get(project.project_id)
        if disc is None:
            continue
        kept, rejected = _kept_and_rejected(disc)
        kept_by_pid[project.project_id] = kept
        for cid in kept | rejected:
            surfaced_by_case.setdefault(cid, set()).add(project.project_id)

    candidates: dict[str, tuple[str, int]] = {}
    for project in projects:
        kept = kept_by_pid.get(project.project_id) or set()
        if not kept:
            continue
        assocs = [
            surfaced_by_case.get(cid, set()) - {project.project_id}
            for cid in kept
        ]
        if not all(len(a) == 1 for a in assocs):
            continue
        targets = {next(iter(a)) for a in assocs}
        if len(targets) != 1:
            continue
        candidates[project.project_id] = (targets.pop(), len(kept))
    return candidates


_FRAGMENT_FLAG_PREFIX = "片段家族合併候選"


def _flag_fragment_families(projects: list[Project], candidates: dict[str, tuple[str, int]],
                            complete: bool = True) -> None:
    """Put a 臨界對-style review flag on each fragment's anchor record.
    Review output only — no family membership or record structure changes.

    rebuild-renews-cached-values: a flag that a --from-js reload brought in and that the evidence of today does not
    give goes, and so does one with an old number of cases. The evidence is the search result of every project, so with
    ``complete`` false (a project has none, or one with an error) a flag about another family stays: a missing result proves nothing."""
    for project in projects:
        anchor_record = next(
            (m for m in project.members if m.recno == project.anchor_recno),
            project.members[0] if project.members else None,
        )
        if anchor_record is None:
            continue
        target_pid, n_cases = candidates.get(project.project_id, ("", 0))
        flag = (
            f"{_FRAGMENT_FLAG_PREFIX}: 全部 {n_cases} 筆案例錨定於 "
            f"{target_pid}（合併候選，需人工確認）"
        ) if target_pid else ""
        for member in project.members:
            old = [f for f in member.review_flags if f.startswith(_FRAGMENT_FLAG_PREFIX) and f != flag
                   and (complete or (target_pid and f"錨定於 {target_pid}（" in f))]
            if old:
                member.review_flags = [f for f in member.review_flags if f not in old]
        if flag and flag not in anchor_record.review_flags:
            anchor_record.review_flags = list(anchor_record.review_flags) + [flag]


def emission_case_names(disc) -> dict[str, str]:
    """The case names the emission works with: the parcel search's, with the gaps filled
    from the city's own case header (name-nameless-orphans; optimization board, M3).

    A case that came in by a national page or a same-day id was returned by no parcel
    search, so ``candidate_names`` and ``search_rejected`` know no name for it, and only the
    refresh's header read (``case_case_names``) does. Measured 2026-12-23: 7 cases. The
    header fills a gap and never replaces a name (design D1): a case the search named or
    refused keeps that name, a blank text is no name, and a case that no store names gets
    no entry. Returns a new dict; the stores mean different things to the refresh's gates.
    """
    names = {cid: name for cid, name in (getattr(disc, "candidate_names", None) or {}).items()
             if str(name or "").strip()}
    refused = getattr(disc, "search_rejected", None) or {}
    header = getattr(disc, "case_case_names", None) or {}
    for cid in getattr(disc, "city_case_ids", None) or []:
        if cid in names or str(refused.get(cid) or "").strip():
            continue
        name = str(header.get(cid) or "").strip()
        if name:
            names[cid] = name
    return names


def attach_links_to_projects(projects: list[Project], discovered: dict,
                             probe_headers: dict | None = None,
                             permit_index_getter=None, licence_index=None) -> None:
    """Attach discovered links; probe_headers is the resolver's offline memo
    ({case_id: header row}) from earlier probing runs — production emits it
    from the sweep driver, tests pass doubles. ``permit_index_getter`` is a
    zero-arg callable returning the building authority's permit index (or
    None); called once, after the links of all projects are attached. ``licence_index``
    is the one of `urtpe/building_licences.py`, or None when its files cannot be read."""
    disc_by_pid = {}
    for k, v in discovered.items():
        if hasattr(v, 'project_id'):
            disc_by_pid[k] = v
        elif isinstance(v, dict):
            obj = type('DiscoveryDict', (object,), {})()
            obj.project_id = k
            obj.twur_url = v.get("twur", "")
            # label-by-own-name round trip: the payload's twur_name survives a
            # --from-js reload like every other links field.
            obj.twur_name = v.get("twur_name", "")
            obj.city_case_ids = v.get("taipei", [])
            obj.national_milestones = v.get("milestones_national", {})
            obj.taipei_milestones = v.get("milestones_taipei", {})
            obj.case_milestones = v.get("case_milestones", {})
            obj.milestones_source = v.get("milestones_source", {})
            obj.recorded_credit = obj.milestones_source
            obj.implementation = v.get("implementation", {})
            obj.rewards = v.get("rewards", {})
            obj.search_rejected = v.get("search_rejected", {})
            obj.candidate_names = v.get("candidate_names", {})
            obj.case_schedules = v.get("case_schedules", {})
            # Pass through only when the payload carries it: a legacy payload
            # without the key must emit without the key (the viewer cannot
            # distinguish "no ids" from "never recorded"), and the orphan gate
            # reads it via getattr(..., None).
            if "view_verified_case_ids" in v:
                obj.view_verified_case_ids = v["view_verified_case_ids"]
            # supersede-headerless-cases D6: this object is built field by
            # field, so a field missing here is dropped on the next --from-js
            # run without any error (test_supersede pins the round trip).
            obj.superseded_by = v.get("superseded_by", {})
            # §8 (reject-foreign-view-cases): the same round-trip contract for
            # the ownership-gate fields.
            obj.case_headers = v.get("case_headers", {})
            obj.case_case_names = v.get("case_case_names", {})
            obj.view_rejected = v.get("view_rejected", {})
            obj.adopted_from_view = v.get("adopted_from_view", {})
            obj.foreign_cases = v.get("foreign_cases", {})
            disc_by_pid[k] = obj

    for project in projects:
        disc = disc_by_pid.get(project.project_id)
        if not disc:
            project.links = {
                "twur": "",
                "taipei": [],
                "milestones_national": {},
                "milestones_taipei": {},
            }
            continue

        # name-nameless-orphans D2/D3: every reader below (the node step, the plan-case pick,
        # the stage check, the orphan branch, the emitted labels) sees ONE name per case. On a
        # copy: the caller's result, and the cache it came from, keep "what a search returned".
        disc = copy.copy(disc)
        disc.candidate_names = emission_case_names(disc)

        # keep-latest-case-date D3: the merged dates are computed HERE, from the per-case
        # dates emitted beside them. The stored merge follows whatever rule was in force
        # when the cache was last refreshed, and rewriting the caches would falsify their
        # file time, which means "when the city was last read". Every reader below (the
        # card, a node without dates of its own, the orphan nodes) uses this one pair.
        merged_dates, merged_source = merged_case_dates(
            disc.city_case_ids, getattr(disc, "case_milestones", None) or {},
            credit=getattr(disc, "recorded_credit", None))
        # D5: a label no case holds keeps its value. In the payload form the construction
        # dates (開工, 使照, 成果報備) are such labels, and so is every date of a legacy
        # project without per-case dates.
        stored_source = getattr(disc, "milestones_source", None) or {}
        for label, date in (disc.taipei_milestones or {}).items():
            if label not in merged_dates:
                merged_dates[label] = date
                if label in stored_source:
                    merged_source[label] = stored_source[label]

        project.links = {
            "twur": disc.twur_url,
            "taipei": sorted(disc.city_case_ids),
            "milestones_national": disc.national_milestones.copy(),
            "milestones_taipei": dict(merged_dates),
        }
        if merged_source:
            project.links["milestones_source"] = dict(merged_source)
        if getattr(disc, "case_milestones", None):
            project.links["case_milestones"] = {
                k: dict(v) for k, v in disc.case_milestones.items()
            }
        if getattr(disc, "search_rejected", None):
            project.links["search_rejected"] = dict(disc.search_rejected)
        if getattr(disc, "candidate_names", None):
            project.links["candidate_names"] = dict(disc.candidate_names)
        if getattr(disc, "case_schedules", None):
            project.links["case_schedules"] = dict(disc.case_schedules)
        # supersede-headerless-cases D6: {old: new} for a case the city re-filed
        # under a new id; the viewer names the successor in 相關連結.
        if getattr(disc, "superseded_by", None):
            project.links["superseded_by"] = dict(disc.superseded_by)
        # label-by-own-name (C10): the national page's own 案名 rides the
        # payload beside twur_url; the viewer labels 國 with it. A legacy
        # result without the field (or an empty parse) emits without the key.
        _tn = getattr(disc, "twur_name", "") or ""
        if _tn:
            project.links["twur_name"] = _tn
        # fix-row-order-tiebreak-and-view-badges D4: the cases the project's
        # own national view page names in 相關連結 — the portal's assertion —
        # reach the payload so the viewer can badge those nodes 國. A legacy
        # result without the field emits without the key; an empty list is a
        # discovery fact (page had no ids) and is emitted as it is.
        if hasattr(disc, "view_verified_case_ids") and                 disc.view_verified_case_ids is not None:
            project.links["view_verified_case_ids"] = list(
                disc.view_verified_case_ids)
        # §8 (reject-foreign-view-cases): the ownership-gate records ride the
        # payload beside case_schedules, so a rejection is auditable offline.
        # Legacy results without the fields emit without the keys.
        for _f in ("view_rejected", "adopted_from_view", "foreign_cases"):
            _v = getattr(disc, _f, None)
            if _v:
                project.links[_f] = dict(_v)

        # Implementation (third.ashx) / rewards (fourth.ashx): project-level
        # attachment with case provenance (design D2/D5). Date fields surface as
        # milestones; the rest goes into the emitted objects.
        impl_all = getattr(disc, "implementation", None) or {}
        # D13 and approved-case-supplies-card: the cases that must not supply
        # this card are out of both selection layers — the key-count pick and
        # the plan-case date collection. Each card has its own set.
        schedules = getattr(disc, "case_schedules", None) or {}
        impl_excluded = cases_not_for_card(impl_all, schedules)
        impl_cid, impl_payload, impl_flags = select_best_payload(impl_all, excluded=impl_excluded)
        # dates-follow-plan-case (C8a): the date fields follow the 擬訂 plan
        # case (per area), the statistics keep the D5 one-payload rule.
        impl_dates, impl_date_source, _stats_cid, impl_date_flags =             pick_implementation_payload(impl_all, getattr(disc, "candidate_names", None) or {}, excluded=impl_excluded)

        # split-unit-figures: a unit whose areas are cases of their own takes its statistics from the record of the
        # whole unit. The dates below and their fallback stay with the best-populated payload (D3). Both fields are
        # assigned on every run, so a value that a reload brought in cannot stay.
        case_names = {**(getattr(disc, "case_case_names", None) or {}), **(getattr(disc, "candidate_names", None) or {})}
        unit = unit_figures(impl_all, case_names, getattr(disc, "case_milestones", None), excluded=impl_excluded)
        project.implementation_by_area = [{**a, **impl_all[a["case_id"]]} for a in unit.get("areas", [])]
        project.base_area = unit.get("base_area") or {}

        # rebuild-renews-cached-values: the two cards too. Without a record in the cache an ingest writes no card.
        # A result with an error is no answer (a missing cache folder starts a live search, and the city can be down),
        # so it takes nothing away.
        answered = not getattr(disc, "error", "")
        if answered:
            project.implementation = {}
            project.rewards = {}
        if impl_payload:
            card_cid, card_flags, date_flags = impl_cid, list(impl_flags), list(impl_date_flags)
            if unit.get("whole") and unit["whole"] != impl_cid:
                card_cid = unit["whole"]
                card_flags = _payload_conflicts(impl_all, card_cid)
                date_flags = date_flags[len(impl_flags):]   # the list starts with the flags of the other case
            impl_out = dict(impl_all[card_cid])
            impl_out["case_id"] = card_cid
            merged_flags = card_flags + date_flags
            if merged_flags:
                impl_out["review_flags"] = merged_flags
            project.implementation = impl_out
            for label, date in implementation_milestones(impl_payload).items():
                project.links["milestones_taipei"][label] = date
                project.links.setdefault("milestones_source", {})[label] = impl_cid
            # the plan case's dates overwrite the D5 payload's dates, with the
            # plan case as their provenance
            for label, date in impl_dates.items():
                project.links["milestones_taipei"][label] = date
                project.links.setdefault("milestones_source", {})[label] = impl_date_source[label]
        rew_all = getattr(disc, "rewards", None) or {}
        rew_cid, rew_payload, rew_flags = select_best_payload(
            rew_all, excluded=cases_not_for_card(rew_all, schedules))
        if rew_payload:
            rew_out = dict(rew_payload)
            rew_out["case_id"] = rew_cid
            if rew_flags:
                rew_out["review_flags"] = rew_flags
            project.rewards = rew_out

        for member in project.members:
            node_links = {"taipei": [], "milestones_national": {}, "milestones_taipei": {}}
            track = member.track

            # Spec (official-link-discovery): per-stage city links land on the
            # node whose 核定日期 matches the case's approval date. When dates
            # cannot disambiguate, resolve-recno-case (S10, C6) binds the node
            # by the 4-step resolver — 案名 tiers, same-day probe, header
            # dates, all-parcel search — never by list position (the
            # positional fallback bound 71 nodes on 51 projects to a case the
            # node's own date refutes; the user rule 2026-11-04: every recno
            # has a corresponding city case).
            # member.date is the raw gazette date — ROC (97/1/2) in the PDF
            # pipeline, ISO in --from-js regens; the matcher handles both.
            matched = _match_case_by_date(member.date, disc)
            if matched:
                node_links["taipei"].append(matched)
            else:
                resolved = resolve_node_cases(member, disc,
                                              probe_headers=probe_headers)
                node_links["taipei"].extend(resolved)
                if not resolved:
                    flag = _UNPLACED_FLAG.format(
                        name=(getattr(member, "name", "") or "")[:40],
                        date=_flag_date(getattr(member, "date", "") or ""))
                    if flag not in member.review_flags:
                        member.review_flags = list(member.review_flags) + [flag]
            # D9c-2a: a node that NOW binds a case must not keep the flag
            # that says it binds none. The flag is a property of the node's
            # binding, not of the run: the second id source and the alias
            # merge give a node the case the parcel search could not reach
            # (南港566's nodes 744 and 1063), and the flag carried forward by
            # the --from-js loader then read as a live finding.
            if node_links["taipei"]:
                stale = [f for f in member.review_flags
                         if f.startswith(_UNPLACED_FLAG.split("{")[0])]
                if stale:
                    member.review_flags = [f for f in member.review_flags
                                           if f not in stale]

            # §12 #2 chimera emit fix: the node carries ITS OWN approval's
            # per-case timeline, not the project-level merged
            # dict (319 families have multiple distinct 核定日期 — the merged
            # value is the newest one, the same on every node). The
            # merged dict remains the fallback and stays at project level
            # unchanged (the 階段辦理過程 card + milestones_source provenance).
            anchored_cid = node_links["taipei"][0] if node_links["taipei"] else ""
            own_ms = (getattr(disc, "case_milestones", None) or {}).get(anchored_cid)
            if own_ms:
                node_links["milestones_taipei"] = dict(own_ms)
            else:
                node_links["milestones_taipei"] = dict(merged_dates)

            # §9.4 gazette printing anomaly: the PDF's printed 階段 may
            # disagree with the platform's recorded case state for the
            # anchored case (吉林段四小段603 node 920: gazette 擬訂 vs platform
            # 變更[已核准]). Keep the printed stage (faithful to the PDF) and
            # route the disagreement to human review via a flag.
            if anchored_cid and member.stage:
                case_name = (getattr(disc, "candidate_names", None) or {}).get(anchored_cid, "")
                if case_name:
                    m_case = re.match(r"(擬訂|變更(?:\(第[一二三四五六七八九十]+\))?)", case_name)
                    if m_case and m_case.group(1) != member.stage:
                        # Idempotent: a disagreement is a property of the record/case
                        # pair, not an event that recurs. Appending unconditionally,
                        # combined with --from-js reading clean.tsv back as its input,
                        # made every run add a copy — measured at 1162 occurrences of
                        # one flag across 282 nodes.
                        flag = (f"階段與平台案件狀態不一致"
                                f"(公報{member.stage}/平台{m_case.group(1)})")
                        if flag not in member.review_flags:
                            member.review_flags = list(member.review_flags) + [flag]

            member.links = node_links

            # Per-record implementation snapshot (additive, optional): the case
            # this record anchors to may carry its own third.ashx payload, so
            # per-record callouts can show plan-revision drift. Records whose
            # case has an empty/absent payload carry nothing.
            # joined-node-section-callouts (2026-11-13): a joined node (2+
            # anchored cases) emits `implementation_by_case` — the per-case
            # snapshots keyed by case id — so the callout can show one box per
            # section. The first snapshot stays in `implementation` (the D5
            # pick; existing consumers unchanged). The old loop took the FIRST
            # case's payload and discarded the rest.
            # rebuild-renews-cached-values: both fields are assigned on every
            # run whose result has no error. `if not member.implementation` kept the figures that a
            # --from-js reload brought in, so 62 approvals showed old ones until
            # the PDF ingest of 2026-12-27.
            by_case = {}
            for cid in node_links["taipei"]:
                payload = (getattr(disc, "implementation", None) or {}).get(cid)
                if payload:
                    by_case[cid] = {**payload, "case_id": cid}
            if answered or not member.implementation:
                member.implementation = next(iter(by_case.values()), {})
            if answered or len(by_case) >= 2:
                member.implementation_by_case = by_case if len(by_case) >= 2 else {}

            # one-form-for-every-row (O19): `project.rewards` is one set over all cases, and in 11 projects it came
            # from a case that nobody had approved. The page shows the current approval only, so that node carries the
            # rewards of its own cases. Assigned on every answered run, on the other approvals as empty: an approval
            # that is not the current one any more must not keep them. The newest case of an area can stand on an older
            # row (逸仙151 and three more units), and the page shows the same columns in all cards.
            paid = getattr(disc, "rewards", None) or {}
            if answered or not member.rewards_by_case:
                shown = dict.fromkeys([*node_links["taipei"], *(a["case_id"] for a in project.implementation_by_area or ())])
                member.rewards_by_case = {cid: {**paid[cid], "case_id": cid} for cid in shown if paid.get(cid)} \
                    if member.recno == project.anchor_recno else {}

        anchored_case_ids = set()
        for member in project.members:
            for cid in (member.links or {}).get("taipei", []):
                anchored_case_ids.add(cid)

        orphan_case_ids = set(disc.city_case_ids) - anchored_case_ids
        orphan_flags: set[str] = set()
        if orphan_case_ids and project.members:
            anchor_record = next(
                (m for m in project.members if m.recno == project.anchor_recno),
                project.members[0],
            )
            anchor_landcore_str = build_land_core_key(anchor_record)
            # The anchor's own core, not the cache's: a stale core there would hide a
            # case that the old rule drew (test_case_date_merge caught it).
            unit = Unit(anchor_landcore_str,
                        tuple(getattr(disc, "own_parcels", None) or ()),
                        tuple(getattr(disc, "own_counts", None) or ()))
            attributed_case_ids = set(merged_source.values())
            anchored_date_pool = set()
            for aid in anchored_case_ids:
                anchored_date_pool |= set((disc.case_milestones.get(aid) or {}).items())
            orphan_nodes = []
            view_verified = set(getattr(disc, "view_verified_case_ids", None) or [])
            superseded = set(getattr(disc, "superseded_by", None) or {})
            for cid in orphan_case_ids:
                # hide-superseded-orphans (S6, B2): a re-filed case's undated
                # node showed a process the city has replaced — withhold the
                # node; the case stays in city_case_ids (append-only) and the
                # successor carries the live history
                if cid in superseded:
                    continue
                similar = False
                twin_shared_dates = None
                own_milestones = disc.case_milestones.get(cid) or {}
                case_name = (getattr(disc, "search_rejected", None) or {}).get(cid, "")
                if not str(case_name or "").strip():
                    case_name = disc.candidate_names.get(cid, "")
                if cid in view_verified:
                    # Portal-verified: the case is listed on this project's own
                    # national view page 相關連結 — no similarity gate needed
                    # (parcel-less case names would score 0.0).
                    similar = True
                elif case_name:
                    # S5-2 (orphan-branch-gate-rule): the rule that lets a case in also
                    # draws it. The land core alone refused 15 own cases whose name starts
                    # at another parcel of the unit (華中247's 09305080, 0.45).
                    if membership_verdict(case_name, unit, "gate").accept:
                        similar = True
                elif cid in attributed_case_ids:
                    similar = True
                else:
                    own_dates = set(own_milestones.items())
                    shared = own_dates & anchored_date_pool
                    if len(shared) >= TWIN_BRIDGE_MIN_SHARED_DATES:
                        similar = True
                        # in the case's own order: a set has none, and every rebuild
                        # would write these dates in another one (玉成166's 11412011)
                        twin_shared_dates = {label: date for label, date in own_milestones.items()
                                             if (label, date) in shared}
                if not similar:
                    # parse-listed-parcel-names: a named orphan that fails the
                    # gate is named on the anchor record, never dropped
                    # silently (AGENTS.md; C4 measured 8 silent drops). Two
                    # reasons get distinct flags: the name still yields no
                    # land core (unparseable), or it parses but scores below
                    # LINK_THRESHOLD and names no own parcel with a declared
                    # count (臨沂412's 413地號等3筆). Parcel-less names (崇仁新村) are the
                    # designed exclusion and are not reported.
                    if case_name and not _is_parcel_less_name(case_name):
                        lc = extract_landcore_from_case_name(case_name)
                        if lc == "":
                            flag = (f"孤兒案件名稱無法解析地段地號(案{cid}:"
                                    f"{case_name[:40]})")
                        else:
                            sim = compute_landcore_similarity(anchor_landcore_str, lc)
                            flag = (f"孤兒案件未達相似度門檻(案{cid}:"
                                    f"{sim:.2f}<{_link_threshold():.2f}:"
                                    f"{case_name[:40]})")
                        orphan_flags.add(flag)
                        if flag not in anchor_record.review_flags:
                            anchor_record.review_flags = list(anchor_record.review_flags) + [flag]
                    continue
                if twin_shared_dates is not None:
                    orphan_milestones_taipei = dict(twin_shared_dates)
                else:
                    orphan_milestones_taipei = {}
                    for label, src_cid in merged_source.items():
                        if src_cid == cid and label in merged_dates:
                            orphan_milestones_taipei[label] = merged_dates[label]
                orphan_milestones_national = dict(disc.case_milestones.get(cid) or {})
                orphan_nodes.append({
                    "case_id": cid,
                    "case_name": case_name,
                    "orphan": True,
                    "provenance": "orphan-case-anchoring",
                    "stage": derive_stage_from_case_name(case_name),
                    "track": derive_track_from_case_name(case_name),
                    "node_date": _ghost_node_date(own_milestones, derive_track_from_case_name(case_name)),
                    "schedule": (getattr(disc, "case_schedules", None) or {}).get(cid, ""),
                    "milestones_taipei": orphan_milestones_taipei,
                    # D1 (inspection-batchD): this dict is the Taipei ashx's
                    # per-case milestones — the old key `milestones_national`
                    # falsely claimed the national data space (name wrong,
                    # data right). `--from-js` aliases the old key on load.
                    "milestones_taipei_case": orphan_milestones_national,
                })
            if orphan_nodes:
                # sorted at publication, not at build: the build order follows the
                # concurrent Taipei fetches, and two runs must emit the same file
                project.links["orphan_nodes"] = _sorted_orphan_nodes(orphan_nodes)
        # remove-foreign-cases D8: an orphan flag is a property of this emission, but --from-js
        # carries it inside the payload; one that was not derived again no longer holds (its
        # case left the project, or found its node).
        for member in project.members:
            if any(f.startswith(_ORPHAN_FLAGS) and f not in orphan_flags for f in member.review_flags):
                member.review_flags = [f for f in member.review_flags
                                       if not f.startswith(_ORPHAN_FLAGS) or f in orphan_flags]

    # permit-of-another-project D7: the choice compares projects, so it waits for all links.
    permit_index = permit_index_getter() if permit_index_getter else None
    if permit_index:
        _attach_permit_witnesses(projects, disc_by_pid, permit_index)
    _attach_licences(projects, permit_index, licence_index)
    if permit_index:
        _attach_own_permits(projects, disc_by_pid, permit_index, licence_index)
        _attach_buildings(projects, disc_by_pid, permit_index, licence_index)

    # §6.8: after node anchoring, surface fragment families as merge
    # candidates (review flags on anchor records; no family mutation).
    _flag_fragment_families(projects, detect_fragment_families(projects, discovered),
                            complete=all(d is not None and not getattr(d, "error", "")
                                         for d in (discovered.get(p.project_id) for p in projects)))


_PERMIT_FLAG = "使照兩源不一致"


def _permit_parcel_keys(project: Project, known: set[tuple[str, str]]) -> list[tuple[str, str, str]]:
    """The project's parcels, of all its approvals, as the permit index (or the index of the building licences) names them.

    ``known`` holds each (district, section) of the files. The files write 青年段一小段 where the gazette prints
    崇仁新村青年段一小段, so a section that they do not know counts without its leading place name. A section that they
    know is never shortened: two places could end with the same name (permit-section-names D2)."""
    keys: dict[tuple[str, str, str], None] = {}
    for member in project.members:
        section = getattr(member, "section", "") or ""
        district = getattr(member, "district_land", "") or getattr(member, "district", "") or ""
        if district and section.startswith(district):
            district = ""
        section = section_name(section)
        if (district, section) not in known:
            section = _section_variants(section, getattr(member, "name", "") or "")[-1]
        for parcel in getattr(member, "parcels", None) or []:
            keys[(district, section, str(parcel))] = None
    return list(keys)


def _first_approval(project: Project) -> str:
    return min((m.iso_date for m in project.members if m.iso_date), default="")


def _attach_permit_witnesses(projects: list[Project], disc_by_pid: dict, permit_index: dict) -> None:
    """building-permit-adapter (S15, C5): the building authority's 使用執照摘要 witnesses the 使照 date
    the two portals copy. The index is the caller's (downloaded once per run under the archive root);
    a project without a permit entry or without both portal dates stays unflagged — the witness never
    repairs (design D4). Runs after the links of all projects exist."""
    known = {(district, section) for district, section, _ in permit_index}
    parcels = {p.project_id: _permit_parcel_keys(p, known) for p in projects}
    # permit-of-another-project D4: what a project holds comes from the gazette alone. With the
    # city's dates in it, a new date of one project would change the permit of another one. A project
    # that discovery did not reach holds its parcels too.
    most_held: dict[str, int] = {}
    for project in projects:
        for no, n in held_parcels(permit_index, parcels[project.project_id],
                                  first_approval=_first_approval(project)).items():
            most_held[no] = max(most_held.get(no, 0), n)

    for project in projects:
        if not parcels[project.project_id] or not disc_by_pid.get(project.project_id):
            continue
        try:
            permits = match_project_permits(
                permit_index, parcels[project.project_id],
                first_approval=_first_approval(project),
                building_since=_city_building_since(project.links),
                most_held=most_held, built_by=_city_built_by(project.links))
        except Exception:
            permits = []
        if permits:
            # D10: the witness is the permit whose 開工日期 equals the
            # city's. A parcel that was redeveloped carries one permit
            # per building phase, and the old "first of the tie" rule
            # named the OLDEST one — 43 projects showed a 執照 date
            # that was not their own 使照, silently.
            #
            # The city's 開工 date is read from the SOURCE MAP, not
            # from the merged dict: the merged dict can be stale, and
            # the source map names the case that holds the value (the
            # same rule D4a established for the construction chain).
            city_start = _city_construction_start(project.links)
            best, ambiguous = select_permit_witness(permits, city_start)
            if best is not None:
                project.links["permit"] = {
                    "permit_no": best.permit_no,
                    "date": best.date,
                    "permits": [p.permit_no for p in permits],
                }
            elif ambiguous:
                # no single permit: show the candidates rather than an
                # arbitrary one. `ambiguous` and this intermediate shape are
                # rewritten below by `_attach_own_permits`; only its record
                # list reaches the emission.
                project.links["permit"] = {
                    "ambiguous": True,
                    "permits": [p.permit_no for p in permits],
                }
        # several-use-permits D5: the flag derives in `_attach_own_permits`,
        # from the own permits of the project (a superset of these).


def _flag_permit(project: Project, permits: list) -> None:
    """使照兩源不一致 of one project, for the permits that witness it."""
    mt = project.links.get("milestones_taipei") or {}
    mn = project.links.get("milestones_national") or {}
    flags = permit_review_flags(
        mt.get("使照核發日期", ""), mn.get("使用核發日期", ""), permits)
    # derived again at each emission: --from-js carries the old text, which can name
    # a permit that is no candidate any more (permit-after-approval)
    for member in project.members:
        if any(f.startswith(_PERMIT_FLAG) and f not in flags for f in member.review_flags):
            member.review_flags = [f for f in member.review_flags
                                   if not f.startswith(_PERMIT_FLAG) or f in flags]
    if flags:
        anchor = next(
            (m for m in project.members
             if m.recno == project.anchor_recno), project.members[0])
        for flag in flags:
            if flag not in anchor.review_flags:
                anchor.review_flags = list(anchor.review_flags) + [flag]


def _attach_licences(projects: list[Project], permit_index: dict | None, licence_index) -> None:
    """building-licence-numbers: `links.licences`, the licence of each building. It runs after the permits are chosen, because a
    use permit names its licence.

    The step above builds `project.links` anew on each run. So without one of the files a value that a reload brought in
    (`project.licences`) is written again: no answer takes nothing away. The use permits count too, because without them a
    replaced licence and one that was built look the same."""
    if not permit_index or licence_index is None:
        for project in projects:
            if getattr(project, "licences", None):
                project.links["licences"] = project.licences
        return
    permits = {r.permit_no: r for r in records_of(permit_index)}
    used = {r.orig_permit for r in permits.values() if r.orig_permit}
    known = {key[:2] for key in licence_index.by_parcel}
    for project in projects:
        own = (project.links.get("permit") or {}).get("permits") or []
        found = project_licences(licence_index, _permit_parcel_keys(project, known), first_approval=_first_approval(project),
                                 named=[permits[no].orig_permit for no in own if no in permits], used=used)
        if found:
            project.links["licences"] = found


def _attach_own_permits(projects: list[Project], disc_by_pid: dict, permit_index: dict, licence_index) -> None:
    """several-use-permits (board step 8z, part 2): each own use permit of the project shows, as a
    record ``{no, date, by}`` in ``links.permit.permits``, in the order of their days.

    The own permits are the ones the project's licences name (use-permit-through-the-licence D1: the
    record names its licence — no inference; after 權利變換 the plots of a unit get one new number, the
    permit states it and the gazette and the licence the old ones, 吉林705: parcel 923), beside the
    candidates the parcel match attached above (design D1). A permit that the guard of the neighbour
    removed from the parcel match stays out: the licence of the neighbour is not in the project's
    ``links.licences`` (福和165 and 福和10-1, measured 2027-01-01).

    ``by`` says what supports the record. ``licence``: its building licence is the project's by the licence's own
    parcels. ``parcels``: only the parcel match of use permits does. "A licence of the list names it" would not do,
    because `_attach_licences` puts the licence of each parcel-matched permit into the list (circular: 356 of 356
    records, 2027-01-01). The dashboard's agreed-portals guard holds the ``parcels`` records (design D7). Without the
    licence files nothing is independent for a parcel candidate. One of them is the **lead** (:func:`select_permit_lead`,
    design D4) and rides ``permit_no``/``date``; with no lead the records alone show, and the key
    ``ambiguous`` is gone (design D6): every record shows with its day, so 無法確定 states nothing the
    list does not show better. The disagreement flag is derived here, from every own permit (design
    D5) — never from the lead alone — and for a project with no own permit it still says 無執照佐證.

    Runs after `_attach_licences`, which reads the plain-number candidates of the intermediate shape
    above and does not run again: the licences never depend on a permit found here."""
    by_no = {r.permit_no: r for r in records_of(permit_index)}
    named: dict[str, list] = {}
    for r in records_of(permit_index):
        if r.is_jianzi:
            named.setdefault(r.orig_permit, []).append(r)
    used = {r.orig_permit for r in by_no.values() if r.orig_permit}
    known = {key[:2] for key in licence_index.by_parcel} if licence_index is not None else set()
    for project in projects:
        if not disc_by_pid.get(project.project_id):
            continue
        linked = project.links.get("permit") or {}
        own: dict = {}
        for no in linked.get("permits") or []:
            if no in by_no:
                own.setdefault(no, by_no[no])
        licence_nos = {lic["no"] for lic in project.links.get("licences") or []}
        for licence_no in licence_nos:
            for r in named.get(licence_no, ()):
                own.setdefault(r.permit_no, r)
        records = sorted(own.values(), key=lambda r: (r.date, r.permit_no))
        if records:
            witness = by_no.get(linked.get("permit_no") or "")
            lead = select_permit_lead(records, _city_permit_date(project.links),
                                      _city_construction_start(project.links),
                                      witness if witness in records else None)
            if licence_index is not None:
                independent = {e["no"] for e in project_licences(
                    licence_index, _permit_parcel_keys(project, known),
                    first_approval=_first_approval(project), used=used)}
            else:
                candidates = set(linked.get("permits") or [])
                independent = {r.orig_permit for r in records if r.permit_no not in candidates}
            entry: dict = {"permits": [
                {"no": r.permit_no, "date": r.date,
                 "by": "licence" if r.orig_permit in independent else "parcels",
                 # the building that the permit closes: a licence that no record names is an open building
                 "licence": r.orig_permit}
                for r in records]}
            if lead is not None:
                entry["permit_no"], entry["date"] = lead.permit_no, lead.date
            project.links["permit"] = entry
        _flag_permit(project, records)


def _city_construction_dates(links: dict) -> list[str]:
    """The city's 建照核發日期 and 開工日期, ISO; a value that is no date is left out."""
    merged = (links or {}).get("milestones_taipei") or {}
    dates = (portal_date_iso(merged.get(k, "")) for k in ("建照核發日期", "開工日期"))
    return [d for d in dates if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)]


def _city_building_since(links: dict) -> str:
    """The earlier of the city's 建照核發日期 and 開工日期, ISO, or "".

    The earlier one, because the city overwrites 建照核發日期 when a licence is changed: 木柵623
    states 2024 for a building that started in 2022."""
    return min(_city_construction_dates(links), default="")


def _city_built_by(links: dict) -> str:
    """The later of the two, or "": the limit for a licence that is too late (permit-of-another-project D2)."""
    return max(_city_construction_dates(links), default="")


def _attach_buildings(projects: list[Project], disc_by_pid: dict, permit_index: dict, licence_index) -> None:
    """building-dates-on-the-graph (board step 40): `links.buildings`, one record per building.

    A building is one licence. The record holds the licence (number, day), its zone, the case ids that
    state its site figure (`cases`, board step 42 part 2 — the evidence list, every round included; it
    does not take the zone's one-area gate), its start of construction and the use permit that closed it.
    The zone pairs by the site area of the licence
    (其他基地面積 + 騎樓基地面積 of the files) against the `Base_Area` of the project's city cases, to
    0.03 m², by AREA: every case that states the licence's figure must name one area (`area_of_case` of
    the case name), and that area is the zone — several rounds of one area state the same figure
    legitimately (木柵623: 09907222 of 2019 and 11509004 of 2026 both state 2,425 for B基地). A figure that
    cases of two different areas state pairs with neither, and a figure that no case states pairs with
    nothing (玉成166 110建字第0360號 13,079 m²) — evidence, not inference. The start is the
    earliest 開工日期 of the licence's use permits, else the earliest one of the paired cases. Several use permits of
    one licence are one building (南港566): the later day and the earlier start. The zone name is
    `area_of_case` of the paired case's name. The list is derived and assigned on every run that reads the
    permit files; the milestones, the licences and the permit records do not change because of it, so the
    dashboard and the disagreement flags keep reading what they read. Runs after `_attach_own_permits`."""
    by_licence: dict[str, list] = {}
    for r in records_of(permit_index):
        if r.is_jianzi and r.orig_permit:
            by_licence.setdefault(r.orig_permit, []).append(r)
    for project in projects:
        disc = disc_by_pid.get(project.project_id)
        licences = project.links.get("licences") or []
        if not disc or not licences:
            continue
        figures: dict[float, list[str]] = {}
        for cid, im in (disc.implementation or {}).items():
            try:
                figures.setdefault(round(float(im.get("Base_Area")), 2), []).append(cid)
            except (TypeError, ValueError):
                continue
        names = disc.candidate_names or {}
        case_start = {}
        for cid, ms in (getattr(disc, "case_milestones", None) or {}).items():
            d = portal_date_iso(ms.get("開工日期", ""))
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
                case_start[cid] = d
        buildings = []
        for lic in licences:
            site = getattr(licence_index.by_number.get(lic["no"]), "site", None) if licence_index is not None else None
            paired = figures.get(site, []) if site is not None else []
            # The pairing is by AREA, not by case: several approval rounds of one area state the same
            # figure legitimately (木柵623: 09907222 of 2019 and 11509004 of 2026 both state 2,425 for
            # B基地). The licence takes the area when every case that states its figure names that one
            # area; a figure that cases of two different areas state pairs with neither.
            zone = ""
            if paired:
                areas = {area_of_case(names.get(cid, "")) for cid in paired} - {""}
                if len(areas) == 1:
                    zone = next(iter(areas))
            ps = sorted(by_licence.get(lic["no"], ()), key=lambda r: (r.date, r.permit_no))
            start = min((r.construction_start for r in ps if r.construction_start), default="")
            if not start and zone:
                starts = [case_start[c] for c in paired if c in case_start]
                start = min(starts) if starts else ""
            buildings.append({"no": lic["no"], "date": lic["date"], "start": start,
                              **({"zone": zone} if zone else {}),
                              **({"cases": sorted(paired)} if paired else {}),
                              **({"permit_no": ps[-1].permit_no, "permit_date": ps[-1].date} if ps else {})})
        project.links["buildings"] = buildings



def _city_construction_start(links: dict) -> str:
    """The city's 開工日期, read from the milestone SOURCE MAP (D10)."""
    return _city_source_date(links, "開工日期")


def _city_permit_date(links: dict) -> str:
    """The city's 使照核發日期, read the same way as the 開工 date (several-use-permits D4: both
    lead rules read the source map, never the merged dict)."""
    return _city_source_date(links, "使照核發日期")


def _city_source_date(links: dict, label: str) -> str:
    """A city milestone date, read from the milestone SOURCE MAP (D10).

    The permit lead is chosen by the city's dates, so the value must be
    attributable and current. The merged ``milestones_taipei`` dict can be
    stale — that is what D7 found — while ``milestones_source`` names the case
    that holds each value. The same rule D4a established for the construction
    chain.

    The date is normalised to ISO, because the permit record's dates are ISO
    and the city's value may be slash-western.

    Returns "" when the project carries no date for the label, or when the
    merged dict holds one that no case in the source map backs.
    """
    merged = (links or {}).get("milestones_taipei") or {}
    source = (links or {}).get("milestones_source") or {}
    raw = merged.get(label, "")
    if not raw:
        return ""
    cid = source.get(label)
    if not cid:
        # no source for the label: the value is unattributable, so it cannot
        # choose the witness
        return ""
    m = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", str(raw).strip())
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(raw).strip())
    if m:
        return m.group(0)
    return str(raw).strip()


class LinksDiscovery:
    """High-level discovery orchestrator with CLI-friendly interface."""

    def __init__(self, cache_dir: str = "data/.link_cache", delay: float = 1.0):
        self.cache_dir = Path(cache_dir)
        self.delay = delay

    def _fresh_backup(self) -> None:
        """A destructive --fresh renames the cache to a timestamped backup
        instead of deleting it (P2.2): portal_index.json (the only reachability
        path for the ~110 oldest portal entries), no_match_ledger.json, and the
        per-project result.json dirs are durable state the coverage guard
        cannot resurrect once gone. The five .link_cache_backup_* directories
        in data/ exist because of this class of incident."""
        if self.cache_dir.exists():
            stamp = time.strftime("%Y%m%d_%H%M%S")
            backup = self.cache_dir.parent / f".link_cache_backup_{stamp}"
            suffix = 1
            while backup.exists():          # two backups in the same second
                suffix += 1
                backup = self.cache_dir.parent / f".link_cache_backup_{stamp}_{suffix}"
            self.cache_dir.rename(backup)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def run(self, projects: list[Project], fresh: bool = False, use_playwright: bool = False) -> dict[str, DiscoveryResult]:
        """Run discovery for all projects."""
        if fresh:
            self._fresh_backup()

        portal_index = build_portal_index(self.cache_dir, fresh)
        multimap = build_index_multimap(portal_index)

        sorted_projects = sorted(projects, key=lambda p: p.project_id)

        # A record naming a project this dataset no longer contains is a moved identity.
        # Reporting it here is the only place the whole dataset is enumerated, so it would
        # otherwise never be reported and the record would silently stop applying.
        unattached_overrides(self.cache_dir, [p.project_id for p in projects])

        # refresh-searches-every-parcel: one set of limits and one map of held cases for
        # the run. Both cost nothing when every project is cached (a rebuild).
        budget = ParcelSearchBudget(max_seconds=DISCOVERY_MAX_SECONDS)
        held = HeldCases(self.cache_dir, [p.project_id for p in projects])

        results = {}
        for project in sorted_projects:
            result = discover_project_links(
                project,
                self.cache_dir,
                fresh,
                self.delay,
                portal_index,
                use_playwright=use_playwright,
                parcel_budget=budget,
                held=held,
            )
            results[project.project_id] = result

        if budget.asked or budget.projects_without:
            print(f"[INFO] first discovery, {budget.summary()}")
        return results

    def write_crawl_log(self, results: dict[str, DiscoveryResult], out_path: str) -> None:
        lines = ["project_id\tland_core\tstatus\ttwur_url\tcity_case_ids\tnational_milestones\ttaipei_milestones\terror"]
        for r in results.values():
            lines.append("\t".join([
                r.project_id,
                r.land_core,
                r.status,
                r.twur_url,
                "|".join(r.city_case_ids),
                "|".join(f"{k}:{v}" for k, v in r.national_milestones.items()),
                "|".join(f"{k}:{v}" for k, v in r.taipei_milestones.items()),
                r.error,
            ]))
        Path(out_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


async def _search_taipei_case_ids(land_core: str) -> TaipeiSearchResult:
    try:
        async with TaipeiPlaywrightSearcher(headless=True) as searcher:
            return await searcher.search_by_land_core(land_core)
    except Exception as e:
        return TaipeiSearchResult(
            case_ids=[],
            status="error",
            error=str(e)
        )


if __name__ == "__main__":
    pass