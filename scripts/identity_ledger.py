"""The identity ledger of the renewal units: report, draft and append (openspec identity-ledger, O1).

    python scripts/identity_ledger.py status
    python scripts/identity_ledger.py draft --out draft.jsonl
    python scripts/identity_ledger.py draft --project <project_id> --out one.jsonl
    python scripts/identity_ledger.py draft --only <project_id> --reading pending/readings/<time>.json --out some.jsonl
    python scripts/identity_ledger.py draft --project <project_id> --reading <file> --application <case_id> --out one.jsonl
    python scripts/identity_ledger.py draft --project … --reading … --application <case_id> --strength parcels_most --out one.jsonl
    python scripts/identity_ledger.py draft --units --reading pending/readings/<time>.json --out units.jsonl
    python scripts/identity_ledger.py draft --units --reading <file> --application <case_id> --uid <uid> --out one.jsonl
    python scripts/identity_ledger.py draft --project <project_id> --uid <uid> --out one.jsonl
    python scripts/identity_ledger.py append draft.jsonl --by "<name>"

`status` and `draft` are read-only. Only `append` writes, and only a person runs it: no scheduled
task calls this script. A draft for one project holds the approvals that the evidence rule leaves
to a person; write its `why` before the append. `--only` (repeatable) limits the draft to named projects, and
`--reading` adds the applications of the district pages (`pending_applications.py read`). When the city prints other land under
a number that the ledger holds, the draft lists it for a person; `--application` then drafts the new name for the same unit.
`--strength` joins a case that names a parcel of the project and declares a parcel count that the project never had. The land rule leaves
such a case outside, so a person says how much was confirmed, and the page shows it: `parcels_most` (at least 3 of 4 asked parcels, and a
similar count), `parcels_part` (at least 2 of them) or `parcel_named` (only the parcel of the case name).
`--units` drafts a uid for each unit under review that no gazette has approved, and nothing else (uid-for-pending-units). Make it on the day of
the append, with the newest reading. When the gazette approves such a unit, the normal draft gives its approvals the same uid. With
`--application` it drafts one unit that the rule leaves to a person. `--uid` names the unit that this one is: approvals or applications without a uid take
it, and two units with a uid each become one by a merge. `--uid new` says that it is another unit.
Exit 0 is done, 1 is a refusal (nothing written).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import applications, identity, pending, pending_dataset  # noqa: E402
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
    print(f"uids that stand on no project: {len(identity.waiting(projects, ledger.state(), r))}")
    print(f"uids on two or more projects: {len(r.spread)}")
    for uid, pids in r.spread.items():
        print(f"  - {uid}: {'、'.join(pids)}")
    print(f"approvals of the ledger that no record matches: {len(r.lost)}")
    for member, uid in r.lost:
        print(f"  - {' @ '.join(member[1:])}: {uid}")


def _check_options(args) -> None:
    if args.project and args.only:
        raise identity.IdentityError("--project drafts one project by hand; it does not go with --only")
    if args.units and (args.project or args.only or args.strength):
        raise identity.IdentityError("--units drafts units without a project; it does not go with --project, --only or --strength")
    if args.units and not args.reading:
        raise identity.IdentityError("--units needs --reading")
    if args.uid and (not args.application if args.units else not args.project or args.application):
        raise identity.IdentityError("--uid needs --project without --application, or --units with --application")
    if args.application and not ((args.project or args.units) and args.reading):
        raise identity.IdentityError("--application needs --project and --reading, or --units and --reading")
    if args.strength and not args.application:
        raise identity.IdentityError("--strength needs --application")
    if args.project and args.reading and not args.application:
        raise identity.IdentityError("--project with --reading needs --application")


def make_draft(args, doc, ledger) -> None:
    _check_options(args)
    if args.out and args.out.resolve() == ledger.path.resolve():
        raise identity.IdentityError("a draft cannot be written to the ledger itself")
    state, day = ledger.state(), doc.get("published_date") or ""
    projects, apps, more, doubtful = doc["projects"], [], pending.ApplicationDraft(), []
    if args.reading:
        reading = json.loads(args.reading.read_text(encoding="utf-8"))
        apps = applications.applications(pending_dataset.rows_of(reading, projects), projects)
    if args.units and args.application:
        entries, review = [pending.draft_unit_by_hand(apps, projects, state, args.application, day, args.uid)], []
    elif args.units:
        made = pending.draft_units(apps, projects, state, day)
        entries, review, doubtful = made.entries, [], made.review
    elif args.application:
        entry = pending.draft_application_by_hand(apps, projects, state, args.project, args.application, day, args.strength)
        entries, review = [entry], []
        app = next(a for a in apps if a.member == entry.members[0])
        if args.strength and (others := [pid for pid in pending.sharing_parcel(app, projects) if pid != args.project]):
            print(f"note: an approval of {'、'.join(others)} holds the parcel of this case too", file=sys.stderr)
    elif args.project:
        entries, review = [identity.draft_by_hand(projects, state, args.project, day, args.uid)], []
    else:
        made = identity.draft(projects, state, day, only=args.only)
        more = pending.draft_applications(apps, projects, state, made, only=args.only, gazette_date=day)
        entries, review = [*made.entries, *more.entries], made.review
    if args.out:
        args.out.write_text(dump_entries(entries), encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(dump_entries(entries))
    kinds = [m[0] for e in entries for m in e.members]
    print(f"drafted {len(entries)} entries with {kinds.count('approval')} approvals"
          + (f" and {kinds.count('application')} applications" if args.reading else "")
          + (f"; {len(doubtful)} units" if args.units else f"; {len(review)} approvals" + (f" and {len(more.review)} applications" if args.reading else ""))
          + " for a person", file=sys.stderr)
    for e in entries:
        if e.action == "merge":
            print(f"  this entry merges {e.from_uid} into {e.project_uid}", file=sys.stderr)
    for r in doubtful:
        print(f"  - {r.name} ({'、'.join(r.case_ids)}): {r.reason}", file=sys.stderr)
    for r in review:
        print(f"  - {r.project_id} 編號 {r.recno}: {r.reason} ({r.case_name})", file=sys.stderr)
    for r in more.review:
        print(f"  - {r.project_id or '(no project)'} application {r.case_id}: {r.reason}\n      {r.case_name} | {r.status}\n"
              f"      applicant {r.applicant or '(blank)'}; latest approval {r.implementer or '(blank)'}: "
              f"{r.applicant_agrees}" + (f"; also printed as {'、'.join(r.known_as)}" if r.known_as else ""),
              file=sys.stderr)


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
    d.add_argument("--only", action="append", metavar="PROJECT_ID", help="draft this project only; repeat for more")
    d.add_argument("--reading", type=Path, help="a reading of the district pages: draft the applications too")
    d.add_argument("--units", action="store_true", help="with --reading: a uid for each unit under review that has no project")
    d.add_argument("--application", metavar="CASE_ID", help="with --project and --reading: one application that a person decided; "
                                                            "with --units: the unit that holds it")
    d.add_argument("--uid", default="", help="with --project, or with --units and --application: the unit that this one is, or `new`")
    d.add_argument("--strength", default="", choices=identity.JOIN_STRENGTHS,
                   help="with --application: join a case that declares another parcel count, and say how much was confirmed")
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
    except (identity.IdentityError, pending_dataset.ReadingError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
