#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the PDF cycle: take a newly archived gazette to a checked emission, then stop.

openspec change a4-pdf-cycle-coordinator (optimization board, A4). The coordinator runs the
existing commands in one fixed order and adds no polling, ingest or refresh logic of its own:

    poll_gazette --json, poll_p168 --json, detect, ingest, refresh_awaiting_caches,
    find_new_cases, renew_permit_files (for the use permits, then for the building licences), rebuild (--from-js),
    post_ingest_check, pytest, viewer_smoke,
    publish_emission, publish_report.

The coordinator's own use of git is one read-only `git status`. After a FINISHED ingest it
records the hash as finished and then runs two child commands, emission first. The commits and
the pushes are theirs, never this process's:

- `publish_emission.py` (openspec a5-cycle-emission-publication; the operator's decision of
  2026-11-23 reversed U-D2 for the emission) commits the ten emission paths in one
  path-limited commit and pushes `main`. It refuses uncommitted code and a record-count drop.
- `publish_release_diff.py` (design D13) commits and pushes only `docs/release-diff.html`,
  `docs/coverage-report.html`, `docs/domain-model.html` and `docs/etl_process.html`, as one set.

The pages are committed and pushed AFTER the emission they describe, so they never describe data
the viewer does not serve; between the two pushes the site may briefly show the new data with the
old pages, and if the second child fails that lag stays until a retry (`check_deploy.py` reports it
stale and the record names the failed stage). It never passes `--allow-reconcile-block` or `--no-archive`, and stops at
the first step that exits non-zero. There are two exceptions. The first: a failed poll of the 168 list goes into
the record with its cause (`poll_causes`), and the cycle goes on, because that list decides nothing
about a gazette (openspec poll-168-not-fatal). The two renewals, of the use-permit files and of the building-licence
files, are another: their results go into the record (`permit_files`, `licence_files`), and without new files the
rebuild reads the held ones (openspec permit-files-renewed, building-licence-numbers). Before the ingest the cycle asks the city host
`gis.uro.taipei` about a case that it certainly holds, because the refresh after the ingest cannot
work without that host; no answer is `city_unavailable`, and the gazette waits for the next run. A failed publication is its own outcome, `publish_failed`: it
never un-finishes the hash and never brings the ingest back, and a failed emission publication
stops the report publication, because the pages would describe an emission that did not land.

The pure rules (which gazette to ingest, when to stop, what a record holds) are in
`urtpe/cycle.py`. This file is the adapters: the subprocess runner, a READ-ONLY `git status`,
the record store, the locks. Read `urtpe/cycle.py`'s docstring first.

Locks. The coordinator holds no lock over `data/` across its steps (the A8 lesson: a parent that
holds it makes the child CLI exit 5). It probes `data/` once before its first write step, and
each child then takes its own lock. A lock of its own over the ARCHIVE ROOT, a different
directory, keeps two cycles apart without ever blocking a child.

Exit codes: 0 finished, nothing to do, or already done; 1 a step failed, a hash awaits a
person's diagnosis, or a publication failed; 2 bad usage; 5 a lock was held or another cycle was running; 6 refused
because an owned path has uncommitted changes; 7 the city host did not answer before the ingest.
The record says the rest.

    python scripts/run_cycle.py [--dry-run] [--resume SHA256] [--archive-root PATH]

`--dry-run` runs only the two polls (with their own `--dry-run`), says what it would do, and
writes nothing. It asks the city host too when an ingest would start. It exits 1 when the gazette
poll failed, not when only the 168 poll did.
`--resume` restarts a stopped hash at its failed stage; polls are skipped.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from urtpe import cycle  # noqa: E402
from urtpe.lock import LockHeld, SingleWriterLock  # noqa: E402

LOG_NAME = "cycle_log.jsonl"
STATE_NAME = "cycle_state.json"
PAYLOAD = ROOT / "viewer" / "projects.data.js"

#: What the city host is asked before an ingest: (case, section, first parcel). Three finished cases
#: of 2002 and 2005 in three districts, each found by its own parcel (measured 2026-12-24). More than
#: one, because the city gives a case a new number at times and empties the old one.
KNOWN_CASES = (("08907101", "仁愛段四小段", "54"),
               ("08909161", "龍泉段一小段", "712"),
               ("09001120", "榮星段六小段", "53"))


@dataclass
class RunResult:
    """What a step returned. A timeout is exit 124 with `timed_out` set."""

    exit_code: int
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False


@dataclass
class Options:
    dry_run: bool = False
    resume: str | None = None
    python: str = sys.executable
    archive_root: str | None = None


@dataclass
class Deps:
    """Every outward call. Tests replace them; `main()` builds the real ones."""

    runner: Callable[[list, int], RunResult]
    git_dirty: Callable[[tuple], list]
    store: "CycleStore"
    clock: Callable[[], datetime]
    list_archived: Callable[[], list]
    verify: Callable[[cycle.Archived], tuple]
    dataset_date: Callable[[], str]
    data_dir: Path
    archive_dir: Path
    city_answers: Callable[[], tuple]
    status_page: Callable[[], None] | None = None


class CycleStore:
    """The operational record, in the archive root beside `poll_log.jsonl`: outside the repo,
    shared by every process that imports `urtpe`, and honoring `URTPE_ARCHIVE_ROOT`."""

    def __init__(self, root: Path | str):
        self.root = Path(root)

    @property
    def log_path(self) -> Path:
        return self.root / LOG_NAME

    @property
    def state_path(self) -> Path:
        return self.root / STATE_NAME

    def append(self, record: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def read_records(self) -> list[dict]:
        if not self.log_path.is_file():
            return []
        out = []
        for line in self.log_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue                     # a torn line must not hide the others
        return out

    def load_state(self) -> dict:
        try:
            state = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cycle.empty_state()
        if not isinstance(state, dict) or not isinstance(state.get("hashes"), dict):
            return cycle.empty_state()
        return state

    def save_state(self, state: dict) -> None:
        """Atomic: write beside the file, then replace. A failed write keeps the old state."""
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_name(STATE_NAME + ".tmp")
        try:
            tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, self.state_path)
        except OSError:
            try:
                tmp.unlink()
            except OSError:
                pass
            raise


def resolve_archive_root(arg: str | None) -> Path:
    if arg:
        return Path(arg)
    from urtpe.archive import DEFAULT_ARCHIVE_ROOT
    return Path(DEFAULT_ARCHIVE_ROOT)


# --- the cycle ---------------------------------------------------------------------------------

def _poll_status(res: RunResult) -> tuple[str, bool]:
    """(status word, ok). A timeout and an unreadable result are failures, never 'nothing new'."""
    if res.timed_out:
        return "timeout", False
    try:
        body = json.loads(res.stdout)
        status = str(body["status"])
    except (ValueError, KeyError, TypeError):
        return "malformed", False
    return status, res.exit_code == 0


def _poll_p168(opts: Options, deps: Deps) -> tuple[str, str]:
    """Poll the 168 list: (word, cause). Never raises, so that no failure of this poll reaches the
    handler for unexpected ones, which stops the cycle.

    The cause goes to stderr. Under the Windows task stdout has the code page of the machine, and
    `print` raises on a character that it does not hold; stderr escapes it."""
    step = next(s for s in cycle.build_steps(opts.python, dry_run=opts.dry_run,
                                             archive_root=opts.archive_root) if s.name == "poll_p168")
    try:
        res = deps.runner(list(step.argv), step.timeout)
        word, cause = cycle.read_p168_poll(res.exit_code, res.stdout, res.stderr, res.timed_out,
                                           step.timeout)
    except Exception as exc:  # noqa: BLE001 - a poll that cannot start is a failed poll
        word, cause = "failed", cycle.one_line("%s: %s" % (type(exc).__name__, exc))
    if cause:
        print("poll_p168: %s: %s (this does not stop the cycle; the last good 168 snapshot stays)" % (word, cause),
              file=sys.stderr)
    return word, cause


def _renew(step: cycle.Step, deps: Deps) -> dict:
    """Renew one pair of files and return the result for the record. Never raises and never stops the run: the
    gazette is worth more than a newer file, and the held files stay."""
    try:
        res = deps.runner(list(step.argv), step.timeout)
        found = cycle.read_renewal(res.exit_code, res.stdout, res.stderr, res.timed_out, step.timeout)
    except Exception as exc:  # noqa: BLE001 - a command that cannot start renews nothing
        found = {"status": "failed", "cause": cycle.one_line("%s: %s" % (type(exc).__name__, exc))}
    if found["cause"]:
        print("%s: %s: %s (this does not stop the cycle; the held files stay)" % (step.name, found["status"], found["cause"]),
              file=sys.stderr)
    return found


def _ask_city(deps: Deps) -> tuple[bool, str]:
    """(answered, why not), asked before an ingest. Never raises: at that point the hash is known, and
    the handler for unexpected failures would mark it as stopped."""
    try:
        ok, why = deps.city_answers()
    except Exception as exc:  # noqa: BLE001 - a question that cannot be asked has no answer
        ok, why = False, "%s: %s" % (type(exc).__name__, exc)
    return bool(ok), cycle.one_line(why)


def _say(text: str) -> None:
    """Print a line that can hold text of the city. Under the Windows task stdout has the code page of
    the machine, and `print` raises on a character that it does not hold."""
    enc = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(text.encode(enc, "backslashreplace").decode(enc), flush=True)


def run(opts: Options, deps: Deps) -> int:
    if opts.dry_run:
        return _dry_run(opts, deps)
    try:
        cycle_lock = SingleWriterLock(deps.archive_dir).acquire()
    except LockHeld as exc:
        return _finish(deps, {}, "another_cycle", reason="another cycle is running: %s" % exc)
    try:
        return _cycle(opts, deps)
    finally:
        cycle_lock.release()


def _now(deps: Deps) -> str:
    return deps.clock().isoformat(timespec="seconds")


def _finish(deps: Deps, polls: dict, outcome: str, **kw) -> int:
    """Append the record, refresh the status page (best effort), return the exit code."""
    record = cycle.make_record(_now(deps), polls, outcome, **kw)
    deps.store.append(record)
    _say("cycle: %s%s" % (outcome, (" - " + record["reason"]) if record["reason"] else ""))
    if deps.status_page is not None:
        try:
            deps.status_page()
        except Exception as exc:  # noqa: BLE001 - the page must never change the cycle's result
            print("status page not written: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
    return cycle.exit_code_for(outcome)


def _cycle(opts: Options, deps: Deps) -> int:
    polls: dict = {}
    causes: dict = {}                        # why a poll failed that did not stop the run
    renewed: dict = {field: {} for field in cycle.RENEWALS.values()}     # what each renewal said
    finish = partial(_finish, deps, polls, poll_causes=causes, **renewed)
    sha = gazette_id = ""
    current = ""                             # the step in hand, for an unexpected failure
    done = False                             # the ingest finished and the hash is recorded
    last_stage = ""
    state = deps.store.load_state()
    try:
        if opts.resume:
            try:
                gazette_id, start = cycle.resume_plan(state, opts.resume)
            except ValueError as exc:
                print("cannot resume: %s" % exc, file=sys.stderr)
                return cycle.EXIT_USAGE
            sha = opts.resume
            path = next((a.path for a in deps.list_archived() if a.sha256 == sha), "")
            cycle.mark_in_progress(state, sha, gazette_id, start, _now(deps))
            deps.store.save_state(state)
        else:
            current = "poll_gazette"
            step = next(s for s in cycle.build_steps(opts.python, archive_root=opts.archive_root)
                        if s.name == current)
            res = deps.runner(list(step.argv), step.timeout)
            polls["gazette"], ok = _poll_status(res)
            if not ok:
                return finish("stopped", failed_stage=current,
                              last_stage=last_stage, exit_code=res.exit_code or 1,
                              reason=cycle.gazette_poll_reason(polls["gazette"], res.stdout))
            last_stage = current
            current = "poll_p168"
            polls["p168"], cause = _poll_p168(opts, deps)
            if cause:
                causes["p168"] = cause
            else:
                last_stage = current
            current = "detect"
            det = cycle.pick_candidate(deps.list_archived(), deps.dataset_date(), state, deps.verify)
            if det.kind == "none":
                return finish("nothing_new", last_stage="detect")
            sha, gazette_id, path = det.sha256, det.gazette_id, det.path
            if det.kind == "already_done":
                return finish("already_done", sha256=sha, gazette_id=gazette_id,
                              last_stage="detect", reason="this hash already finished a cycle")
            if det.kind == "awaiting_diagnosis":
                return finish("awaiting_diagnosis", sha256=sha, gazette_id=gazette_id,
                              last_stage="detect", failed_stage=det.stage, reason=det.reason)
            if det.kind == "unverified":
                cycle.mark_stopped(state, sha, gazette_id, "detect", cycle.EXIT_FAILED, _now(deps))
                deps.store.save_state(state)
                return finish("refused", sha256=sha, gazette_id=gazette_id,
                              last_stage="detect", failed_stage="detect", reason=det.reason)
            start = "ingest" if det.kind == "candidate" else det.stage
            last_stage = "detect"

        steps = {s.name: s for s in cycle.build_steps(opts.python, pdf=path or "<pdf>",
                                                      archive_root=opts.archive_root)}
        order = [n for n in cycle.STEP_ORDER if n not in ("poll_gazette", "poll_p168", "detect")]
        # the publications are not tracked as progress: they follow the finished mark
        run_steps = [n for n in order[order.index(start):] if n not in cycle.PUBLICATION_STEPS]

        # Before the first step that writes: the dirty-tree check (only when the cycle starts
        # fresh at the ingest; past it the dirt is this cycle's own), then the lock probe, then the
        # question to the city, last because it is the only one that leaves this machine.
        if start == "ingest":
            dirty = deps.git_dirty(cycle.OWNED_PATHS)
            if cycle.dirty_decision(True, dirty) == "refuse":
                return finish("dirty_tree", sha256=sha, gazette_id=gazette_id,
                              last_stage=last_stage,
                              reason="uncommitted changes in owned paths: " + ", ".join(dirty))
        if steps[start].writes:
            try:
                probe = SingleWriterLock(deps.data_dir).acquire()
                probe.release()
            except LockHeld as exc:
                return finish("locked", sha256=sha, gazette_id=gazette_id,
                              last_stage=last_stage, failed_stage=start,
                              exit_code=cycle.EXIT_LOCKED,
                              reason="a writer holds the lock over data/: %s" % exc)
        if start == "ingest":
            answered, why = _ask_city(deps)
            if not answered:
                return finish("city_unavailable", sha256=sha, gazette_id=gazette_id,
                              last_stage=last_stage,
                              reason="the city host did not answer before the ingest: %s" % why)

        cycle.mark_in_progress(state, sha, gazette_id, start, _now(deps))
        deps.store.save_state(state)

        for name in run_steps:
            current = name
            step = steps[name]
            print("cycle: %s" % name, flush=True)
            if name in cycle.RENEWALS:
                renewed[cycle.RENEWALS[name]].update(_renew(step, deps))
                kind = "ok"
            else:
                res = deps.runner(list(step.argv), step.timeout)
                kind = cycle.classify_exit(name, res.exit_code, res.timed_out)
            if kind == "ok":
                nxt = cycle.next_step_after(name)
                if nxt is not None and nxt not in cycle.PUBLICATION_STEPS:
                    cycle.mark_in_progress(state, sha, gazette_id, nxt, _now(deps))
                    deps.store.save_state(state)
                last_stage = name
                continue
            if kind == "transient":
                # Another writer took the lock after the last step. Keep the hash at THIS stage
                # so the next run resumes here (the ingest has already moved the dataset).
                cycle.mark_in_progress(state, sha, gazette_id, name, _now(deps))
                deps.store.save_state(state)
                return finish("locked", sha256=sha, gazette_id=gazette_id,
                              last_stage=last_stage, failed_stage=name, exit_code=res.exit_code,
                              reason="%s exited %s: a lock was held" % (name, res.exit_code))
            cycle.mark_stopped(state, sha, gazette_id, name, res.exit_code, _now(deps))
            deps.store.save_state(state)
            refused = name == "ingest" and res.exit_code in cycle.INGEST_REFUSALS
            return finish("refused" if refused else "stopped", sha256=sha,
                          gazette_id=gazette_id, last_stage=last_stage, failed_stage=name,
                          exit_code=res.exit_code,
                          reason=cycle.step_reason(name, res.exit_code, res.stderr, res.timed_out))

        # Finished FIRST, then published: a failed push must never bring the ingest back.
        cycle.mark_finished(state, sha, gazette_id, _now(deps))
        deps.store.save_state(state)
        done = True
        # The two publications, emission first, each a child command that commits and pushes.
        # A failure of the first stops the second: the pages describe an emission that did not
        # land, and the report publisher would push them. Neither failure touches the hash.
        for pub_name in cycle.PUBLICATION_STEPS:
            current = pub_name
            step = steps[pub_name]
            print("cycle: %s" % pub_name, flush=True)
            res = deps.runner(list(step.argv), step.timeout)
            if cycle.classify_exit(pub_name, res.exit_code, res.timed_out) != "ok":
                return finish("publish_failed", sha256=sha, gazette_id=gazette_id,
                              last_stage=last_stage, failed_stage=pub_name,
                              exit_code=res.exit_code,
                              reason=("%s timed out" % pub_name if res.timed_out
                                      else "%s exited %s" % (pub_name, res.exit_code)))
            last_stage = pub_name
        return finish("ingested", sha256=sha, gazette_id=gazette_id,
                      last_stage=last_stage)
    except Exception as exc:  # noqa: BLE001 - an unexpected failure is a recorded stop, not a traceback
        if done:       # the ingest finished; only the report publication failed
            return finish("publish_failed", sha256=sha, gazette_id=gazette_id,
                          last_stage=last_stage, failed_stage="publish_report",
                          exit_code=cycle.EXIT_FAILED,
                          reason="%s: %s (during publish_report)" % (type(exc).__name__, exc))
        if sha and current in cycle.STEP_ORDER:
            try:
                cycle.mark_stopped(state, sha, gazette_id, current, cycle.EXIT_FAILED, _now(deps))
                deps.store.save_state(state)
            except Exception:  # noqa: BLE001
                pass
        return finish("stopped", sha256=sha, gazette_id=gazette_id,
                      last_stage=last_stage, failed_stage="internal", exit_code=cycle.EXIT_FAILED,
                      reason="%s: %s (during %s)" % (type(exc).__name__, exc, current or "start"))


def _dry_run(opts: Options, deps: Deps) -> int:
    """Read-only: the two polls with their own --dry-run, then say what a real run would do.
    Writes no record, no archive file and nothing under the emitted tree."""
    step = next(s for s in cycle.build_steps(opts.python, dry_run=True,
                                             archive_root=opts.archive_root) if s.name == "poll_gazette")
    status, gazette_ok = _poll_status(deps.runner(list(step.argv), step.timeout))
    print("dry run: poll_gazette -> %s" % status)
    print("dry run: poll_p168 -> %s" % _poll_p168(opts, deps)[0])
    state = deps.store.load_state()
    det = cycle.pick_candidate(deps.list_archived(), deps.dataset_date(), state, deps.verify)
    if det.kind == "none":
        print("dry run: nothing to ingest: no archived gazette is newer than the dataset")
    elif det.kind in ("candidate", "resume"):
        start = "ingest" if det.kind == "candidate" else det.stage
        order = [n for n in cycle.STEP_ORDER if n not in ("poll_gazette", "poll_p168", "detect")]
        print("dry run: would %s gazette %s (%s), starting at %s" %
              ("ingest" if det.kind == "candidate" else "resume", det.gazette_id, det.sha256[:12], start))
        print("dry run: steps: " + ", ".join(order[order.index(start):])
              + "; the last two steps commit and push the emission, then the four generated pages")
        if start == "ingest":
            dirty = deps.git_dirty(cycle.OWNED_PATHS)
            if cycle.dirty_decision(True, dirty) == "refuse":
                print("dry run: it would be REFUSED: uncommitted changes in " + ", ".join(dirty))
            else:
                answered, why = _ask_city(deps)
                _say("dry run: the city host answers" if answered else
                     "dry run: it would WAIT for the city host, and the next run would ask again: " + why)
    else:
        print("dry run: %s for %s %s" % (det.kind, det.gazette_id, det.reason))
    return cycle.EXIT_OK if gazette_ok else cycle.EXIT_FAILED


# --- the real adapters --------------------------------------------------------------------------

def _real_runner(argv: list, timeout: int) -> RunResult:
    try:
        proc = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout if isinstance(exc.stdout, str) else ""
        return RunResult(124, stdout=out, timed_out=True)
    if proc.stderr:
        print(proc.stderr, end="" if proc.stderr.endswith("\n") else "\n", file=sys.stderr)
    return RunResult(proc.returncode, stdout=proc.stdout, stderr=proc.stderr)


def _real_git_dirty(paths: tuple) -> list:
    """READ-ONLY: `git status --porcelain` over the owned paths. This is the only git command.

    `--untracked-files=no`: a new file is not code the cycle runs (a modified tracked file that
    imports it would itself be dirty), and without this every scratch probe script another
    session leaves under `scripts/` would stop the cycle."""
    proc = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", *paths],
                          cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        raise RuntimeError("git status failed: %s" % proc.stderr.strip())
    return [line[3:].strip().strip('"') for line in proc.stdout.splitlines() if line.strip()]


def _city_answers() -> tuple[bool, str]:
    """Does the city host answer what the refresh will ask it: (answered, why not).

    The three questions of the refresh about one known case: the parcel search, the case header and
    the dates. A failed request or an error page ends the question at once. An EMPTY answer about a
    case that the city certainly holds is no answer either (the refresh would read it as "the case is
    gone" and mark it with 無), but it can also mean that the city moved this one case, so the next
    known case is asked. It never asks for the 168 list, which decides nothing about a gazette."""
    from urtpe import links                                   # only on a night with a gazette
    empty = []
    for cid, section, parcel in KNOWN_CASES:
        questions = (
            ("parcel search", lambda: any(e.get("case_id") == cid for e in
                                          links.search_taipei_cases_for_node(section, parcel, strict=True))),
            ("case header", lambda: links.fetch_taipei_case_header_api(cid, strict=True).get("CASE_NAME")),
            ("case dates", lambda: links.fetch_taipei_milestones_api(cid, strict=True)))
        for what, ask in questions:
            try:
                good = ask()
            except Exception as exc:  # noqa: BLE001 - whatever failed, the host gave no answer
                return False, cycle.one_line("%s of case %s: %s: %s" % (what, cid, type(exc).__name__, exc))
            if not good:
                empty.append("%s of case %s" % (what, cid))
                break
        else:
            return True, ""
    return False, "empty answers: " + ", ".join(empty)


def _dataset_date() -> str:
    head = PAYLOAD.read_text(encoding="utf-8")[:8192]
    return cycle.parse_published_date(head)


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--dry-run", action="store_true",
                       help="run only the two polls (read-only), say what would happen, write nothing")
    group.add_argument("--resume", metavar="SHA256", default=None,
                       help="restart a stopped gazette at its failed stage")
    ap.add_argument("--archive-root", default=None,
                    help="archive directory (default: the configured archive root)")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    root = resolve_archive_root(args.archive_root)
    from urtpe.archive import GazetteArchive
    archive = GazetteArchive(root)

    def list_archived():
        out = []
        for gid in archive.archived_ids():
            path = archive.path_of(gid)
            shas = [e.sha256 for e in archive.entries() if e.gazette_id == gid and e.sha256]
            out.append(cycle.Archived(gid, shas[-1] if shas else "", str(path) if path else ""))
        return out

    def verify(a):
        try:
            archive.assert_matches_entry(a.path, a.gazette_id)
            return True, ""
        except (FileNotFoundError, KeyError, ValueError) as exc:
            return False, str(exc)

    status_page = None
    try:
        import cycle_status                                   # optional: the status page can be cut
        status_page = lambda: cycle_status.write_page(root)   # noqa: E731
    except ImportError:
        pass

    deps = Deps(runner=_real_runner, git_dirty=_real_git_dirty, store=CycleStore(root),
                clock=lambda: datetime.now().astimezone(), list_archived=list_archived,
                verify=verify, dataset_date=_dataset_date, data_dir=ROOT / "data",
                archive_dir=root, city_answers=_city_answers, status_page=status_page)
    return run(Options(dry_run=args.dry_run, resume=args.resume, python=sys.executable,
                       archive_root=args.archive_root), deps)


if __name__ == "__main__":
    raise SystemExit(main())
