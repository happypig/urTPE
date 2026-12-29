#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fetch_remaining_national_portal.py

Time-bounded script to fetch missing national portal data for projects lacking twur links.

Usage:
    python scripts/fetch_remaining_national_portal.py [--dry-run] [--max-projects N] [--max-probe N]

Behavior:
- Loads viewer/projects.data.js
- Finds projects missing twur links
- Prioritizes by 現況 date descending (newest first)
- For each: searches portal via ?title=, fetches view page, parses 推導歷程
- Updates per-project cache with twur_view_id, twur_url, national_milestones
- Waits 1-3 min between projects (random 60-180s; calibrated from 3-5 min —
  watch fetch_failures.json for WAF resets and revert to 180-300 if seen)
- Retries failed fetches up to 3x with exponential backoff (2s, 4s, 8s)
- Logs failures to data/.link_cache/fetch_failures.json (JSON Lines)
- Stops at 06:30 local time, completes current fetch, then regenerates viewer. --deadline names
  another time, and --max-minutes a duration that counts from the moment the crawl holds the
  lock; with both, the earlier one stops it. A time that is already past means tomorrow, so a
  time alone is no limit after a late start
- Auto-regenerates viewer/projects.data.js on completion, but only when a project was updated
- Holds the single-writer lock over data/ for the crawl and releases it before the rebuild
  (the child urtpe.cli takes the same lock). Exit 5: another writer holds it, or a gazette
  cycle is running. Exit 1: the rebuild failed. One line per run goes to
  data/.link_cache/sweep_runs.jsonl (board U9/A8)
- With --wait-minutes N it waits for its turn before it gives up with exit 5 (openspec
  sweep-waits-for-its-turn): the sweep runs once a week, so a lost turn is a lost week. The
  gazette cycle goes first. It leaves the lock over data/ free between two steps, so the sweep
  also looks at the lock that the cycle holds over the archive root, and never takes that one.
  The record says how long it waited (`waited_s`), what was in the way (`blocked_by`), when the
  crawl had to stop (`stop_at`) and how many searches ended in an error (`errors`)
- For its whole run it also holds data/.portal-job.lock (openspec nightly-city-refresh): the nightly
  city refresh publishes the same payload, and the guard of each refuses the changes of the other.
  Here too it waits with --wait-minutes and ends with exit 5 (`blocked_by`: job) without it
- With --publish (default OFF; board U10/A9, openspec a9-sweep-payload-publication), a run that
  updated at least one project and rebuilt successfully runs
  `scripts/publish_emission.py --sweep-triggered` ONCE as a child command, after the rebuild and
  with the lock over data/ free. The sweep commits and pushes nothing itself: the emission publisher is the
  single committer of the tracked payload. The run record's `publish` field reads published,
  skipped or failed (`publish_exit` carries the child's exit code when failed). A failed
  publication exits 1 so Task Scheduler shows it, but it never changes `status` and never undoes
  the night's cache updates or the rebuilt payload. The child's output goes to
  data/.link_cache/publish_log.txt.

Usage:
    python scripts/fetch_remaining_national_portal.py
    python scripts/fetch_remaining_national_portal.py --dry-run
    python scripts/fetch_remaining_national_portal.py --max-projects 10
    python scripts/fetch_remaining_national_portal.py --wait-minutes 90 --max-minutes 120 \
        --deadline 00:15 --reprobe-days 13 --publish        (the weekly task)
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
from datetime import datetime, time as dtime, timedelta
from pathlib import Path
from typing import Optional

# Force UTF-8 stdout/stderr for Chinese characters
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr.encoding != 'utf-8':
    sys.stderr.reconfigure(encoding='utf-8')

# Ensure local imports work
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from urtpe import answers
from urtpe.links import (
    Heard,
    count_answer,
    fetch_url,
    is_view_page,
    listening,
    parse_view_title,
    extract_tuidui_history_from_view,
    extract_case_ids_from_view,
    extract_view_id_from_search,
    SEARCH_URL,
    _project_cache_dir,
    resolve_cache_dir,
)
from urtpe.archive import DEFAULT_ARCHIVE_ROOT
from urtpe.lock import EXIT_LOCK_HELD, PORTAL_JOB_LOCK, SingleWriterLock, take_job_turn

# ──────────────────────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────────────────────

# The requirement says 06:30; the implementation said 07:00. The requirement wins, and the
# window is now a launch-time option so the two can never disagree again.
DEFAULT_DEADLINE = "06:30"
SEARCH_URL = "https://twur.nlma.gov.tw/zh/urban/rebuild/0"
VIEW_URL_BASE = "https://twur.nlma.gov.tw/zh/urban/rebuild/view/"
ROOT = Path("data/.link_cache")
FAILURES_LOG = ROOT / "fetch_failures.json"
LEDGER_PATH = ROOT / "no_match_ledger.json"
# The output tree whose single-writer lock the crawl takes (optimization board U9 / A8). It is
# the tree urtpe.cli locks for its own rebuild (`urtpe/cli.py:567`, `-o data`), so the sweep
# and any ingest exclude each other. Absolute, so the lock does not depend on the cwd.
LOCK_ROOT = REPO_ROOT / "data"
# The tree whose lock `scripts/run_cycle.py` holds for its whole run (its `resolve_archive_root`).
# The sweep looks at it and never takes it.
CYCLE_LOCK_ROOT = Path(DEFAULT_ARCHIVE_ROOT)
# With --wait-minutes: the pause before the first look, for a cycle that starts at the same moment,
# and the pause between two looks (openspec sweep-waits-for-its-turn, D4).
SETTLE_S = 60.0
POLL_S = 30.0
RUN_LOG_NAME = "sweep_runs.jsonl"
DEFAULT_REPROBE_DAYS = 14
DEFAULT_MAX_PROBE = 8
# List paging (openspec twur-sweep-coverage, design D6). A twur list page held 10 results when
# measured (2026-11-26: 南港段一小段 returned 10 + 8, then an empty page 3). A page shorter than
# that is the last one, so the common section with fewer than 10 results costs one request.
# The delay is between list pages only; the probe requests themselves are not paced here, and
# the sweep waits 60-180 s between projects.
LIST_PAGE_SIZE_HINT = 10
MAX_LIST_PAGES = 10
LIST_PAGE_DELAY_S = 1.5

# ──────────────────────────────────────────────────────────────────────────────
# No-Match Ledger (design D1/D3/D5)
# ──────────────────────────────────────────────────────────────────────────────

def load_ledger(path: Path = LEDGER_PATH) -> dict:
    """Load the no-match ledger; a corrupt file is quarantined and run starts fresh."""
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError) as e:
        corrupt = path.with_suffix(path.suffix + ".corrupt")
        print(f"WARNING: unreadable no-match ledger {path} ({e}); quarantining to {corrupt}",
              file=sys.stderr)
        try:
            os.replace(path, corrupt)
        except OSError:
            pass
        return {}


def save_ledger(ledger: dict, path: Path = LEDGER_PATH) -> None:
    """Persist ledger atomically (write temp, then os.replace)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


# Outcome of a targeted search. miss is a negative: the portal answered and had nothing.
# rror means every fetch raised, so the search never completed and the project was never
# shown to be absent -- recording it as a miss would bury it for the re-probe TTL on the
# strength of a network blip.
OUTCOME_MATCH = "match"
OUTCOME_MISS = "miss"
OUTCOME_ERROR = "error"


def annotate_class(ledger: dict, project_id: str, cls: str) -> None:
    """Annotate a ledger entry with the project's twur class
    (never-approved / recoverable) from the top.ashx outcome classification —
    never-approved entries are excluded from re-probes regardless of TTL.

    Classification reads case outcomes, so it applies to negatives only. An rror entry
    retrieved nothing and therefore has no case outcome; forcing 
ecoverable onto it
    would assert the portal should hold a page we never reached.
    """
    entry = ledger.get(project_id)
    if entry is None:
        return
    if entry.get("twur_class") == OUTCOME_ERROR:
        return
    entry["twur_class"] = cls


def record_no_match(ledger: dict, project_id: str, view_ids_checked: list[str],
                    now: Optional[datetime] = None) -> None:
    """Record/update a project's no-match probe result (mutates ledger in place)."""
    record_outcome(ledger, project_id, view_ids_checked,
                   outcome=OUTCOME_MISS, now=now)


def record_outcome(ledger: dict, project_id: str, view_ids_checked: list[str],
                   *, outcome: str, now: Optional[datetime] = None) -> None:
    """Record a targeted search's outcome. Only a miss carries the re-probe exclusion.

    The entry shape is identical for all three so the ledger stays one table; 	wur_class
    is what distinguishes them, and ilter_candidates keys eligibility off it rather than
    off the timestamp. An rror keeps its last_probed -- when the failure happened is
    evidence -- without that timestamp buying an exclusion, because it was never a negative.
    """
    entry = {
        "last_probed": (now or datetime.now()).isoformat(timespec="seconds"),
        "view_ids_checked": list(view_ids_checked),
    }
    if outcome == OUTCOME_ERROR:
        entry["twur_class"] = OUTCOME_ERROR
    elif outcome == OUTCOME_MISS:
        entry["twur_class"] = ledger.get(project_id, {}).get("twur_class")
        if entry["twur_class"] in (None, OUTCOME_ERROR):
            entry["twur_class"] = OUTCOME_MISS
    ledger[project_id] = entry


def clear_entry(ledger: dict, project_id: str) -> None:
    """Remove a project's ledger entry (no-op when absent)."""
    ledger.pop(project_id, None)


def filter_candidates(candidates: list[dict], ledger: dict, reprobe_days: float = DEFAULT_REPROBE_DAYS,
                      now: Optional[datetime] = None) -> tuple[list[dict], list[dict]]:
    """Split candidates into (kept, skipped-as-recently-probed).

    Pure logic over in-memory entries — no filesystem access. A project is
    skipped when its ledger entry is annotated never-approved (the portal will
    never list the unit — liveness policy, §6.14 E3) or when its entry has a
    parseable last_probed newer than now - reprobe_days. Malformed or missing
    entries never exclude.
    """
    now = now or datetime.now()
    cutoff = now - timedelta(days=reprobe_days)
    kept: list[dict] = []
    skipped: list[dict] = []
    for cand in candidates:
        entry = ledger.get(cand["project_id"]) or {}
        if entry.get("twur_class") == "never-approved":
            skipped.append(cand)
            continue
        if entry.get("twur_class") == OUTCOME_ERROR:
            # Never a negative: the search did not complete, so the project must not be
            # suppressed for the TTL. Re-probe pacing for a portal that is down is the
            # politeness interval's job, not this entry's.
            kept.append(cand)
            continue
        probed = None
        raw = entry.get("last_probed")
        if isinstance(raw, str):
            try:
                probed = datetime.fromisoformat(raw)
            except ValueError:
                probed = None
        if probed is not None and probed > cutoff:
            skipped.append(cand)
        else:
            kept.append(cand)
    return kept, skipped


def sweep_matched_entries(ledger: dict, cache_root: Path = ROOT) -> list[str]:
    """Drop ledger entries for projects whose cache already carries a twur link.

    Self-heals entries left behind when a match came from another writer.
    Returns the removed project_ids; caller persists the mutated ledger.
    """
    removed: list[str] = []
    for pid in list(ledger):
        result_file = _project_cache_dir(cache_root, pid) / "result.json"
        try:
            result = json.loads(result_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if result.get("twur_url"):
            clear_entry(ledger, pid)
            removed.append(pid)
    return removed

# ──────────────────────────────────────────────────────────────────────────────
# Core Functions
# ──────────────────────────────────────────────────────────────────────────────

# Captured at import so is_past_deadline can resolve an HH:MM deadline that
# has already passed today into tomorrow instead of stopping instantly.
_PROCESS_START = datetime.now()


def parse_deadline(text: str) -> tuple[int, int]:
    """Parse an `HH:MM` stop time.

    Raises ValueError on anything unparseable. Falling back to the default instead would be
    worse than refusing: a typo in `--deadline` would silently become 06:30 and a sweep
    meant to stop this afternoon would run overnight against the portal.
    """
    raw = (text or "").strip()
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", raw)
    if not m:
        raise ValueError(
            "stop time must be HH:MM in 24-hour form, got %r" % text)
    hour, minute = int(m.group(1)), int(m.group(2))
    if not (0 <= hour <= 23) or not (0 <= minute <= 59):
        raise ValueError("stop time out of range: %r" % text)
    return hour, minute


def resolve_deadline(start: datetime, hour: int, minute: int) -> datetime:
    """The first occurrence of the stop time strictly after `start`.

    A stop time at-or-before the launch moment means tomorrow: launching at 10:30 with a
    06:30 stop targets tomorrow 06:30, not an already-past 06:30 that would exit instantly.
    """
    target = start.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= start:
        target += timedelta(days=1)
    return target


def crawl_stop(started: datetime, locked: datetime, deadline: str | None,
               minutes: float | None) -> datetime:
    """When the crawl must stop: the earlier of the wall-clock time and the duration.

    The clock time resolves from the start of the process, the duration from the moment the run
    holds the lock, so waiting does not shorten the crawl. The default time applies only when
    neither is given. A clock time alone is no limit after a late start: 05:30 at 09:38 is
    tomorrow, and Windows then ended the run with no record (board U13 d)."""
    stops = []
    if deadline is not None or minutes is None:
        stops.append(resolve_deadline(started, *parse_deadline(deadline or DEFAULT_DEADLINE)))
    if minutes is not None:
        stops.append(locked + timedelta(minutes=minutes))
    return min(stops)


# Resolved once at startup so is_past_deadline stays a cheap comparison in the hot loop.
# Rebound by main() when --deadline supplies a different window.
_DEADLINE: list[datetime] = [resolve_deadline(_PROCESS_START, *parse_deadline(DEFAULT_DEADLINE))]


def is_past_deadline() -> bool:
    """True once now passes the resolved stop time."""
    now = datetime.now()
    return now >= _DEADLINE[0]


def load_candidates(js_path: Optional[Path] = None) -> list[dict]:
    """Load projects from viewer/projects.data.js and return candidates missing twur."""
    js_path = js_path or (REPO_ROOT / "viewer" / "projects.data.js")
    if not js_path.exists():
        raise FileNotFoundError(f"Viewer data not found: {js_path}")

    content = js_path.read_text(encoding="utf-8")
    # Extract window.PROJECTS JSON
    # Format: window.PROJECTS = {...};
    import re
    match = re.search(r"window\.PROJECTS\s*=\s*(\{.*?\});", content, re.DOTALL)
    if not match:
        raise ValueError("Could not parse window.PROJECTS from projects.data.js")
    data = json.loads(match.group(1))
    projects = data.get("projects", [])

    candidates = []
    for p in projects:
        links = p.get("links", {})
        if links.get("twur"):
            continue  # Already has twur link

        # Find anchor (現況) node
        current_node = None
        for node in p.get("nodes", []):
            if node.get("is_current"):
                current_node = node
                break

        if not current_node:
            continue

        section = current_node.get("section", "")
        land = current_node.get("land", "")
        # Parcel keyword = the anchor record's NAMED first parcel — the parcel the
        # case name is titled after. Never derive it positionally from an
        # enumerated land string ("599、599-1、…、623地號" must yield 599, not 623).
        parcel = current_node.get("first_parcel") or ""
        count = ""
        if land:
            m2 = re.search(r"等(\d+)筆", land)
            if m2:
                count = m2.group(1)
            if not parcel:
                # Fallback: first parcel token appearing in the land string.
                m = re.search(r"(\d+(?:-\d+)?)", land)
                if m:
                    parcel = m.group(1)

        if not section or not parcel:
            continue

        candidates.append({
            "project_id": p["project_id"],
            "section": section,
            "parcel": parcel,
            "count": count,
            "current_date": current_node.get("date", ""),
        })

    # Sort by current_date descending (newest first)
    candidates.sort(key=lambda x: x["current_date"], reverse=True)
    return candidates


class SearchIds(list):
    """The view ids of a search, in returned order, plus each result's list title.

    A plain `list` of ids to every caller and every test fake. `titles` maps a view id to the
    title the list page printed for it, and is empty when the page carried none. A list title
    can be cut short (view/58 ends "...權利變換計"), so it is only ever used to order probes
    (`order_probes`), never to accept or reject a page and never read for a count.

    It is a list subclass, not a second return value, so `find_matching_view_with_outcome`
    keeps calling `search_portal(section)` and every fake that injects an error or a miss
    there keeps injecting it (openspec twur-sweep-coverage, design D5).
    """

    def __init__(self, ids=(), titles=None):
        super().__init__(ids)
        self.titles: dict[str, str] = dict(titles or {})


_LIST_ANCHOR_TITLE = re.compile(r"""<a\s[^>]*?/view/(\d+)['"][^>]*?\stitle=(['"])(.*?)\2""", re.S)


def search_portal(section: str) -> tuple[str, "SearchIds"]:
    """Search the portal by section name. Returns `(outcome, view_ids)`.

    The outcome is returned rather than inferred, because a request that failed and a
    search that succeeded with no results are otherwise the same empty list -- and only one
    of them is evidence that the portal lacks the case. Collapsing them recorded a 14-day
    negative for every project a brief outage happened to touch, indistinguishable
    afterwards from a genuine miss.

    Reads list pages 1, 2, ... (a section with 18 results holds 10 + 8): the next page is read
    only after a full page that added a new id, up to `MAX_LIST_PAGES`. Page 1 failing is an
    error with no ids. A later page failing, or the stop time passing between pages, is an
    error that still carries the ids read so far: the caller probes them, and without a match
    reports an error, because an unread page might have held the match (a miss would bury the
    project for the re-probe TTL on the strength of pages the sweep never saw).
    """
    from urllib.parse import urlencode

    ids = SearchIds()
    for page in range(1, MAX_LIST_PAGES + 1):
        if page > 1:
            if is_past_deadline():
                print(f"  search stopped before list page {page}: stop time reached", file=sys.stderr)
                return OUTCOME_ERROR, ids
            time.sleep(LIST_PAGE_DELAY_S)
        params = {"title": section, "city_id": "2", "page": str(page)}
        url = f"{SEARCH_URL}?{urlencode(params)}"
        try:
            html = fetch_url(url, None, True)
        except Exception as e:
            print(f"  search failed (list page {page}): {e}", file=sys.stderr)
            return OUTCOME_ERROR, ids
        if not parse_view_title(html):
            count_answer(False)         # a block page: no proof of an answer (last-asked-record)

        page_ids: list[str] = []
        for m in re.finditer(r"/view/(\d+)", html):
            if m.group(1) not in page_ids:
                page_ids.append(m.group(1))
        new_ids = [v for v in page_ids if v not in ids]
        for m in _LIST_ANCHOR_TITLE.finditer(html):
            ids.titles.setdefault(m.group(1), m.group(3).strip())
        if not new_ids:
            break
        ids.extend(new_ids)
        if len(page_ids) < LIST_PAGE_SIZE_HINT:
            break
    else:
        print(f"  list page cap ({MAX_LIST_PAGES}) reached for {section}; later pages not read")
    return OUTCOME_MISS, ids


def fetch_and_parse_view(view_id: str) -> tuple[dict[str, str], list[str]]:
    """Fetch view page and parse milestones and city case_ids."""
    url = f"https://twur.nlma.gov.tw/zh/urban/rebuild/view/{view_id}"
    try:
        html = fetch_url(url, None, True)
    except Exception as e:
        print(f"  fetch view/{view_id} failed: {e}", file=sys.stderr)
        return {}, []

    from urtpe.links import extract_tuidui_history_from_view, extract_case_ids_from_view
    milestones = extract_tuidui_history_from_view(html)
    city_ids = extract_case_ids_from_view(html)
    return milestones, city_ids


_FULLWIDTH_DIGITS = str.maketrans("０１２３４５６７８９", "0123456789")


def normalize_land_token(token: str) -> str:
    """Normalize a parcel/count token: full-width→ASCII digits, 之→- (design D2).

    Notation equivalence only — never changes numeric values.
    """
    return (token or "").translate(_FULLWIDTH_DIGITS).replace("之", "-")


def _title_tail_after_parcel(title: str, section: str, parcel: str) -> Optional[str]:
    """The text after `<section><parcel>地號` in a title, or None when the title lacks it.

    One test for two jobs (openspec twur-sweep-coverage, design D3): the list-title screen
    that orders probes, and the countless-title fallback of `view_page_matches` that decides.
    The parcel must come directly after the section and `地號` directly after the parcel, so
    the whole parcel is compared: `1-13` and `13` are not found in `51-13地號`, `51-1` is not
    found in it, and `51-130地號` is not `51-13`. The section must start the title or follow
    區 or 市, so a longer section name that ends in this one is not it. Notation drift (之 for
    a hyphen, full-width digits) is normalized the way `view_page_matches` does.
    """
    if not title or not section or not parcel:
        return None
    parcel_n = normalize_land_token(parcel)
    if not parcel_n:
        return None
    text = re.sub(r"(\d+)之(\d+)", r"\1-\2", title.translate(_FULLWIDTH_DIGITS))
    needle = parcel_n + "地號"
    start = text.find(section)
    while start != -1:
        after = text[start + len(section):]
        if (start == 0 or text[start - 1] in "區市") and after.startswith(needle):
            return after[len(needle):]
        start = text.find(section, start + 1)
    return None


def title_names_parcel(title: str, section: str, parcel: str) -> bool:
    """True when `title` names `section` followed by the whole `parcel` and 地號."""
    return _title_tail_after_parcel(title, section, parcel) is not None


def order_probes(vids, section: str, parcel: str) -> list[str]:
    """Probe order: results whose list title names the candidate's section and whole parcel
    first, then the rest, each group in returned order. Nothing is dropped.

    A title only reorders. It never accepts a page (the view page's own title decides), never
    rejects one, and is never read for a count, because a list title can be cut short. With no
    titles (a plain list, or a page that printed none) the order is the returned order.
    """
    titles = getattr(vids, "titles", None) or {}
    hits = [v for v in vids if title_names_parcel(titles.get(v, ""), section, parcel)]
    return hits + [v for v in vids if v not in hits]


def view_page_matches(html: str, section: str, parcel: str, count: str = "") -> bool:
    """Strict match: the page title must carry the same section + named first
    parcel (+ equal land count when both sides carry one).

    Comparisons are type-safe and notation-normalized so text '27' equals
    parsed count 27 and 263之19 equals 263-19. Prevents substring collisions
    (263-19 vs 209-19) and same-parcel different-project collisions
    (444等7筆 vs 444等17筆).
    """
    parcel_n = normalize_land_token(parcel)
    count_n = normalize_land_token(count)
    if not section or not parcel_n:
        return False

    # Body check accepts both hyphen and 之 spellings of the sub-parcel.
    body_variants = (f"{parcel_n}地號", f"{parcel_n.replace('-', '之')}地號")
    if not any(v in html for v in body_variants):
        return False

    import re
    m = re.search(r"<title>([^<]+)</title>", html)
    title = m.group(1) if m else ""
    if not title:
        return False

    # parse_name_id only reads ASCII digits and hyphen sub-parcels — normalize
    # the title's 地號 notation before parsing.
    title_norm = title.translate(_FULLWIDTH_DIGITS)
    title_norm = re.sub(r"(\d+)之(\d+)", r"\1-\2", title_norm)

    from urtpe.cleanse import parse_name_id
    t_district, t_section, t_parcel, t_count = parse_name_id(title_norm)
    if not t_section and not t_parcel and t_count is None:
        # The title carries no land count in any form, so it did not parse at all (view/239:
        # `...寶清段一小段51-13地號土地...`). The spec already says an absent count is decided
        # by section and parcel alone; the parse failed before that rule could run. Accept only
        # a title that names this section and this whole parcel before 地號, with no count
        # after it. A title that parses, with any count form, never reaches this branch.
        tail = _title_tail_after_parcel(title_norm, section, parcel_n)
        if tail is None or re.match(r"等?\d", tail):
            return False
        # The check above ran on the whole page, so the title alone satisfied it. Here the
        # parcel must also be named in the page text outside <title> and the meta tags (the
        # og:title meta repeats the title). view/239 names it 7 times there (probed 2026-11-26).
        text_only = re.sub(r"<title>.*?</title>|<meta[^>]*>", "", html, flags=re.S | re.I)
        return any(v in text_only for v in body_variants)
    if t_section != section:
        return False
    if normalize_land_token(t_parcel) != parcel_n:
        return False
    if count_n and t_count is not None and str(t_count) != count_n:
        return False
    return True


def find_matching_view_with_outcome(section: str, parcel: str, count: str = "",
                       max_probe: int = DEFAULT_MAX_PROBE) -> tuple[str, dict[str, str], list[str], str, list[str]]:
    """Search for view_id matching section, then filter by strict identity match.

    Probes at most max_probe results (default 8) in returned order; stops at
    the first match. When the limit truncates unprobed results without a
    match, a note with the unprobed count is printed.

    Returns (view_id, milestones, city_ids, html, view_ids_checked, outcome); html is
    empty when no match. view_ids_checked lists every probed view_id (match,
    reject, or error) so no-match probes can be recorded in the ledger.

    Every return path carries the outcome. A search that returned no view ids at all is a
    real negative -- the portal answered, with nothing in it -- so it is a miss, not an
    error: there was nothing to fetch and therefore nothing that could have failed.
    """
    search_outcome, vids = search_portal(section)
    if search_outcome == OUTCOME_ERROR and not vids:
        # The search never completed, so nothing was learned about the portal. Probing is
        # pointless with no candidates, and a miss here would suppress the project for the
        # re-probe TTL on the strength of a network blip.
        return "", {}, [], "", [], OUTCOME_ERROR
    if not vids:
        # The portal answered and held nothing for this section: a real negative.
        return "", {}, [], "", [], OUTCOME_MISS
    # An error that still carries ids is a search cut short after some pages answered (a later
    # list page failed, or the stop time passed). Those ids are probed, and a match among them
    # is a match. Without one the result is an error, never a miss: an unread page might have
    # held it (openspec twur-sweep-coverage, design D7).
    search_partial = search_outcome == OUTCOME_ERROR

    limit = max(1, int(max_probe))
    checked: list[str] = []
    raised = 0
    ordered = order_probes(vids, section, parcel)
    for vid in ordered[:limit]:
        print(f"  Checking view/{vid} for parcel {parcel}...")
        checked.append(vid)
        try:
            url = f"https://twur.nlma.gov.tw/zh/urban/rebuild/view/{vid}"
            html = fetch_url(url, None, True)
            if not is_view_page(html):
                count_answer(False)
            if view_page_matches(html, section, parcel, count):
                print(f"  Match found: view/{vid}")
                milestones = extract_tuidui_history_from_view(html)
                city_ids = extract_case_ids_from_view(html)
                # Some probes may have raised; a page that satisfies the strict matcher is
                # still a match, so no error is recorded for the ones that did not.
                return vid, milestones, city_ids, html, checked, OUTCOME_MATCH
            print(f"  view/{vid} rejected (section/parcel/count mismatch)")
        except Exception as e:
            raised += 1
            print(f"  Error checking view/{vid}: {e}")
            continue

    remaining = len(vids) - len(checked)
    if remaining > 0:
        print(f"  No match within {limit} probes ({remaining} unprobed results remain)")
    # Every probe raised, or at least one did and none answered. A miss is a negative only
    # when the portal actually answered, and only when the search read all its pages.
    if search_partial or (checked and raised == len(checked)):
        return "", {}, [], "", checked, OUTCOME_ERROR
    return "", {}, [], "", checked, OUTCOME_MISS


def update_project_cache(project_id: str, view_id: str, milestones: dict[str, str], view_html: str = "",
                         ledger: Optional[dict] = None, ledger_path: Path = LEDGER_PATH,
                         city_case_ids: Optional[list[str]] = None,
                         cache_root: Path = Path("data/.link_cache")) -> bool:
    """Update project cache with twur_view_id, twur_url, national_milestones (and view.html when provided).

    ``city_case_ids`` carries the 臺北市案件 identifiers the same page exposes. They are
    written additively so the project renders its city-platform link and can resolve Taipei
    milestones; a match found without them showed a portal link and nothing else.

    When a ledger dict is supplied, a successful update also clears the
    project's no-match entry and persists the ledger (design D4).
    """
    from urtpe.links import _project_cache_dir

    cache_dir = _project_cache_dir(cache_root, project_id)
    result_file = cache_dir / "result.json"
    if not result_file.exists():
        print(f"  SKIP (no cache): {project_id}", file=sys.stderr)
        return False

    try:
        content = result_file.read_text(encoding="utf-8")
        result = json.loads(content)
    except (json.JSONDecodeError, OSError) as e:
        print(f"  ERROR reading cache {project_id}: {e}", file=sys.stderr)
        return False

    # Merge milestones (new wins on overlap)
    existing = result.get("national_milestones", {})
    merged = {**existing, **milestones}
    result["national_milestones"] = merged

    # Update twur info
    result["twur_view_id"] = view_id
    result["twur_url"] = f"https://twur.nlma.gov.tw/zh/urban/rebuild/view/{view_id}"

    # City case ids, which the view page also carries. Without these the project renders
    # a 都市更新入口網 link but no 臺北市案件 link, and never resolves Taipei milestones:
    # the 09112120 that was sitting on the page had nowhere to go.
    if city_case_ids:
        have = list(result.get("city_case_ids") or [])
        result["city_case_ids"] = have + [c for c in city_case_ids if c not in have]

    # Write back
    try:
        result_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        if view_html:
            (cache_dir / "view.html").write_text(view_html, encoding="utf-8")
    except OSError as e:
        print(f"  ERROR writing cache {project_id}: {e}", file=sys.stderr)
        return False

    if ledger is not None and project_id in ledger:
        clear_entry(ledger, project_id)
        save_ledger(ledger, ledger_path)

    return True


def log_failure(project_id: str, view_id: str, error: str) -> None:
    """Log failure to fetch_failures.json (JSON Lines)."""
    entry = {
        "project_id": project_id,
        "view_id": view_id,
        "error": str(error),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
    }
    ROOT = Path("data/.link_cache")
    ROOT.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "fetch_failures.json", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  FAILURE logged: {project_id} - {error}", file=sys.stderr)


def regenerate_viewer() -> bool:
    """Regenerate viewer/projects.data.js via CLI.

    Child output goes to a log file instead of capture pipes: an orphaned
    child can always finish writing and stays observable, and slow
    regenerations don't hit the timeout into silent 'viewer not refreshed'
    states (facts_2_portals.md §17 #1 correction, §12.9).
    """
    import subprocess
    cmd = [
        sys.executable, "-m", "urtpe.cli",
        "--from-js", "viewer/projects.data.js",
        "-o", "data",
        "--viewer", "viewer",
        "--links"
    ]
    log_path = ROOT / "regen_log.txt"
    print("Regenerating viewer...")
    try:
        with open(log_path, "ab") as log:
            log.write(f"\n=== regen start {time.strftime('%Y-%m-%dT%H:%M:%S')} ===\n".encode("utf-8"))
            log.flush()
            result = subprocess.run(cmd, cwd=REPO_ROOT, stdout=log, stderr=log, timeout=1800)
        if result.returncode == 0:
            print("Viewer regenerated successfully")
            return True
        else:
            print(f"Viewer regeneration failed (see {log_path})", file=sys.stderr)
            return False
    except subprocess.TimeoutExpired:
        print(f"Viewer regeneration timed out after 1800s (see {log_path})", file=sys.stderr)
        return False
    except Exception as e:
        print(f"Viewer regeneration error: {e}", file=sys.stderr)
        return False


#: Seconds the publisher child may run. Its own git commands carry 120 s limits and it parses an
#: 11 MB payload twice; this bound only stops a child that is stuck for another reason.
PUBLISH_TIMEOUT = 900


def publish_payload() -> int:
    """Run `scripts/publish_emission.py --sweep-triggered` as one child command and return its
    exit code (0 published or nothing to publish, 1 the push failed, 2 not fit to publish).
    A child that cannot start or does not finish returns -1: that is a failed publication, never
    a crash, so the run record is still written and the night's work stays as it is.

    The sweep commits nothing itself (board U10/A9, design D1): a second committer of the tracked
    payload is the 2026-08-24 shape. The child's output goes to a log beside `regen_log.txt`."""
    import subprocess
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / "publish_emission.py"), "--sweep-triggered"]
    log_path = ROOT / "publish_log.txt"
    print("Publishing the rebuilt payload...")
    try:
        ROOT.mkdir(parents=True, exist_ok=True)
        with open(log_path, "ab") as log:
            log.write(f"\n=== publish start {time.strftime('%Y-%m-%dT%H:%M:%S')} ===\n".encode("utf-8"))
            log.flush()
            result = subprocess.run(cmd, cwd=REPO_ROOT, stdout=log, stderr=log,
                                    timeout=PUBLISH_TIMEOUT)
        if result.returncode == 0:
            print("Payload published")
        else:
            print(f"Publication failed with exit {result.returncode} (see {log_path})", file=sys.stderr)
        return result.returncode
    except subprocess.TimeoutExpired:
        print(f"Publication timed out after {PUBLISH_TIMEOUT}s (see {log_path})", file=sys.stderr)
        return -1
    except Exception as e:
        print(f"Publication error: {e}", file=sys.stderr)
        return -1


def _append_run_log(entry: dict) -> None:
    """One JSON line per run. The scheduled task keeps no stdout, so file times and this
    line are the only evidence of what a night did (U9)."""
    ROOT.mkdir(parents=True, exist_ok=True)
    with open(ROOT / RUN_LOG_NAME, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _log_run(entry: dict) -> None:
    """A failing log write must never change what the run reports."""
    try:
        _append_run_log(entry)
    except OSError as exc:
        print(f"WARNING: run log not written: {exc}", file=sys.stderr)


def _minutes(text: str) -> float:
    """A number of minutes, 0 or more. argparse makes exit 2 of a refusal, before any read."""
    try:
        value = float(text)
    except ValueError:
        value = -1.0
    if not 0 <= value < float("inf"):       # false for nan too
        raise argparse.ArgumentTypeError("a number of minutes is needed, got %r" % text)
    return value


def _some_minutes(text: str) -> float:
    value = _minutes(text)
    if value == 0:
        raise argparse.ArgumentTypeError("a crawl of 0 minutes asks nobody")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch missing national portal data for projects.")
    parser.add_argument("--dry-run", action="store_true", help="Process only first 3 candidates")
    parser.add_argument("--max-projects", type=int, default=0, help="Maximum projects to process (0 = all)")
    parser.add_argument("--reprobe-days", type=int, default=DEFAULT_REPROBE_DAYS,
                        help=f"Re-probe no-match candidates after N days (default {DEFAULT_REPROBE_DAYS}; 0 disables skipping)")
    parser.add_argument("--max-probe", type=int, default=DEFAULT_MAX_PROBE,
                        help=f"Max view pages to probe per project (default {DEFAULT_MAX_PROBE})")
    parser.add_argument("--deadline", default=None, metavar="HH:MM",
                        help="Stop initiating fetches at this local time; resolves to the next "
                             "occurrence after launch (default: %s, unless --max-minutes is "
                             "given). Malformed input is refused rather than defaulted." % DEFAULT_DEADLINE)
    parser.add_argument("--max-minutes", type=_some_minutes, default=None, metavar="N",
                        help="Stop initiating fetches N minutes after the run got the lock. With "
                             "--deadline, the earlier of the two stops the crawl.")
    parser.add_argument("--wait-minutes", type=_minutes, default=0.0, metavar="N",
                        help="Wait up to N minutes for a running gazette cycle and for another "
                             "writer (default 0: exit 5 at once).")
    parser.add_argument("--publish", action="store_true",
                        help="After a rebuild that follows an update, run "
                             "scripts/publish_emission.py --sweep-triggered once (default off). "
                             "The sweep commits nothing itself.")
    return parser


def _sweep(args, resolved_deadline: datetime) -> dict:
    """The crawl. The caller holds the single-writer lock for the whole call and runs the
    rebuild afterwards; this function never rebuilds. Returns the run's counts."""
    # Load ledger + self-heal entries for projects that gained twur elsewhere
    ledger = load_ledger()
    removed = sweep_matched_entries(ledger)
    if removed:
        save_ledger(ledger)
        print(f"Ledger sweep: cleared {len(removed)} entries (projects now have twur)")

    # Load candidates, then exclude recently-probed no-matches (design D2)
    print("Loading candidates from viewer/projects.data.js...")
    all_candidates = load_candidates()
    candidates, skipped_list = filter_candidates(all_candidates, ledger, reprobe_days=args.reprobe_days)
    skipped_count = len(skipped_list)
    print(f"Found {len(all_candidates)} projects missing twur links")
    if skipped_count:
        print(f"Ledger: skipping {skipped_count} probed within {args.reprobe_days} days "
              f"— {len(candidates)} to process this run")

    if not candidates:
        print("No candidates to process.")
        return {"status": "no_candidates", "candidates": len(all_candidates),
                "skipped": skipped_count, "processed": 0, "updated": 0, "failed": 0, "errors": 0}

    # Show top 5
    print("Top 5 candidates (by 現況 date desc):")
    for i, c in enumerate(candidates[:5]):
        print(f"  {i+1}. {c['project_id']} | {c['current_date']} | {c['section']}{c['parcel']}")

    if args.dry_run:
        candidates = candidates[:3]
        print(f"\nDRY RUN: processing only first {len(candidates)} candidates")

    if args.max_projects > 0:
        candidates = candidates[:args.max_projects]
        print(f"\nLimited to first {args.max_projects} candidates")

    processed = 0
    updated = 0
    failed = 0
    errors = 0      # searches that did not complete; all of them = the portal was down

    for i, cand in enumerate(candidates):
        # Check deadline at start of each iteration
        if is_past_deadline():
            print(f"\nStop time {resolved_deadline:%H:%M} reached. Stopping.")
            break

        project_id = cand["project_id"]
        section = cand["section"]
        parcel = cand["parcel"]
        count = cand.get("count", "")
        current_date = cand["current_date"]

        print(f"\n[{processed+1}/{len(candidates)}] {project_id} | {current_date} | {section}{parcel}")

        # Search portal by section, then filter by strict identity match
        since, heard = answers.now_iso(), Heard()
        with listening(heard):
            chosen_vid, milestones, city_ids, view_html, checked_vids, outcome = \
                find_matching_view_with_outcome(section, parcel, count, max_probe=args.max_probe)
        matched = outcome == OUTCOME_MATCH
        # last-asked-record: a miss needs only one probe that answered, a recorded answer needs all of them
        answered = ["national_search"] if outcome != OUTCOME_ERROR and not heard.missed else []
        if outcome == OUTCOME_ERROR:
            # Every fetch raised. The search did not complete, so this is not evidence the
            # portal lacks the case -- recording it as a miss would suppress the project for
            # the re-probe TTL on the strength of a network blip.
            errors += 1
            print(f"  All {len(checked_vids)} portal fetches failed for {parcel}; "
                  f"recording an error, not a no-match")
            record_outcome(ledger, project_id, checked_vids, outcome=OUTCOME_ERROR)
            save_ledger(ledger)
        elif not matched:
            print(f"  No matching view_id found for parcel {parcel}, skipping")
            # Record immediately (design D3): a deadline kill must not lose tonight's negatives
            record_outcome(ledger, project_id, checked_vids, outcome=OUTCOME_MISS)
            save_ledger(ledger)
        else:
            print(f"  Matched view/{chosen_vid}")
            print(f"  Milestones: {len(milestones)}")

            for k, v in milestones.items():
                print(f"    {k} = {v}")

            # Update cache (also persists matched view.html for future re-parsing);
            # success clears the project's ledger entry (design D4)
            success = update_project_cache(cand["project_id"], chosen_vid, milestones, view_html,
                                           ledger=ledger)
            if success:
                answered.append("national_page")
                updated += 1
                print(f"  Cache updated for {chosen_vid}")
            else:
                # The portal matched but the cache could not be written. That is our
                # failure, not the portal's absence, so it must not become a 14-day miss.
                failed += 1
                record_outcome(ledger, project_id, checked_vids, outcome=OUTCOME_ERROR)
                save_ledger(ledger)

        answers.note(resolve_cache_dir(ROOT, project_id), answered, since)
        processed += 1

        # Check deadline before sleeping
        if is_past_deadline():
            print(f"\nDeadline reached after processing {project_id}. Stopping.")
            break

        # Polite interval (not after last, not in dry-run) — applies to matches
        # AND skips: a long no-match stretch must not run at bulk-crawl tempo.
        if i < len(candidates) - 1 and not is_past_deadline() and not args.dry_run:
            wait = random.uniform(60, 180) if matched else random.uniform(15, 45)
            print(f"  Sleeping {wait:.0f}s...")
            time.sleep(wait)

    print(f"\n{'='*60}")
    print(f"Candidates: {len(all_candidates)} total · {skipped_count} skipped as recently probed")
    print(f"Processed: {processed}")
    print(f"Updated:   {updated}")
    print(f"Failed:    {failed}")
    print(f"Errors:    {errors}")

    return {"status": "ok", "candidates": len(all_candidates), "skipped": skipped_count,
            "processed": processed, "updated": updated, "failed": failed, "errors": errors}


def main() -> int:
    """Exit 0 ok, 1 the rebuild or the --publish publication failed, 2 a bad --deadline or number,
    5 another writer holds the lock or a gazette cycle is running."""
    args = _parser().parse_args()

    print("=" * 60)
    print("Fetch Remaining National Portal Data")

    # Refuse a malformed stop time before touching the ledger or the portal: silently
    # defaulting would turn a typo into an overnight crawl.
    try:
        clock_stop = (crawl_stop(_PROCESS_START, _PROCESS_START, args.deadline, None)
                      if args.deadline is not None or args.max_minutes is None else None)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    started_at = datetime.now().isoformat(timespec="seconds")

    # The lock is taken before the first read, as urtpe/lock.py requires, and covers the whole
    # crawl. The gazette cycle goes first; see `take_turn`. A turn that does not come means another
    # run owns the tree: write nothing but the record, and say who was in the way.
    # The second lock covers the whole run, the rebuild and the publication too: the nightly city
    # refresh (scripts/refresh_nightly.py) publishes the same payload, and the guard of each job
    # refuses the changes of the other (openspec nightly-city-refresh, D8).
    lock = SingleWriterLock(LOCK_ROOT)
    job_lock = SingleWriterLock(LOCK_ROOT, name=PORTAL_JOB_LOCK)
    cycle_lock = SingleWriterLock(CYCLE_LOCK_ROOT)      # looked at, never taken
    turn = take_job_turn(job_lock, lock, cycle_lock, wait_s=args.wait_minutes * 60,
                         settle_s=SETTLE_S, poll_s=POLL_S,
                         stop_at=clock_stop.timestamp() if clock_stop else None)
    waited_s = round(turn.waited_s, 1) if args.wait_minutes else 0
    if turn.blocked_by:
        who, held = {"cycle": ("a gazette cycle", cycle_lock), "job": ("the nightly city refresh", job_lock)
                     }.get(turn.blocked_by, ("another run", lock))
        pid = f" (pid {turn.holder.pid} on {turn.holder.host or 'this host'})" if turn.holder else ""
        print(f"[ERROR] {who} holds {held.path}{pid}; waited {waited_s:.0f} s. The single-writer "
              "rule forbids concurrent runs over one output tree.", file=sys.stderr)
        _log_run({"started_at": started_at,
                  "finished_at": datetime.now().isoformat(timespec="seconds"),
                  "status": "lock_held", "blocked_by": turn.blocked_by, "waited_s": waited_s,
                  "candidates": 0, "processed": 0, "updated": 0, "failed": 0, "rebuild": "skipped",
                  "publish": "skipped"})
        return EXIT_LOCK_HELD
    try:
        return _run_in_turn(args, lock, started_at, waited_s)
    finally:
        job_lock.release()


def _run_in_turn(args, lock: SingleWriterLock, started_at: str, waited_s: float) -> int:
    """The crawl, the rebuild, the publication and the record. The caller took `lock`; this frees it after the crawl."""
    try:
        global _DEADLINE
        locked = datetime.now()
        resolved_deadline = crawl_stop(_PROCESS_START, locked, args.deadline, args.max_minutes)
        _DEADLINE = [resolved_deadline]
        print(f"Stop time: {resolved_deadline:%Y-%m-%d %H:%M} local "
              f"({(resolved_deadline - locked).total_seconds() / 3600:.1f}h window), "
              f"waited {waited_s:.0f} s")
        print("=" * 60)
        result = _sweep(args, resolved_deadline)
    finally:
        # Released before the rebuild: the child urtpe.cli takes the same lock and would
        # exit 5 against a parent that still held it.
        lock.release()

    # A run that changed no project has nothing to emit. A rebuild with no input change is
    # not harmless: it is a second emitter of the tracked payload (U9).
    if result["updated"] > 0:
        print("\nRegenerating viewer...")
        rebuild = "ok" if regenerate_viewer() else "failed"
    else:
        print("\nNo project updated; viewer not regenerated.")
        rebuild = "skipped"

    # Publication (U10/A9): only when asked, and only after a rebuild that followed an update
    # (rebuild == "ok" implies updated > 0). The lock over data/ is free here, and the sweep writes no payload
    # path; the emission publisher is the one committer. A failure is recorded in its own field
    # and never undoes the cache updates or the rebuilt payload.
    publish = "skipped"
    record_extra: dict = {}
    if args.publish and rebuild == "ok":
        code = publish_payload()
        if code == 0:
            publish = "published"
        else:
            publish = "failed"
            record_extra["publish_exit"] = code

    status = "rebuild_failed" if rebuild == "failed" else result["status"]
    _log_run({"started_at": started_at,
              "finished_at": datetime.now().isoformat(timespec="seconds"),
              **result, "status": status, "waited_s": waited_s,
              "stop_at": resolved_deadline.isoformat(timespec="seconds"),
              "rebuild": rebuild, "publish": publish,
              **record_extra})
    return 1 if rebuild == "failed" or publish == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())