#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Search the parcels of a unit that no refresh asks for, and add the cases found.

refresh-searches-every-parcel. The city lists a case under some parcels of a unit and not
under others, and the refresh reaches only the projects that await an approval. 懷生16 and
萬隆463 had none awaiting, so their missing zones would have stayed missing
(docs/portals/urotpe_api.md 10.13). This command covers every payload project.

It works in ROUNDS: one never-answered parcel of each project, then a second one, so a run
that stops early has covered many projects, and the next run finishes the round first. The second search of a unit finds most of what
its first parcel misses. What was answered is recorded in each project's
`parcel_search.json`, so the next run continues and never repeats a search.

The dry run (default) reads files only: no request, no lock, no write. With `--apply` it
takes the single-writer lock, waits `--delay` seconds before each request, copies a
`result.json` to a dated backup before it changes it, and stops at `--max-searches`,
`--max-minutes` or the third failure. A case joins on the unit rule only
(`unit_accepts_case_name`), never when another project holds it, appended after the held
ids. A held case is not read again, moved or removed: the §8 gate does not run here, because
a whole-corpus run of it would cut 5 held ids (docs/inspections/optimization.md M6).

It emits and commits nothing. After a run that added a case, rebuild in the same sitting
(the command is printed): the nightly sweep refuses to publish a payload whose caches a
person changed. Run it by day; the sweep starts at 00:30 and the cycle at 04:00.

Exit codes: 0 done or a limit was reached, 1 the third failure ended the run or an input is
missing, 5 another run holds the lock (nothing was written).

    python scripts/search_unit_parcels.py
    python scripts/search_unit_parcels.py --apply [--max-searches 600] [--max-minutes 30]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
import time
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import links  # noqa: E402
from urtpe.links import DiscoveryResult, HeldCases, ParcelSearchBudget  # noqa: E402
from urtpe.lock import LockHeld, SingleWriterLock  # noqa: E402

EXIT_LOCK_HELD = 5  # the same code urtpe.cli returns for LockHeld
REBUILD = ("python -m urtpe.cli --from-js viewer/projects.data.js -o data "
           "--viewer viewer --links")


def new_report() -> dict:
    return {"projects": 0, "parcels": 0, "no_cache": [], "no_key": [], "added": {},
            "names": {}, "no_dates": {}, "refused": {}, "held_elsewhere": {}, "errors": {}, "written": [],
            "stopped": "", "summary": "", "requests": 0, "left": 0}


def join_case(disc: DiscoveryResult, found: dict, fetch) -> None:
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
    links._join_unit_case(disc, cid, found["case_name"], header, milestones)
    status = links.refreshed_schedule(
        found["schedule"], links.schedule_from_top(header), milestones,
        header_state=links.state_of_header(header))
    if status:
        disc.case_schedules[cid] = status
    if implementation:
        disc.implementation[cid] = implementation
    if rewards:
        disc.rewards[cid] = rewards
    # The merged projection is what the emission reads (D7: derived from the cases).
    disc.taipei_milestones, disc.milestones_source = links.merged_case_dates(
        disc.city_case_ids, disc.case_milestones)


def run(cache_dir: Path, projects: dict[str, dict], backup_dir: Path, *, apply: bool = False,
        max_searches: int | None = 600, max_seconds: float | None = 1800, delay: float = 1.0,
        today: str = "", search=None, fetch_header=None, fetch_milestones=None,
        fetch_implementation=None, fetch_rewards=None, sleep=None, clock=time.monotonic) -> dict:
    """Plan (dry run) or run the rounds. Returns the run report."""
    report = new_report()
    today = today or dt.date.today().isoformat()
    sleep = sleep or time.sleep
    todo: dict[str, tuple] = {}
    for pid, project in projects.items():
        key = links.anchor_search_key(project)
        if not key:
            report["no_key"].append(pid)
            continue
        directory = links.resolve_cache_dir(cache_dir, pid)
        if not (directory / "result.json").is_file():
            report["no_cache"].append(pid)
            continue
        record = links.load_parcel_record(cache_dir, pid)
        ask = links.additional_parcels_to_ask(key[3], record, key[0], limit=None,
                                              repeat_answered=False)
        if ask:
            todo[pid] = (directory, key, record, ask)
    report["projects"] = len(todo)
    report["parcels"] = report["left"] = sum(len(ask) for *_, ask in todo.values())
    if not apply:
        return report

    def paced(fn):
        def call(cid):
            sleep(delay)
            report["requests"] += 1
            return fn(cid)
        return call
    fetch = {"header": paced(fetch_header or links.fetch_taipei_case_header_api),
             "milestones": paced(fetch_milestones or links.fetch_taipei_milestones_api),
             "implementation": paced(fetch_implementation
                                     or links.fetch_taipei_implementation_api),
             "rewards": paced(fetch_rewards or links.fetch_taipei_rewards_api)}
    budget = ParcelSearchBudget(per_project=None, max_searches=max_searches,
                                max_seconds=max_seconds, clock=clock)
    held = HeldCases(cache_dir, projects)
    # A round is counted over all runs: a project that already has n answers waits for round n.
    # The live run of 2026-12-23 stopped in round 0 with 183 of 600 projects not reached.
    done = {pid: len(record["answered"]) for pid, (_, _, record, _) in todo.items()}
    for n in range(max((done[pid] + len(ask) for pid, (*_, ask) in todo.items()), default=0)):
        for pid, (directory, key, record, ask) in todo.items():
            if not 0 <= n - done[pid] < len(ask):
                continue
            if not budget.is_open():
                break
            _one_parcel(pid, directory, key, record, ask[n - done[pid]], budget=budget, held=held,
                        search=search, fetch=fetch, sleep=sleep, delay=delay, today=today,
                        backup_dir=backup_dir, report=report)
        if not budget.is_open():
            break
    report["requests"] += budget.asked
    # `is_open` closes the budget when the last search used it up; that is an early stop
    # only when parcels are left.
    report["stopped"] = budget.closed_by if report["left"] else ""
    report["summary"] = budget.summary()
    return report


def _one_parcel(pid, directory: Path, key, record, parcel, *, budget, held, search, fetch,
                sleep, delay, today, backup_dir: Path, report) -> None:
    """Ask one parcel of one project, join what it returns, then note the answer."""
    section, _first, anchor_name, parcels, cell_section = key
    rf = directory / "result.json"
    disc = DiscoveryResult(**json.loads(rf.read_text(encoding="utf-8")))
    disc.own_parcels = disc.own_parcels or list(parcels)
    found = links.search_additional_parcels(
        disc, section, [parcel], budget=budget, project_id=pid, anchor_name=anchor_name,
        extra_sections=[cell_section], held=held, search=search, sleep=sleep, delay=delay)
    for kind in ("refused", "held_elsewhere"):
        if found[kind]:
            report[kind].setdefault(pid, {}).update(found[kind])
    for u in found["unanswered"]:
        report["errors"].setdefault(pid, []).append(f"parcel {u['parcel']}: {u['error']}")

    joined = []
    for case in found["found"]:
        started = budget.clock()
        try:
            join_case(disc, case, fetch)
        except Exception as exc:            # a stall: the case stays out, the parcel unasked
            budget.failed += 1
            report["errors"].setdefault(pid, []).append(
                f"{case['case_id']}: {type(exc).__name__}: {exc}")
            found["answered"] = []
            continue
        finally:
            budget.seconds += budget.clock() - started
        joined.append(case)
    if joined:
        backup = backup_dir / directory.name / "result.json"
        if not backup.exists():             # a later round must not replace the first state
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rf, backup)
        rf.write_text(json.dumps(asdict(disc), ensure_ascii=False, indent=2), encoding="utf-8")
        if pid not in report["written"]:
            report["written"].append(pid)
        for case in joined:
            held.add(case["case_id"], pid)
            report["added"].setdefault(pid, []).append(case["case_id"])
            if not disc.case_milestones[case["case_id"]]:
                report["no_dates"].setdefault(pid, []).append(case["case_id"])
            report["names"][case["case_id"]] = f"{case['case_name']} (parcel {case['parcel']})"
    report["left"] -= len(found["answered"])
    if found["answered"] or found["refused"]:
        links.note_parcel_answers(record, section, found, today)
        links.save_parcel_record(directory.parent, directory.name, record)


def _print(report: dict, backup_dir: Path) -> None:
    print(report["summary"])
    print(f"requests: {report['requests']}; parcels still without an answer: {report['left']}")
    print(f"added: {sum(map(len, report['added'].values()))} case(s) in "
          f"{len(report['added'])} project(s)")
    for pid, cids in report["added"].items():
        for cid in cids:
            print(f"  + {pid} {cid}: {report['names'].get(cid, '')}")
    for pid, cids in report["no_dates"].items():
        print(f"  ? {pid} joined with no dates, check by hand: {', '.join(cids)}")
    for pid, cases in report["held_elsewhere"].items():
        for cid, r in cases.items():
            print(f"  = {pid} {cid} (parcel {r['parcel']}) is held by "
                  f"{', '.join(r['holders'])}; not taken: {r['name']}")
    for pid, cases in report["refused"].items():
        for cid, r in cases.items():
            print(f"  - {pid} {cid} (parcel {r['parcel']}) refused: {r['name']}")
    for pid, errors in report["errors"].items():
        for e in errors:
            print(f"  ! {pid} not recorded, asked again later: {e}")
    if report["stopped"]:
        print(f"stopped early ({report['stopped']}); run again to continue")
    if report["written"]:
        print(f"backup: {backup_dir}")
    if report["added"]:
        print(f"next, in this sitting: {REBUILD}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=str(ROOT / "data" / ".link_cache"))
    ap.add_argument("--payload", default=str(ROOT / "data" / "projects.json"))
    ap.add_argument("--apply", action="store_true",
                    help="search live and write the caches (default: dry run, no request)")
    ap.add_argument("--max-searches", type=int, default=600)
    ap.add_argument("--max-minutes", type=float, default=30)
    ap.add_argument("--delay", type=float, default=1.0, help="seconds before each request")
    args = ap.parse_args(argv)

    cache_dir, payload = Path(args.cache), Path(args.payload)
    for path, ok in ((cache_dir, cache_dir.is_dir()), (payload, payload.is_file())):
        if not ok:
            print(f"not found: {path}", file=sys.stderr)
            return 1
    doc = json.loads(payload.read_text(encoding="utf-8"))
    projects = {p["project_id"]: p for p in doc["projects"]}
    backup_dir = cache_dir.parent / f".link_cache_backup_{time.strftime('%Y%m%d_%H%M%S')}_unitparcels"

    if not args.apply:
        report = run(cache_dir, projects, backup_dir)
        print(f"dry run: {report['parcels']} parcel(s) without an answer in "
              f"{report['projects']} project(s) of {len(projects)} (no request issued)")
        for kind in ("no_cache", "no_key"):
            if report[kind]:
                print(f"skipped, {kind.replace('_', ' ')}: {', '.join(report[kind])}")
        return 0

    try:
        lock = SingleWriterLock(cache_dir.parent).acquire()
    except LockHeld as exc:
        print(f"[LOCKED] another run owns {cache_dir.parent}: {exc}", file=sys.stderr)
        return EXIT_LOCK_HELD
    try:
        report = run(cache_dir, projects, backup_dir, apply=True,
                     max_searches=args.max_searches, max_seconds=args.max_minutes * 60,
                     delay=args.delay)
    finally:
        lock.release()
    _print(report, backup_dir)
    return 1 if report["stopped"] == "failures" else 0


if __name__ == "__main__":
    sys.exit(main())
