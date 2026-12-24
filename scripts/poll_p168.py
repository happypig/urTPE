#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Poll the city's 168 fast-track case list, and detect a change by hash.

Acquisition only. This NEVER ingests and NEVER writes `data/.link_cache/` —
the same rule the gazette poller follows (AGENTS.md: "Acquisition is separate
from ingestion").

What it does:
  - fetches the 168 list (`Get_project168.ashx`) — one request, sized by the
    `TotalCount` the endpoint reports (its paging is broken: with
    `pageSize=50` each page advances by exactly ONE row, so a paged walk
    gathers 90 of the 466 rows in 40 requests);
  - writes a snapshot under `urtpe-gazettes/p168_snapshots/`, named by the
    content hash;
  - compares the hash with the previous snapshot's, and reports whether the
    list CHANGED.

Change detection is by content hash, never by the platform's timestamp — the
same rule the gazette poller follows.

    python scripts/poll_p168.py [--archive-root PATH] [--dry-run] [--json]

Result and failure record (optimization board, A3). `--json` prints one object whose
`status` is `first_seen`, `changed`, `unchanged` or `failed`; the keys it already had are
kept. A failed check (an empty list, or an archive write that raised) prints a `failed`
object on stdout, appends a `failed` row to `p168_log.jsonl`, and leaves `p168_state.json`
alone, so the last good hash survives. The row's `cause` carries the underlying error —
the exception the adapter recorded, or "empty list, no exception" when the endpoint
answered but returned nothing usable (the 12-03~05 2026 empty-list failures left three
stopped cycles that could not be diagnosed from the log alone). A dry run writes no row.
A failing log write never hides the failure. Exit code: 1 for a failed check, 0 otherwise.

The snapshot and the state are replaced in one step (openspec poll-168-not-fatal). The cycle goes on
after a failed poll, and `post_ingest_check.py` then reads the last good ones in the same run. A
file that a kill or a full disk cut in the middle would stop that check, and with it the gazette.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import urtpe.links as links
from urtpe.links import fetch_taipei_168_list_api  # noqa: E402

SNAPSHOT_DIRNAME = "p168_snapshots"
STATE_NAME = "p168_state.json"
LOG_NAME = "p168_log.jsonl"


def _archive_root(arg: str | None) -> Path:
    if arg:
        return Path(arg)
    from urtpe.archive import DEFAULT_ARCHIVE_ROOT
    return Path(DEFAULT_ARCHIVE_ROOT)


def _canonical(rows: list[dict]) -> str:
    """The list's canonical form: the rows as they are, sorted by case id.

    The sort makes the hash a property of the CONTENT, not of the order the
    endpoint happened to return.
    """
    return json.dumps(sorted(rows, key=lambda r: str(r.get("case_id") or "")),
                      ensure_ascii=False, sort_keys=True)


def _replace(path: Path, text: str) -> None:
    """Write beside the file, then replace it. A write that breaks off keeps the old file."""
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def _fail(args, log_path: Path, error: str, text: str | None = None,
          cause: str | None = None) -> int:
    """Report a failed check, record it, keep the last good state, and return 1."""
    out = {
        "status": "failed",
        "error": error,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dry_run": bool(args.dry_run),
    }
    if cause:
        # The 12-03~05 2026 failures (three stopped cycles) could not be diagnosed
        # from the log alone: the adapter swallowed the exception and the row held
        # only the coarse message. The cause is what makes the next one readable.
        out["cause"] = cause
    if not args.dry_run:
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(out, ensure_ascii=False) + "\n")
        except OSError:
            pass            # a failing log write must never hide the failure it records
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(text or "[WARN] the 168 check failed: %s" % error, file=sys.stderr)
    return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archive-root", default=None,
                    help="archive directory (default: the configured archive root)")
    ap.add_argument("--dry-run", action="store_true",
                    help="report whether the list changed without writing a snapshot")
    ap.add_argument("--json", action="store_true", help="print the outcome as JSON")
    args = ap.parse_args(argv)

    root = _archive_root(args.archive_root)
    snap_dir = root / SNAPSHOT_DIRNAME
    state_path = root / STATE_NAME
    log_path = root / LOG_NAME

    try:
        rows = fetch_taipei_168_list_api()
    except Exception as exc:
        # fetch_taipei_168_list_api catches per-page exceptions itself and returns
        # [] only when every page failed; an escape here is a failure it does not
        # catch (an archive-level error, a import-time failure). Record it as-is.
        return _fail(args, log_path,
                     "the 168 list came back empty — the fetch failed or the endpoint "
                     "changed: %s" % exc,
                     text="[WARN] the 168 list came back empty — the fetch failed or "
                          "the endpoint changed: %s" % exc,
                     cause="%s: %s" % (type(exc).__name__, exc))
    if not rows:
        detail = links.LAST_TAIPEI_API_ERROR or "empty list, no exception (an error body or a changed schema)"
        return _fail(args, log_path,
                     "the 168 list came back empty — the fetch failed or the endpoint "
                     "changed: %s" % detail,
                     text="[WARN] the 168 list came back empty — the fetch failed or the "
                          "endpoint changed: %s" % detail,
                     cause=detail)
    body = _canonical(rows)
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()

    previous = ""
    if state_path.is_file():
        try:
            previous = json.loads(state_path.read_text(encoding="utf-8")).get("sha256", "")
        except (json.JSONDecodeError, OSError):
            previous = ""
    changed = bool(previous) and previous != digest

    out = {
        "status": "first_seen" if not previous else "changed" if changed else "unchanged",
        "rows": len(rows),
        "sha256": digest,
        "previous_sha256": previous,
        "changed": changed,
        "first_seen": not previous,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dry_run": bool(args.dry_run),
    }

    if not args.dry_run:
        try:
            snap_dir.mkdir(parents=True, exist_ok=True)
            snap = snap_dir / f"p168-{digest[:16]}.json"
            if not snap.is_file():
                _replace(snap, json.dumps(rows, ensure_ascii=False, indent=1))
            _replace(state_path, json.dumps(out, ensure_ascii=False, indent=2))
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(out, ensure_ascii=False) + "\n")
        except OSError as exc:
            return _fail(args, log_path, "archive write failed: %s: %s"
                         % (type(exc).__name__, exc))
        out["snapshot"] = str(snap)

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print("168 list check: %d rows" % out["rows"])
        print("  sha256 : %s" % digest[:16])
        if out["first_seen"]:
            print("  status : first snapshot (no previous hash to compare)")
        elif changed:
            print("  status : CHANGED — the list moved since the last check")
        else:
            print("  status : unchanged")
        if out.get("snapshot"):
            print("  snapshot: %s" % out["snapshot"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
