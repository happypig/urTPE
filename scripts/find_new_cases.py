"""Look for city cases that no project holds yet, and join the clear ones.

openspec change find-new-cases (optimization board, step 5m). The daily refresh reads only the
projects with a case that waits for an approval, so a new application of a quiet project was not
seen. This command asks both of the city's lists: the 12 district case pages, and the parcel
search with the first parcel of every project. The PDF cycle runs it with `--apply` after the
refresh of a new gazette; the rebuild after it emits what joined.

A case joins only when the name in its OWN header fits exactly one project and the city shows it
as approved, or as under review and newer than the project's newest gazette row. An unclear case
goes to the review list, which the cycle status page shows. The rules are in `urtpe/new_cases.py`.

A city that stalls never stops a gazette: at the time limit or after three failed requests the
command keeps what it decided, records what ended it and exits 0. The next run starts with the
projects that were asked longest ago. The record is `data/.link_cache/new_cases.json`.

    python scripts/find_new_cases.py            # a look: asks the city, writes nothing
    python scripts/find_new_cases.py --apply    # takes the lock, backs up, joins, records

Exit codes: 0 done, also a partial run; 1 no cache or payload; 5 a lock is held. By hand, rebuild
and commit in the same sitting: a cache change without its payload stops the nightly publication.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import sys
import time
import urllib.request
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import answers, links, new_cases  # noqa: E402
from urtpe.lock import LockHeld, SingleWriterLock  # noqa: E402

RECORD = "new_cases.json"
EXIT_LOCK_HELD = 5  # the same code urtpe.cli returns for LockHeld
#: 681 searches took 35 to 50 minutes in the rounds of 2026-12-23. The cycle's own limit for this
#: step is an hour, so the last slow request (127 s at worst) and the joins still end inside it.
MAX_SECONDS = 45 * 60
MAX_FAILURES = 3
#: 12 new applications came in four months. More than this in one run is a fault of the rule or
#: of a parcel list, and a person must look (design D6).
MAX_JOINS = 20
MAX_FOREIGN = 10    # the refresh's limit (remove-foreign-cases D5)
KEEP_RUNS = 60


def fetch_page(url: str) -> str:
    """One district page. Three attempts: the page set is used whole or not at all."""
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=links.BROWSER_HEADERS)
            with urllib.request.urlopen(req, timeout=40) as resp:
                raw = resp.read()
            return (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace")
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise AssertionError("unreachable")


def search_first_parcel(key: tuple) -> list[dict]:
    """The raw search for a project's anchor key. Not the refresh's guarded one: the unit rule
    decides here, and the guard's stem form lets a neighbour's case in (大龍265-7)."""
    section, parcel, anchor_name, _parcels, cell_section = key
    return links.search_taipei_cases_for_node(section, parcel, extra_sections=[cell_section],
                                              strict=True, anchor_name=anchor_name)


def live_adapters() -> dict:
    """The four per-case adapters. The two that decide raise on a block page (design D9)."""
    return {**links.live_case_adapters(),
            "header": lambda cid: links.fetch_taipei_case_header_api(cid, strict=True),
            "milestones": lambda cid: links.fetch_taipei_milestones_api(cid, strict=True)}


def load_projects(payload: Path) -> dict[str, dict]:
    """{project_id: {key: the anchor search key or None, latest: the date of the newest row}}."""
    doc = json.loads(Path(payload).read_text(encoding="utf-8"))
    return {p["project_id"]: {"key": links.anchor_search_key(p),
                              "latest": max((str(n.get("date") or "") for n in p["nodes"]), default="")}
            for p in doc["projects"]}


def load_record(cache_dir: Path) -> dict:
    """{runs, review, asked}. A missing or damaged file costs an order and a first day, no case."""
    empty = {"runs": [], "review": [], "asked": {}}
    try:
        data = json.loads((cache_dir / RECORD).read_text(encoding="utf-8"))
        return {k: data[k] if isinstance(data.get(k), type(v)) else v for k, v in empty.items()}
    except (OSError, ValueError, AttributeError):
        return empty


class _Run:
    """One run: the caches as read, the limits, and what was decided."""

    def __init__(self, cache_dir, projects, *, search, fetch, clock, sleep, delay, max_seconds,
                 max_failures):
        self.projects, self.search, self.fetch = projects, search, fetch
        self.clock, self.sleep, self.delay = clock, sleep, delay
        self.max_seconds, self.max_failures = max_seconds, max_failures
        self.started, self.failed, self.ended_by = clock(), 0, ""
        self.files, self.discs, self.holders = {}, {}, {}
        for pid in projects:
            rf = links.resolve_cache_dir(cache_dir, pid) / "result.json"
            try:
                disc = links.DiscoveryResult(**json.loads(rf.read_text(encoding="utf-8")))
            except (OSError, ValueError, TypeError):
                continue
            self.files[pid], self.discs[pid] = rf, disc
            for cid in disc.city_case_ids:
                self.holders.setdefault(cid, []).append(pid)
        self.units = new_cases.Units({
            pid: links.Unit(d.land_core, tuple(d.own_parcels), tuple(d.own_counts), "")
            for pid, d in self.discs.items()})
        self.seen: dict[str, dict] = {}         # every case read and decided
        self.tried: set[str] = set()
        self.unread: set[str] = set()

    def is_open(self) -> bool:
        if not self.ended_by:
            if self.failed >= self.max_failures:
                self.ended_by = f"{self.failed} failed requests"
            elif self.clock() - self.started >= self.max_seconds:
                self.ended_by = f"the limit of {self.max_seconds:.0f} seconds"
        return not self.ended_by

    def wanted(self, cid: str, name: str) -> bool:
        return (cid not in self.tried
                and new_cases.is_open_question(name, self.holders.get(cid, []), self.units)
                and bool(self.units.fits(name)))

    def wanted_again(self, cid: str) -> bool:
        """A case that a source named and this run did not get to read."""
        return cid in self.unread or cid not in self.tried

    def look(self, cid: str, source: str) -> None:
        """Read one case and decide. A read that fails is counted and decides nothing."""
        self.tried.add(cid)
        try:
            self.sleep(self.delay)
            header = self.fetch["header"](cid) or {}
            name = str(header.get("CASE_NAME") or "").strip()
            fits = self.units.fits(name)
            if fits and not new_cases.is_open_question(name, self.holders.get(cid, []), self.units):
                return                          # held where it belongs; the page row was wrong
            milestones = {}
            if fits:
                self.sleep(self.delay)
                milestones = {k: v for k, v in (self.fetch["milestones"](cid) or {}).items() if v}
        except Exception:
            self.failed += 1
            self.unread.add(cid)
            return
        latest = self.projects[fits[0]]["latest"] if len(fits) == 1 else ""
        action, reason = new_cases.decide(header, milestones, fits, latest)
        if action == "join" and cid in self.discs[fits[0]].view_rejected:
            action, reason = "review", "refused for the project's own national page"
        self.seen[cid] = {
            "case_id": cid, "name": name, "project_id": "、".join(fits), "source": source,
            "action": action, "reason": reason, "status": str(header.get("NAME") or ""),
            "applied": new_cases.applied_on(header, milestones), "latest_row": latest,
            "header": header, "milestones": milestones}

    def of(self, action: str) -> list[dict]:
        return [c for c in self.seen.values() if c["action"] == action]


def _read_pages(run: _Run, fetch) -> tuple[list, str]:
    """(every row, "") or ([], why the pages are not used)."""
    pages: dict[str, list] = {}
    try:
        _rows, found = new_cases.parse_district_page(fetch(new_cases.DISTRICT_PAGE))
        for district, url in found.items():
            run.sleep(run.delay)
            pages[district] = new_cases.parse_district_page(fetch(url))[0]
    except Exception as exc:
        return [], f"not read ({type(exc).__name__}: {exc})"
    held: dict[str, set[str]] = {}
    for pid, disc in run.discs.items():
        held.setdefault(disc.land_core[:3], set()).update(disc.city_case_ids)
    problem = new_cases.table_problem(pages, held)
    return ([] if problem else list({r.case_id: r for rows in pages.values() for r in rows}.values()), problem)


def _join(run: _Run, joins: list[dict], backup_dir: Path) -> tuple[list[dict], list[str]]:
    """Write the decided joins. Returns (joined, the ids whose last layers were not read)."""
    joined, failed = [], []
    for case in joins:
        if len(failed) >= run.max_failures:
            failed.append(case["case_id"])
            continue
        pid, cid = case["project_id"], case["case_id"]
        disc, rf = run.discs[pid], run.files[pid]
        try:
            links.join_case(disc, {"case_id": cid, "case_name": case["name"], "schedule": ""},
                            {**run.fetch, "header": lambda _c, h=case["header"]: h,
                             "milestones": lambda _c, m=case["milestones"]: m})
        except Exception:
            failed.append(cid)
            continue
        disc.foreign_cases.pop(cid, None)       # the name fits now (remove-foreign-cases D3)
        stat = rf.stat()
        dest = backup_dir / rf.parent.name / rf.name
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rf, dest)
        rf.write_text(json.dumps(asdict(disc), ensure_ascii=False, indent=2), encoding="utf-8")
        os.utime(rf, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        joined.append(case)
    return joined, failed


def run(cache_dir: Path, projects: dict, *, apply: bool, now: str, backup_dir: Path,
        fetch_page=fetch_page, search=search_first_parcel, fetch=None, clock=time.monotonic,
        sleep=time.sleep, delay: float = 0.5, max_seconds: float = MAX_SECONDS,
        max_failures: int = MAX_FAILURES, max_joins: int = MAX_JOINS) -> dict:
    """One run. All requests that decide come before the first write. The caller holds the lock.
    Returns the run's record; without ``apply`` nothing is written."""
    cache_dir = Path(cache_dir)
    book = load_record(cache_dir)
    r = _Run(cache_dir, projects, search=search, fetch=fetch or live_adapters(), clock=clock,
             sleep=sleep, delay=delay, max_seconds=max_seconds, max_failures=max_failures)

    rows, problem = _read_pages(r, fetch_page)
    listed = {e["case_id"]: e for e in book["review"]}
    for cid in listed:
        if r.is_open():
            r.look(cid, "review")
    for row in rows:
        if r.wanted(row.case_id, row.name) and r.is_open():
            r.look(row.case_id, "page")

    asked, answered = 0, []
    keyed = [pid for pid in r.discs if projects[pid]["key"]]
    for pid in sorted(keyed, key=lambda pid: book["asked"].get(pid, "")):
        if not r.is_open():
            break
        try:
            sleep(delay)
            entries = r.search(projects[pid]["key"])
        except Exception:
            r.failed += 1
            continue
        answered.append(pid)                    # the search raises on anything that is no case list
        found = [str(e["case_id"]) for e in entries
                 if e.get("case_id") and r.wanted(str(e["case_id"]), e.get("case_name") or "")]
        for cid in found:
            if r.is_open():
                r.look(cid, "parcel")
        if not any(r.wanted_again(cid) for cid in found):
            asked += 1                          # else it stays at the head of the next run
            book["asked"][pid] = now
    r.is_open()                                 # the last request can be the one that ends it

    joins, review = r.of("join"), r.of("review")
    over = len(joins) if len(joins) > max_joins else 0
    if over:
        review += [{**c, "reason": f"more than {max_joins} joins in one run"} for c in joins]
        joins = []
    failed: list[str] = []
    foreign = {"removed": [], "selected": [], "over_limit": False, "leftovers_removed": []}
    if apply:
        joins, failed = _join(r, joins, Path(backup_dir))
        # Offline and after the questions, so it also runs on a night when the city gave no answer. The rebuild follows,
        # and no leftover of a rejected case reaches it (rejected-case-leaves-every-layer D8).
        foreign = links.remove_foreign_cases(cache_dir, projects, limit=MAX_FOREIGN, today=now[:10],
                                             search_keys={pid: p["key"] for pid, p in projects.items()},
                                             backup_dir=Path(backup_dir) / "foreign")
    review += [e for cid, e in listed.items() if r.wanted_again(cid)]    # not read: it stays
    entry = {"case_id", "name", "project_id", "reason", "status", "applied", "latest_row"}
    review = [{**{k: v for k, v in c.items() if k in entry},
               "first_seen": listed.get(c["case_id"], {}).get("first_seen", now[:10])}
              for c in sorted(review, key=lambda c: (c["project_id"], c["case_id"]))]
    record = {
        "time": now, "projects": len(projects), "asked": asked, "page_rows": len(rows),
        "page_problem": problem, "ended_by": r.ended_by, "failed_requests": r.failed + len(failed),
        "joined": [{k: c[k] for k in ("case_id", "project_id", "source", "name", "status")} for c in joins],
        "joins_over_limit": over, "not_joined": failed,
        "closed": sorted(c["case_id"] for c in r.of("closed")),
        "stale": sorted(c["case_id"] for c in r.of("stale")),
        "foreign_removed": [f["case_id"] for f in foreign["removed"]],
        "foreign_over_limit": len(foreign["selected"]) if foreign["over_limit"] else 0,
        "leftovers_removed": [f["case_id"] for f in foreign["leftovers_removed"]]}
    if apply:
        for pid in answered:
            answers.note(links.resolve_cache_dir(cache_dir, pid), ["search"], now)
        book["runs"] = [*book["runs"], record][-KEEP_RUNS:]
        book["review"] = review
        tmp = cache_dir / (RECORD + ".tmp")
        tmp.write_text(json.dumps(book, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, cache_dir / RECORD)
    return {**record, "review": review}


def _print(rec: dict) -> None:
    print("district pages: " + (f"not used: {rec['page_problem']}" if rec["page_problem"]
                                else f"{rec['page_rows']} rows"))
    print(f"parcel search: {rec['asked']} of {rec['projects']} projects asked, "
          f"{rec['failed_requests']} failed request(s)")
    if rec["ended_by"]:
        print(f"ended early by {rec['ended_by']}; the next run starts with the projects not asked")
    for c in rec["joined"]:
        print(f"  + {c['project_id']}: {c['case_id']} ({c['source']}) {c['status']} {c['name']}")
    for c in rec["review"]:
        print(f"  ? {c['project_id']}: {c['case_id']} {c['reason']}")
    print(f"{len(rec['joined'])} joined, {len(rec['review'])} to review, {len(rec['closed'])} closed, "
          f"{len(rec['stale'])} out-of-date number(s), {len(rec['foreign_removed'])} foreign removed")
    if rec["leftovers_removed"]:
        print(f"leftover data of {len(rec['leftovers_removed'])} rejected case(s) removed: {', '.join(rec['leftovers_removed'])}")
    if rec["joins_over_limit"]:
        print(f"{rec['joins_over_limit']} cases would join, more than the limit: none joined")
    if rec["foreign_over_limit"]:
        print(f"{rec['foreign_over_limit']} foreign cases, more than {MAX_FOREIGN}: none removed; "
              "look with python scripts/remove_foreign_cases.py")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=str(ROOT / "data" / ".link_cache"))
    ap.add_argument("--payload", default=str(ROOT / "data" / "projects.json"))
    ap.add_argument("--apply", action="store_true", help="join, back up and record (default: a look)")
    ap.add_argument("--max-seconds", type=float, default=MAX_SECONDS)
    ap.add_argument("--max-joins", type=int, default=MAX_JOINS,
                    help="more joins than this in one run: none is written (default %(default)s)")
    args = ap.parse_args(argv)
    cache_dir, payload = Path(args.cache), Path(args.payload)
    if not cache_dir.is_dir() or not payload.is_file():
        print(f"no cache directory at {cache_dir} or no payload at {payload}", file=sys.stderr)
        return 1
    lock = SingleWriterLock(cache_dir.parent) if args.apply else None
    if lock:
        try:
            lock.acquire()
        except LockHeld as exc:
            print(f"LOCKED: {exc}", file=sys.stderr)
            return EXIT_LOCK_HELD
    backup_dir = cache_dir.parent / f".link_cache_backup_{time.strftime('%Y%m%d_%H%M%S')}_newcases"
    try:
        rec = run(cache_dir, load_projects(payload), apply=args.apply, backup_dir=backup_dir,
                  now=datetime.now().astimezone().isoformat(timespec="seconds"),
                  max_seconds=args.max_seconds, max_joins=args.max_joins)
    finally:
        if lock:
            lock.release()
    _print(rec)
    if not args.apply:
        print("a look: nothing written")
    elif backup_dir.is_dir():
        print(f"backup: {backup_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
