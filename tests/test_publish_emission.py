# -*- coding: utf-8 -*-
"""A5 — the emission publisher (`scripts/publish_emission.py`).

openspec change a5-cycle-emission-publication, capability `pdf-cycle-coordinator`. The
publisher commits the emission paths in one path-limited commit and pushes `main`, verified
against the remote. It is modelled on `publish_release_diff.py`, and these tests follow that
script's: a REAL temporary git repository with a bare remote, with the module's `ROOT` pointed
at it. Nothing here touches the real repository or the network.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts import publish_emission as pub  # noqa: E402

EMISSION = pub.OWNED_PATHS


def _payload(records, projects=677):
    return ('window.PROJECTS = {"schema_version": 2, "generated_at": "x", '
            '"published_date": "2026-11-19", "counts": {"projects": %d, "records": %d}, '
            '"projects": []};' % (projects, records))


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """A temporary repository the publisher is pointed at, with a bare remote."""
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args, cwd=None):
        return subprocess.run(["git", *args], cwd=str(cwd or repo), capture_output=True,
                              text=True, encoding="utf-8", errors="replace")

    git("init", "-q")
    git("config", "user.email", "test@example.invalid")
    git("config", "user.name", "test")
    box = types.SimpleNamespace(repo=repo, git=git, remote=tmp_path / "remote.git")

    def write(rel, text):
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    box.write = write
    # the base commit: every emission path, a payload of 1,448 records, and one code file
    for rel in EMISSION:
        write(rel, "base %s" % rel)
    write("viewer/projects.data.js", _payload(1448))
    write("urtpe/code.py", "x = 1\n")
    write("scripts/tool.py", "y = 1\n")
    git("add", ".")
    git("commit", "-qm", "base")
    git("branch", "-M", "main")
    git("init", "-q", "--bare", str(box.remote))
    git("remote", "add", "origin", str(box.remote))
    git("push", "-q", "origin", "main")
    monkeypatch.setattr(pub, "ROOT", repo)
    return box


def _remote_head(box):
    return box.git("ls-remote", "origin", "refs/heads/main").stdout.split()[0]


def _emit(box, records=1450):
    """Rewrite every emission path, as an ingest does."""
    for rel in EMISSION:
        box.write(rel, "new %s" % rel)
    box.write("viewer/projects.data.js", _payload(records))


# --- 1.1 the path-limited commit and the verified push -----------------------

def test_the_owned_paths_are_the_emission_the_dashboard_and_the_config_sentence():
    """Nine paths. openspec/config.yaml carries the emission's own record count and date, which
    post_ingest_check rewrites; committed with the emission it stays self-consistent, and no
    cycle leaves it dirty for the next gazette to refuse on."""
    assert set(EMISSION) == {
        "data/projects.json", "data/raw.tsv", "data/clean.tsv", "data/merged.tsv",
        "data/review_report.txt", "viewer/projects.data.js", "viewer/index.html",
        "viewer/dashboard.html", "openspec/config.yaml"}


def test_the_emission_is_committed_in_one_commit_and_pushed(sandbox):
    _emit(sandbox)
    assert pub.main([]) == 0
    files = set(sandbox.git("show", "--name-only", "--format=", "HEAD").stdout.split())
    assert files == set(EMISSION)
    assert _remote_head(sandbox) == sandbox.git("rev-parse", "HEAD").stdout.strip()


def test_another_sessions_staged_file_is_neither_committed_nor_discarded(sandbox):
    _emit(sandbox)
    sandbox.write("docs/other_session.md", "their work")
    sandbox.git("add", "docs/other_session.md")
    assert pub.main([]) == 0
    files = set(sandbox.git("show", "--name-only", "--format=", "HEAD").stdout.split())
    assert "docs/other_session.md" not in files
    still_staged = sandbox.git("diff", "--cached", "--name-only").stdout.split()
    assert still_staged == ["docs/other_session.md"], "their file was committed or unstaged"
    assert (sandbox.repo / "docs" / "other_session.md").read_text(encoding="utf-8") == "their work"


def test_a_push_that_did_not_land_exits_1_and_names_it(sandbox, capsys):
    _emit(sandbox)
    sandbox.git("remote", "set-url", "origin", str(sandbox.repo.parent / "no-such-remote.git"))
    assert pub.main([]) == 1
    assert "push" in capsys.readouterr().err.lower()
    # the commit stays local, so a later run can push it
    assert sandbox.git("log", "-1", "--format=%s").stdout.strip().startswith("chore: emit the")


def test_a_retry_after_a_failed_push_pushes_the_commit_that_is_ahead(sandbox):
    _emit(sandbox)
    sandbox.git("remote", "set-url", "origin", str(sandbox.repo.parent / "no-such-remote.git"))
    assert pub.main([]) == 1
    sandbox.git("remote", "set-url", "origin", str(sandbox.remote))
    assert pub.main([]) == 0
    assert _remote_head(sandbox) == sandbox.git("rev-parse", "HEAD").stdout.strip()


def test_nothing_to_publish_commits_nothing_and_exits_0(sandbox):
    before = sandbox.git("rev-parse", "HEAD").stdout.strip()
    assert pub.main([]) == 0
    assert sandbox.git("rev-parse", "HEAD").stdout.strip() == before


def test_a_detached_head_push_that_leaves_the_remote_behind_is_a_failure(sandbox):
    """`git push origin main` on a detached HEAD says 'up-to-date' and exits 0 while the
    commit lives only on HEAD (measured 2026-11-09 for the pages publisher)."""
    _emit(sandbox)
    sandbox.git("checkout", "-q", "--detach")
    assert pub.main([]) == 1


# --- 1.2 the no-drop guard ----------------------------------------------------

def test_a_lower_record_count_commits_and_pushes_nothing(sandbox, capsys):
    _emit(sandbox, records=1400)             # the committed payload holds 1,448
    before = sandbox.git("rev-parse", "HEAD").stdout.strip()
    assert pub.main([]) != 0
    assert sandbox.git("rev-parse", "HEAD").stdout.strip() == before, "a commit was made"
    assert "count" in capsys.readouterr().err.lower()
    assert _remote_head(sandbox) == before


@pytest.mark.parametrize("records", [1448, 1449, 1500])
def test_an_equal_or_higher_record_count_proceeds(sandbox, records):
    _emit(sandbox, records=records)
    # an equal count with different content still publishes: only a DROP stops
    assert pub.main([]) == 0
    assert _remote_head(sandbox) == sandbox.git("rev-parse", "HEAD").stdout.strip()


def test_an_unreadable_count_exits_2_and_commits_nothing(sandbox):
    _emit(sandbox)
    sandbox.write("viewer/projects.data.js", "window.PROJECTS = {};")
    before = sandbox.git("rev-parse", "HEAD").stdout.strip()
    assert pub.main([]) == 2
    assert sandbox.git("rev-parse", "HEAD").stdout.strip() == before


# --- 1.3 the code-clean check -------------------------------------------------

@pytest.mark.parametrize("path", ["urtpe/code.py", "scripts/tool.py"])
def test_uncommitted_code_exits_2_and_commits_nothing(sandbox, path):
    _emit(sandbox)
    sandbox.write(path, "edited = True\n")
    before = sandbox.git("rev-parse", "HEAD").stdout.strip()
    assert pub.main([]) == 2
    assert sandbox.git("rev-parse", "HEAD").stdout.strip() == before


def test_an_untracked_file_in_the_code_directories_does_not_stop_it(sandbox):
    _emit(sandbox)
    sandbox.write("scripts/probe_scratch.py", "print(1)\n")      # untracked
    assert pub.main([]) == 0


# --- 1.4 the no-prompt environment, the time limit, the dry run ---------------

def test_every_git_command_carries_the_no_prompt_environment(sandbox, monkeypatch):
    seen = []
    real = subprocess.run

    def spy(cmd, *a, **kw):
        if cmd and cmd[0] == "git":
            seen.append(kw.get("env") or {})
        return real(cmd, *a, **kw)

    monkeypatch.setattr(subprocess, "run", spy)
    _emit(sandbox)
    assert pub.main([]) == 0
    assert seen, "no git command was observed"
    for env in seen:
        assert env.get("GIT_TERMINAL_PROMPT") == "0"
        assert env.get("GCM_INTERACTIVE") == "never"


def test_a_push_over_its_time_limit_is_a_failure_that_names_the_credential(sandbox, monkeypatch, capsys):
    real = pub.run

    def slow(*args, cwd=None):
        if len(args) > 1 and args[0] == "git" and args[1] == "push":
            raise subprocess.TimeoutExpired(args, 120)
        return real(*args, cwd=cwd)

    monkeypatch.setattr(pub, "run", slow)
    _emit(sandbox)
    assert pub.main([]) == 1
    assert "credential" in capsys.readouterr().err.lower()


def test_a_remote_check_over_its_time_limit_is_a_failure(sandbox, monkeypatch):
    real = pub.run

    def slow(*args, cwd=None):
        if len(args) > 1 and args[0] == "git" and args[1] == "ls-remote":
            raise subprocess.TimeoutExpired(args, 120)
        return real(*args, cwd=cwd)

    monkeypatch.setattr(pub, "run", slow)
    _emit(sandbox)
    assert pub.main([]) == 1


def test_a_dry_run_commits_and_pushes_nothing(sandbox):
    _emit(sandbox)
    before = sandbox.git("rev-parse", "HEAD").stdout.strip()
    assert pub.main(["--dry-run"]) == 0
    assert sandbox.git("rev-parse", "HEAD").stdout.strip() == before
    assert _remote_head(sandbox) == before


def test_a_dry_run_still_applies_the_guards(sandbox):
    _emit(sandbox, records=1400)
    assert pub.main(["--dry-run"]) != 0


# =============================================================================================
# A9 — the sweep-triggered mode (openspec change a9-sweep-payload-publication, capability
# `sweep-payload-publication`). A productive nightly sweep rebuilds the payload and has no new
# gazette, so the record count cannot change. The mode skips ONLY the count-drop guard; every other
# refusal stays, and the commit says it came from a sweep. Same sandbox as above.
# =============================================================================================

SWEEP = ["--sweep-triggered"]


def _linked_payload(records, linked, total=30, projects_count=677, *, generated="x"):
    """A payload whose `projects` list holds `total` projects, the first `linked` of them with a
    `links.twur`, as the sweep's rebuild leaves it. Same head as `_payload`, so the publisher's
    head-of-file count and date readers apply unchanged."""
    projects = []
    for i in range(total):
        links = {"taipei": ["1070%04d" % i]}
        if i < linked:
            links["twur"] = "https://twur.nlma.gov.tw/zh/urban/rebuild/view/%d" % i
        projects.append({"project_id": "p%03d" % i, "links": links})
    body = {"schema_version": 2, "generated_at": generated, "published_date": "2026-11-19",
            "counts": {"projects": projects_count, "records": records}, "projects": projects}
    return "window.PROJECTS = " + json.dumps(body) + ";"


def _head(box):
    return box.git("rev-parse", "HEAD").stdout.strip()


def _commit_payload(box, text):
    """Replace the committed payload (a new base for a test) and push it."""
    box.write("viewer/projects.data.js", text)
    box.git("add", "viewer/projects.data.js")
    box.git("commit", "-qm", "payload for a test")
    box.git("push", "-q", "origin", "main")


def _sweep_night(box, *, before=7, after=30, records=1448):
    """The committed payload holds `before` linked projects; the sweep's rebuild leaves `after`.
    Only the payload changes: a sweep rewrites no other owned path."""
    _commit_payload(box, _linked_payload(records, before))
    box.write("viewer/projects.data.js", _linked_payload(records, after, generated="sweep"))


# --- 1.1 the count guard is the one guard the mode skips ---------------------

def test_a_lower_count_is_published_in_the_sweep_mode_and_refused_in_the_default_mode(sandbox):
    _commit_payload(sandbox, _linked_payload(1450, 7))
    sandbox.write("viewer/projects.data.js", _linked_payload(1449, 30, generated="sweep"))
    before = _head(sandbox)
    assert pub.main([]) == 2, "the default mode must still refuse a count drop"
    assert _head(sandbox) == before, "the default mode committed"
    assert pub.main(SWEEP) == 0
    assert _head(sandbox) != before
    assert _remote_head(sandbox) == _head(sandbox)


# --- 1.2 / 1.3 the refusals the mode keeps -----------------------------------

@pytest.mark.parametrize("path", ["urtpe/code.py", "scripts/tool.py"])
def test_uncommitted_code_stops_a_sweep_triggered_publication(sandbox, path):
    _sweep_night(sandbox)
    sandbox.write(path, "edited = True\n")
    before = _head(sandbox)
    assert pub.main(SWEEP) == 2
    assert _head(sandbox) == before, "a commit was made"
    assert _remote_head(sandbox) == before, "a push was made"


def test_an_unreadable_record_count_stops_a_sweep_triggered_publication(sandbox):
    _sweep_night(sandbox)
    sandbox.write("viewer/projects.data.js", "window.PROJECTS = {};")
    before = _head(sandbox)
    assert pub.main(SWEEP) == 2
    assert _head(sandbox) == before


# --- 1.4 the path-limited commit ---------------------------------------------

def test_a_sweep_commit_holds_only_owned_paths_and_leaves_a_staged_foreign_file(sandbox):
    _sweep_night(sandbox)
    sandbox.write("docs/other_session.md", "their work")
    sandbox.git("add", "docs/other_session.md")
    assert pub.main(SWEEP) == 0
    files = set(sandbox.git("show", "--name-only", "--format=", "HEAD").stdout.split())
    assert files == {"viewer/projects.data.js"}
    assert sandbox.git("diff", "--cached", "--name-only").stdout.split() == ["docs/other_session.md"]
    assert (sandbox.repo / "docs" / "other_session.md").read_text(encoding="utf-8") == "their work"


# --- 1.5 / 1.6 the no-op rule and the retry ----------------------------------

def test_a_payload_equal_to_the_committed_one_makes_no_commit_and_no_push(sandbox, monkeypatch):
    before = _head(sandbox)
    monkeypatch.setattr(pub, "push", lambda: pytest.fail("a push was attempted"))
    assert pub.main(SWEEP) == 0
    assert _head(sandbox) == before


def test_a_failed_push_exits_1_and_the_next_sweep_run_pushes_the_commit_that_is_ahead(sandbox):
    _sweep_night(sandbox)
    sandbox.git("remote", "set-url", "origin", str(sandbox.repo.parent / "no-such-remote.git"))
    assert pub.main(SWEEP) == 1
    ahead = _head(sandbox)
    sandbox.git("remote", "set-url", "origin", str(sandbox.remote))
    assert pub.main(SWEEP) == 0
    assert _head(sandbox) == ahead, "a second commit was made"
    assert _remote_head(sandbox) == ahead


# --- 1.7 / 1.9 the commit message names the sweep and the count --------------

def test_the_sweep_commit_message_names_the_sweep_and_the_23_links_it_added(sandbox):
    _sweep_night(sandbox, before=7, after=30)               # 23 projects gain a link
    assert pub.main(SWEEP) == 0
    subject = sandbox.git("log", "-1", "--format=%s").stdout.strip()
    assert "nightly sweep" in subject
    assert "twur links added: 23" in subject
    assert "gazette" not in subject.lower(), "a sweep rebuild must never read as an ingest"


def test_a_sweep_commit_that_adds_no_link_reports_zero(sandbox):
    _commit_payload(sandbox, _linked_payload(1448, 7))
    sandbox.write("viewer/projects.data.js", _linked_payload(1448, 7, generated="sweep"))
    assert pub.main(SWEEP) == 0
    subject = sandbox.git("log", "-1", "--format=%s").stdout.strip()
    assert "nightly sweep" in subject
    assert "twur links added: 0" in subject


def test_the_default_mode_message_is_unchanged(sandbox):
    _emit(sandbox)
    assert pub.main([]) == 0
    subject = sandbox.git("log", "-1", "--format=%s").stdout.strip()
    assert subject == "chore: emit the 2026-11-19 gazette (1,450 records / 677 projects)"


# --- 1.8 an uncountable link change is refused -------------------------------

def test_a_working_payload_whose_links_cannot_be_compared_is_refused(sandbox):
    _commit_payload(sandbox, _linked_payload(1448, 7))
    # the head (counts, date) reads fine; the project list is cut off, so it is not JSON
    sandbox.write("viewer/projects.data.js", _linked_payload(1448, 30)[:-400])
    before = _head(sandbox)
    assert pub.main(SWEEP) == 2
    assert _head(sandbox) == before, "a commit was made with a guessed count"
    assert _remote_head(sandbox) == before


def test_a_committed_payload_that_cannot_be_parsed_refuses_a_publication_that_needs_a_commit(sandbox):
    _commit_payload(sandbox, _linked_payload(1448, 7)[:-400])
    sandbox.write("viewer/projects.data.js", _linked_payload(1448, 30, generated="sweep"))
    before = _head(sandbox)
    assert pub.main(SWEEP) == 2
    assert _head(sandbox) == before


def test_a_dry_run_reports_the_refusal_for_an_uncountable_link_change(sandbox, capsys):
    _commit_payload(sandbox, _linked_payload(1448, 7))
    sandbox.write("viewer/projects.data.js", _linked_payload(1448, 30)[:-400])
    assert pub.main(SWEEP + ["--dry-run"]) == 2
    assert "link" in capsys.readouterr().err.lower()


def test_a_dry_run_in_the_sweep_mode_names_what_it_would_commit(sandbox, capsys):
    _sweep_night(sandbox, before=7, after=30)
    before = _head(sandbox)
    assert pub.main(SWEEP + ["--dry-run"]) == 0
    assert _head(sandbox) == before
    assert "23" in capsys.readouterr().out


# --- 1.8a the check order: the count is needed only for a NEW commit ---------

def test_an_unparsable_committed_payload_does_not_stop_a_no_op(sandbox, monkeypatch):
    _commit_payload(sandbox, _linked_payload(1448, 7)[:-400])      # HEAD's payload is not JSON
    before = _head(sandbox)
    monkeypatch.setattr(pub, "push", lambda: pytest.fail("a push was attempted"))
    assert pub.main(SWEEP) == 0, "a payload equal to HEAD makes no commit and needs no count"
    assert _head(sandbox) == before


def test_an_unparsable_committed_payload_does_not_stop_the_push_of_a_commit_that_is_ahead(sandbox):
    sandbox.write("viewer/projects.data.js", _linked_payload(1448, 7)[:-400])
    sandbox.git("add", "viewer/projects.data.js")
    sandbox.git("commit", "-qm", "ahead of the remote")             # a local commit, not pushed
    ahead = _head(sandbox)
    assert _remote_head(sandbox) != ahead
    assert pub.main(SWEEP) == 0
    assert _remote_head(sandbox) == ahead
    assert _head(sandbox) == ahead, "a second commit was made"


# --- 1.10 a sweep commit does not move the gazette date or the project ids ---

def test_a_sweep_commit_leaves_the_published_date_and_the_project_ids_unchanged(sandbox):
    _sweep_night(sandbox, before=7, after=30)
    assert pub.main(SWEEP) == 0

    def parse(rev):
        text = sandbox.git("show", rev + ":viewer/projects.data.js").stdout
        return json.loads(text[text.index("{"):text.rindex("}") + 1])

    old, new = parse("HEAD~1"), parse("HEAD")
    assert new["published_date"] == old["published_date"] == "2026-11-19"
    assert [p["project_id"] for p in new["projects"]] == [p["project_id"] for p in old["projects"]]
