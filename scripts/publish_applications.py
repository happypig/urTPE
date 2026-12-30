# -*- coding: utf-8 -*-
"""Publish the applications of the pending lane: two files under viewer/, one commit, one push.

    python scripts/publish_applications.py --dry-run   # every check, and nothing is written
    python scripts/publish_applications.py             # by hand, after a good daily run

openspec change applications-publication, part B1 (optimization board, step 14b). `pending_applications.py daily --publish`
starts it as a child after a good day. It owns `viewer/applications.data.js` and `viewer/applications.stamp.js` and
writes nothing else. It makes them from the pending dataset, the committed payload, the link cache and the answers of
the case platform (`urtpe/application_records.py`). The data file also names the uid of each project, from the bytes of the
identity ledger whose digest was checked (project-uid-on-the-page). A doubtful uid is left out and never stops the
publication: a line `[WARN] ...` on the error output names it, and `daily` keeps that line in the record of the run.

Exit codes: 0 published, or nothing to do; 2 refused, and no file was changed; 1 the commit or the push did not land.

- **It has an end.** The task of the lane has ten minutes, and the city part may use seven of them. `daily` gives the
  seconds that are left (`--seconds`, 90 at least). The steps with git have 80 of them, each its own limit (LIMITS), so
  the 120 seconds that the other publishers give to each git command do not fit here. The checks have the rest: they
  read about 700 cache files, and from a cold disk that takes more than 10 seconds (measured 2026-12-25).
- **A push sends every commit that is ahead**, also one of another session that waits for the user's word. So it
  refuses when local `main` is ahead by anything other than earlier commits of its own two files, and the push names
  the commit that was checked.
- **It gives way to the other writers.** It only looks at the locks of the gazette cycle and of `data/`. A day without a
  publication costs one day of age, and the page says how old it is.
- The two files are not in `urtpe.cycle.OWNED_PATHS`: a publication that failed must never stop the next gazette.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import answers, application_records, identity, pending_daily, platform_answers  # noqa: E402
from urtpe.archive import DEFAULT_ARCHIVE_ROOT  # noqa: E402
from urtpe.identity_store import IdentityLedger, parse_entries  # noqa: E402
from urtpe.lock import SingleWriterLock  # noqa: E402

FILES = ("viewer/applications.data.js", "viewer/applications.stamp.js")
PAYLOADS = ("data/projects.json", "viewer/projects.data.js")
CODE = ("urtpe", "scripts")
#: The tree whose lock `run_cycle.py` holds for its whole run. Looked at, never taken.
ARCHIVE_ROOT = Path(DEFAULT_ARCHIVE_ROOT)
#: Seconds for each step after the checks (design.md, point 2).
LIMITS = {"remote": 10, "commit": 15, "push": 45, "confirm": 10}
MIN_CHECKS = 10
#: `daily` ends a publisher that is this many seconds late, so it must hang and not only be slow.
GRACE = 5
#: What stands in .git while a person or another session is in the middle of something.
UNFINISHED = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")
#: Unattended, nobody answers a prompt for a credential, so git must fail at once.
NO_PROMPT = {"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}


class Refused(RuntimeError):
    """The state is not fit to publish from. Nothing was written. Exit 2."""


class Failed(RuntimeError):
    """The commit or the push did not land. Exit 1. The next good day repairs it."""


# ── commands with a limit ────────────────────────────────────────────────────

def run_bounded(command, seconds: float, *, cwd=None, env=None, end: bool = True) -> tuple[int, str, str]:
    """(exit code, output, errors), or subprocess.TimeoutExpired after `seconds`.

    `subprocess.run(timeout=...)` with pipes does not hold its limit on Windows: it ends git, and then waits for the
    pipe that git's helper (git-remote-https) still holds. So the output goes to files, and the whole tree is ended.
    With `end=False` a command that is too slow is left to finish by itself: a `git commit` that is ended in the
    middle leaves its index.lock behind, and that stops every other session."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        process = subprocess.Popen([str(c) for c in command], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err)
        try:
            code = process.wait(timeout=max(seconds, 0.01))
        except subprocess.TimeoutExpired:
            if end:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True, check=False)
                process.kill()
                process.wait()
            raise
        texts = []
        for f in (out, err):
            f.seek(0)
            texts.append(f.read().decode("utf-8", "replace"))
    return code, *texts


class Git:
    """git inside one step of the publication: all its commands together have the limit of the step."""

    def __init__(self, step: str, limit: float = 0):
        self.step, self.limit = step, limit or LIMITS[step]
        self.end = time.monotonic() + self.limit

    def try_(self, *args) -> tuple[int, str, str]:
        try:
            return run_bounded(["git", "-c", "gc.auto=0", *args], self.end - time.monotonic(), cwd=str(ROOT),
                               env={**os.environ, **NO_PROMPT}, end=self.step != "commit")
        except subprocess.TimeoutExpired:
            raise Failed(f"git {args[0]} did not end in {self.limit:.0f} seconds" + (
                "; it may still finish by itself" if self.step == "commit" else
                ". Unattended, a push that waits is mostly a refused credential: push once by hand" if self.step == "push" else "")) from None

    def __call__(self, *args) -> str:
        code, out, err = self.try_(*args)
        if code:
            raise Failed(f"git {args[0]} failed: {(err or out).strip()[-600:]}")
        return out.strip()


# ── the checks ───────────────────────────────────────────────────────────────

def _json(path: Path) -> tuple[dict, str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def _lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []


def _confirmed_at(pending: Path) -> str:
    """By hand: when the last run of the lane, which must be a good one, confirmed the data."""
    if SingleWriterLock(pending).holder():
        raise Refused("a run of the pending lane holds the lock of pending/")
    lines = [x for x in _lines(pending / "runs.jsonl") if x.strip()]
    if not lines:
        raise Refused("there is no run of the pending lane")
    try:
        last = json.loads(lines[-1])
        result, at = last["result"], last["data_confirmed_at"]
    except (ValueError, KeyError, TypeError) as exc:
        raise Refused(f"the last run of the pending lane cannot be read ({type(exc).__name__})") from None
    if result not in pending_daily.GOOD:
        raise Refused(f"the last run of the pending lane was not good: {result}")
    return at


def check_locks() -> None:
    for root, name in ((ARCHIVE_ROOT, "the gazette cycle runs (the lock of the archive root)"), (ROOT / "data", "a writer holds the lock of data/")):
        if held := SingleWriterLock(root).holder():
            raise Refused(f"{name}, process {held.pid}")


def check_checkout(git: Git) -> str:
    """The commit of `main` that this checkout stands on."""
    code, branch, _ = git.try_("symbolic-ref", "-q", "--short", "HEAD")
    if code or branch.strip() != "main":
        raise Refused(f"the checkout is not on main ({branch.strip() or 'no branch'})")
    folder = ROOT / git("rev-parse", "--git-dir")
    if found := [n for n in UNFINISHED if (folder / n).exists()]:
        raise Refused(f"a merge or another change of history is not finished ({', '.join(found)})")
    if dirty := git("status", "--porcelain", "--untracked-files=no", "--", *PAYLOADS, *CODE).splitlines():
        raise Refused("the payload or the code has an uncommitted change: " + ", ".join(x.strip().split(maxsplit=1)[-1] for x in dirty[:5]))
    return git("rev-parse", "HEAD")


def check_remote(git: Git, head: str) -> str:
    """The commit of the remote's `main`. The local one may be ahead by earlier commits of the two files only."""
    remote = remote_main(git)
    if remote == head:
        return remote
    if git.try_("merge-base", "--is-ancestor", remote, head)[0]:
        raise Refused(f"the remote's main ({remote[:9]}) holds a commit that this checkout does not have")
    others = {f for f in git("log", "-m", "--format=", "--name-only", f"{remote}..{head}").splitlines() if f} - set(FILES)
    if others:
        raise Refused(f"local main holds a commit that is not pushed, with other files ({', '.join(sorted(others)[:3])}); a push would make it public")
    return remote


def remote_main(git: Git) -> str:
    said = git("ls-remote", "origin", "refs/heads/main").split()
    if not said:
        raise Failed("the remote names no main")
    return said[0]


def read_link_cache(cache: Path, projects) -> dict[str, dict]:
    """What the link cache holds of each project, with the times at which the city last answered."""
    out = {}
    for p in projects:
        folder = cache / p["project_id"]
        try:
            out[p["project_id"]] = {**_json(folder / "result.json")[0], "last_answered": answers.read(folder)}
        except (OSError, ValueError, TypeError):
            continue                                        # without a cache its cases show as not read, which is true
    return out


def make_files(pending: Path, ledger, confirmed_at: str) -> tuple[dict[str, str], str, str]:
    """({file: text}, the commit message, the note about doubtful uids), or Refused when an application would be missing or
    stand twice."""
    dataset, _ = _json(pending / "projects.pending.json")
    payload, payload_digest = _json(ROOT / PAYLOADS[0])
    readings = sorted((pending / "readings").glob("*.json"))
    path = IdentityLedger(ledger).path
    ledger_bytes = path.read_bytes() if path.exists() else None     # read once: the operator can append at any moment
    reasons = pending_daily.build_reasons(dataset, _json(readings[-1])[1] if readings else "", payload_digest,
                                          "" if ledger_bytes is None else hashlib.sha256(ledger_bytes).hexdigest())
    if reasons:
        raise Refused(f"the pending dataset is not the newest ({', '.join(reasons)}); run `pending_applications.py build` or wait for the next run")
    projects = payload["projects"]
    store = platform_answers.Store(_lines(pending / "platform_answers.jsonl"))
    records = application_records.records(dataset, projects, read_link_cache(ROOT / "data" / ".link_cache", projects), store)
    state = identity.replay(parse_entries((ledger_bytes or b"").decode("utf-8"), path))
    uids, retired, doubtful = application_records.uid_list(projects, state, dataset)
    data = application_records.data_file(application_records.document(dataset, projects, records, uids, retired))
    if bad := application_records.problems(dataset, projects, records, application_records.parse(data)):
        raise Refused(f"{len(bad)} faults in the file: " + "; ".join(bad[:3]))
    counts = dataset["counts"]
    return ({FILES[0]: data, FILES[1]: application_records.stamp_file(data, observed_at=dataset["observed_at"], confirmed_at=confirmed_at)},
            f"chore: publish the applications of {confirmed_at[:10]} ({counts['applications']:,}, {counts['under_review']:,} under review)",
            application_records.uid_note(doubtful, application_records.merges_due(dataset)))


# ── the publication ──────────────────────────────────────────────────────────

def commit(texts: dict[str, str], message: str, head: str) -> str:
    """Write the two files and commit them, and nothing else that is staged. Returns the commit to push."""
    git = Git("commit")
    for name, text in texts.items():
        path = ROOT / name
        part = path.with_name(path.name + ".part")
        part.write_bytes(text.encode("utf-8"))
        os.replace(part, path)
    git("add", "--", *FILES)
    if git.try_("diff", "--cached", "--quiet", "--", *FILES)[0] == 0:
        return head
    git("commit", "-q", "-m", message, "--", *FILES)
    made, *parents = git("rev-list", "--parents", "-n", "1", "HEAD").split()
    if parents != [head]:
        raise Failed("another commit came between the check and this commit, so nothing is pushed")
    return made


def push(sha: str) -> None:
    Git("push")("push", "origin", f"{sha}:refs/heads/main")
    landed = remote_main(Git("confirm"))
    if landed != sha:
        raise Failed(f"git push reported success, but the remote does not hold the commit ({landed[:9]} and not {sha[:9]})")


def publish(args) -> str:
    checks = Git("checks", max(MIN_CHECKS, args.seconds - sum(LIMITS.values())))
    confirmed_at = args.confirmed_at or _confirmed_at(args.pending)
    check_locks()
    head = check_checkout(checks)
    texts, message, note = make_files(args.pending, args.ledger, confirmed_at)
    if note:
        print(f"[WARN] {note}", file=sys.stderr)
    if time.monotonic() > checks.end:
        raise Failed(f"the checks did not end in {checks.limit:.0f} seconds")
    remote = check_remote(Git("remote"), head)
    if args.dry_run:
        return f"dry run: would publish {len(texts[FILES[0]].encode('utf-8')):,} bytes as {message!r}"
    check_locks()                                           # the cycle can start while the remote answers
    sha = commit(texts, message, head)
    if sha == remote:
        return "nothing to publish: the remote holds these files"
    push(sha)
    return f"published {sha[:9]}: {message}"


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="make every check and write nothing")
    ap.add_argument("--pending", type=Path, default=ROOT / "pending")
    ap.add_argument("--ledger", type=Path, help="the identity ledger that the dataset was built with (default: the live one)")
    ap.add_argument("--seconds", type=float, default=300, help="the time for everything; `daily` gives what its task has left")
    ap.add_argument("--confirmed-at", default="", help="given by `daily --publish`, whose run is good, holds the lock of pending/ and has no record yet")
    args = ap.parse_args(argv)
    try:
        print(f"[INFO] {publish(args)}")
        return 0
    except Refused as exc:
        print(f"[ERROR] refused, nothing was written: {exc}", file=sys.stderr)
        return 2
    except (Failed, OSError, ValueError, KeyError) as exc:
        print(f"[ERROR] {exc if isinstance(exc, Failed) else f'{type(exc).__name__}: {exc}'}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
