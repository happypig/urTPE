# -*- coding: utf-8 -*-
"""The publisher of the applications and `daily --publish` (openspec applications-publication, part B1).

A real temporary repository with a bare remote, as for the other two publishers. Nothing here touches the real
repository or the network, and no test reads the two published files of the live tree (design D10)."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from scripts import pending_applications as CLI
from scripts import publish_applications as PUB
from scripts import publish_emission, publish_release_diff
from tests.test_pending_daily import BASE, LOST, MOVED, City, _silent_platform, day, edited  # noqa: F401 - `day` is a fixture
from tests.test_pending_dataset import PROJECTS
from urtpe import application_records as R
from urtpe import cycle
from urtpe.lock import SingleWriterLock

DATA, STAMP = PUB.FILES
PAYLOAD = json.dumps({"schema_version": 2, "published_date": "2026-12-17", "projects": PROJECTS}, ensure_ascii=False)


def git(where, *args, ok=True):
    r = subprocess.run(["git", *args], cwd=str(where), capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0 or not ok, r.stderr
    return r.stdout.strip()


def write(root, rel, text):
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8", newline="\n")


def lane(repo, pages=BASE, *more):
    return CLI.main(["--payload", str(repo / "data/projects.json"), "--ledger", str(repo / "pending/ledger.jsonl"),
                     "--out", str(repo / "pending"), "daily", *more], fetch=City(pages), ask=_silent_platform)


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    """A repository on `main` that its remote holds, after one good day of the pending lane."""
    root = tmp_path_factory.mktemp("publish")
    repo = root / "repo"
    write(repo, "data/projects.json", PAYLOAD)
    write(repo, "viewer/projects.data.js", "window.PROJECTS = " + PAYLOAD + ";\n")
    for rel in ("urtpe/code.py", "scripts/code.py", "README.md"):
        write(repo, rel, "x = 1\n")
    write(repo, ".gitignore", "/pending/\ndata/.pipeline.lock\n")
    git(root, "init", "-q", "--bare", "-b", "main", "remote.git")
    git(repo, "init", "-q", "-b", "main")
    for key, value in (("user.email", "test@example.invalid"), ("user.name", "test"), ("core.autocrlf", "true")):
        git(repo, "config", key, value)
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "base")
    git(repo, "remote", "add", "origin", "../remote.git")
    git(repo, "push", "-q", "origin", "main")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(CLI, "PAUSE", 0)
        mp.setattr(CLI, "ASK_PAUSE", 0)
        assert lane(repo) == 0
    return root


#: The limits of these tests. The gazette cycle runs this suite, so a slow night must never fail it: the lane must not
#: stop a gazette (O-D4). `test_the_limits_fit_into_the_task` holds the real ones.
SLOW = 300


def slow_night(monkeypatch):
    for step in PUB.LIMITS:
        monkeypatch.setitem(PUB.LIMITS, step, SLOW)
    monkeypatch.setattr(PUB, "MIN_CHECKS", SLOW)


@pytest.fixture
def box(base, tmp_path, monkeypatch, capsys):
    root = tmp_path / "w"
    shutil.copytree(base, root)
    repo = root / "repo"
    monkeypatch.setattr(PUB, "ROOT", repo)
    monkeypatch.setattr(PUB, "ARCHIVE_ROOT", root / "gazettes")
    slow_night(monkeypatch)
    monkeypatch.setattr(CLI, "PAUSE", 0)
    monkeypatch.setattr(CLI, "ASK_PAUSE", 0)

    class Box:
        pass
    b = Box()
    b.repo, b.root = repo, root
    b.remote = lambda: (root / "remote.git/refs/heads/main").read_text().strip()
    b.head = lambda: (repo / ".git/refs/heads/main").read_text().strip()
    b.files = lambda rev="HEAD": set(git(repo, "show", "--name-only", "--format=", rev).split())

    def publish(*args):
        code = PUB.main(["--pending", str(repo / "pending"), "--ledger", str(repo / "pending/ledger.jsonl"), *args])
        b.said = capsys.readouterr()
        return code
    b.publish = publish
    b.refused = lambda word: (publish(), word in b.said.err, b.remote() == b.start,
                              not (repo / DATA).exists() and not (repo / STAMP).exists()) == (2, True, True, True)
    b.start = b.head()
    b.commit = lambda rel, text="other\n", message="other work": (write(repo, rel, text), git(repo, "add", rel), git(repo, "commit", "-q", "-m", message, "--", rel))
    return b


def published(box, rev="HEAD"):
    doc = R.parse(git(box.repo, "show", f"{rev}:{DATA}") + "\n")
    stamp = json.loads(git(box.repo, "show", f"{rev}:{STAMP}").removeprefix("window.APPLICATIONS_STAMP = ").rstrip(";"))
    return doc, stamp


# ── a good day ───────────────────────────────────────────────────────────────

def test_a_first_day_a_quiet_day_and_a_day_with_a_change(box, monkeypatch):
    seen, real = [], PUB.run_bounded
    monkeypatch.setattr(PUB, "run_bounded", lambda command, seconds, **kw: (seen.append((command, seconds, kw["env"])), real(command, seconds, **kw))[1])
    write(box.repo, "README.md", "the work of another session\n")
    git(box.repo, "add", "README.md")
    assert box.publish() == 0, box.said.err
    assert box.remote() == box.head() != box.start and box.files() == {DATA, STAMP}
    assert git(box.repo, "status", "--porcelain") == "M  README.md"          # still staged, and not in the commit
    doc, stamp = published(box)
    data = json.loads((box.repo / "pending" / CLI.DATASET).read_text(encoding="utf-8"))
    run = json.loads((box.repo / "pending" / CLI.RUNS).read_text(encoding="utf-8").splitlines()[-1])
    assert len(doc["applications"]) == data["counts"]["applications"] and doc["observed_at"] == stamp["observed_at"] == data["observed_at"]
    assert stamp["confirmed_at"] == run["data_confirmed_at"] and stamp["data_sha256"] == hashlib.sha256((box.repo / DATA).read_bytes()).hexdigest()
    assert git(box.repo, "log", "-1", "--format=%s").startswith("chore: publish the applications of ")
    # git never asks for a credential, and no command has more time than its step
    assert all(e["GIT_TERMINAL_PROMPT"] == "0" and e["GCM_INTERACTIVE"] == "never" and 0 < s <= SLOW for _, s, e in seen)

    first = box.head()
    assert box.publish() == 0 and box.head() == first == box.remote()         # the same run again: nothing to do

    assert box.publish("--confirmed-at", "2026-12-27T03:00:30+08:00") == 0     # nothing changed, so only the time is new
    assert box.files() == {STAMP} and published(box)[1]["confirmed_at"] == "2026-12-27T03:00:30+08:00" and box.remote() == box.head()

    assert lane(box.repo, MOVED) == 0 and box.publish() == 0
    added = [x for x in git(box.repo, "show", "--format=", "--unified=0", "HEAD", "--", DATA).splitlines() if x.startswith("+{")]
    assert 1 <= len(added) <= 4


def test_a_dry_run_changes_nothing(box):
    assert box.publish("--dry-run") == 0 and "would publish" in box.said.out
    assert box.head() == box.start == box.remote() and not (box.repo / DATA).exists()


# ── each refusal: nothing is written, nothing is committed ───────────────────

def last_run(box, **change):
    path = box.repo / "pending" / CLI.RUNS
    runs = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    path.write_text("".join(json.dumps(r) + "\n" for r in [*runs, {**runs[-1], **change}]), encoding="utf-8")


def test_the_last_run_was_not_good(box):
    last_run(box, result="refused")
    assert box.refused("the last run of the pending lane")


def test_there_is_no_run(box):
    (box.repo / "pending" / CLI.RUNS).unlink()
    assert box.refused("no run")


def test_the_dataset_is_not_the_newest(box):
    path = box.repo / "pending/readings"
    shutil.copy(next(path.iterdir()), path / "20990101T000000.json")
    (path / "20990101T000000.json").write_text("{}", encoding="utf-8")
    assert box.refused("not the newest (reading)")


def test_the_dataset_was_built_with_another_payload(box):
    box.commit("data/projects.json", PAYLOAD + "\n")
    git(box.repo, "push", "-q", "origin", "main")
    box.start = box.head()
    assert box.refused("not the newest (payload)")


@pytest.mark.parametrize("rel", ["data/projects.json", "viewer/projects.data.js", "urtpe/code.py", "scripts/code.py"])
def test_an_uncommitted_payload_or_code(box, rel):
    write(box.repo, rel, (box.repo / rel).read_text(encoding="utf-8") + "\n")
    if rel == "data/projects.json":
        assert lane(box.repo) == 0                          # the lane built with the payload that nobody committed
    assert box.refused(rel)


def test_a_lock_of_the_cycle_or_of_a_writer(box):
    for where, word in ((box.root / "gazettes", "gazette cycle"), (box.repo / "data", "data/"), (box.repo / "pending", "pending")):
        where.mkdir(exist_ok=True)
        with SingleWriterLock(where):
            before = (where / ".pipeline.lock").read_bytes()
            assert box.refused(word)
            assert (where / ".pipeline.lock").read_bytes() == before
    assert box.publish() == 0


def test_the_daily_run_holds_the_lock_of_the_lane(box):
    with SingleWriterLock(box.repo / "pending"):
        assert box.publish("--confirmed-at", "2026-12-26T03:00:30+08:00") == 0


def test_another_branch(box):
    git(box.repo, "switch", "-q", "-c", "other")
    assert box.refused("not on main")


def test_a_merge_that_is_not_finished(box):
    git(box.repo, "switch", "-q", "-c", "side")
    box.commit("README.md", "side\n")
    git(box.repo, "switch", "-q", "main")
    git(box.repo, "merge", "--no-commit", "--no-ff", "side")
    assert (box.repo / ".git/MERGE_HEAD").exists() and box.refused("merge")


@pytest.mark.parametrize("message", ["other work", "chore: refresh of the open cases (nightly)"])
def test_a_commit_of_another_job_that_is_not_pushed(box, message):
    box.commit("data/projects.json" if "nightly" in message else "README.md", PAYLOAD + "\n", message)
    if "nightly" in message:
        assert lane(box.repo) == 0
    assert box.refused("not pushed")


def test_the_remote_has_a_commit_that_is_not_here(box):
    other = box.root / "other"
    git(box.root, "clone", "-q", str(box.root / "remote.git"), "other")
    for key, value in (("user.email", "test@example.invalid"), ("user.name", "test")):
        git(other, "config", key, value)
    write(other, "README.md", "elsewhere\n")
    git(other, "commit", "-q", "-am", "elsewhere")
    git(other, "push", "-q", "origin", "main")
    assert box.publish() == 2 and "remote" in box.said.err and box.head() == box.start


def test_an_application_that_would_be_lost(box, monkeypatch):
    whole = R.document
    monkeypatch.setattr(PUB.application_records, "document", lambda *a: {**(d := whole(*a)), "applications": d["applications"][1:]})
    assert box.refused("is missing")


# ── the push ─────────────────────────────────────────────────────────────────

def hook(box, name, text):
    path = box.repo / ".git/hooks" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text("#!/bin/sh\n" + text, encoding="utf-8", newline="\n")
    path.chmod(0o755)
    return path


def test_a_failed_push_and_the_next_days(box):
    stop = hook(box, "pre-push", "echo no credential >&2\nexit 1\n")
    assert box.publish() == 1 and "no credential" in box.said.err
    assert box.remote() == box.start != box.head() and box.files() == {DATA, STAMP}
    assert lane(box.repo, MOVED) == 0 and box.publish() == 1                   # the push fails again, with a second commit
    stop.unlink()
    assert box.publish() == 0 and box.remote() == box.head()                   # nothing new, and both commits go
    assert git(box.repo, "rev-list", "--count", f"{box.start}..HEAD") == "2"


def test_a_push_that_does_not_end(box, monkeypatch):
    """git starts a helper, and the helper would keep a pipe open after git was ended (the 120 s of the other publishers)."""
    hook(box, "pre-push", "sleep 200\n")
    monkeypatch.setitem(PUB.LIMITS, "push", 2)
    started = time.monotonic()
    assert box.publish() == 1 and "did not end in 2 seconds" in box.said.err
    assert time.monotonic() - started < 100 and box.remote() == box.start


def test_a_push_that_says_yes_and_does_not_land(box, monkeypatch):
    real = PUB.Git.__call__
    monkeypatch.setattr(PUB.Git, "__call__", lambda self, *a: "" if a[0] == "push" else real(self, *a))
    assert box.publish() == 1 and "does not hold" in box.said.err


def test_a_commit_that_comes_between_is_not_pushed(box):
    """Another session commits after the check. The push names one commit, and that commit must stand on the checked one."""
    hook(box, "pre-commit", "if [ -z \"$URTPE_TEST_INNER\" ]; then export URTPE_TEST_INNER=1; unset GIT_INDEX_FILE; "
                            "git commit-tree HEAD^{tree} -p HEAD -m between | xargs git update-ref refs/heads/main; fi\n")
    assert box.publish() == 1 and box.remote() == box.start


def test_the_limits_fit_into_the_task():
    """design.md, point 2: the city part ends at 420 seconds, the publisher at 510, and the record and the status page
    have 60 more, in a task of 600."""
    lane = CLI.pending_daily
    assert (lane.READ_SECONDS, lane.PUBLISH_END) == (420, 510) and lane.PUBLISH_END + PUB.GRACE + 60 < 600
    assert sum(PUB.LIMITS.values()) == 80 and lane.PUBLISH_END - lane.READ_SECONDS - 80 == PUB.MIN_CHECKS == 10


def test_slow_checks_have_the_time_that_the_day_left(box, monkeypatch):
    """The first run at real size read 681 cache files from a cold disk and passed a fixed limit of 10 seconds."""
    now, real = {"add": 0.0}, time.monotonic
    monkeypatch.setattr(PUB.time, "monotonic", lambda: real() + now["add"])
    monkeypatch.setattr(PUB, "LIMITS", {"remote": 10, "commit": 15, "push": 45, "confirm": 10})
    monkeypatch.setattr(PUB, "MIN_CHECKS", 10)
    make = PUB.make_files
    monkeypatch.setattr(PUB, "make_files", lambda *a: (now.__setitem__("add", now["add"] + 60), make(*a))[1])
    monkeypatch.setitem(PUB.LIMITS, "remote", SLOW)
    assert box.publish("--dry-run", "--seconds", "1000") == 0
    monkeypatch.setitem(PUB.LIMITS, "remote", 10)
    assert box.publish("--seconds", "90") == 1 and "10 seconds" in box.said.err and not (box.repo / DATA).exists()


def test_what_is_published_and_what_stops_the_cycle():
    assert PUB.FILES == ("viewer/applications.data.js", "viewer/applications.stamp.js")
    for rel in PUB.FILES:
        assert not any(rel == p or p.endswith("/") and rel.startswith(p) for p in cycle.OWNED_PATHS)
        assert rel not in publish_emission.OWNED_PATHS and rel not in publish_release_diff.OWNED_PATHS


# ── the daily command ────────────────────────────────────────────────────────

@pytest.fixture
def child(day, tmp_path, monkeypatch):  # noqa: F811
    """A publisher that writes down how it was called and ends as the test wants."""
    def make(code=0, said="", seconds=0):
        script = tmp_path / "publisher.py"
        script.write_text(f"import json, sys, time\nopen({str(tmp_path / 'called')!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                          f"time.sleep({seconds})\nprint('told'); print({said!r}, file=sys.stderr)\nsys.exit({code})\n", encoding="utf-8")
        monkeypatch.setattr(CLI, "PUBLISHER", script)
    make()
    make.calls = lambda: [json.loads(x) for x in (tmp_path / "called").read_text().splitlines()] if (tmp_path / "called").exists() else []
    return make


def test_the_command_does_not_publish_unless_asked(day, child):  # noqa: F811
    assert day() == 0 and child.calls() == [] and "publish" not in day.runs()[-1]


def test_a_good_day_is_published(day, child):  # noqa: F811
    assert day(BASE, "--publish") == 0
    r = day.runs()[-1]
    (args,) = child.calls()
    assert (r["result"], r["publish"], r["publish_reason"], r["exit_code"]) == ("updated", "published", "", 0)
    assert args[args.index("--pending") + 1] == str(day.out) and args[args.index("--confirmed-at") + 1] == r["data_confirmed_at"]
    assert args[args.index("--ledger") + 1] == str(day.ledger) and "told" in day.said.out
    assert 100 < int(args[args.index("--seconds") + 1]) <= 510                  # all the time that this short day left
    assert day(BASE, "--publish") == 0 and day.runs()[-1]["result"] == "unchanged" and len(child.calls()) == 2


@pytest.mark.parametrize("code,word", [(2, "refused"), (1, "failed"), (7, "failed")])
def test_a_publication_that_does_not_land_leaves_the_reading_good(day, child, code, word):  # noqa: F811
    child(code, "[ERROR] the gazette cycle runs\n")
    assert day(BASE, "--publish") == 1
    r = day.runs()[-1]
    assert (r["result"], r["exit_code"], r["reason"]) == ("updated", 1, "") and r["reading"] == "kept" and r["dataset"] == "built"
    assert (r["publish"], r["publish_reason"]) == (word, "the gazette cycle runs")
    child(0)
    assert day(BASE, "--publish") == 0 and day.runs()[-1]["publish"] == "published"


def test_a_publisher_that_does_not_end(day, child, monkeypatch):  # noqa: F811
    child(seconds=200)
    monkeypatch.setattr(CLI, "GRACE", -505)
    assert day(BASE, "--publish") == 1 and day.runs()[-1]["publish"] == "failed" and "did not end" in day.runs()[-1]["publish_reason"]


@pytest.mark.parametrize("fault", ["no python", "a fault of the code"])
def test_a_publisher_that_cannot_start(day, monkeypatch, fault):  # noqa: F811
    """Every ending has a record, or the status page says that the lane has stopped."""
    if fault == "no python":
        monkeypatch.setattr(CLI.sys, "executable", str(day.root / "no-python.exe"))
    else:
        monkeypatch.setattr(CLI, "run_bounded", lambda *a, **kw: {}["x"])
    assert day(BASE, "--publish") == 1 and day.runs()[-1]["publish"] == "failed" and day.runs()[-1]["result"] == "updated"


def test_a_bad_reading_is_not_published(day, child):  # noqa: F811
    assert day(fetch=City(BASE, broken="文山區")) == 1
    code = CLI.main(["--payload", str(day.root / "data/projects.json"), "--ledger", str(day.ledger), "--out", str(day.out), "daily", "--publish"],
                    fetch=City(BASE, broken="文山區"), ask=_silent_platform)
    assert code == 1 and child.calls() == [] and "publish" not in day.runs()[-1]


def test_no_time_is_left(day, child, monkeypatch):  # noqa: F811
    """The dataset is ready after 420 seconds: the day is good, and the page is one day older."""
    now = {"s": 0.0}
    monkeypatch.setattr(CLI.time, "monotonic", lambda: now["s"])
    build = CLI.do_build
    monkeypatch.setattr(CLI, "do_build", lambda args: (now.__setitem__("s", 421.0), build(args))[1])
    assert day(BASE, "--publish") == 0
    r = day.runs()[-1]
    assert (r["result"], r["publish"], r["exit_code"]) == ("updated", "skipped", 0) and "7 minutes" in r["publish_reason"] and child.calls() == []


def test_the_whole_day_in_a_copy_of_the_code(box):
    """Acceptance: `daily --publish` as the task starts it. Only the city is a stub; the child is the real publisher in its
    own process, in a repository that holds the real code."""
    root = Path(CLI.__file__).resolve().parents[1]
    for folder in ("urtpe", "scripts"):
        shutil.copytree(root / folder, box.repo / folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "probe_*", "*_2026*"))
    code = (box.repo / "scripts/publish_applications.py").read_text(encoding="utf-8")
    limits = 'LIMITS = {"remote": 10, "commit": 15, "push": 45, "confirm": 10}\nMIN_CHECKS = 10\n'
    assert limits in code
    write(box.repo, "scripts/publish_applications.py", code.replace(limits, f"LIMITS = dict.fromkeys(('remote', 'commit', 'push', 'confirm'), {SLOW})\nMIN_CHECKS = {SLOW}\n"))
    write(box.repo, ".gitignore", "/pending/\ndata/.pipeline.lock\n__pycache__/\n")
    git(box.repo, "add", ".")
    git(box.repo, "commit", "-q", "-m", "code")
    git(box.repo, "push", "-q", "origin", "main")
    start = box.head()
    program = ("import json, sys\nsys.path.insert(0, '.')\nfrom scripts import pending_applications as CLI\n"
               "from urtpe import new_cases\nPAGES = json.load(open(sys.argv[1], encoding='utf-8'))\nCLI.PAUSE = CLI.ASK_PAUSE = 0\n"
               "def fetch(url):\n    return PAGES[url]\ndef ask(*a):\n    raise OSError('no platform')\n"
               "sys.exit(CLI.main(['--ledger', 'pending/ledger.jsonl', 'daily', '--publish'], fetch=fetch, ask=ask))\n")

    class Pages(City):
        seen = {}

        def __call__(self, url):
            self.seen[url] = found = super().__call__(url)
            return found
    CLI.read_pages(Pages(edited(lambda p: p[LOST].pop())), CLI.Clock())
    write(box.repo, "pending/run.py", program)
    write(box.repo, "pending/pages.json", json.dumps(Pages.seen, ensure_ascii=False))
    r = subprocess.run([sys.executable, "pending/run.py", "pending/pages.json"], cwd=box.repo, capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "URTPE_ARCHIVE_ROOT": str(box.root / "gazettes")})
    assert r.returncode == 0, r.stderr
    run = json.loads((box.repo / "pending" / CLI.RUNS).read_text(encoding="utf-8").splitlines()[-1])
    assert (run["result"], run["publish"]) == ("updated", "published") and box.files() == {DATA, STAMP}
    assert box.remote() == box.head() != start and published(box)[1]["confirmed_at"] == run["data_confirmed_at"]
    assert git(box.repo, "status", "--porcelain") == ""
