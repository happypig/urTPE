"""The PDF-cycle coordinator's pure logic: no I/O.

openspec change a4-pdf-cycle-coordinator (optimization board, A4). The coordinator runs the
existing commands in one fixed order, stops at the first refusal, and records where it
stopped. This module holds the parts that need no disk, no clock and no process: the step
list as data, how a gazette to ingest is chosen, when a cycle stops, how the record changes,
which exit code a run returns. `scripts/run_cycle.py` supplies the adapters.

Three decisions are worth reading before changing anything here.

**The archive decides, not a status word.** `poll_gazette.py` reports `new_gazette` once:
the poll that archives a gazette updates the poller's state, so every later poll says
`unchanged`. Any poll can be that first one, including one started by hand (both real catches
so far were). A coordinator that waited for the word would archive a gazette and never ingest
it. So the gazette to ingest is chosen from the archive: the newest one that is newer than the
emitted dataset, whose file matches its archive entry, and that the record shows neither
finished nor stopped.

**The 168 list never stops a cycle** (openspec poll-168-not-fatal). It decides nothing about a
gazette, and the snapshot of the poll serves only the coverage report, which can use the last good
one. The gazette of 2026-11-25 waited three days because the list came back empty, so a failed poll
is recorded with its cause and the cycle goes on. A failed poll of the gazette page still stops the
cycle, and so does a later step whose own requests to the city fail.

**A gazette waits for the city host, before the ingest** (the same change). The refresh after the
ingest searches about a hundred parcels on `gis.uro.taipei`, and one failed search stops the hash for
a person, with a dataset that no reader sees yet. So the cycle asks that host about a case that it
certainly holds before it starts an ingest. No answer is `city_unavailable`: nothing is written, the
hash is not marked, and the next run asks again. It never asks for the 168 list: a list that is down
alone must not hold a gazette.

**The permit files never stop a cycle** (openspec permit-files-renewed). They are a witness of one date. The renewal stands
directly before the rebuild, so new files change the payload only in a run that publishes it or leaves it to a person.

**A refusal waits for a person; a busy moment does not.** A non-zero exit is a refusal, not a
flake (AGENTS.md), so a hash that stopped at one is never retried by a later scheduled run. A
held lock (exit 5), a dirty tree, another running cycle and a city host that does not answer before
the ingest are transient: the data was not refused, only the moment.

**The emission and the report are published last, after the hash is finished** (design D13, and
openspec a5-cycle-emission-publication). The coordinator's own git use is read-only, but after a
finished ingest it runs two child commands, emission first: `publish_emission.py`, which commits
and pushes the ten emission paths (the operator's decision of 2026-11-23 reversed U-D2 for the
emission), then the existing `publish_release_diff.py`, which publishes the four generated pages
(release-diff report, coverage report, domain model, ETL page) as one set when the report or the
payload counts changed. A failed publication is its own outcome and never brings the ingest back;
a failed emission publication also stops the report publication, because the pages would describe
an emission that did not land.

**Progress is kept after every step.** The ingest updates the dataset, so once it has run the
gazette no longer looks newer. If a later step then stops on a held lock, only a progress
entry can tell the next run to resume at that step rather than conclude there is nothing to do.

The record never keys on 編號, `recno` or `project_id`.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass
from typing import Callable, NamedTuple

STEP_ORDER = ("poll_gazette", "poll_p168", "detect", "ingest", "refresh",
              "find_new_cases", "renew_permits", "renew_licences", "rebuild", "post_ingest_check", "tests", "viewer_smoke", "publish_emission", "publish_report")

#: The two steps that ask data.taipei for newer files, each with its field in the record. No result of them stops a run
#: (permit-files-renewed, building-licence-numbers). One step for each pair, so a refusal or a timeout of one leaves the other alone.
RENEWALS = {"renew_permits": "permit_files", "renew_licences": "licence_files"}

#: The two steps that run AFTER the hash is recorded finished, each a child command that commits
#: and pushes (a5-cycle-emission-publication). Neither is tracked as progress, a failure of either
#: is `publish_failed` and never a refusal, and the second does not run after a failure of the first.
PUBLICATION_STEPS = ("publish_emission", "publish_report")

#: The two flags that pass a refusal. No step may carry either (AGENTS.md: a non-zero exit is
#: a refusal, and `--allow-reconcile-block` and `--no-archive` are marked dangerous for a reason).
FORBIDDEN_FLAGS = ("--allow-reconcile-block", "--no-archive")

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_LOCKED = 5      # the code urtpe.cli returns for LockHeld
EXIT_DIRTY = 6
EXIT_CITY = 7        # the city host gave no answer before the ingest
EXIT_LEDGER = 8      # the code urtpe.cli returns for a ledger line that cannot be read
#: The ingest refused and says why. The dataset is not written (exit 2 writes the archive and its index), a person must
#: act, and a second try gives the same.
INGEST_REFUSALS = (2, 3, 4, EXIT_LEDGER)

OUTCOMES = ("nothing_new", "ingested", "already_done", "refused", "stopped",
            "awaiting_diagnosis", "locked", "another_cycle", "dirty_tree", "publish_failed",
            "city_unavailable")

_EXIT_FOR_OUTCOME = {
    "nothing_new": EXIT_OK, "ingested": EXIT_OK, "already_done": EXIT_OK,
    "refused": EXIT_FAILED, "stopped": EXIT_FAILED, "awaiting_diagnosis": EXIT_FAILED,
    "locked": EXIT_LOCKED, "another_cycle": EXIT_LOCKED,
    "dirty_tree": EXIT_DIRTY, "city_unavailable": EXIT_CITY,
    "publish_failed": EXIT_FAILED,
}

#: The tracked paths a cycle rewrites, and so the paths whose uncommitted changes another
#: session could mix with the cycle's output: what an ingest emits, what the check regenerates,
#: and the current-dataset sentence that `sync_etl_process.py` keeps in `openspec/config.yaml`.
#: Also the code an ingest runs, `urtpe/` and `scripts/` (operator's word 2026-11-24): another
#: session left `urtpe/links.py` edited while the cycle went live, and an ingest with half-edited
#: code would write an emission no commit explains. Only tracked files count (see
#: `run_cycle._real_git_dirty`), so a scratch probe script does not stop a cycle.
#: A test asserts each exists, so the list cannot drift silently when a file moves.
OWNED_PATHS = (
    "data/projects.json",
    "data/raw.tsv",
    "data/clean.tsv",
    "data/merged.tsv",
    "data/review_report.txt",
    "viewer/projects.data.js",
    "viewer/patched_values.data.js",  # written by the ingest with the payload (patched-values-on-the-page)
    "viewer/index.html",
    "viewer/dashboard.html",     # rewritten by an ingest; the emission publisher commits it
    "docs/etl_process.html",
    "docs/domain-model.html",
    "docs/release-diff.html",
    "docs/coverage-report.html",
    "openspec/config.yaml",
    "urtpe/",
    "scripts/",
)


@dataclass(frozen=True)
class Step:
    """One command of the cycle. `argv` is None for the one internal step, detection."""

    name: str
    argv: tuple[str, ...] | None
    timeout: int           # seconds; a timeout counts as a failed step
    writes: bool           # writes the emitted files or the cache


def build_steps(python: str = "python", pdf: str = "<pdf>", dry_run: bool = False,
                archive_root: str | None = None) -> list[Step]:
    """The cycle as data, in the fixed order. No step is git, and none carries a bypass flag.

    `archive_root`, when the operator chose one, goes to both polls: the coordinator reads the
    archive there, so the polls must write there too. It also makes the report publication a
    `--dry-run`: a hand or smoke cycle on an alternate archive must never push the real report."""
    poll_flags = ("--json", "--dry-run") if dry_run else ("--json",)
    if archive_root:
        poll_flags = (*poll_flags, "--archive-root", str(archive_root))
    steps = [
        Step("poll_gazette", (python, "scripts/poll_gazette.py", *poll_flags), 300, False),
        Step("poll_p168", (python, "scripts/poll_p168.py", *poll_flags), 300, False),
        Step("detect", None, 0, False),
        Step("ingest", (python, "-m", "urtpe.cli", pdf, "-o", "data", "--viewer", "viewer",
                        "--links", "--recover-truncated"), 900, True),
        Step("refresh", (python, "scripts/refresh_awaiting_caches.py"), 1800, True),
        # find-new-cases: ends itself after 45 minutes and exits 0 when the city stalls, so a search
        # for new cases never keeps a gazette from its readers.
        Step("find_new_cases", (python, "scripts/find_new_cases.py", "--apply"), 3600, True),
        # permit-files-renewed: directly before the rebuild and not before the ingest. A refused ingest would leave
        # new files beside an old payload, and the guard of the next sweep would refuse. Its result never stops a run.
        # building-licence-numbers: the same for the licences.
        *(Step(name, (python, "scripts/renew_permit_files.py", "--files", files, "--json", "--apply",
                      *(("--archive-root", str(archive_root)) if archive_root else ())), 600, True)
          for name, files in (("renew_permits", "permits"), ("renew_licences", "licences"))),
        Step("rebuild", (python, "-m", "urtpe.cli", "--from-js", "viewer/projects.data.js",
                         "-o", "data", "--viewer", "viewer", "--links"), 900, True),
        Step("post_ingest_check", (python, "scripts/post_ingest_check.py"), 1800, True),
        Step("tests", (python, "-m", "pytest", "-q"), 1800, False),
        Step("viewer_smoke", ("node", "scripts/viewer_smoke.js"), 300, False),
        # a5-cycle-emission-publication: the emission publisher, only after a finished ingest and
        # before the report, so the pages are pushed after the data they describe. It
        # commits only the ten emission paths; the coordinator itself runs no git write.
        Step("publish_emission", (python, "scripts/publish_emission.py",
                                  *(("--dry-run",) if archive_root else ())), 600, False),
        # Design D13: the existing publisher, only after a finished ingest. It stages and
        # commits only the four generated pages, as one set; the coordinator itself runs no git.
        Step("publish_report", (python, "scripts/publish_release_diff.py",
                                *(("--dry-run",) if archive_root else ())), 600, False),
    ]
    assert tuple(s.name for s in steps) == STEP_ORDER
    return steps


def next_step_after(stage: str) -> str | None:
    """The step that follows `stage`, or None after the last one."""
    i = STEP_ORDER.index(stage)
    return STEP_ORDER[i + 1] if i + 1 < len(STEP_ORDER) else None


# --- choosing the gazette to ingest ---------------------------------------------------------

class Archived(NamedTuple):
    """An archived gazette: its id (an ISO date), the SHA-256 of its file, and the file."""

    gazette_id: str
    sha256: str
    path: str


@dataclass(frozen=True)
class Detection:
    """What detection found. `kind` is one of: none, candidate, resume, already_done,
    awaiting_diagnosis, unverified."""

    kind: str
    gazette_id: str = ""
    sha256: str = ""
    path: str = ""
    stage: str = ""        # for `resume` the step to restart at; for `awaiting_diagnosis` the failed one
    reason: str = ""


def pick_candidate(archived: list[Archived], dataset_date: str, state: dict,
                   verify: Callable[[Archived], tuple[bool, str]]) -> Detection:
    """Decide from the archive and the record, never from a poller's status word.

    A hash with a progress entry resumes first: its ingest already moved the dataset, so the
    date rule alone would say there is nothing to do. Otherwise only the NEWEST archived
    gazette newer than the dataset is considered. Each gazette is a complete list, so ingesting
    the newest one is enough, and an older unfinished one is simply superseded.
    """
    hashes = state.get("hashes", {})
    progress = [(e.get("at", ""), sha, e) for sha, e in hashes.items()
                if e.get("status") == "in_progress"]
    if progress:
        _, sha, entry = max(progress)
        path = next((a.path for a in archived if a.sha256 == sha), "")
        return Detection("resume", entry.get("gazette_id", ""), sha, path,
                         stage=entry.get("next_stage", ""))

    newer = [a for a in archived if a.gazette_id > dataset_date]
    if not newer:
        return Detection("none")
    newest = max(newer, key=lambda a: a.gazette_id)
    entry = hashes.get(newest.sha256)
    if entry and entry.get("status") == "finished":
        return Detection("already_done", newest.gazette_id, newest.sha256, newest.path)
    if entry and entry.get("status") == "stopped":
        return Detection("awaiting_diagnosis", newest.gazette_id, newest.sha256, newest.path,
                         stage=entry.get("stage", ""),
                         reason="stopped at %s with exit %s" % (entry.get("stage"), entry.get("exit_code")))
    ok, reason = verify(newest)
    if not ok:
        return Detection("unverified", newest.gazette_id, newest.sha256, newest.path, reason=reason)
    return Detection("candidate", newest.gazette_id, newest.sha256, newest.path)


# --- the stop rule ------------------------------------------------------------------------------

def classify_exit(step: str, exit_code: int, timed_out: bool = False) -> str:
    """`ok`, `transient` (exit 5: a lock was held) or `refusal` (anything else, a timeout too).

    The two publications are different: by then the ingest has finished, so a failure of either
    (exit 1, the push failed; exit 2, the tree or the count is not fit to publish from; a
    timeout) is `publish_failed`, never a refusal and never transient, and it must not undo the
    ingest. Exit 5 from a publisher is not a held lock: a publisher takes none."""
    if step in PUBLICATION_STEPS:
        return "ok" if exit_code == 0 and not timed_out else "publish_failed"
    if timed_out:
        return "refusal"
    if exit_code == 0:
        return "ok"
    if exit_code == EXIT_LOCKED:
        return "transient"
    return "refusal"


def exit_code_for(outcome: str) -> int:
    return _EXIT_FOR_OUTCOME[outcome]


# --- the poll of the 168 list, the one step whose failure does not stop the cycle -----------------

#: The words of a good 168 poll. Every other word is a failure, on the status page too.
P168_GOOD = ("first_seen", "changed", "unchanged")
CAUSE_LIMIT = 300


def one_line(text: str) -> str:
    """A cause as the record and the page hold it: one line, not long, and valid UTF-8 (a lone
    surrogate in an answer would make the append of the record raise)."""
    flat = " ".join(str(text).split())[:CAUSE_LIMIT]
    return flat.encode("utf-8", "replace").decode("utf-8")


def step_reason(name: str, exit_code: int, stderr: str = "", timed_out: bool = False) -> str:
    """Why a step stopped the cycle. A refusal over the correction ledger names its lines, because the page shows this
    text and nobody reads the output of the night (stop-on-unreadable-ledger-line)."""
    if timed_out:
        return "%s timed out" % name
    said = [line for line in (stderr or "").splitlines() if line.strip()]
    if name == "ingest" and exit_code == EXIT_LEDGER and said:
        return "%s exited %s: %s" % (name, exit_code, one_line(said[-1]))
    return "%s exited %s" % (name, exit_code)


def gazette_poll_reason(word: str, stdout: str) -> str:
    """Why the poll of the gazette page stopped the cycle: how often it asked, and its last cause.

    The number is what the poll said. After a timeout, an unreadable answer or an answer without the
    number nobody knows it, so the text gives none (gazette-poll-retry)."""
    text = "poll_gazette: %s" % word
    if word != "failed":
        return text
    body = json.loads(stdout)
    tries, cause = body.get("tries"), one_line(body.get("error") or "")
    if isinstance(tries, int) and tries > 0:
        text += " after %d %s" % (tries, "try" if tries == 1 else "tries")
    return "%s: %s" % (text, cause) if cause else text


def read_p168_poll(exit_code: int, stdout: str, stderr: str = "", timed_out: bool = False,
                   limit: int = 0) -> tuple[str, str]:
    """(the word for the record, the cause). A good poll has no cause, a failed one always has.

    A good word with another exit code is `failed`: recorded as it stands, it would read as good."""
    if timed_out:
        return "timeout", "no answer within %d s" % limit
    try:
        body = json.loads(stdout)
        word = body["status"]
    except (ValueError, KeyError, TypeError):
        last = next((ln for ln in reversed((stderr or "").splitlines()) if ln.strip()), "")
        return "malformed", one_line("unreadable answer, exit %s%s" % (exit_code, ": " + last if last else ""))
    if word in P168_GOOD:
        return (word, "") if exit_code == 0 else ("failed", "exit %s with the word %s" % (exit_code, word))
    if word != "failed":
        return "malformed", one_line("unknown status word %r, exit %s" % (word, exit_code))
    return "failed", one_line(body.get("cause") or body.get("error") or "no cause given, exit %s" % exit_code)


# --- the renewal of the permit files and of the licence files, whose result does not stop the cycle either ---

#: The words of a renewal after which the held files are the newest ones.
PERMITS_GOOD = ("renewed", "unchanged")


def read_renewal(exit_code: int, stdout: str, stderr: str = "", timed_out: bool = False, limit: int = 0) -> dict:
    """The answer of `renew_permit_files.py` for the record. Each word that is not good has a cause.

    A good word with another exit code is `failed`: recorded as it stands, it would read as good."""
    if timed_out:
        return {"status": "timeout", "cause": "no answer within %d s" % limit}
    try:
        body = json.loads(stdout)
        said = {key: body[key] for key in ("status", "cause", "new", "numbers", "newest")}
    except (ValueError, KeyError, TypeError):
        last = next((ln for ln in reversed((stderr or "").splitlines()) if ln.strip()), "")
        return {"status": "malformed", "cause": one_line("unreadable answer, exit %s%s" % (exit_code, ": " + last if last else ""))}
    if said["status"] in PERMITS_GOOD:
        return said if exit_code == 0 else {**said, "status": "failed", "cause": "exit %s with the word %s" % (exit_code, said["status"])}
    if said["status"] not in ("refused", "failed"):
        return {"status": "malformed", "cause": one_line("unknown status word %r, exit %s" % (said["status"], exit_code))}
    return {**said, "cause": one_line(said["cause"] or "no cause given, exit %s" % exit_code)}


# --- the record of hashes -------------------------------------------------------------------------

def empty_state() -> dict:
    return {"hashes": {}}


def mark_in_progress(state: dict, sha256: str, gazette_id: str, next_stage: str, at: str) -> dict:
    state["hashes"][sha256] = {"status": "in_progress", "gazette_id": gazette_id,
                               "next_stage": next_stage, "at": at}
    return state


def mark_finished(state: dict, sha256: str, gazette_id: str, at: str) -> dict:
    state["hashes"][sha256] = {"status": "finished", "gazette_id": gazette_id, "at": at}
    return state


def mark_stopped(state: dict, sha256: str, gazette_id: str, stage: str, exit_code: int,
                 at: str) -> dict:
    state["hashes"][sha256] = {"status": "stopped", "gazette_id": gazette_id, "stage": stage,
                               "exit_code": exit_code, "at": at}
    return state


def resume_plan(state: dict, sha256: str) -> tuple[str, str]:
    """(gazette id, stage to restart at) for a stopped or in-progress hash; ValueError else."""
    entry = state.get("hashes", {}).get(sha256)
    if not entry or entry.get("status") not in ("stopped", "in_progress"):
        raise ValueError("no stopped or in-progress cycle for %s" % sha256)
    stage = entry["stage"] if entry["status"] == "stopped" else entry["next_stage"]
    return entry.get("gazette_id", ""), stage


# --- the record of runs -----------------------------------------------------------------------------

def make_record(now_iso: str, polls: dict, outcome: str, *, sha256: str = "",
                gazette_id: str = "", last_stage: str = "", failed_stage: str = "",
                exit_code: int | None = None, reason: str = "",
                poll_causes: dict | None = None, permit_files: dict | None = None,
                licence_files: dict | None = None) -> dict:
    """One line of `cycle_log.jsonl`. Every run writes one, including the quiet ones.

    `poll_causes` says why a poll in `polls` failed, for a poll that did not stop the run: `reason`
    belongs to the outcome, and a run with a failed 168 poll can end for a reason of its own.
    `permit_files` and `licence_files` are the results of the two renewals, for a run that reached them."""
    if outcome not in OUTCOMES:
        raise ValueError("unknown outcome: %r" % outcome)
    return {
        "time": now_iso,
        "polls": dict(polls),
        "poll_causes": dict(poll_causes or {}),
        "permit_files": dict(permit_files or {}),
        "licence_files": dict(licence_files or {}),
        "sha256": sha256,
        "gazette_id": gazette_id,
        "last_stage": last_stage,
        "failed_stage": failed_stage,
        "exit_code": exit_code_for(outcome) if exit_code is None else exit_code,
        "outcome": outcome,
        "reason": reason,
    }


def newest_record_age_hours(records: list[dict], now_iso: str) -> float | None:
    """Hours since the newest record, or None when there is none: a gap is visible from the
    records alone, without asking the publisher."""
    if not records:
        return None
    newest = max(dt.datetime.fromisoformat(r["time"]) for r in records)
    return (dt.datetime.fromisoformat(now_iso) - newest).total_seconds() / 3600.0


# --- the dirty-tree decision and the dataset's date --------------------------------------------------

def dirty_decision(candidate_ready: bool, dirty_paths: list[str]) -> str:
    """`refuse` only when a gazette is ready and an owned path has uncommitted changes. A quiet
    day is never stopped by a dirty tree: it writes nothing."""
    return "refuse" if candidate_ready and dirty_paths else "run"


_PUBLISHED_RE = re.compile(r'"published_date"\s*:\s*"(\d{4}-\d{2}-\d{2})"')


def parse_published_date(head_text: str) -> str:
    """The emitted dataset's publication date, from the head of `viewer/projects.data.js`."""
    m = _PUBLISHED_RE.search(head_text)
    if not m:
        raise ValueError("no published_date in the payload head")
    return m.group(1)
