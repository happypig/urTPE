"""The pending applications of the city's district pages: read the pages, build the dataset (openspec pending-dataset, O6).

    python scripts/pending_applications.py daily      # one day: read, compare, build when needed, ask the platform, record
    python scripts/pending_applications.py read       # 12 public pages, about a minute
    python scripts/pending_applications.py build      # offline, from the newest reading

The task `urtpe-pending` runs `daily` (openspec pending-daily-run, O9 part 1); a person runs the others. No gazette cycle
and no sweep calls it. It writes only under pending/ (git-ignored), under a lock of its own: readings/<time>.json,
changes.jsonl, projects.pending.json, platform_answers.jsonl and runs.jsonl. It reads data/projects.json, the link cache
and the identity ledger and changes none of them. A page or a reading that is not complete is not kept, and the old files stay.

After the build, `daily` asks the city's case platform (gis.uro.taipei) about the open cases that are due: about 68
questions, one a second (openspec applications-publication, part A). An answer that does not come leaves the reading good.

A reading is kept only when an application differs from the last kept one. A page that lost more than a few applications is
refused; `--accept-drop 大安區:8` accepts a real drop for one run. Never put that option in the task.

Exit codes: 0 done; 1 refused or failed, the old files stay; 2 bad usage; 5 another run holds the lock. `daily` writes a
record of every run, also of a bad one.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import http.client
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zlib
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.publish_applications import GRACE, run_bounded  # noqa: E402
from urtpe import application_records, identity, links, new_cases, pending_daily, pending_dataset, platform_answers  # noqa: E402
from urtpe.identity_store import IdentityLedger  # noqa: E402
from urtpe.lock import LockHeld, SingleWriterLock  # noqa: E402

DATASET = "projects.pending.json"
CHANGES = "changes.jsonl"
RUNS = "runs.jsonl"
ANSWERS = "platform_answers.jsonl"
EXIT_LOCK_HELD = 5
PAUSE = 3.0
PAGE_SECONDS, PAGE_TRIES = 40, 3
ASK_PAUSE = 1.0
PUBLISHER = ROOT / "scripts" / "publish_applications.py"
ANSWER_SECONDS = 20
QUESTION_URLS = dict(zip(platform_answers.QUESTIONS, (
    links.TAIPEI_TOP_API, links.TAIPEI_STAGE_API, links.TAIPEI_THIRD_API, links.TAIPEI_FOURTH_API), strict=True))


class Clock:
    """One clock for the whole run. Every limit counts from its start."""

    def __init__(self):
        self.start = time.monotonic()

    def left(self, limit: float) -> float:
        return self.start + limit - time.monotonic()


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def _append(path: Path, record: dict) -> None:
    """One line at the end. A run that was stopped can leave the last line without its end."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with path.open("ab+") as fh:
        if fh.tell():
            fh.seek(-1, os.SEEK_END)
            if fh.read(1) != b"\n":
                line = "\n" + line
        fh.write(line.encode("utf-8"))


def _records(path: Path) -> list[dict]:
    """The lines that can be read. A damaged one hides no other."""
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else ():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict):
            out.append(record)
    return out


def _load(path: Path):
    """(the document, the digest of the same bytes)."""
    raw = Path(path).read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def payload_commit(path: Path) -> str:
    """The commit that holds these bytes of the payload, or "" when none does. `git status` can take the lock of the
    index, and the gazette cycle can commit at the same time after a late wake (O-D4)."""
    def git(*args):
        r = subprocess.run(["git", "--no-optional-locks", *args, "--", path.name], cwd=path.parent, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    return (git("log", "-1", "--format=%H") or "") if git("status", "--porcelain") == "" else ""


def _body(request, seconds: float) -> str:
    """The text of an answer, or TimeoutError after `seconds`. The timeout of a socket counts from one piece to the next,
    so a server that sends a byte at a time would never pass it. Every failure is an OSError, also an answer that is cut."""
    end = time.monotonic() + seconds
    parts = []
    try:
        with urllib.request.urlopen(request, timeout=seconds) as resp:
            while part := resp.read1(1 << 16):
                parts.append(part)
                if time.monotonic() > end:
                    raise TimeoutError(f"the answer was not complete after {seconds:.0f} seconds")
            missing = getattr(resp, "length", 0)            # read1 ends without an error when the connection breaks off
        raw = b"".join(parts)
        if missing:
            raise ConnectionError(f"the connection broke off after {len(raw)} bytes; {missing} are missing")
        return (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace")
    except (http.client.HTTPException, EOFError, zlib.error) as exc:
        raise ConnectionError(f"the answer broke off: {type(exc).__name__}: {exc}") from exc


def read_page(url: str, clock: Clock) -> str:
    """One district page. Each try gets only the time that the city part of the run has left.

    A reader of its own: the cycle's search for new cases has another one without a clock, and it runs in the gazette night."""
    request = urllib.request.Request(url, headers=links.BROWSER_HEADERS)
    for attempt in range(PAGE_TRIES):
        left = clock.left(pending_daily.READ_SECONDS)
        if left <= 0:
            break
        try:
            return _body(request, min(PAGE_SECONDS, left))
        except OSError:
            if clock.left(pending_daily.READ_SECONDS) <= 0:
                break
            if attempt == PAGE_TRIES - 1:
                raise
            time.sleep(2 ** attempt)
    raise TimeoutError(f"the read passed its limit of {pending_daily.READ_SECONDS // 60} minutes at {url}")


def ask_platform(what: str, case_id: str, seconds: float) -> str:
    """One question to the case platform, one request and no repeat: what does not come today is asked tomorrow."""
    data = urllib.parse.urlencode({"case_id": case_id}).encode("ascii")
    return _body(urllib.request.Request(QUESTION_URLS[what], data=data, headers=links.BROWSER_HEADERS), seconds)


def read_pages(fetch, clock: Clock) -> dict:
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
        if clock.left(pending_daily.READ_SECONDS) <= 0:
            raise TimeoutError(f"the read passed its limit of {pending_daily.READ_SECONDS // 60} minutes after {len(pages)} of 12 pages")
        pages[district] = pending_dataset.parse_page(district, fetch(found[district]))
    return pending_dataset.make_reading(pages, observed)


def _kept(out: Path) -> list[Path]:
    return sorted((out / "readings").glob("*.json"))


def _kept_rows(path: Path):
    """(what the change log says of a kept reading, its rows)."""
    try:
        reading, _ = _load(path)
        return {"file": path.name, "observed_at": reading["observed_at"]}, pending_dataset.rows_of(reading, ())
    except (ValueError, KeyError, TypeError) as exc:
        raise pending_dataset.ReadingError(f"the kept reading {path.name} cannot be used: {exc}") from None


def _log_missing(out: Path) -> None:
    """Write the line of the newest kept reading when a run was stopped before it did. Without it the next comparison
    starts from that reading, and the changes are lost."""
    kept = _kept(out)
    if len(kept) < 2 or any(b.get("to") == kept[-1].name for b in _records(out / CHANGES)):
        return
    (earlier, before), (later, after) = map(_kept_rows, kept[-2:])
    _append(out / CHANGES, pending_daily.batch(earlier, later, pending_daily.compare(before, after), recovered=True))


def acquire(args, run: dict) -> None:
    """Read the pages, and keep the reading when an application differs from the last kept one. `run` is the record."""
    payload, _ = _load(args.payload)
    _log_missing(args.out)
    kept = _kept(args.out)
    earlier, before = _kept_rows(kept[-1]) if kept else (None, ())
    reading = read_pages(args.fetch or (lambda url: read_page(url, args.clock)), args.clock)
    # named each day, also when no reading is kept: nothing else shows that the city's page holds one more row
    if apart := pending_dataset.set_aside(reading):
        run["set_aside"] = [{"district": r.district, "case_id": r.case_id, "case_name": r.case_name, "status": r.status} for r in apart]
    rows = pending_dataset.rows_of(reading, payload["projects"])
    changes = pending_daily.compare(before, rows) if kept else []
    run.update(rows=len(rows), changes=pending_daily.counts(changes), confirmed_at=reading["observed_at"])
    if kept and not changes:
        run.update(reading="unchanged", reading_file=kept[-1].name)
        return
    if problem := pending_daily.drop_problem(changes, args.accept_drop):
        raise pending_dataset.ReadingError(problem)
    path = args.out / "readings" / (reading["observed_at"][:19].replace(":", "").replace("-", "") + ".json")
    if path.exists():
        raise pending_dataset.ReadingError(f"{path} is there already")
    _write(path, reading)
    run.update(reading="kept", reading_file=path.name)
    if drop := pending_daily.accepted(changes, args.accept_drop):
        run["accepted_drop"] = drop
    if kept:
        _append(args.out / CHANGES, pending_daily.batch(
            earlier, {"file": path.name, "observed_at": reading["observed_at"]}, changes, drop))


def _said(run: dict) -> str:
    c = run["changes"]
    return (f"{run['rows']} rows, reading {run['reading']}: {run['reading_file']}; "
            f"{c['new']} new, {c['gone']} gone, {c['changed']} changed"
            + "".join(f"\nset aside, the case number is wrong: {r['district']} {r['case_id']!r} {r['case_name']}"
                      for r in run.get("set_aside", ())))


def do_read(args) -> str:
    run = {}
    acquire(args, run)
    return _said(run)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ""


def do_build(args) -> str:
    path = args.reading or max(_kept(args.out), default=None)
    if path is None:
        raise pending_dataset.ReadingError(f"no reading under {args.out / 'readings'}; run read first")
    reading, reading_digest = _load(path)
    payload, payload_digest = _load(args.payload)
    commit = payload_commit(args.payload)
    ledger = IdentityLedger(args.ledger)
    ledger_digest = _digest(ledger.path)        # before the read: an entry that comes between makes the next run build
    entries = ledger.read()
    rows = pending_dataset.rows_of(reading, payload["projects"])
    data = pending_dataset.build(
        rows, payload["projects"], identity.replay(entries), observed_at=reading["observed_at"],
        source={"reading": path.name, "reading_sha256": reading_digest, "payload_commit": commit,
                "payload_sha256": payload_digest, "gazette": payload.get("published_date") or "",
                "identity_entries": len(entries), "identity_sha256": ledger_digest, "built_at": _now()})
    _write(args.out / DATASET, data)
    c = data["counts"]
    lines = [f"{c['applications']} applications of {data['observed_at']}, {c['under_review']} under review; "
             f"{c['meeting_labels_left_out']} meeting labels left out",
             f"in a project: {c['unit']}; for a person: {c['person']}; pending: {c['pending']} in {c['pending_units']} "
             f"units, {c['pending_units_under_review']} of them under review",
             f"possibly the same unit: {len(data['possible_same_unit'])} pairs"]
    for e in data["applications"]:
        if held := e["placement"].get("ledger"):
            printed = "、".join(r["case_name"] for r in e.get("printed", [e]))
            lines.append(f"  ! {e['case_id']} in {e['district']}: the ledger holds {held['case_name']} ({held['project_uid']}), "
                         f"and the page prints {printed}")
        if e["placement"].get("rule_disagrees") is not None:
            lines.append(f"  ! {e['case_id']} {e['case_name']}: the ledger says {e['project_uid']}, "
                         f"and the name fits {e['placement']['rule_disagrees']}")
    lines += [f"  ! {pid}: merge {'、'.join(uids)} into {own} (identity_ledger.py draft --project {pid} --uid {uids[0]})"
              for pid, (own, uids) in application_records.merges_due(data).items()]
    lines += [f"  ! {u['name']}: {u['for_a_person']}" for u in data["pending_units"] if u["for_a_person"].startswith("its land")]
    for x in data["not_printed_any_more"]:
        lines.append(f"  - {x['case_id']} in {x['district']} {x['case_name']} ({x['project_uid']}) is not printed any more")
        lines += [f"    the exact name now stands under {n['case_id']} in {n['district']}"
                  + (f" ({n['project_uid']})" if n["project_uid"] else ", which has no uid")
                  for n in x["ids_now_with_this_name"]]
        lines += [f"    {x['case_id']} now names {name}" for name in x["names_now_under_this_id"]]
    return "\n".join([*lines, str(args.out / DATASET)])


def _dataset(out: Path):
    """The dataset, or None when there is none that can be read."""
    try:
        return _load(out / DATASET)[0]
    except (OSError, ValueError):
        return None


def _cached(payload: Path, project_id: str) -> set[str]:
    """The numbers whose header and dates the link cache of a project holds."""
    try:
        held, _ = _load(payload.parent / ".link_cache" / project_id / "result.json")
        return set(held["case_headers"]) & set(held["case_milestones"])
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def _questions(args, said: dict) -> None:
    """Ask what is due today. Each answer is kept at once, because a run can be stopped."""
    data, projects = _dataset(args.out), _load(args.payload)[0]["projects"]
    path = args.out / ANSWERS
    store = platform_answers.Store(path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else ())
    said["unreadable_lines"] = store.unreadable
    open_in = {a["placement"]["project_id"] for a in data["applications"] if a["under_review"]} - {""}
    wanted = platform_answers.wanted(data, projects, {pid: _cached(args.payload, pid) for pid in open_in})
    cases = platform_answers.due(wanted, store, platform_answers.last_changes(_records(args.out / CHANGES)))
    said["due"] = said["not_reached"] = len(cases)
    failures = 0
    for case_id in cases:
        questions, complete = ["top"], True
        for what in questions:                              # the others join the list after the first answer
            if said["requests"]:
                time.sleep(ASK_PAUSE)
            if args.clock.left(pending_daily.ASK_SECONDS) < 0:
                said["stopped"] = f"the limit of {pending_daily.ASK_SECONDS // 60} minutes"
                return
            said["requests"] += 1
            try:
                row, more = platform_answers.answer_of(args.ask(what, case_id, ANSWER_SECONDS), what, case_id)
            except (OSError, platform_answers.NotAnAnswer) as exc:
                complete, failures = False, failures + 1
                if failures == platform_answers.MAX_FAILURES:
                    said["stopped"] = f"{failures} failures in a row; the last: {type(exc).__name__}: {exc}"[:300]
                    return
                continue
            failures = 0
            answer = platform_answers.record(case_id, what, row, _now(), more)
            _append(path, answer)
            store.add(answer)
            said["answers"] += 1
            if what == "top":
                questions += store.follow_ups(case_id)
        said["not_reached"] -= complete


def _platform(args) -> dict:
    """What the run says about its questions. Whatever goes wrong with them, the reading of the pages stays good."""
    said = {"due": 0, "requests": 0, "answers": 0, "not_reached": 0, "unreadable_lines": 0, "stopped": ""}
    try:
        _questions(args, said)
    except Exception as exc:  # noqa: BLE001 - a fault here is a line in the record and no failed day
        said["stopped"] = f"{type(exc).__name__}: {exc}"[:300]
    print(f"case platform: {said['answers']} answers to {said['requests']} questions; {said['due']} cases were due, "
          f"{said['not_reached']} were not completed" + (f"; stopped: {said['stopped']}" if said["stopped"] else ""))
    return said


def _one_day(args, run: dict) -> None:
    acquire(args, run)
    print(_said(run))
    reasons = pending_daily.build_reasons(_dataset(args.out), _digest(args.out / "readings" / run["reading_file"]),
                                          _digest(args.payload), _digest(IdentityLedger(args.ledger).path))
    run["build_reasons"] = reasons
    if reasons:
        print(do_build(args))
        run["dataset"] = "built"
    else:
        run["dataset"] = "unchanged"
    run["result"] = "updated" if run["reading"] == "kept" else "rebuilt" if reasons else "unchanged"
    run["platform"] = _platform(args)


def _publish(args, run: dict) -> int:
    """Start the publisher for this good day. What it says goes into the record and never changes the result. Of a good
    publication the record keeps only its `[WARN]` lines, for example a uid that the page does not show."""
    if args.clock.left(pending_daily.READ_SECONDS) <= 0:
        run.update(publish="skipped", publish_reason=f"the publication cannot start later than {pending_daily.READ_SECONDS // 60} minutes after the start")
        return 0
    out = ""
    try:
        seconds = int(args.clock.left(pending_daily.PUBLISH_END))
        command = [sys.executable, PUBLISHER, "--pending", args.out, "--confirmed-at", run["confirmed_at"], "--seconds", seconds]
        code, out, said = run_bounded([*command, *(["--ledger", args.ledger] if args.ledger else [])], seconds + GRACE, cwd=str(ROOT))
    except subprocess.TimeoutExpired:
        code, said = 1, f"the publisher did not end in {seconds + GRACE} seconds"
    except Exception as exc:  # noqa: BLE001 - every ending is recorded
        code, said = 1, f"the publisher did not start: {type(exc).__name__}: {exc}"
    lines = said.strip().splitlines()
    notes = [x.removeprefix("[WARN] ") for x in lines if x.startswith("[WARN] ")]
    error = "\n".join(x for x in lines if not x.startswith("[WARN] ")).removeprefix("[ERROR] ")
    said = "\n".join([*([error] if code else []), *notes])[:600]    # the error first, because the text is cut
    run.update(publish={0: "published", 2: "refused"}.get(code, "failed"), publish_reason=said)
    print("\n".join(filter(None, [out.strip(), *([] if code else notes)])) or f"publication {run['publish']}: {said}")
    return 1 if code else 0


def do_daily(args) -> int:
    """One day, and one record of it, however it ends. `changes` stays None when nothing was compared. A fixed list of exceptions would miss a broken answer:
    http.client.IncompleteRead is no OSError."""
    run = {"time": _now(), "finished_at": "", "result": "", "exit_code": 0, "reason": "", "reading": "", "reading_file": "",
           "dataset": "", "build_reasons": [], "changes": None}

    def close(result: str = "", code: int = 0, exc: Exception | None = None) -> int:
        run["exit_code"] = code
        if exc is not None:
            run.update(result=result, reason=f"{type(exc).__name__}: {exc}"[:600])
            print(f"{result}, the old files stay: {run['reason']}", file=sys.stderr)
        run["finished_at"] = _now()
        run.update(pending_daily.data_state(_dataset(args.out), _records(args.out / RUNS),
                                            (run["reading_file"], run.pop("confirmed_at", "")), run["finished_at"]))
        _append(args.out / RUNS, run)
        print(f"run {run['result']}; the data was confirmed at {run['data_confirmed_at'] or 'no time'}")
        return code

    try:
        with SingleWriterLock(args.out):
            try:
                _one_day(args, run)
            except (pending_dataset.ReadingError, identity.IdentityError) as exc:
                return close("refused", 1, exc)
            except Exception as exc:  # noqa: BLE001 - every ending is recorded
                return close("failed", 1, exc)
            return close(code=_publish(args, run) if args.publish else 0)
    except LockHeld as exc:
        return close("locked", EXIT_LOCK_HELD, exc)      # one short line without the lock; nothing else is written


def _drop(text: str) -> tuple[str, int]:
    district, _, number = text.partition(":")
    if district not in new_cases.DISTRICTS or not number.isdecimal():
        raise argparse.ArgumentTypeError(f"{text!r} is not 區:number, for example 大安區:8")
    return district, int(number)


def main(argv: list[str] | None = None, fetch=None, ask=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--payload", type=Path, default=ROOT / "data" / "projects.json")
    ap.add_argument("--ledger", type=Path, help="the identity ledger to read (default: the live one)")
    ap.add_argument("--out", type=Path, default=ROOT / "pending")
    sub = ap.add_subparsers(dest="command", required=True)
    d = sub.add_parser("daily", help="one day: read, compare, build when needed, ask the case platform, record the run")
    r = sub.add_parser("read", help="read the 12 district pages once and keep the reading when it differs")
    d.add_argument("--publish", action="store_true",
                   help="after a good day, publish the applications to viewer/ and push main (scripts/publish_applications.py)")
    for p in (d, r):
        p.add_argument("--accept-drop", type=_drop, action="append", default=[], metavar="區:N",
                       help="accept for this run that up to N applications of a district are gone; never in a task")
    b = sub.add_parser("build", help="build the dataset from a reading; no request")
    b.add_argument("--reading", type=Path, help="default: the newest one")
    args = ap.parse_args(argv)
    args.clock, args.fetch, args.ask = Clock(), fetch, ask or ask_platform
    args.accept_drop = dict(getattr(args, "accept_drop", ()))
    args.reading = getattr(args, "reading", None)
    if args.command == "daily":
        try:
            return do_daily(args)
        except OSError as exc:
            print(f"failed, and the run could not be recorded: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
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
