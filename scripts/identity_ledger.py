"""The identity ledger of the renewal units: report, draft and append (openspec identity-ledger, O1).

    python scripts/identity_ledger.py status
    python scripts/identity_ledger.py draft --out draft.jsonl
    python scripts/identity_ledger.py draft --project <project_id> --out one.jsonl
    python scripts/identity_ledger.py append draft.jsonl --by "<name>"

`status` and `draft` are read-only. Only `append` writes, and only a person runs it: no scheduled
task calls this script. A draft for one project holds the approvals that the evidence rule leaves
to a person; write its `why` before the append. Exit 0 is done, 1 is a refusal (nothing written).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import identity  # noqa: E402
from urtpe.identity_store import IdentityLedger, dump_entries, load_entries  # noqa: E402


def print_status(projects, ledger) -> None:
    r = identity.compare(projects, ledger.state())
    print(f"identity ledger: {ledger.path}" + ("" if ledger.path.exists() else " (no file)"))
    print(f"projects with one uid: {len(r.settled)}")
    print(f"projects with one uid and approvals without one: {len(r.partial)}")
    for pid, (uid, recnos) in r.partial.items():
        print(f"  - {pid} {uid}: 編號 {'、'.join(map(str, recnos))}")
    print(f"projects without a uid: {len(r.without)}")
    print(f"projects with two or more uids: {len(r.conflicts)}")
    for pid, uids in r.conflicts.items():
        print(f"  - {pid}: {'、'.join(uids)}")
    print(f"uids on two or more projects: {len(r.spread)}")
    for uid, pids in r.spread.items():
        print(f"  - {uid}: {'、'.join(pids)}")
    print(f"approvals of the ledger that no record matches: {len(r.lost)}")
    for member, uid in r.lost:
        print(f"  - {' @ '.join(member[1:])}: {uid}")


def make_draft(args, doc, ledger) -> None:
    if args.out and args.out.resolve() == ledger.path.resolve():
        raise identity.IdentityError("a draft cannot be written to the ledger itself")
    state, day = ledger.state(), doc.get("published_date") or ""
    if args.project:
        entries, review = [identity.draft_by_hand(doc["projects"], state, args.project, day)], []
    else:
        made = identity.draft(doc["projects"], state, day)
        entries, review = made.entries, made.review
    if args.out:
        args.out.write_text(dump_entries(entries), encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(dump_entries(entries))
    print(f"drafted {len(entries)} entries with {sum(len(e.members) for e in entries)} approvals; "
          f"{len(review)} approvals for a person", file=sys.stderr)
    for r in review:
        print(f"  - {r.project_id} 編號 {r.recno}: {r.reason} ({r.case_name})", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--payload", type=Path, default=ROOT / "data" / "projects.json")
    ap.add_argument("--ledger", type=Path, help="default: identities.jsonl beside the correction ledger")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="compare the ledger with the emitted projects")
    d = sub.add_parser("draft", help="propose entries; writes nothing to the ledger")
    d.add_argument("--out", type=Path)
    d.add_argument("--project", help="the approvals of one project that a person decided")
    a = sub.add_parser("append", help="append a checked draft to the ledger")
    a.add_argument("draft", type=Path)
    a.add_argument("--by", default="", help="who decided")
    args = ap.parse_args(argv)
    ledger = IdentityLedger(args.ledger)
    try:
        if args.command == "append":
            entries = [identity.with_author(e, args.by) for e in load_entries(args.draft)]
            ledger.append(entries)
            print(f"appended {len(entries)} entries to {ledger.path}")
            return 0
        doc = json.loads(args.payload.read_text(encoding="utf-8"))
        if args.command == "status":
            print_status(doc["projects"], ledger)
        else:
            make_draft(args, doc, ledger)
    except identity.IdentityError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
