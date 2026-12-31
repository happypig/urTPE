"""Take a case out of a project that holds it by mistake.

remove-foreign-cases (optimization board, step 5j). The city's parcel search answers for a
piece of land, so a unit that was split from a larger one gets the larger one's cases:
大龍段一小段265-7 showed 核定日期 2026/11/10 of 265地號等30筆 instead of its own 2012/04/26. The
rule (`urtpe.links.foreign_holdings`) needs three things: the name does not fit this project,
this project's national page does not name the case, and a proof. The proof is another payload
project that holds the case and fits its name, or a name that stands in another section
(guard-compares-section, board step 7g: 文林段四小段176 held two cases of 振興段四小段176, which no
project holds yet). The removal is recorded in `foreign_cases`, so no later search adds the case
again.

The daily refresh applies the same rule at its end, up to ten cases. This command is for a
look (the default issues no request and writes nothing) and for more than ten. With `--apply`
it takes the single-writer lock and copies each `result.json` it changes into a dated backup
directory first. It emits and commits nothing: rebuild in the same sitting, by day.

    python scripts/remove_foreign_cases.py
    python scripts/remove_foreign_cases.py --apply
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe.links import anchor_search_key, foreign_reason, remove_foreign_cases  # noqa: E402
from urtpe.lock import LockHeld, SingleWriterLock  # noqa: E402

EXIT_LOCK_HELD = 5  # the same code urtpe.cli returns for LockHeld


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=str(ROOT / "data" / ".link_cache"))
    ap.add_argument("--payload", default=str(ROOT / "data" / "projects.json"))
    ap.add_argument("--apply", action="store_true", help="change the caches (default: only list the cases)")
    args = ap.parse_args(argv)
    cache_dir = Path(args.cache)
    if not cache_dir.is_dir():
        print(f"no cache directory at {cache_dir}", file=sys.stderr)
        return 1
    keys = {p["project_id"]: anchor_search_key(p)
            for p in json.loads(Path(args.payload).read_text(encoding="utf-8"))["projects"]}
    lock = SingleWriterLock(cache_dir.parent) if args.apply else None
    if lock:
        try:
            lock.acquire()
        except LockHeld as exc:
            print(f"LOCKED: {exc}", file=sys.stderr)
            return EXIT_LOCK_HELD
    backup_dir = cache_dir.parent / f".link_cache_backup_{time.strftime('%Y%m%d_%H%M%S')}_foreigncases"
    try:
        report = remove_foreign_cases(cache_dir, keys, search_keys=keys, apply=args.apply, backup_dir=backup_dir)
    finally:
        if lock:
            lock.release()
    for f in report["selected"]:
        print(f"  {f['holder']}: {f['case_id']} {foreign_reason(f['owner'])}: {f['name']}")
    for f in report["leftovers"]:
        print(f"  {f['holder']}: {f['case_id']} left the project before, and its data is still there: {', '.join(f['layers'])}")
    if not args.apply:
        print(f"{len(report['leftovers'])} rejected case(s) with leftover data")
        print(f"dry run: {len(report['selected'])} foreign case(s); nothing written")
        return 0
    print(f"{len(report['removed'])} foreign case(s) removed")
    print(f"{len(report['leftovers_removed'])} rejected case(s) with leftover data cleaned")
    if report["removed"] or report["leftovers_removed"]:
        print(f"backup: {backup_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
