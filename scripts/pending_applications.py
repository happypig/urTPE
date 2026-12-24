"""The pending applications of the city's district pages: read the pages, build the dataset (openspec pending-dataset, O6).

    python scripts/pending_applications.py read       # 12 public pages, about a minute
    python scripts/pending_applications.py build      # offline, from the newest reading

A person runs it; no scheduled task does. It writes only under pending/ (git-ignored), under a lock of its own:
readings/<time>.json and projects.pending.json. It reads data/projects.json and the identity ledger and changes
neither. A page or a reading that is not complete writes nothing, and the old file stays.

Exit codes: 0 done; 1 refused, nothing written; 5 another run holds the lock.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import identity, new_cases, pending_dataset  # noqa: E402
from urtpe.identity_store import IdentityLedger  # noqa: E402
from urtpe.lock import LockHeld, SingleWriterLock  # noqa: E402

DATASET = "projects.pending.json"
EXIT_LOCK_HELD = 5
PAUSE = 3.0


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def _load(path: Path):
    """(the document, the digest of the same bytes)."""
    raw = Path(path).read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def payload_commit(path: Path) -> str:
    """The commit that holds these bytes of the payload, or "" when none does."""
    def git(*args):
        r = subprocess.run(["git", *args, "--", path.name], cwd=path.parent, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    return (git("log", "-1", "--format=%H") or "") if git("status", "--porcelain") == "" else ""


def read_pages(fetch) -> dict:
    """One reading of the 12 pages. The entry page is one of them and names the others."""
    observed = _now()
    entry = fetch(new_cases.DISTRICT_PAGE)
    _rows, found = new_cases.parse_district_page(entry)
    first = pending_dataset.district_of(entry)
    pages = {first: pending_dataset.parse_page(first, entry)}
    for district in new_cases.DISTRICTS:
        if district in pages:
            continue
        if district not in found:
            raise pending_dataset.ReadingError(f"the entry page has no link to {district}")
        time.sleep(PAUSE)
        pages[district] = pending_dataset.parse_page(district, fetch(found[district]))
    return pending_dataset.make_reading(pages, observed)


def do_read(args) -> str:
    from scripts.find_new_cases import fetch_page
    payload, _ = _load(args.payload)
    reading = read_pages(args.fetch or fetch_page)
    rows = pending_dataset.rows_of(reading, payload["projects"])
    path = args.out / "readings" / (reading["observed_at"][:19].replace(":", "").replace("-", "") + ".json")
    if path.exists():
        raise pending_dataset.ReadingError(f"{path} is there already")
    _write(path, reading)
    return f"{len(rows)} rows of {len(reading['pages'])} districts: {path}"


def do_build(args) -> str:
    path = args.reading or max((args.out / "readings").glob("*.json"), default=None)
    if path is None:
        raise pending_dataset.ReadingError(f"no reading under {args.out / 'readings'}; run read first")
    reading, reading_digest = _load(path)
    payload, payload_digest = _load(args.payload)
    commit = payload_commit(args.payload)
    ledger = IdentityLedger(args.ledger)
    entries = ledger.read()
    rows = pending_dataset.rows_of(reading, payload["projects"])
    data = pending_dataset.build(
        rows, payload["projects"], identity.replay(entries), observed_at=reading["observed_at"],
        source={"reading": path.name, "reading_sha256": reading_digest, "payload_commit": commit,
                "payload_sha256": payload_digest, "gazette": payload.get("published_date") or "",
                "identity_entries": len(entries), "built_at": _now()})
    _write(args.out / DATASET, data)
    c = data["counts"]
    lines = [f"{c['applications']} applications of {data['observed_at']}, {c['under_review']} under review; "
             f"{c['meeting_labels_left_out']} meeting labels left out",
             f"in a project: {c['unit']}; for a person: {c['person']}; pending: {c['pending']} in {c['pending_units']} "
             f"units, {c['pending_units_under_review']} of them under review",
             f"possibly the same unit: {len(data['possible_same_unit'])} pairs"]
    for e in data["applications"]:
        if e["placement"].get("rule_disagrees") is not None:
            lines.append(f"  ! {e['case_id']} {e['case_name']}: the ledger says {e['project_uid']}, "
                         f"and the name fits {e['placement']['rule_disagrees']}")
    for x in data["not_printed_any_more"]:
        lines.append(f"  - {x['case_id']} {x['case_name']} ({x['project_uid']}) is not printed any more")
        lines += [f"    the exact name now stands under {n['case_id']}"
                  + (f" ({n['project_uid']})" if n["project_uid"] else ", which has no uid")
                  for n in x["ids_now_with_this_name"]]
        lines += [f"    {x['case_id']} now names {name}" for name in x["names_now_under_this_id"]]
    return "\n".join([*lines, str(args.out / DATASET)])


def main(argv: list[str] | None = None, fetch=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--payload", type=Path, default=ROOT / "data" / "projects.json")
    ap.add_argument("--ledger", type=Path, help="the identity ledger to read (default: the live one)")
    ap.add_argument("--out", type=Path, default=ROOT / "pending")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("read", help="read the 12 district pages once and keep the reading")
    b = sub.add_parser("build", help="build the dataset from a reading; no request")
    b.add_argument("--reading", type=Path, help="default: the newest one")
    args = ap.parse_args(argv)
    args.fetch = fetch
    try:
        with SingleWriterLock(args.out):
            print(do_read(args) if args.command == "read" else do_build(args))
    except LockHeld as exc:
        print(f"LOCKED: {exc}", file=sys.stderr)
        return EXIT_LOCK_HELD
    except (pending_dataset.ReadingError, identity.IdentityError, OSError, ValueError, KeyError) as exc:
        print(f"refused, nothing written: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
