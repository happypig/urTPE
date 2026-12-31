"""Commit the emission of a finished ingest, and publish it.

The PDF cycle (`scripts/run_cycle.py`, scheduled as `urtpe-cycle`) runs this step after it has
recorded a gazette's hash as finished, and before `publish_release_diff.py`, so one push carries
the viewer's data before the four generated pages that describe it. A person may run it by hand,
for example to retry a failed push. openspec change a5-cycle-emission-publication; the user's
decision of 2026-11-23 reversed U-D2 ("generate and stop") for the emission.

It does **not** ingest and writes no file. It reads the payload's record count, runs `git`,
and nothing else: the emission was written by the ingest and checked by the cycle before this
step started. The coordinator's own git use stays read-only; the commit and the push belong to
this child command, as the pages' do to `publish_release_diff.py`.

The commit is **path-limited**, for the reason the pages publisher names (measured 2026-11-09):
a `git commit` without a path limit takes the whole index, and the index holds whatever another
session has staged. The step names its ten emission paths on the commit command itself, so
another session's staged file is neither committed nor discarded, and stays staged for them.

Two guards run before anything is committed:

- **The code is clean.** A tracked file under `urtpe/` or `scripts/` with an uncommitted change
  means the code that wrote the emission is not the code a commit would record, so the commit
  would be one no history explains. The dirty-tree check watches this before the ingest; this
  re-check closes the window between that check and now. Untracked files do not count.
- **The record count does not drop.** A payload with fewer records than the committed one is
  not published. The dataset's measured trajectory only grows (1,444, 1,448, 1,450 over
  2026-10-15, 2026-11-12, 2026-11-19), so a drop names a defect: a truncated gazette that was
  accepted, or a reconcile block that was missed. Equal and higher counts proceed. This is the
  one extra check the board left open; it is deliberately narrow, so a legitimate gazette is
  never blocked.

A failed push is reported as a failure, never swallowed, and a push is only believed after the
remote has been asked whether it holds the commit (`git push origin main` on a detached HEAD
says "Everything up-to-date" and exits 0 while the remote never moves).

**`--sweep-triggered`** (openspec change a9-sweep-payload-publication, board U10/A9). The nightly
national-portal sweep (`fetch_remaining_national_portal.py --publish`) rebuilds the payload when it
links projects and reads no gazette, so it cannot change the record count. In this mode the
count-drop guard is the ONE guard skipped: it would have nothing to catch, and it would block a
publication for a reason the sweep did not cause (a lower count an earlier ingest already
committed). Kept: the code-clean guard, the readable record count, the path-limited commit, the
no-prompt environment, the 120 s limits and the remote check. Added: the mode refuses (exit 2,
nothing committed) when it cannot count the projects that gained a `twur` link, because it names
that count in the commit message (`chore: nightly sweep rebuild (twur links added: N)`, never
"gazette": history must not present a sweep rebuild as an ingest). The order matters. The code
check runs first; a payload already committed, or a commit already ahead of the remote, comes
next and needs no count, because neither makes a new commit; only a payload that needs a new
commit is then checked for a readable record count and a countable link change.

**The explained-diff guard** (openspec change a11-live-payload-validation, board U12/A11). Since
the sweep commits its own payload (A9), `HEAD` is the last published state, so in the sweep mode the
publisher checks that the change is one a sweep makes, and refuses (exit 2, nothing committed, the
first violations named) when it is not. Measured on the 23-link event of 2026-11-29 (`6a67faf~1`
against `6a67faf`, both payload files): only `links.twur`, `links.milestones_national`,
`links.twur_name` and the node field `national_badges` changed, in the projects that gained a link.
So: no owned path other than the two payload files may differ; in each payload file the project ids
and their order and every top-level field except `generated_at` and `counts` stay the same; each
changed project gained or changed `links.twur` and differs only in those fields, with the same nodes
in the same order. `counts` is left out on purpose: it derives from the projects, which are checked,
and the A9 scenario "ignores the count guard" stays true. The list rests on one event and fails
closed: a night outside it fails visibly (`publish: failed` in the sweep's record, on the status
page) and a later, reviewed change widens `SWEEP_LINK_KEYS` or `SWEEP_NODE_KEYS`. A refusal does not
clear itself: the rebuild re-derives every project from the whole cache, so a cache change another
writer made (a hand refresh) lands in every later night's diff and is refused until a person commits
or reverts it. The default mode
never runs the guard (a gazette moves project ids and `recno`, which the guard would refuse).

**`--asked FILE`** (openspec change nightly-city-refresh, board step 8). The nightly city refresh asks the city
about some projects and rebuilds the payload. `FILE` is its list: project id -> what was asked of it. In this mode
the publisher accepts only what such a question can change, and only in the projects of the list
(`urtpe.nightly.explain`; the job itself calls the same function before it writes the payload). No case, no
national link and no node may be lost, and no case may newly read 無. A missing or damaged list allows nothing.
The two modes do not overlap: a sweep changes `links.twur`, which this mode refuses, and `--sweep-triggered`
reads no list. Both together are a wrong call.

This mode also refuses while `main` holds a commit of other work that is not pushed. `git push` sends everything
that is ahead of `origin/main`, and a job that publishes six nights a week would push a merge that waits for a
person's word. The other two modes push it, as before.

    python scripts/publish_emission.py [--dry-run] [--sweep-triggered | --asked FILE]

Exit codes: 0 published (or nothing to publish), 1 the push failed (a retry pushes the commit
that is already ahead), 2 the step is not in a state to publish from (uncommitted code, a count
that dropped, a count that cannot be read, a link change that cannot be counted in the sweep
mode, a change that the list of asked projects does not explain, unpushed work of others): a
person decides.

Rollback of an emission that is already served: `git revert` its commit, push, and fix the cause.
The cycle never rewrites history, and it does not ingest a finished hash again.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import nightly  # noqa: E402  (standard library only: no network adapter comes with it)

# The paths this step owns. Nothing else is ever staged by it. The dirty-tree check of the
# cycle (`urtpe.cycle.OWNED_PATHS`) must watch every one of them: a test asserts it does.
OWNED_PATHS = ["data/projects.json", "data/raw.tsv", "data/clean.tsv", "data/merged.tsv",
               "data/review_report.txt", "viewer/projects.data.js",
               # The ingest writes it with the payload that it describes (patched-values-on-the-page).
               "viewer/patched_values.data.js",
               "viewer/index.html", "viewer/dashboard.html",
               # The emission's own count-and-date sentence: `post_ingest_check` rewrites it on
               # every ingest that moves the count. Left out, it stayed modified after a cycle and
               # the next gazette refused with exit 6 (measured 2026-11-25: committed by hand).
               "openspec/config.yaml"]
# The code an ingest runs. An uncommitted change here stops the step (see the module docstring).
CODE_PATHS = ["urtpe", "scripts"]
PAYLOAD = "viewer/projects.data.js"


class PublishError(RuntimeError):
    """The step could not publish: the state is not fit to publish from. Exit 2."""


class PushError(RuntimeError):
    """The push did not land. Exit 1."""


#: Seconds a git command that talks to the remote may take. Unattended, a push that is still
#: waiting after this is a credential problem, not a slow network.
GIT_NETWORK_TIMEOUT = 120
_NETWORK_GIT = {"push", "ls-remote", "fetch", "pull"}
#: Git Credential Manager would open a browser if the stored credential were revoked or expired.
#: Unattended, nobody answers it, so the step would wait. Refuse the prompt and fail fast.
_NO_PROMPT_ENV = {"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}


def run(*args: str, cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess:
    kwargs: dict = {}
    if args and args[0] == "git":
        kwargs["env"] = {**os.environ, **_NO_PROMPT_ENV}
        if len(args) > 1 and args[1] in _NETWORK_GIT:
            kwargs["timeout"] = GIT_NETWORK_TIMEOUT
    return subprocess.run(
        list(args), cwd=str(cwd or ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace", **kwargs)


def git(*args: str) -> subprocess.CompletedProcess:
    return run("git", *args)


# --- the guards ----------------------------------------------------------------------------

def dirty_code() -> list[str]:
    """The TRACKED files under the code directories with uncommitted changes."""
    proc = git("status", "--porcelain", "--untracked-files=no", "--", *CODE_PATHS)
    out = []
    for line in proc.stdout.splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        out.append(path.strip('"'))
    return out


def check_code_clean() -> None:
    dirty = dirty_code()
    if dirty:
        raise PublishError(
            "the code that wrote the emission has uncommitted changes (%s); a commit now would "
            "record an emission that no commit explains. Commit or stash them first."
            % ", ".join(dirty))


_RECORDS_RE = re.compile(r'"counts"\s*:\s*\{[^}]*?"records"\s*:\s*(\d+)')
_PROJECTS_RE = re.compile(r'"counts"\s*:\s*\{[^}]*?"projects"\s*:\s*(\d+)')
_DATE_RE = re.compile(r'"published_date"\s*:\s*"(\d{4}-\d{2}-\d{2})"')


def payload_records(text: str) -> int:
    """The record count from the head of a payload. An unreadable count is an error: the step
    never guesses whether the dataset shrank."""
    m = _RECORDS_RE.search(text[:8192])
    if not m:
        raise PublishError("the payload carries no readable record count; refusing to guess "
                           "whether the dataset shrank")
    return int(m.group(1))


def check_count_not_dropped() -> None:
    """Stop when the payload's record count is below the committed payload's."""
    path = ROOT / PAYLOAD
    if not path.exists():
        raise PublishError("the payload %s does not exist; there is no emission to publish" % PAYLOAD)
    new = payload_records(path.read_text(encoding="utf-8"))
    proc = git("show", "HEAD:" + PAYLOAD)
    if proc.returncode != 0:
        return                                    # nothing committed yet: no count to compare
    old = payload_records(proc.stdout)
    if new < old:
        raise PublishError(
            "the payload's record count dropped from %d to %d. The dataset's trajectory only "
            "grows, so a drop names a defect; nothing is committed or pushed. A person "
            "diagnoses it (a truncated gazette accepted? a reconcile block missed?)." % (old, new))


def check_count_readable() -> int:
    """The sweep-triggered mode's share of the count guard: the working payload's record count
    must be readable. The comparison with the committed count is the part the mode skips."""
    path = ROOT / PAYLOAD
    if not path.exists():
        raise PublishError("the payload %s does not exist; there is no emission to publish" % PAYLOAD)
    return payload_records(path.read_text(encoding="utf-8"))


#: What a nightly sweep changes (board U12/A11). Measured on `6a67faf~1` against `6a67faf`, in both
#: payload files; anything else is refused in the sweep mode.
SWEEP_PAYLOADS = ("data/projects.json", "viewer/projects.data.js")
SWEEP_LINK_KEYS = frozenset({"twur", "milestones_national", "twur_name"})
SWEEP_NODE_KEYS = frozenset({"national_badges"})
SWEEP_TOP_FREE = frozenset({"generated_at", "counts", "projects"})   # a stamp; derived; the list itself
_MAX_NAMED = 3                                       # violations named in one refusal


def _parse_payload(text: str) -> dict:
    """A whole payload file: `viewer/projects.data.js` wraps the JSON, `data/projects.json` is it."""
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def _payload_pair(rel: str) -> tuple[dict | None, dict]:
    """(the committed payload of one file, or None when nothing is committed; the working one)."""
    new = _parse_payload((ROOT / rel).read_text(encoding="utf-8"))
    proc = git("show", "HEAD:" + rel)
    return (_parse_payload(proc.stdout) if proc.returncode == 0 else None), new


def _twur(project: dict) -> str:
    return (project.get("links") or {}).get("twur") or ""


def explain_change(old: dict, new: dict) -> list[str]:
    """The violations, in order, of one payload file's change against what a sweep makes. Empty
    when the change is one a sweep makes. Pure: two parsed payloads in, text out."""
    if [p["project_id"] for p in old["projects"]] != [p["project_id"] for p in new["projects"]]:
        return ["the project ids or their order changed"]
    out = ["the top-level field %r changed" % k
           for k in sorted((set(old) | set(new)) - SWEEP_TOP_FREE) if old.get(k) != new.get(k)]
    before = {p["project_id"]: p for p in old["projects"]}
    for p in new["projects"]:
        pid, q = p["project_id"], before[p["project_id"]]
        if p == q:
            continue
        if _twur(q) and not _twur(p):
            out.append("project %s lost its national-portal link" % pid)
        elif _twur(p) == _twur(q):
            out.append("project %s differs without a new or changed national-portal link" % pid)
        for k in sorted((set(p) | set(q)) - {"links", "nodes"}):
            if p.get(k) != q.get(k):
                out.append("project %s: the field %r is outside what a sweep changes" % (pid, k))
        pl, ql = p.get("links") or {}, q.get("links") or {}
        for k in sorted(set(pl) | set(ql)):
            if pl.get(k) != ql.get(k) and k not in SWEEP_LINK_KEYS:
                out.append("project %s: links.%s is outside what a sweep changes" % (pid, k))
        pn, qn = p.get("nodes") or [], q.get("nodes") or []
        if [n.get("recno") for n in pn] != [n.get("recno") for n in qn]:
            out.append("project %s: its nodes changed in number or order" % pid)
            continue
        for a, b in zip(pn, qn):
            for k in sorted(set(a) | set(b)):
                if a.get(k) != b.get(k) and k not in SWEEP_NODE_KEYS:
                    out.append("project %s: node %s field %r is outside what a sweep changes"
                               % (pid, a.get("recno"), k))
    return out


def changed_owned_paths() -> list[str]:
    """The owned paths that differ from `HEAD` (modified, staged or untracked)."""
    paths = stageable_paths()
    if not paths:
        return []
    out = []
    for line in git("status", "--porcelain", "--", *paths).stdout.splitlines():
        if line.strip():
            path = line[3:].strip()
            if " -> " in path:
                path = path.split(" -> ", 1)[1]
            out.append(path.strip('"'))
    return out


def owned_paths_changed() -> bool:
    return bool(changed_owned_paths())


def sweep_review() -> int:
    """The sweep mode's check of what changed. Returns the number of projects that gained a
    `links.twur` (the commit message names it). Raises PublishError, with nothing committed, when an
    owned path other than the two payload files changed, when a payload cannot be compared, or when
    the change is not one a sweep makes (see `explain_change`).

    Counted from the two payloads, not from the sweep's run log, so the message stays true when a
    person ran the rebuild by hand. A payload file equal to `HEAD` is not read."""
    changed = changed_owned_paths()
    outside = [p for p in changed if p not in SWEEP_PAYLOADS]
    if outside:
        raise PublishError(
            "an owned path other than the two payload files changed (%s); a nightly sweep writes only "
            "%s, so this is not its change. Nothing is committed or pushed. A person looks at it."
            % (", ".join(outside), " and ".join(SWEEP_PAYLOADS)))
    added, found = 0, []
    for rel in SWEEP_PAYLOADS:
        if rel not in changed:
            continue
        try:
            old, new = _payload_pair(rel)
            if old is None:
                raise ValueError("no committed copy of %s to compare with" % rel)
            found += ["%s: %s" % (rel, v) for v in explain_change(old, new)]
            if rel == PAYLOAD:
                before = {p["project_id"]: p for p in old["projects"]}
                added = sum(1 for p in new["projects"]
                            if _twur(p) and not _twur(before.get(p["project_id"], {})))
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
            raise PublishError(
                "cannot count the projects that gained a twur link between the committed payload "
                "and the working one in %s (%s: %s); nothing is committed or pushed. A person looks "
                "at the payload." % (rel, type(exc).__name__, exc))
    if found:
        more = " (and %d more)" % (len(found) - _MAX_NAMED) if len(found) > _MAX_NAMED else ""
        raise PublishError(
            "the change is not one a nightly sweep makes: %s%s. Nothing is committed or pushed. A person "
            "looks at the payload; a new, legitimate kind of change widens SWEEP_LINK_KEYS or "
            "SWEEP_NODE_KEYS in a reviewed change." % ("; ".join(found[:_MAX_NAMED]), more))
    return added


def sweep_commit_message(added: int) -> str:
    """The sweep's commit names the sweep and the count, never a gazette."""
    return "chore: nightly sweep rebuild (twur links added: %d)" % added


def unpushed_work(git=git) -> list[str]:
    """The commits that a push from here would send and that are no refresh of the payload: a merge, or a commit that touches
    any path other than the two payload files. The nightly refresh asks this before its first question, with its own `git`."""
    branch = git("symbolic-ref", "--short", "-q", "HEAD").stdout.strip()
    if branch != "main":
        return ["the branch is %r and not main" % (branch or "a detached HEAD")]
    proc = git("log", "--format=%H%x09%P%x09%h %s", "origin/main..HEAD")
    if proc.returncode != 0:
        return ["cannot compare with origin/main: %s" % proc.stderr.strip()]
    out = []
    for line in proc.stdout.splitlines():
        commit_id, parents, text = line.split("\t", 2)
        paths = set(git("show", "--format=", "--name-only", commit_id).stdout.split("\n")) - {""}
        if len(parents.split()) != 1 or paths - set(SWEEP_PAYLOADS):          # a merge has no paths of its own here
            out.append(text)
    return out


def check_nothing_waits() -> None:
    waiting = unpushed_work()
    if waiting:
        raise PublishError("work of others is not pushed, and a push would release it: %s. Nothing is committed or pushed. A person "
                           "pushes it or takes it off main; the next run then goes on by itself." % "; ".join(waiting[:_MAX_NAMED]))


def asked_review(listed: pathlib.Path) -> str:
    """The check of the `--asked` mode. Returns the commit message. Raises PublishError, with nothing committed, when the
    change is not one that the questions of the list explain."""
    changed = changed_owned_paths()
    outside = [p for p in changed if p not in SWEEP_PAYLOADS]
    if outside:
        raise PublishError("an owned path other than the two payload files changed (%s); a refresh writes only %s. Nothing is committed or "
                           "pushed. A person looks at it." % (", ".join(outside), " and ".join(SWEEP_PAYLOADS)))
    try:
        asked = nightly.scopes(nightly.read_note(listed.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError):
        asked = {}                                                            # names nobody, so it allows nothing
    ids, found = set(), []
    for rel in SWEEP_PAYLOADS:
        if rel not in changed:
            continue
        try:
            old, new = _payload_pair(rel)
            if old is None:
                raise ValueError("no committed copy to compare with")
            found += ["%s: %s%s" % (rel, "project %s: " % pid if pid else "", text) for pid, text in nightly.explain(old, new, asked)]
            ids |= set(nightly.changed_ids(old, new))
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
            raise PublishError("cannot compare %s with the committed one (%s: %s); nothing is committed or pushed. A person looks at the "
                               "payload." % (rel, type(exc).__name__, exc))
    if found:
        more = " (and %d more)" % (len(found) - _MAX_NAMED) if len(found) > _MAX_NAMED else ""
        raise PublishError("the change is not one that the questions of the list explain: %s%s. Nothing is committed or pushed. A person "
                           "looks at the payload; a new, legitimate kind of change widens the fields of `urtpe/nightly.py` in a reviewed "
                           "change." % ("; ".join(found[:_MAX_NAMED]), more))
    return "chore: nightly city refresh (%d projects changed, %d asked)" % (len(ids), len(asked))


def commit_message() -> str:
    text = (ROOT / PAYLOAD).read_text(encoding="utf-8")[:8192]
    date = _DATE_RE.search(text)
    records, projects = _RECORDS_RE.search(text), _PROJECTS_RE.search(text)
    what = "the %s gazette" % date.group(1) if date else "the gazette"
    counts = (" (%s records / %s projects)" % (format(int(records.group(1)), ","),
                                                format(int(projects.group(1)), ","))
              if records and projects else "")
    return "chore: emit %s%s" % (what, counts)


# --- the commit and the push ---------------------------------------------------------------

def stageable_paths() -> list[str]:
    """The owned paths that exist or are tracked. `git add` fails on a path that is neither."""
    tracked = set(git("ls-files", "--", *OWNED_PATHS).stdout.split())
    return [p for p in OWNED_PATHS if (ROOT / p).exists() or p in tracked]


def unpushed_owned() -> bool:
    """Whether a commit that touches an owned path is ahead of `origin/main`. After a failed
    push the commit already exists, so a retry has nothing new to commit but must still push."""
    proc = git("rev-list", "origin/main..HEAD", "--", *OWNED_PATHS)
    return proc.returncode == 0 and bool(proc.stdout.split())


def commit(message: str, only=None) -> bool:
    """Commit the owned paths, or the ones of them in `only`. Returns whether a commit was made. Path-limited: see
    the module docstring."""
    paths = [p for p in stageable_paths() if only is None or p in only]
    if not paths:
        return False
    proc = git("add", "--", *paths)
    if proc.returncode != 0:
        raise PublishError("git add failed: %s" % proc.stderr.strip())
    staged = git("diff", "--cached", "--name-only", "--", *paths).stdout.split()
    if not staged:
        return False
    proc = git("commit", "-m", message, "--", *paths)
    if proc.returncode != 0:
        raise PublishError("git commit failed: %s" % proc.stderr.strip())
    return True


def push() -> None:
    """Push to the branch Pages publishes from. Raises PushError on failure, and only returns
    when the remote has been asked and holds the commit."""
    head = git("rev-parse", "HEAD").stdout.strip()
    try:
        proc = git("push", "origin", "main")
    except subprocess.TimeoutExpired:
        raise PushError(
            "git push timed out after %d s. Unattended, that usually means the stored GitHub "
            "credential was refused and git was waiting for a prompt (revoked or expired token, "
            "or no session to unlock it). Sign in again with `gh auth login` or push once by "
            "hand. The committed emission is ahead of the served one; scripts/check_deploy.py "
            "will report it stale until the push lands." % GIT_NETWORK_TIMEOUT)
    if proc.returncode != 0:
        raise PushError(
            "git push failed: %s\nThe committed emission is ahead of the served one; "
            "scripts/check_deploy.py will report it stale until the push lands."
            % (proc.stderr or proc.stdout).strip()[-2000:])
    try:
        remote = git("ls-remote", "origin", "refs/heads/main").stdout.split()
    except subprocess.TimeoutExpired:
        raise PushError(
            "git ls-remote timed out after %d s, so the push cannot be confirmed. The emission "
            "may or may not have landed; run scripts/check_deploy.py." % GIT_NETWORK_TIMEOUT)
    if not remote or remote[0] != head:
        raise PushError(
            "git push reported success but the remote does not hold the commit (%s). The "
            "committed emission is ahead of the served one; scripts/check_deploy.py will report "
            "it stale until the push lands." % (remote[0] if remote else "no refs/heads/main"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="apply the guards and report what would be published, without "
                         "committing or pushing")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--sweep-triggered", action="store_true",
                      help="called by the nightly sweep after a rebuild: skip the record-count-drop "
                           "guard (a sweep never changes the count), keep every other refusal, and "
                           "commit with a message that names the sweep and the links it added")
    mode.add_argument("--asked", metavar="FILE", type=pathlib.Path,
                      help="called by the nightly city refresh: accept only what a question to the city can "
                           "change, in the projects that FILE lists, and only while no work of others waits "
                           "for its push")
    args = ap.parse_args(argv)

    gazette = not (args.sweep_triggered or args.asked)
    message = None                # set only in the other two modes, and only when a commit is needed
    try:
        check_code_clean()
        if args.asked:
            check_nothing_waits()                    # on a quiet night too: a commit of ours can be ahead
        if gazette:
            check_count_not_dropped()
        elif owned_paths_changed():
            # A new commit is needed, so the count and the message are needed. A payload
            # already committed, or a commit already ahead, needs neither (the order, above).
            check_count_readable()
            message = asked_review(args.asked) if args.asked else sweep_commit_message(sweep_review())
    except PublishError as exc:
        print("[ERROR] %s" % exc, file=sys.stderr)
        return 2

    if args.dry_run:
        if gazette:
            print("[INFO] dry run: the guards passed; not committing, not pushing")
        elif message:
            print("[INFO] dry run: the guards passed; would commit the emission as %r; "
                  "not committing, not pushing" % message)
        else:
            print("[INFO] dry run: the guards passed; no owned path changed; would push only "
                  "a commit that is already ahead; not pushing")
        return 0

    try:
        if gazette:
            made = commit(commit_message())
        else:
            made = commit(message, SWEEP_PAYLOADS if args.asked else None) if message else False
        if made:
            print("[INFO] committed the emission")
        if made or unpushed_owned():
            if not made:
                print("[INFO] a commit of the emission is ahead of the remote; pushing it")
            push()
            print("[INFO] published")
            return 0
    except PublishError as exc:
        print("[ERROR] %s" % exc, file=sys.stderr)
        return 2
    except PushError as exc:
        print("[ERROR] %s" % exc, file=sys.stderr)
        return 1

    print("[INFO] the emission is unchanged; nothing to publish")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
