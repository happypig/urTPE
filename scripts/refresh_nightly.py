#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The nightly city refresh: ask the city about some projects, and publish what changed.

openspec nightly-city-refresh (board step 8, decision on U-D14 of 2026-12-24). Between two gazettes nobody asked the city about
the held cases, so a new 使照 or a new status could wait for weeks. The Windows task `urtpe-refresh` runs this job at 03:30 on
the six nights without a sweep. It asks no national site and searches no new case.

One run, in this order:

1. Its turn. The gazette cycle goes first (this job only looks at that lock). The job and the weekly sweep hold
   `.portal-job.lock` for their whole runs, so neither can publish the changes of the other.
2. The checks, before the first question: no work of others waits for a push, no emitted file and no code is uncommitted, the
   city answers, and the committed payload is what the present caches and code give. If not, the job asks nobody.
3. The questions, under the lock of `data/`. Whom to ask is in `urtpe/nightly.py`. The list `asked_projects.json` and the copy of the
   earlier data are written before the first question about a project, so a stop in the middle loses nothing.
4. The rule, on a copy of the output tree: only the asked projects may differ, only in what a question can change, and nobody loses a
   case. A project that breaks it gets its earlier data back, is named, and holds up nobody. More than 5 refuse the night.
5. The publication: the rebuild that the cycle runs, `viewer_smoke.js`, and `publish_emission.py --asked`. That command commits
   and pushes; this one never does. A night without a change writes no emitted file.

A refused night leaves the published payload and the earlier data, the times of the answers too, so the next run asks the same
projects. After a failed push the commit stays and the next run pushes it.

Exit codes and results: `urtpe.nightly.EXIT`. The record is `data/.link_cache/nightly_runs.jsonl`; the status page shows it.

    python scripts/refresh_nightly.py [--dry-run] [--publish] [--max-projects N] [--wait-minutes 90] [--max-minutes 25] [--deadline HH:MM]

Without `--publish` a run that found changes ends as `not_published`: the emitted files stay as they are, and the next run with
`--publish` publishes them. Do not leave that state over a Wednesday, because the sweep would refuse it.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import answers, links, nightly  # noqa: E402
from urtpe.city_host import city_answers  # noqa: E402
from urtpe.cycle import one_line  # noqa: E402
from urtpe.lock import PORTAL_JOB_LOCK, SingleWriterLock, take_job_turn, take_turn  # noqa: E402
from scripts import publish_emission as publisher  # noqa: E402

SETTLE_S, POLL_S = 60.0, 30.0                   # as the sweep: a job that starts at the same moment shows its lock first
WAY_BACK_S = 120.0                              # how long a refused night waits for the lock of `data/`
PACE_S = 1.0                                    # between two requests
PAYLOADS = publisher.SWEEP_PAYLOADS             # data/projects.json, viewer/projects.data.js
#: What a rebuild reads in the output tree beside the link cache: the former names of projects, the corrected national links,
#: and the rows that its own gate compares with. Without them the copy would give another payload than the tree.
TREE_FILES = ("project_aliases.json", "twur_overrides.json", "clean.tsv")


@dataclass(frozen=True)
class Place:
    """Where the job works: the repository, and the folder in which the gazette cycle holds its lock."""

    repo: Path
    gazettes: Path

    data = property(lambda self: self.repo / "data")
    cache = property(lambda self: self.data / ".link_cache")
    note = property(lambda self: self.cache / "asked_projects.json")
    record = property(lambda self: self.cache / "nightly_runs.jsonl")
    changes = property(lambda self: self.repo / "pending" / "changes.jsonl")
    # beside `.link_cache` and not in it: every folder there is read as a project
    copy = property(lambda self: self.data / ".nightly_copy")
    backup = property(lambda self: self.data / ".nightly_backup")


@dataclass(frozen=True)
class Options:
    wait_minutes: float = 0.0
    max_minutes: float = 25.0
    deadline: str | None = None
    max_projects: int | None = None
    publish: bool = False
    dry_run: bool = False


@dataclass
class Deps:
    """What reaches outside: tests pass doubles."""

    asking: Callable                            # a context; inside, (cache, project id) -> the report of `links.refresh_project`
    city_answers: Callable                      # () -> (answered, why not)
    rebuild: Callable                           # (payload to start from, output tree, viewer folder) -> (done, why not)
    viewer_check: Callable                      # () -> (good, why not)
    publish: Callable                           # (the list of asked projects) -> (exit code, last line)
    clock: Callable = field(default=lambda: datetime.now().astimezone())
    sleep: Callable = time.sleep


class Stop(Exception):
    """The run ends here, with one of the results of `urtpe.nightly.EXIT`."""

    def __init__(self, result: str, cause: str = ""):
        super().__init__(cause)
        self.result, self.cause = result, cause


# --- files ----------------------------------------------------------------------------------------------

def _write(path: Path, text: str) -> None:
    """All or nothing: a computer that goes off must not leave half a list."""
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8")
    os.replace(part, path)


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _remove(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)
        if path.exists():
            print("[WARN] could not remove %s; the next run removes it" % path, file=sys.stderr)


def _mirror(source: Path, target: Path) -> None:
    """`target` holds the same files as `source`, with their times. A source that does not exist or is empty means: no folder."""
    files = [f for f in source.iterdir() if f.is_file()] if source.is_dir() else []
    if not files:
        if target.is_dir():
            shutil.rmtree(target)
        return
    target.mkdir(parents=True, exist_ok=True)
    for f in files:
        shutil.copy2(f, target / f.name)
    for f in target.iterdir():
        if f.is_file() and not (source / f.name).exists():
            f.unlink()


class Backup:
    """The data of the projects from before the job asked them: `data/.nightly_backup/<start of the run>/<folder>`.

    An empty folder says that the project had no folder of its own name: it reads its former name (`project_aliases.json`), and
    the refresh writes a new one. A copy of an earlier broken night is never replaced, because only that one is published."""

    def __init__(self, place: Place, now: datetime):
        self.cache, self.root, self.mine = place.cache, place.backup, place.backup / now.strftime("%Y%m%dT%H%M%S")

    def _folder(self, pid: str) -> Path:
        return links._project_cache_dir(self.cache, pid)

    def of(self, pid: str) -> Path | None:
        name = self._folder(pid).name
        return next((d / name for d in sorted(self.root.iterdir()) if (d / name).is_dir()), None) if self.root.is_dir() else None

    def take(self, pid: str) -> None:
        if self.of(pid) is None:
            folder, part = self._folder(pid), self.mine / (self._folder(pid).name + ".part")
            _remove(part)
            part.mkdir(parents=True)
            if folder.is_dir():
                _mirror(folder, part)
            part.rename(self.mine / folder.name)          # a copy that was cut in the middle keeps the other name

    def give_back(self, pids, keep_times: bool) -> list[str]:
        """Put the earlier data back. Returns the projects that have no copy. The caller holds the lock of `data/`."""
        missing = []
        for pid in pids:
            copy = self.of(pid)
            if copy is None:
                missing.append(pid)
                continue
            times = answers.read(links.resolve_cache_dir(self.cache, pid)) if keep_times else {}
            _mirror(copy, self._folder(pid))
            for source, when in times.items():
                answers.note(links.resolve_cache_dir(self.cache, pid), [source], when)
        return missing

    def discard(self, pid: str | None = None) -> None:
        if pid is None:
            _remove(self.root)
        elif (copy := self.of(pid)) is not None:
            _remove(copy)


# --- one night ------------------------------------------------------------------------------------------

def why_no_answer(report: dict) -> str:
    """Why the city did not answer everything that was asked for a project, or "". The stored copy of the national page is
    read too, but a fault of it is no failure of the city."""
    error = str(report.get("error") or "")
    if error and not error.startswith("view absorb:"):
        return one_line(error)
    missing = [s for s in nightly.CITY_SOURCES if s in (report.get("not_answered") or ())]
    return "no complete answer: " + ", ".join(missing) if missing else ""


def _same(changed: list[str], word: str) -> str:
    return "%d %s: %s%s" % (len(changed), word, ", ".join(changed[:10]), " and more" if len(changed) > 10 else "")


class Night:
    def __init__(self, options: Options, deps: Deps, place: Place, tree: SingleWriterLock, record: dict, started: datetime):
        self.o, self.deps, self.place, self.tree, self.record, self.started = options, deps, place, tree, record, started
        self.locked = deps.clock()
        self.backup = Backup(place, started)
        self.note: dict[str, dict] = {}
        self.checked = False                    # past the checks: from here on an ending must leave a clean state
        self.tree_differs = False               # the payload files of the tree do not hold what HEAD holds
        self.before_publishing = ""             # HEAD just before the publisher ran

    # --- Git, read only: the commit and the push belong to the publisher
    def git(self, *args) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], cwd=self.place.repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              env={**os.environ, **publisher._NO_PROMPT_ENV})

    def _git(self, *args) -> str:
        proc = self.git(*args)
        if proc.returncode:
            raise RuntimeError("git %s failed: %s" % (args[0], proc.stderr.strip()))
        return proc.stdout

    def head(self) -> str:
        return self._git("rev-parse", "HEAD").strip()

    def load_published(self) -> None:
        text = {rel: self._git("show", "HEAD:" + rel) for rel in PAYLOADS}
        self.published, self.source_text = {rel: publisher._parse_payload(t) for rel, t in text.items()}, text[publisher.PAYLOAD]

    # --- the list
    def save_note(self) -> None:
        _write(self.place.note, json.dumps(self.note, ensure_ascii=False, indent=1))

    def forget(self, pids=None) -> None:
        """These projects are settled (default: all). The list goes first: a copy without a name in the list is discarded by the
        next run, but a name without a copy could not be put back."""
        self.note = {} if pids is None else {p: e for p, e in self.note.items() if p not in set(pids)}
        if self.place.note.exists():
            self.save_note()
        if pids is None:
            self.backup.discard()
        else:
            for pid in pids:
                self.backup.discard(pid)

    # --- 2. the checks
    def check_the_tree(self) -> None:
        waiting = publisher.unpushed_work(self.git)
        if waiting:
            raise Stop("unpushed_work", "work of others is not pushed: " + "; ".join(waiting[:3]))
        self.load_published()
        dirty = [line[3:].strip().strip('"') for line in self._git(
            "status", "--porcelain", "--untracked-files=no", "--", *publisher.OWNED_PATHS, *publisher.CODE_PATHS).splitlines() if line.strip()]
        if not dirty:
            return
        cause = "uncommitted: " + ", ".join(dirty[:5])
        if self.note and set(dirty) <= set(PAYLOADS):
            wrong = []                          # the rest of our own broken night? Then this run publishes it.
            for rel in dirty:
                try:
                    now = publisher._parse_payload((self.place.repo / rel).read_text(encoding="utf-8"))
                    wrong += ["%s: %s %s" % (rel, pid, text) for pid, text in nightly.explain(self.published[rel], now, nightly.scopes(self.note))]
                except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                    wrong.append("%s cannot be read (%s)" % (rel, type(exc).__name__))
            if not wrong:
                self.tree_differs = True
                return
            cause += ". No broken night of this job explains it: " + "; ".join(wrong[:3])
        raise Stop("dirty_tree", cause)

    def make_copy(self) -> None:
        _remove(self.place.copy)
        shutil.copytree(self.place.cache, self.place.copy / ".link_cache")
        for name in TREE_FILES:
            if (self.place.data / name).is_file():
                shutil.copy2(self.place.data / name, self.place.copy / name)
        self.source = self.place.copy / "published.data.js"
        self.source.write_text(self.source_text, encoding="utf-8")

    def rebuilt_copy(self) -> dict:
        done, why = self.deps.rebuild(self.source, self.place.copy, self.place.copy / "viewer")
        if not done:
            raise Stop("rebuild_failed", "the rebuild of the copy: " + why)
        at = {"data/projects.json": self.place.copy / "projects.json", publisher.PAYLOAD: self.place.copy / "viewer" / "projects.data.js"}
        return {rel: publisher._parse_payload(at[rel].read_text(encoding="utf-8")) for rel in PAYLOADS}

    def changed(self, payload: dict) -> list[str]:
        """The projects that differ from the published payload, in its order."""
        found = {pid for rel in PAYLOADS for pid in nightly.changed_ids(self.published[rel], payload[rel])}
        return [p["project_id"] for p in payload[publisher.PAYLOAD]["projects"] if p["project_id"] in found]

    def broken(self, payload: dict) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for rel in PAYLOADS:
            for pid, text in nightly.explain(self.published[rel], payload[rel], nightly.scopes(self.note)):
                if text not in out.setdefault(pid, []):
                    out[pid].append(text)
        return out

    def check_nothing_foreign(self) -> None:
        """Does the committed payload hold what the present caches and code give? If not, somebody's change is not published, and
        the rule could take it for an answer of the city."""
        payload = self.rebuilt_copy()
        whole = self.broken(payload).get("", [])
        changed = self.changed(payload)
        foreign = [p for p in changed if p not in self.note]
        if whole or foreign:
            raise Stop("foreign_change", "; ".join([*whole, *([_same(foreign, "projects changed and were not published")] if foreign else [])]))
        settled = [p for p in self.note if p not in changed]
        if settled:                             # a gazette published them, or their project is gone; an old copy must not come back
            self.forget(settled)

    # --- 3. the questions
    def last_asked(self) -> dict[str, datetime | None]:
        out = {}
        for p in self.published[publisher.PAYLOAD]["projects"]:
            folder = links.resolve_cache_dir(self.place.cache, p["project_id"])
            try:
                out[p["project_id"]] = nightly.last_asked(answers.read(folder), json.loads(_read(folder / "result.json") or ""))
            except (ValueError, AttributeError, TypeError):
                out[p["project_id"]] = None     # no readable cache: the question will fail and name it
        return out

    def choose(self) -> list[nightly.Choice]:
        batches, self.record["change_log"] = nightly.read_changes(_read(self.place.changes))
        self.records = read_records(self.place.record)
        chosen = nightly.choose(self.published[publisher.PAYLOAD]["projects"], self.last_asked(), batches, self.records,
                                self.started.date(), self.o.max_projects)
        self.record["first"] = sum(c.why == "changed" for c in chosen)
        self.record["due"] = len(chosen) - self.record["first"]
        return chosen

    def ask(self, chosen: list[nightly.Choice]) -> None:
        stop = nightly.stop_time(self.started, self.locked, self.o.deadline, self.o.max_minutes)
        self.record["stop_at"] = stop.isoformat(timespec="seconds")
        in_a_row = 0
        with self.deps.asking() as question:
            for c in chosen:
                if self.deps.clock() >= stop or in_a_row >= nightly.FAILURES_IN_A_ROW:
                    break
                pid = c.project_id
                self.backup.take(pid)
                self.note[pid] = {"scopes": ["city"], "at": self.deps.clock().isoformat(timespec="seconds")}
                self.save_note()
                try:
                    why = why_no_answer(question(self.place.cache, pid))
                except Exception as exc:  # noqa: BLE001 - one project never ends the night
                    why = one_line("%s: %s" % (type(exc).__name__, exc))
                self.record["asked"] += 1
                if why:
                    self.record["failed"][pid] = why
                    in_a_row += 1
                else:
                    self.record["answered"].append(pid)
                    in_a_row = 0
                print("%s %s" % ("FAILED" if why else "asked", pid) + (": " + why if why else ""), flush=True)

    # --- 4. the rule
    def sync(self, pids) -> None:
        for pid in pids:
            _mirror(links._project_cache_dir(self.place.cache, pid), links._project_cache_dir(self.place.copy / ".link_cache", pid))

    def accepted(self) -> dict:
        """The payload of the night, with every project that breaks the rule put back and named."""
        self.sync([*self.record["answered"], *self.record["failed"]])
        held = self.record["held_back"]
        while True:
            payload = self.rebuilt_copy()
            wrong = self.broken(payload)
            if not wrong:
                return payload
            named = {h["project_id"] for h in held}
            stray = [p for p in wrong if p not in self.note or p in named]     # nothing to put back, or it did not help
            if stray:
                raise Stop("refused", "; ".join("%s%s" % (p + ": " if p else "", wrong[p][0]) for p in stray[:3]))
            held += [{"project_id": pid, "reason": one_line("; ".join(texts[:3]))} for pid, texts in wrong.items()]
            if len(held) > nightly.MAX_HELD_BACK:
                raise Stop("refused", _same([h["project_id"] for h in held], "projects break the rule of the publication"))
            missing = self.backup.give_back(wrong, keep_times=True)
            if missing:
                raise Stop("refused", _same(missing, "projects have no copy of their earlier data"))
            self.sync(wrong)

    # --- 5. the publication
    def rebuild_tree(self) -> tuple[bool, str]:
        """The rebuild of the cycle, from the published payload. The child takes the lock of `data/`, so this job frees it."""
        self.tree.release()
        self.tree_differs = True
        return self.deps.rebuild(self.source, self.place.data, self.place.repo / "viewer")

    def tree_is_published(self) -> bool:
        return not self._git("status", "--porcelain", "--", *publisher.OWNED_PATHS).strip()

    def publish(self) -> str:
        self.before_publishing = self.head()
        self.record["publish"] = "failed"       # until the publisher says otherwise, also when it breaks
        code, why = self.deps.publish(self.place.note)
        if code == 0:
            self.record["publish"] = "published"
            return ""
        moved = self.head() != self.before_publishing
        if code == 2 and not moved:
            self.record["publish"] = "refused"
        return "the publisher ended with %s: %s" % (code, why)

    def go(self) -> str:
        """The result of the run. Any other ending is a `Stop`."""
        self.note = nightly.read_note(_read(self.place.note))
        self.check_the_tree()
        ok, why = self.deps.city_answers()
        if not ok:
            raise Stop("city_unavailable", why)
        if not self.note:
            self.backup.discard()               # the rest of a run that ended before it asked anybody
        self.make_copy()
        self.check_nothing_foreign()
        self.checked = True

        self.ask(self.choose())
        payload = self.accepted()
        changed = self.record["changed"] = self.changed(payload)
        self.record["cards"] = nightly.moved_cards(self.published[publisher.PAYLOAD], payload[publisher.PAYLOAD])
        if not changed:
            if self.tree_differs:               # a broken night left a change that the city took back
                done, why = self.rebuild_tree()
                if not done or not self.tree_is_published():
                    raise Stop("rebuild_failed", why or "the rebuilt payload does not equal HEAD; a person looks at it")
                self.tree_differs = False
            if self.o.publish and self._git("rev-list", "origin/main..HEAD").strip():
                why = self.publish()            # a commit whose push failed
                if why:
                    raise Stop("publish_failed", why)
            if len(self.record["failed"]) >= nightly.FAILURES_IN_A_ROW and not self.record["answered"]:
                # `unchanged` counts as good, and this night learned nothing (seen 2026-12-31 in an offline night). Fewer
                # failures say something about these projects and nothing about the city: `silent_projects` names them.
                raise Stop("city_unavailable", "%d projects were asked and none gave a complete answer; %s: %s" % (
                    self.record["asked"], *next(iter(self.record["failed"].items()))))
            return "unchanged"
        if not self.o.publish:
            return "not_published"

        done, why = self.rebuild_tree()
        if not done:
            raise Stop("rebuild_failed", why)
        good, why = self.deps.viewer_check()
        if not good:
            raise Stop("refused", "the check of the viewer: " + why)
        why = self.publish()
        if why:
            raise Stop("refused", why)          # `leave` sees whether a commit was made
        return "published"

    # --- the end
    def leave(self, result: str, cause: str) -> tuple[str, str]:
        """What each ending leaves behind (design D6). No path of it discards a change of the working tree by Git."""
        try:
            if self.before_publishing and result not in nightly.GOOD and self.head() != self.before_publishing:
                result = "publish_failed"       # the commit exists, so the new data are the published ones
            if result in nightly.GOOD or result == "publish_failed":
                self.forget()
            elif self.checked and result != "not_published":
                cause = "; ".join(filter(None, [cause, self.way_back()]))
        except Exception as exc:  # noqa: BLE001 - the record must be written; the list and the copies stay for the next run
            cause = one_line("%s; the way back failed: %s: %s" % (cause, type(exc).__name__, exc))
        _remove(self.place.copy)
        return result, cause

    def way_back(self) -> str:
        """The earlier data and the earlier times of every project in the list, and the published payload. "" or what is left."""
        if not self.tree._held:
            turn = take_turn(self.tree, SingleWriterLock(self.place.gazettes), wait_s=WAY_BACK_S, settle_s=0.0, poll_s=min(POLL_S, 10.0),
                             clock=lambda: self.deps.clock().timestamp(), sleep=lambda s: self.deps.sleep(s))
            if turn.blocked_by:
                return "the lock of data/ was not free for the way back (%s); the next run goes on from the list" % turn.blocked_by
        missing = self.backup.give_back(self.note, keep_times=False)
        if self.tree_differs:
            done, why = self.rebuild_tree()
            if not done or not self.tree_is_published():
                return "the payload in the tree does not equal HEAD (%s); a person looks at it" % (why or "rebuilt")
            self.tree_differs = False
        if missing:
            return _same(missing, "projects have no copy of their earlier data")
        self.forget()
        return ""


# --- the record -----------------------------------------------------------------------------------------

def read_records(path: Path) -> list[dict]:
    out = []
    for line in (_read(path) or "").splitlines():
        with contextlib.suppress(ValueError):
            out.append(json.loads(line))
    return [r for r in out if isinstance(r, dict)]


def _append(path: Path, record: dict) -> None:
    """A record that cannot be written never changes the exit code."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as exc:
        print("[WARN] the record of this run could not be written: %s" % exc, file=sys.stderr)


def _state_after(night: Night, record: dict, today) -> None:
    """The age of the oldest answer, how many projects have none, and who never answers."""
    asked = night.last_asked()
    known = [t for t in asked.values() if t]
    record["never"] = len(asked) - len(known)
    record["oldest_days"] = (today - min(known).date()).days if known else None
    record["silent"] = nightly.silent_projects([*read_records(night.place.record), record], asked)


def _new_record(started: datetime) -> dict:
    return {"started_at": started.isoformat(timespec="seconds"), "finished_at": "", "result": "", "exit_code": None, "cause": "", "waited_s": 0,
            "stop_at": "", "change_log": "", "first": 0, "due": 0, "asked": 0, "answered": [], "failed": {}, "changed": [], "held_back": [],
            "cards": [], "silent": [], "oldest_days": None, "never": None, "publish": "skipped"}


def run(options: Options, deps: Deps, place: Place) -> int:
    started = deps.clock()
    if options.dry_run:
        return dry_run(options, deps, place, started)
    record = _new_record(started)
    job, tree = SingleWriterLock(place.data, name=PORTAL_JOB_LOCK), SingleWriterLock(place.data)
    until = nightly.stop_time(started, started, options.deadline, 7 * 24 * 60).timestamp() if options.deadline else None
    turn = take_job_turn(job, tree, SingleWriterLock(place.gazettes), wait_s=options.wait_minutes * 60, settle_s=SETTLE_S, poll_s=POLL_S,
                         stop_at=until, clock=lambda: deps.clock().timestamp(), sleep=lambda s: deps.sleep(s))
    record["waited_s"] = int(round(turn.waited_s))
    if turn.blocked_by:
        who = {"cycle": place.gazettes, "job": job.path, "writer": tree.path}[turn.blocked_by]
        result, cause = "lock_held", "%s: pid %s holds %s" % (turn.blocked_by, turn.holder.pid if turn.holder else "?", who)
    else:
        night = Night(options, deps, place, tree, record, started)
        try:
            try:
                result, cause = night.go(), ""
            except Stop as stop:
                result, cause = stop.result, stop.cause
            except Exception as exc:  # noqa: BLE001 - a fault of the job itself must leave a clean tree and a record too
                result, cause = "refused", one_line("%s: %s" % (type(exc).__name__, exc))
            result, cause = night.leave(result, cause)
            if night.checked:
                with contextlib.suppress(Exception):       # figures for the page; they never end a run
                    _state_after(night, record, started.date())
        finally:
            tree.release()
            job.release()
    record.update(result=result, cause=one_line(cause), exit_code=nightly.EXIT[result], finished_at=deps.clock().isoformat(timespec="seconds"))
    _append(place.record, record)
    print("[INFO] %s: asked %d, changed %d, held back %d%s" % (result, record["asked"], len(record["changed"]), len(record["held_back"]),
                                                              ". " + record["cause"] if cause else ""))
    return nightly.EXIT[result]


def dry_run(options: Options, deps: Deps, place: Place, started: datetime) -> int:
    """Whom this run would ask, and why. It takes no lock, asks nobody and writes nothing."""
    night = Night(options, deps, place, SingleWriterLock(place.data), _new_record(started), started)
    night.note = nightly.read_note(_read(place.note))
    try:
        night.check_the_tree()
    except Stop as stop:
        print("this run would end as %s: %s" % (stop.result, stop.cause))
    night.load_published()
    for c in night.choose():
        print("%-8s %s  %s" % (c.why, c.asked.date().isoformat() if c.asked else "never     ", c.project_id))
    print("%d changed on a district page, %d due; change log: %s" % (night.record["first"], night.record["due"], night.record["change_log"] or "read"))
    return 0


# --- the real commands ----------------------------------------------------------------------------------

@contextlib.contextmanager
def asking():
    """The refresh of the whole repository, without a search key: no parcel search and no 168 list. One failed permit ends the
    permits of its project, because a stalled request takes 127 s and three projects in a row end the night."""
    with links.paced(PACE_S):
        yield lambda cache, pid: links.refresh_project(cache, pid, permit_budget=links.RereadBudget(max_failures=1))


def rebuild_command(python: str, source, out, viewer) -> tuple:
    return (python, "-m", "urtpe.cli", "--from-js", str(source), "-o", str(out), "--viewer", str(viewer), "--links")


def _command(argv, repo: Path, timeout: int) -> tuple[int, str]:
    """(exit code, the last line that it said). A command that cannot start or does not end is -1, never a crash."""
    try:
        proc = subprocess.run([str(a) for a in argv], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return -1, one_line("%s: %s" % (type(exc).__name__, exc))
    said = [line for line in (proc.stderr.strip() or proc.stdout.strip()).splitlines() if line.strip()]
    return proc.returncode, one_line(said[-1]) if said else ""


def real_place() -> Place:
    from urtpe.archive import DEFAULT_ARCHIVE_ROOT
    return Place(ROOT, Path(DEFAULT_ARCHIVE_ROOT))


def real_deps(place: Place) -> Deps:
    def good(argv, timeout):
        code, said = _command(argv, place.repo, timeout)
        return code == 0, "" if code == 0 else "exit %s: %s" % (code, said)
    return Deps(asking=asking, city_answers=city_answers,
                rebuild=lambda source, out, viewer: good(rebuild_command(sys.executable, source, out, viewer), 900),
                viewer_check=lambda: good(("node", "scripts/viewer_smoke.js"), 300),
                publish=lambda asked: _command((sys.executable, "scripts/publish_emission.py", "--asked", asked), place.repo, 900))


def parse_args(argv=None) -> Options:
    def number(low, kind=float, strict=False):
        def read(text):
            value = kind(text)
            if not value >= low or strict and value == low:
                raise ValueError(text)
            return value
        read.__name__ = "number"
        return read

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--wait-minutes", type=number(0), default=0.0, help="wait this long for the cycle, the sweep and every writer (default: do not wait)")
    ap.add_argument("--max-minutes", type=number(0, strict=True), default=25.0, help="the questions end this long after the job got its turn (default 25)")
    ap.add_argument("--deadline", metavar="HH:MM", default=None, help="the waiting and the questions end at this clock time too; a time already past means tomorrow")
    ap.add_argument("--max-projects", type=number(1, int), default=None, help="ask at most this many projects")
    ap.add_argument("--publish", action="store_true", help="publish the changes through scripts/publish_emission.py --asked (default: off)")
    ap.add_argument("--dry-run", action="store_true", help="name the projects and why; ask nobody and write nothing")
    args = ap.parse_args(argv)
    if args.deadline is not None:
        now = datetime.now()
        try:
            nightly.stop_time(now, now, args.deadline, 1)
        except ValueError as exc:
            ap.error(str(exc))
    return Options(**vars(args))


def main(argv=None) -> int:
    options = parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")   # a console of another code page must not end the run
    place = real_place()
    return run(options, real_deps(place), place)


if __name__ == "__main__":
    raise SystemExit(main())
