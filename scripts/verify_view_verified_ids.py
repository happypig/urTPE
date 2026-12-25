#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify view-verified case ids by the city's own case name (§8 viewer-UX wave 3b).

The national view page's 相關連結 assertion was treated as unconditional, so
case ids of OTHER projects entered caches as view-verified and rendered as
nameless 孤 anchors carrying the other project's 建照 / 開工 dates — measured:
10202065 (中山254), 09511211 (大安557, shape B), 09807161 (大安龍泉169),
09608220 (信義犁和102, its own case since the ledger merged 犁和165 into it on
2026-11-13); docs/viewer/viewer-UX.md §8, inspection board B7+B8.

This pass runs on the cache of every payload project that holds
``view_verified_case_ids`` — the defect does not depend on the awaiting state —
under the single-writer lock, in two stages. A folder outside the payload is
skipped and counted. In an offline replay of 2026-12-25, 24 of them took 192
requests, and two became the source of cases that the unit had always held.

1. ``refresh_project`` per cache: re-fetches each case's header (harvesting
   CASE_NAME into ``case_case_names``), then the in-refresh gate decides every
   view-verified id by the §8 decision-1 table.
2. ``offer_rejected_ids`` over the run's rejections: a rejected id whose
   city-name land core matches exactly one other project of the payload joins
   that cache (append-only), ``adopted_from_view`` recorded on the target, the
   rejection backfilled on the source. Zero or multiple matches: no move (never
   guess). A cache folder outside the payload never receives an id.

The run report names every rejected id, every offer, every id that was not
offered because only a folder outside the payload fits or because two projects
fit, and every label error — a rejection that vanished silently would read as a
complete dataset.

Single-writer rule (AGENTS.md): do not run this while an ingestion or another
sweep owns the cache. Back up the cache dir first:
``cp -r data/.link_cache data/.link_cache_backup_<stamp>_viewgate``.

    python scripts/verify_view_verified_ids.py [--payload data/projects.json] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe.lock import SingleWriterLock, LockHeld  # noqa: E402
from urtpe.links import offer_rejected_ids, refresh_project, resolve_cache_dir  # noqa: E402


def select_candidates(cache_dir: Path, project_ids: list[str]) -> tuple[list[str], list[str]]:
    """The caches holding view-verified ids, the §8 gate's input set: those of the payload's
    projects, and the folders outside the payload, which the run skips. A project whose cache
    still stands in the folder of its former identity is one of the first."""
    current = {resolve_cache_dir(cache_dir, pid).name for pid in project_ids}
    out: list[str] = []
    skipped: list[str] = []
    for entry in sorted(cache_dir.iterdir()):
        rf = entry / "result.json"
        if not rf.is_file():
            continue
        try:
            data = json.loads(rf.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("view_verified_case_ids"):
            (out if entry.name in current else skipped).append(str(data.get("project_id") or entry.name))
    return out, skipped


def collect_rejections(cache_dir: Path, pids: list[str]) -> dict[str, dict[str, str]]:
    """{source_pid: {case_id: city_case_name}} from the refreshed caches."""
    out: dict[str, dict[str, str]] = {}
    for pid in pids:
        rf = cache_dir / pid / "result.json"
        try:
            data = json.loads(rf.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        rejected = data.get("view_rejected") or {}
        names = data.get("case_case_names") or {}
        for cid, rec in rejected.items():
            # the offer matches on the CITY name, which the refresh persisted;
            # a rejection recorded before the name was harvested has none.
            if rec.get("shape") in ("A", "B") and names.get(cid):
                out.setdefault(pid, {})[cid] = names[cid]
    return out


def payload_project_ids(payload: Path) -> list[str]:
    """The payload's project ids. Raises when it cannot be read or names none: every
    rejection would then read as a case without an owner (offer-pool-payload-only D4)."""
    ids = [p["project_id"] for p in json.loads(payload.read_text(encoding="utf-8"))["projects"]]
    if not ids:
        raise ValueError("it holds no project")
    return ids


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=str(ROOT / "data" / ".link_cache"))
    ap.add_argument("--payload", default=str(ROOT / "data" / "projects.json"),
                    help="the emitted payload; only its projects are verified and can receive a rejected case")
    ap.add_argument("--delay", type=float, default=1.0,
                    help="seconds between projects (the WAF cap)")
    ap.add_argument("--dry-run", action="store_true",
                    help="list the candidates and stop")
    args = ap.parse_args(argv)

    cache_dir = Path(args.cache)
    if not cache_dir.is_dir():
        print(f"no cache directory at {cache_dir}", file=sys.stderr)
        return 1

    def select() -> tuple[list[str], list[str]] | None:
        """(the payload's projects, the candidates), or None when the payload cannot be read."""
        try:
            project_ids = payload_project_ids(Path(args.payload))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"cannot read the projects of the payload {args.payload}: "
                  f"{type(exc).__name__}: {exc}", file=sys.stderr)
            return None
        candidates, skipped = select_candidates(cache_dir, project_ids)
        print(f"candidates (caches holding view-verified ids): {len(candidates)}; "
              f"{len(skipped)} folder(s) outside the payload skipped")
        return project_ids, candidates

    if args.dry_run:
        selected = select()
        for pid in selected[1] if selected else ():
            print(f"  {pid}")
        return 0 if selected else 1

    lock = SingleWriterLock(cache_dir.parent)
    try:
        lock.acquire()
    except LockHeld as exc:
        print(f"LOCKED: {exc}", file=sys.stderr)
        return 5
    try:
        selected = select()  # under the lock, so no ingest replaces the payload during the run
        if selected is None:
            return 1
        project_ids, candidates = selected
        failures = 0
        rejected_ids: list[str] = []
        label_errors: list[str] = []
        not_confirmed: list[str] = []
        for i, pid in enumerate(candidates):
            if i:
                time.sleep(args.delay)
            report = refresh_project(cache_dir, pid)
            if report.get("error"):
                failures += 1
                print(f"  FAILED {pid}: {report['error']}", file=sys.stderr)
                continue
            for cid in report.get("view_rejected_ids") or []:
                rec = "?"
                try:
                    rec = (json.loads(
                        (cache_dir / pid / "result.json").read_text(encoding="utf-8")
                    )["view_rejected"][cid]["reason"])
                except (OSError, ValueError, KeyError):
                    pass
                rejected_ids.append((pid, cid, rec))
                print(f"  {pid}: REJECTED {cid} — {rec}")
            for cid in report.get("view_label_errors") or []:
                label_errors.append((pid, cid))
                print(f"  {pid}: LABEL ERROR (accepted) {cid} — the 相關連結 label "
                      f"names another project; the city's own case name matches")
            for cid in report.get("view_not_confirmed") or []:
                not_confirmed.append((pid, cid))
                print(f"  {pid}: NOT CONFIRMED {cid} — no city case name; the id stays")

        # ── the offer step: move each rejection to its owning project ──────
        outside: dict[tuple[str, str], dict[str, str]] = {}
        ambiguous: dict[tuple[str, str], list[str]] = {}
        moves = offer_rejected_ids(cache_dir, collect_rejections(cache_dir, candidates),
                                   project_ids, outside_out=outside, ambiguous_out=ambiguous)
        for src, target, cid in moves:
            print(f"  OFFERED {cid}: {src} -> {target} (adopted_from_view recorded)")
        for (src, cid), folders in outside.items():
            named = "; ".join(f"{folder} (a former identity of {now})" if now else folder
                              for folder, now in folders.items())
            print(f"  NOT OFFERED {cid}: rejected by {src}; only a cache folder outside "
                  f"the payload fits: {named}")
        for (src, cid), fitting in ambiguous.items():
            named = "; ".join(f"{pid} (the source itself, by its former identity)" if pid == src else pid
                              for pid in fitting)
            print(f"  NOT OFFERED {cid}: rejected by {src}; {len(fitting)} projects fit, "
                  f"and the step does not choose: {named}")

        print(f"\n{len(candidates)} project(s) verified; {len(rejected_ids)} rejection(s); "
              f"{len(moves)} offer(s); {len(outside) + len(ambiguous)} not offered "
              f"(only a folder outside the payload fits: {len(outside)}, two or more projects "
              f"fit: {len(ambiguous)}); {len(label_errors)} label error(s) accepted; "
              f"{len(not_confirmed)} not confirmed; {failures} failure(s)")
        return 1 if failures else 0
    finally:
        lock.release()


if __name__ == "__main__":
    sys.exit(main())
