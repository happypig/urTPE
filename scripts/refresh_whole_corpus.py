#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Whole-corpus refresh, in resumable slices (refresh-whole-corpus / R).

Brings every project cache to the current state: new-case discovery (B1),
status re-derivation (B5), a cleared status kept as a value (B6), the
view-page absorb (C2), and the per-case headers (§7 4.1) — one driver, one
run, instead of five passes against a WAF-capped API.

Slices: about 100 projects each (user decision 2026-11-04). Each slice takes
the single-writer lock, writes into ``data/.link_cache/`` only, records a
checkpoint naming its finished projects, and releases the lock. A re-run
skips finished projects. The tracked datasets are emitted once, after the
last slice, by the standing ``--from-js`` path — never by this driver.

A project is finished when no source that was asked for it failed. The others are
named, are asked again by a re-run, and make the run end with exit 1. ``--reset``
starts a new pass: it moves the old checkpoint to a dated name. Give it once; a re-run
of an interrupted pass goes without it, or the pass starts from the first project again.

What a pass asks (last-asked-record): for every project the parcel search, for every case
its review dates and its header, and the permit data of every approved case that can still
change. A finished case (a 使照 date, 已完工 or 完成成果備查) skips its permit data only. The
168 list is read once in a run. With ``--national`` the linked national page is asked again
too; without it, the stored copy is read. Its content is compared and not its
資料更新日期, which moved on 27 of 30 pages on 2026-12-13 while the data moved on one.
Every skip is counted, so "not asked" never reads as "asked and empty". ``--delay`` is the
pause between any two requests, a retry included. A replay without a network on 2026-12-24
made 7,822 requests for a full pass and 8,452 with ``--national``.

Each slice runs under the coverage guard. It finds a lost flag after the writes and does not
undo them: the run stops with exit 1, the slice gets no checkpoint, and
``coverage_alerts.jsonl`` names the projects.

Single-writer rule (AGENTS.md): each slice takes ``SingleWriterLock`` over the tree
that holds the cache (``data/`` for the default cache), writes the slice and its
checkpoint, and gives the lock back. This is design D1 of the archived change
refresh-whole-corpus; the code did not take the lock until 2026-11-23, although this
docstring said it did. Holding the lock one slice at a time lets the nightly sweep or a
rebuild run in the gaps. Two writers never overlap, but a project refreshed early in a run
can change before the run ends.

On ``LockHeld`` the run stops with exit 5. The slice in hand writes nothing, the
checkpoint keeps the slices that finished, and a re-run resumes where this one stopped.
``--dry-run`` and a run with no slice left take no lock.

Besides each unit's first parcel, at most 2 of its other parcels are searched per run
(refresh-searches-every-parcel). Their limits (3 failures, 5 minutes) apply to one slice, and
a failure among them does not fail the project. After 3 failed second readings of a permit, a slice
reads no more of them; the projects that this leaves out are not finished.

Exit codes: 0 done, 1 a project failed or the guard found a loss, 5 another run holds the lock.

    python scripts/refresh_whole_corpus.py [--dry-run] [--reset] [--national] [--slice N]
        [--slices-size 100] [--delay 1.0]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe.coverage import CoverageRegression, coverage_guard  # noqa: E402
from urtpe.links import (  # noqa: E402
    CaseList168,
    HeldCases,
    ParcelSearchBudget,
    RereadBudget,
    paced,
    refresh_project,
)
from urtpe.lock import LockHeld, SingleWriterLock  # noqa: E402

CHECKPOINT = ".refresh_checkpoint.json"
EXIT_LOCK_HELD = 5  # the same code urtpe.cli returns for LockHeld

#: What the report calls the sources of the record (urtpe/answers.py).
SOURCES = {"national_page": "page", "search": "search", "national_search": "search", "dates": "header",
           "headers": "header", "permits": "permit"}


def new_report() -> dict:
    """fetched / skipped_unchanged / failed per source, failures named. Pages and searches count projects,
    headers and permits count cases, and a failure counts its project."""
    out: dict = {}
    for source in dict.fromkeys(SOURCES.values()):
        out[source] = {"fetched": 0, "skipped_unchanged": 0, "failed": 0}
        out[f"{source}_failed"] = []
    return out


def count(rep: dict, source: str, outcome: str, name: str = "") -> None:
    rep[source][outcome] += 1
    if outcome == "failed" and name:
        rep[f"{source}_failed"].append(name)


def write_checkpoint(path: Path, last_pid: str, finished: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"last_pid": last_pid, "finished": finished},
                               ensure_ascii=False), encoding="utf-8")


def read_checkpoint(path: Path) -> dict:
    if not path.is_file():
        return {"last_pid": "", "finished": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"last_pid": "", "finished": []}
    return {"last_pid": str(data.get("last_pid") or ""),
            "finished": [str(x) for x in (data.get("finished") or [])]}


def is_finished(state: dict, pid: str) -> bool:
    return pid in set(state.get("finished") or [])


def make_slices(keys: list[str], size: int = 100,
                state: dict | None = None) -> list[list[str]]:
    """Sorted keys → ~size slices; with a checkpoint, the finished prefix
    drops out (a re-run resumes from the first unfinished project)."""
    if state and state.get("finished"):
        done = set(state["finished"])
        keys = [k for k in keys if k not in done]
    return [keys[i:i + size] for i in range(0, len(keys), size)]


def set_checkpoint_aside(path: Path) -> Path | None:
    """Move the checkpoint of an earlier pass to a dated name. The caller holds the lock."""
    if not path.is_file():
        return None
    aside = path.with_name(f"{path.stem}.{datetime.now():%Y%m%dT%H%M%S}.json")
    path.rename(aside)
    return aside


def failed_sources(report: dict) -> set[str]:
    """The sources that did not answer everything that this project asked."""
    failed = {SOURCES[s] for s in report.get("not_answered") or ()}
    err = report.get("error") or ""
    if err.startswith(("search:", "168 list:", "portal title search:", "no cache")):
        failed.add("search")
    elif err.startswith("view absorb:"):
        failed.add("page")
    elif ": implementation " in err or ": rewards " in err:
        failed.add("permit")
    elif err:
        failed.add("header")
    return failed


def refresh_slice(cache_dir: Path, pids: list[str], search_keys: dict,
                  refresh_fn=None, report: dict | None = None,
                  finished: list[str] | None = None) -> dict:
    """One slice: refresh each project through the standing refresh_project (``refresh_fn``:
    tests pass doubles). The counts land in ``report``, a project without a failure in ``finished``."""
    from refresh_awaiting_caches import print_changes
    refresh_fn = refresh_fn or refresh_project
    rep = report if report is not None else new_report()
    for pid in pids:
        try:
            one = refresh_fn(cache_dir, pid, search_key=search_keys.get(pid))
        except Exception as exc:
            one = {"error": f"search: {type(exc).__name__}: {exc}"}
        print_changes(pid, one)
        failed = failed_sources(one)
        for source in sorted(failed):
            count(rep, source, "failed", name=pid)
        if one.get("error"):
            print(f"  FAILED {pid}: {one['error']}", file=sys.stderr)
        if one.get("page"):
            count(rep, "page", "fetched" if one["page"] == "read" else "skipped_unchanged")
        if "search" not in failed:
            count(rep, "search", "fetched")
        rep["header"]["fetched"] += one.get("headers_read", 0)
        rep["permit"]["fetched"] += len(one.get("implementation_refetched") or ()) + one.get("permits_reread", 0)
        rep["permit"]["skipped_unchanged"] += one.get("permits_finished", 0)
        if not failed and finished is not None:
            finished.append(pid)
    return rep


def slice_refresh(cache_dir: Path, pids: list[str], fetch_list=None, fresh_page: bool = False):
    """(refresh_fn, budgets) of one slice: the standing refresh with the slice's own limits
    and a map of held cases. The map is per slice too, because another writer can run between
    two slices."""
    budgets = ParcelSearchBudget(max_seconds=300), RereadBudget()
    held = HeldCases(cache_dir, pids)

    def refresh_fn(cache_dir, pid, search_key=None):
        return refresh_project(Path(cache_dir), pid, search_key=search_key, parcel_budget=budgets[0], held=held,
                               permit_budget=budgets[1], fetch_list=fetch_list, fresh_page=fresh_page)
    return refresh_fn, budgets


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=str(ROOT / "data" / ".link_cache"))
    ap.add_argument("--payload", default=str(ROOT / "viewer" / "projects.data.js"))
    ap.add_argument("--slices-size", type=int, default=100)
    ap.add_argument("--slice", type=int, default=None,
                    help="run only the Nth slice (0-based)")
    ap.add_argument("--delay", type=float, default=1.0,
                    help="seconds between any two requests (default %(default)s)")
    ap.add_argument("--reset", action="store_true",
                    help="start a new pass: keep the old checkpoint under a dated name and take every project")
    ap.add_argument("--national", action="store_true",
                    help="ask the national portal for each linked page again (one more request for a project)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the slice plan and stop")
    args = ap.parse_args(argv)

    text = Path(args.payload).read_text(encoding="utf-8").strip()
    doc = json.loads(text[text.index("{"):].rstrip().rstrip(";"))
    keys = sorted(p["project_id"] for p in doc.get("projects", []))

    cache_dir = Path(args.cache)
    ck = cache_dir / CHECKPOINT
    state = {} if args.reset else read_checkpoint(ck)
    slices = make_slices(keys, size=args.slices_size, state=state)
    print(f"payload projects: {len(keys)}; finished (checkpoint): "
          f"{len(state.get('finished') or [])}; slices: {len(slices)} "
          f"(size {args.slices_size})")
    if args.dry_run:
        for i, s in enumerate(slices):
            print(f"  slice {i}: {len(s)} projects  [{s[0][:30]} … {s[-1][:30]}]")
        return 0

    # the anchor search keys (the standing refresh's parcel-search input)
    sys.path.insert(0, str(ROOT / "scripts"))
    from refresh_awaiting_caches import load_search_keys
    search_keys = load_search_keys(Path(args.payload))

    if args.reset:
        try:
            with SingleWriterLock(cache_dir.parent):
                aside = set_checkpoint_aside(ck)
        except LockHeld as exc:
            print(f"[LOCKED] another run owns {cache_dir.parent}: {exc}", file=sys.stderr)
            return EXIT_LOCK_HELD
        print(f"new pass; the old checkpoint is {aside.name}" if aside else "new pass; there was no checkpoint")

    rep = new_report()
    all_finished = list(state.get("finished") or [])
    list_168 = CaseList168()
    stopped = 0
    with paced(args.delay):
        for i, s in enumerate(slices):
            if args.slice is not None and i != args.slice:
                continue
            print(f"slice {i}: {len(s)} project(s)")
            # Design D1: the lock covers one slice and its checkpoint, then is given back.
            # The lock root is the parent of the cache directory: `data/` for the default.
            try:
                lock = SingleWriterLock(cache_dir.parent).acquire()
            except LockHeld as exc:
                print(f"[LOCKED] another run owns {cache_dir.parent}: {exc}", file=sys.stderr)
                print(f"  stopped before slice {i}; the checkpoint keeps "
                      f"{len(all_finished)} finished project(s). Re-run to resume.",
                      file=sys.stderr)
                stopped = EXIT_LOCK_HELD
                break
            finished = list(all_finished)
            try:
                refresh_fn, budgets = slice_refresh(cache_dir, keys, fetch_list=list_168, fresh_page=args.national)
                with coverage_guard(cache_dir, keys):
                    refresh_slice(cache_dir, s, search_keys, refresh_fn=refresh_fn, report=rep,
                                  finished=finished)
                write_checkpoint(ck, s[-1], finished)
            except CoverageRegression as exc:
                print(f"[STOPPED] {exc}\n  slice {i} has no checkpoint, and what it wrote stays. Look at the projects "
                      f"above before the next run.", file=sys.stderr)
                stopped = 1
                break
            finally:
                lock.release()
            all_finished = finished
            for budget in budgets:
                print(f"  {budget.summary()}")
            print(f"  checkpoint: {len(all_finished)} finished")

    print("\n(page and search count projects, header and permit count cases, a failure counts its project)")
    for src in dict.fromkeys(SOURCES.values()):
        n = rep[src]
        print(f"{src}: {n['fetched']} fetched / {n['skipped_unchanged']} skipped / {n['failed']} failed")
    print(list_168.summary())
    failures = 0
    for src in dict.fromkeys(SOURCES.values()):
        for pid in rep[f"{src}_failed"]:
            failures += 1
            print(f"  FAILED {src}: {pid}")
    if stopped:
        return stopped
    if failures:
        print("\na failed project is not finished: run again without --reset to ask for it once more")
        return 1
    print("\nnext: python -m urtpe.cli --from-js viewer/projects.data.js -o data "
          "--links   (once, after the last slice)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
