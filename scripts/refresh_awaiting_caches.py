#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refresh the link caches whose cases were awaiting approval when last written.

A project cache is written once and returned on every later emission without
re-fetching, so a case approved after that moment never reaches the payload:
`_match_case_by_date` finds no matching case, the per-node attach falls to the
positional fallback (`city_case_ids[0]`), and the node wears the wrong case —
which then drives the graph's row order (measured on 通化段四小段-336,
refresh-awaiting-approval-caches).

This pass re-fetches ONLY the projects whose cached cases carry an
application-for-approval date and no approval date — the state a case is in
between applying and receiving approval. Measured 2026-11-02: 21 of 726 projects.
Every other cached field is preserved.

Single-writer rule (AGENTS.md): this pass takes `SingleWriterLock` over the tree that
holds the cache (`data/` for the default cache), the lock `urtpe.cli` and the nightly sweep
take. It used to ask the operator not to run beside an ingestion or a sweep, and nothing
enforced that (optimization board, A1). The sweep holds the lock for hours on a night with
candidates.

Order of a run (A2): select the candidates offline, with no lock and no network. A run with
nothing to do, or `--dry-run`, ends there and takes no lock, so a no-op never collides with
a writer. Otherwise the lock is taken and the candidates are chosen again, because another
writer may have changed the cache between the first look and the lock.

Each unit's first parcel is searched as before. `--extra-parcels N` searches up to N of its
other parcels too (refresh-searches-every-parcel), because the city lists some cases under those
only. The default is 0 on the user's word (2026-12-23; optimization board, step 5f): the cycle
publishes with no person looking, and this script selects few of the projects that miss a case (1
of the 8 that scripts/search_unit_parcels.py found on 2026-12-23).
A failed search of one of THOSE is printed and
does not set the exit code, and after 3 failures or 5 minutes the run asks for no more of them:
this script is a step of the daily cycle, which stops at the first non-zero exit.

The 開工 and 使照 data of a case is read again while the case can still change (last-asked-record):
178 more requests on a gazette night, counted offline on 2026-12-24. The same rule holds: a failed
second reading is printed and does not set the exit code, and after 3 failures or 5 minutes the run
reads no more of them.

Exit codes: 0 done, 1 a project failed or the cache directory is missing, 5 another run
holds the lock (the code `urtpe.cli` returns for `LockHeld`; nothing was written).

    python scripts/refresh_awaiting_caches.py [--dry-run] [--extra-parcels N]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe.links import (  # noqa: E402
    CaseList168,
    HeldCases,
    ParcelSearchBudget,
    RereadBudget,
    anchor_search_key,
    cached_cases_awaiting_approval,
    foreign_reason,
    refresh_project,
    remove_foreign_cases,
    resolve_cache_dir,
)
from urtpe.lock import LockHeld, SingleWriterLock  # noqa: E402

EXIT_LOCK_HELD = 5  # the same code urtpe.cli returns for LockHeld

# The limits of the additional parcel searches, inside the cycle's 1,800 s step (design D6).
MAX_FAILURES = 3
MAX_SECONDS = 300
PERMIT_SECONDS = 300        # and of the second readings of held permits
# 0 is final (the user, 2026-12-23): 631 searches of second and third additional parcels found no
# missed case (urotpe_api.md §10.14). The other callers use links.EXTRA_PARCELS_PER_RUN.
EXTRA_PARCELS = 0
# remove-foreign-cases D5: the nine cases of 2026-12-23 took two years to collect. More than
# this in one run is a fault of the rule or of a parcel list, and a person must look.
MAX_FOREIGN = 10


def select_candidates(cache_dir: Path, payload_keys: dict | None = None) -> list[str]:
    """Projects whose cached cases await an approval — no API call needed.

    B4 (Batch C): a cache dir whose project is absent from the emitted payload
    has no anchor 地段/地號 to search with, so the refresh could only report it
    "not searched" — every run, forever. When ``payload_keys`` is given, such a
    dir is skipped here and named once by :func:`stranded_dirs` instead.
    """
    out: list[str] = []
    for entry in sorted(cache_dir.iterdir()):
        rf = entry / "result.json"
        if not rf.is_file():
            continue
        try:
            data = json.loads(rf.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        pid = str(data.get("project_id") or entry.name)
        if payload_keys is not None and pid not in payload_keys:
            continue
        # refresh-case-status D5: a case closed without approval is no reason to
        # re-fetch, so the cached statuses go to the selector too.
        # supersede-headerless-cases D5: a 無-header or superseded case is no
        # reason either.
        if cached_cases_awaiting_approval(data.get("case_milestones"),
                                          data.get("case_schedules"),
                                          data.get("case_headers"),
                                          data.get("superseded_by")):
            out.append(pid)
    return out


def stranded_dirs(cache_dir: Path, payload_keys: dict) -> list[str]:
    """Cache dirs whose project_id is absent from the payload (B4). Named once
    per run so a moved identity is visible; never silently dropped."""
    out: list[str] = []
    for entry in sorted(cache_dir.iterdir()):
        rf = entry / "result.json"
        if not rf.is_file():
            continue
        try:
            data = json.loads(rf.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        pid = str(data.get("project_id") or entry.name)
        if pid not in payload_keys:
            out.append(pid)
    return out


def load_search_keys(payload: Path) -> dict[str, tuple]:
    """{project_id: (section, first parcel, anchor 案名, every parcel, 地號 cell's section)}
    from the emitted payload (`anchor_search_key`).

    supersede-headerless-cases D4: the same inputs discovery searched with — the
    anchor record's 地段, first 地號 and 案名 (which corroborates a named-area
    case). Read, never parsed from project_id: the id churns and 6 do not parse.
    """
    if not payload.is_file():
        return {}
    text = payload.read_text(encoding="utf-8").strip()
    doc = json.loads(text[len("window.PROJECTS ="):].rstrip().rstrip(";"))
    keys = {p["project_id"]: anchor_search_key(p) for p in doc.get("projects", [])}
    return {pid: key for pid, key in keys.items() if key}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=str(ROOT / "data" / ".link_cache"))
    ap.add_argument("--payload", default=str(ROOT / "viewer" / "projects.data.js"),
                    help="emitted payload the anchor search keys are read from")
    ap.add_argument("--dry-run", action="store_true",
                    help="list the candidates and stop")
    ap.add_argument("--extra-parcels", type=int, default=EXTRA_PARCELS,
                    help="other parcels to search per project (default %(default)s, 0 = none)")
    args = ap.parse_args(argv)

    cache_dir = Path(args.cache)
    if not cache_dir.is_dir():
        print(f"no cache directory at {cache_dir}", file=sys.stderr)
        return 1

    # A2: look offline first. No lock, no network.
    keys = load_search_keys(Path(args.payload))
    candidates = select_candidates(cache_dir, payload_keys=keys)
    stranded = stranded_dirs(cache_dir, keys)
    print(f"candidates (a case awaits approval): {len(candidates)}")
    if stranded:
        print(f"stranded cache dirs (project absent from the payload, skipped): {len(stranded)}")
        for pid in stranded:
            print(f"  {pid}")
    if args.dry_run:
        for pid in candidates:
            print(f"  {pid}")
        return 0
    if not candidates:
        return 0

    # A1: the cache is durable state; one writer at a time. The lock root is the parent of
    # the cache directory: `data/` for the default, the tree `urtpe.cli -o data` locks.
    try:
        lock = SingleWriterLock(cache_dir.parent).acquire()
    except LockHeld as exc:
        print(f"[LOCKED] another run owns {cache_dir.parent}: {exc}", file=sys.stderr)
        return EXIT_LOCK_HELD
    try:
        # Another writer may have changed the cache while this run started.
        keys = load_search_keys(Path(args.payload))
        candidates = select_candidates(cache_dir, payload_keys=keys)
        return _refresh(cache_dir, keys, candidates, args.extra_parcels)
    finally:
        lock.release()


def print_changes(pid: str, report: dict) -> None:
    """One line for each thing that the refresh of a project changed or could not learn."""
    for u in report.get("updated") or []:
        print(f"  {pid}\n    {u['case_id']}: {u['was'] or '(none)'} -> {u['核定日期']}")
    # refresh-case-status-and-drop-withdrawn-fields: each status change names
    # the header NAME it came from; each dropped date and each kept
    # approval-date conflict is printed — the effect must be auditable.
    for c in report.get("status_changes") or []:
        print(f"  {pid}: status {c['case_id']}: {c['was'] or '(none)'} -> "
              f"{c['now'] or '(cleared)'}  [NAME {c['name'] or '(empty)'}]")
    for r in report.get("removed") or []:
        print(f"  {pid}: removed {r['case_id']} {r['label']} {r['was']} "
              f"(no longer on the platform)")
    for r in report.get("conflicts") or []:
        print(f"  {pid}: CONFLICT {r['case_id']} {r['label']} {r['was']} "
              f"absent from the platform reply; kept")
    for c in report.get("page_changes") or []:
        print(f"  {pid}: national page: {c['label']}: {c['was'] or '(none)'} -> {c['now'] or '(gone)'}")
    if report.get("page_added"):
        print(f"  {pid}: ADDED {', '.join(report['page_added'])}, named by the national page; the next refresh reads "
              "its header and permit")
    for c in report.get("permit_changes") or []:
        print(f"  {pid}: permit {c['case_id']}: {c['label']} {c['was'] or '(none)'} -> {c['now'] or '(gone)'}")
    if report.get("not_answered"):
        print(f"  {pid}: no complete answer for {', '.join(report['not_answered'])}")
    if report.get("not_searched"):
        print(f"  {pid}: not searched (no anchor 地段/地號 in the payload)")
    for a in report.get("added") or []:
        under = f" under parcel {a['parcel']}" if a.get("parcel") else ""
        print(f"  {pid}: ADDED {a['case_id']}{under} [{a['schedule'] or '(no status)'}] "
              f"[NAME {a['name'] or '(empty)'}]")
    for sp in report.get("superseded") or []:
        diff = ", ".join(sp.get("differs") or []) or "none"
        print(f"  {pid}: superseded {sp['case_id']} -> {sp['by']} "
              f"(header 無, re-filed; dates that differ: {diff})")
    if report.get("no_successor"):
        print(f"  {pid}: header 無, no successor found: {', '.join(report['no_successor'])}")
    if report.get("ambiguous"):
        print(f"  {pid}: header 無, ambiguous successor: {', '.join(report['ambiguous'])}")
    if report.get("closed"):
        print(f"  {pid}: closed without approval: {', '.join(report['closed'])}")
    if report.get("still_awaiting"):
        print(f"  {pid}: still awaiting approval: {', '.join(report['still_awaiting'])}")


def _remove_foreign(cache_dir: Path, keys: dict) -> None:
    """A case the searches let in although it is another project's leaves on the same run
    (remove-foreign-cases D4), and so does a case of another section (guard-compares-section).
    A finding for a person is never a failure of the step."""
    rep = remove_foreign_cases(cache_dir, keys, search_keys=keys, limit=MAX_FOREIGN)
    for f in rep["leftovers_removed"]:      # decided by an earlier run, so no limit applies
        print(f"  {f['holder']}: {f['case_id']} was rejected before; leftover data removed ({', '.join(f['layers'])})")
    if rep["over_limit"]:
        print(f"{len(rep['selected'])} foreign case(s) selected, more than {MAX_FOREIGN}: none removed; "
              "look with python scripts/remove_foreign_cases.py")
        return
    for f in rep["removed"]:
        print(f"  {f['holder']}: {f['case_id']} {foreign_reason(f['owner'])}; removed")
    print(f"{len(rep['removed'])} foreign case(s) removed")


def _refresh(cache_dir: Path, keys: dict, candidates: list[str],
             extra_parcels: int = EXTRA_PARCELS) -> int:
    """Re-fetch each candidate. The caller holds the lock."""
    failures = 0
    budget = ParcelSearchBudget(per_project=extra_parcels, max_failures=MAX_FAILURES,
                                max_seconds=MAX_SECONDS)
    held = HeldCases(cache_dir, keys)
    permits = RereadBudget(max_failures=MAX_FAILURES, max_seconds=PERMIT_SECONDS)
    list_168 = CaseList168()
    totals = {"updated": 0, "status_changes": 0, "removed": 0, "conflicts": 0,
              "closed": 0, "still_awaiting": 0, "added": 0, "superseded": 0,
              "no_successor": 0, "ambiguous": 0}
    not_searched = 0
    for pid in candidates:
        report = refresh_project(cache_dir, pid, search_key=keys.get(pid),
                                 parcel_budget=budget, held=held, permit_budget=permits,
                                 fetch_list=list_168)
        # Printed before the failure check: what a search did not answer is worth a line
        # even when the project fails afterwards. It is never a failure by itself.
        more = report.get("parcel_search") or {}
        for u in more.get("unanswered") or []:
            print(f"  {pid}: parcel {u['parcel']} not answered ({u['error']}); asked again later")
        for cid, r in (more.get("refused") or {}).items():
            print(f"  {pid}: refused {cid} under parcel {r['parcel']}: {r['name']}")
        for cid, r in (more.get("held_elsewhere") or {}).items():
            print(f"  {pid}: {cid} under parcel {r['parcel']} is held by "
                  f"{', '.join(r['holders'])}; not taken")
        for k in report.get("permits_kept") or []:
            print(f"  {pid}: permit of {k['case_id']} kept as it was ({k['why']})")
        if report.get("error"):
            failures += 1
            print(f"  FAILED {pid}: {report['error']}", file=sys.stderr)
            continue
        for key in totals:
            totals[key] += len(report.get(key) or [])
        print_changes(pid, report)
        not_searched += bool(report.get("not_searched"))

    print(f"\n{len(candidates)} project(s); {totals['updated']} approval date(s) updated; "
          f"{totals['status_changes']} status change(s); {totals['removed']} date(s) removed; "
          f"{totals['conflicts']} conflict(s); {totals['closed']} case(s) closed without "
          f"approval; {totals['still_awaiting']} case(s) still awaiting; "
          f"{totals['added']} case(s) added by search; {totals['superseded']} superseded; "
          f"{totals['no_successor']} 無 without successor; {totals['ambiguous']} ambiguous; "
          f"{not_searched} not searched; {failures} failure(s)")
    print(budget.summary() if extra_parcels else
          "additional parcels: off (first parcel only; --extra-parcels N asks for more)")
    print(permits.summary())
    print(list_168.summary())
    _remove_foreign(cache_dir, keys)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
