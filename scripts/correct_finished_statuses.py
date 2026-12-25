"""Give each finished case the status that its held header states.

finished-case-status (optimization board, step 8i). Until 2026-12-25 the rule read 完成成果備查 as 施工中 and had no
word for 已完工, so 557 of 563 finished cases had the wrong status or none. The refresh corrects a case when it reads the
header again, but the job of a gazette night asks only the projects that wait for an approval. The headers are in the
cache, so this command needs no request.

The default writes nothing. With `--apply` it takes the single-writer lock and copies each `result.json` that it changes
into a dated backup directory first. It emits and commits nothing: rebuild in the same sitting, by day.

    python scripts/correct_finished_statuses.py
    python scripts/correct_finished_statuses.py --apply
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe.links import correct_finished_statuses  # noqa: E402
from urtpe.lock import run_exclusive  # noqa: E402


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
    backup_dir = cache_dir.parent / f".link_cache_backup_{time.strftime('%Y%m%d_%H%M%S')}_finishedstatus"

    def work() -> int:
        projects = [p["project_id"] for p in json.loads(Path(args.payload).read_text(encoding="utf-8"))["projects"]]
        report = correct_finished_statuses(cache_dir, projects, apply=args.apply, backup_dir=backup_dir)
        found = report["selected"]
        for f in found:
            print(f"  {f['case_id']} {f['was'] or '(none)'} -> {f['now']}: {f['project']}")
        for (was, now), n in Counter((f["was"], f["now"]) for f in found).most_common():
            print(f"{was or '(none)'} -> {now}: {n}")
        projects_n = len({f["project"] for f in found})
        print(f"{len(found)} finished case(s) in {projects_n} project(s) " +
              ("corrected" if args.apply else "have another status than their header; nothing written"))
        if args.apply and found:
            print(f"backup: {backup_dir}")
        for u in report["unread"]:
            print(f"NOT READ: {u['project']}: {u['error']}", file=sys.stderr)
        return 1 if report["unread"] else 0

    return run_exclusive(cache_dir.parent, work) if args.apply else work()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
