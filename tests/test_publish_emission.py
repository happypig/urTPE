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
    """Ten paths. openspec/config.yaml carries the emission's own record count and date, which
    post_ingest_check rewrites; committed with the emission it stays self-consistent, and no
    cycle leaves it dirty for the next gazette to refuse on. The file of the patched values goes
    with the payload that it describes (patched-values-on-the-page)."""
    assert set(EMISSION) == {
        "data/projects.json", "data/raw.tsv", "data/clean.tsv", "data/merged.tsv",
        "data/review_report.txt", "viewer/projects.data.js", "viewer/patched_values.data.js",
        "viewer/index.html", "viewer/dashboard.html", "openspec/config.yaml"}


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


# =============================================================================================
# A11 - the explained-diff guard (openspec change a11-live-payload-validation, capability
# `sweep-payload-publication`). The sweep mode used to publish whatever the rebuild left. Since the
# sweep commits its own payload (A9), `HEAD` is the last published state, so the publisher can
# check that the change is one a sweep makes. Measured on the 23-link event of 2026-11-29 (6a67faf~1
# against 6a67faf, both payload files): only `links.twur`, `links.milestones_national`,
# `links.twur_name` and the node field `national_badges` changed, in the projects that gained a link.
# Anything else is refused (exit 2, nothing committed), and the first violation is named.
# =============================================================================================

PAYLOADS = ["data/projects.json", "viewer/projects.data.js"]


def _proj(i, linked=False):
    links = {"taipei": ["1070%04d" % i]}
    node = {"recno": i, "stage": "擬訂", "links": {"taipei": ["1070%04d" % i]}}
    if linked:
        links.update(twur="https://twur.nlma.gov.tw/zh/urban/rebuild/view/%d" % i,
                     milestones_national={"事業計畫核定日期": "108.07.25"},
                     twur_name="擬訂案名%d" % i)
        node["national_badges"] = True
    return {"project_id": "p%03d" % i, "member_recnos": [i], "links": links, "nodes": [node],
            "implementation": {}}


def _world(projects, *, records=1450, generated="x", published="2026-11-19", source="s"):
    """The payload as the viewer file and as the data file (same body, two wrappers)."""
    body = {"schema_version": 2, "generated_at": generated, "source": source,
            "published_date": published, "counts": {"projects": len(projects), "records": records},
            "projects": projects}
    return "window.PROJECTS = " + json.dumps(body) + ";", json.dumps(body)


def _write_world(box, projects, json_projects=None, **kw):
    viewer, _ = _world(projects, **kw)
    _, data = _world(json_projects if json_projects is not None else projects, **kw)
    box.write("viewer/projects.data.js", viewer)
    box.write("data/projects.json", data)


def _night(box, *, before=7, after=30, total=30, mutate=None, json_mutate=None, base_kw=None, **work_kw):
    """The committed payloads hold `before` linked projects; the sweep's rebuild leaves `after`.
    `mutate` edits the working projects (both files), `json_mutate` only those of data/projects.json."""
    _write_world(box, [_proj(i, i < before) for i in range(total)], **(base_kw or {}))
    box.git("add", *PAYLOADS)
    box.git("commit", "-qm", "payloads for a test")
    box.git("push", "-q", "origin", "main")
    working = [_proj(i, i < after) for i in range(total)]
    if mutate:
        mutate(working)
    json_working = None
    if json_mutate:
        json_working = json.loads(json.dumps(working))
        json_mutate(json_working)
    _write_world(box, working, json_working, **work_kw)


def _subject(box):
    return box.git("log", "-1", "--format=%s").stdout.strip()


def _refused(box, capsys, *needles):
    before = _head(box)
    assert pub.main(SWEEP) == 2
    err = capsys.readouterr().err
    assert _head(box) == before, "a commit was made"
    assert _remote_head(box) == before, "a push was made"
    for needle in needles:
        assert needle in err, "the refusal does not name %r: %s" % (needle, err.strip())


# --- 2.1 the explained change is published ---------------------------------------------------

def test_a_night_that_only_links_projects_is_published_in_both_files(sandbox):
    _night(sandbox)                                           # 23 projects gain the link fields
    assert pub.main(SWEEP) == 0
    files = set(sandbox.git("show", "--name-only", "--format=", "HEAD").stdout.split())
    assert files == set(PAYLOADS)
    assert "twur links added: 23" in _subject(sandbox)
    assert _remote_head(sandbox) == _head(sandbox)


def test_a_different_count_and_a_new_stamp_with_an_explained_change_are_still_published(sandbox):
    """The A9 scenario 'ignores the count guard' stays true: `counts` derives from the projects, which
    the guard already checks, and `generated_at` is a stamp."""
    _night(sandbox, records=1449, generated="sweep")
    assert pub.main(SWEEP) == 0


# --- 2.2-2.6 the refusals, each named ----------------------------------------------------------

def _swap_first_two(ps):
    ps[0], ps[1] = ps[1], ps[0]


def _badge_only(ps):
    ps[10]["nodes"][0]["national_badges"] = True              # p010 has no link and gains none


def _lose_link(ps):
    for key in ("twur", "milestones_national", "twur_name"):
        ps[3]["links"].pop(key)                              # p003 had a link in the committed payload


def _outside_project_field(ps):
    ps[20]["implementation"] = {"x": 1}


def _outside_member_recnos(ps):
    ps[20]["member_recnos"] = [999]


def _outside_link_key(ps):
    ps[20]["links"]["view_verified_case_ids"] = ["10701311"]


def _node_added(ps):
    ps[20]["nodes"].append(dict(ps[20]["nodes"][0], recno=500))


def _node_reordered(ps):
    ps[20]["nodes"] = [dict(ps[20]["nodes"][0], recno=500)] + ps[20]["nodes"]


def _node_link_changed(ps):
    ps[20]["nodes"][0]["links"]["taipei"] = ["99999999"]


def _node_field_changed(ps):
    ps[20]["nodes"][0]["stage"] = "變更"


@pytest.mark.parametrize("mutate, needles", [
    (_swap_first_two, ("order",)),
    (_badge_only, ("p010",)),
    (_lose_link, ("p003", "lost")),
    (_outside_project_field, ("p020", "implementation")),
    (_outside_member_recnos, ("p020", "member_recnos")),
    (_outside_link_key, ("p020", "view_verified_case_ids")),
    (_node_added, ("p020", "nodes")),
    (_node_reordered, ("p020", "nodes")),
    (_node_link_changed, ("p020", "links")),
    (_node_field_changed, ("p020", "stage")),
], ids=["order", "badge-only", "lost-link", "project-field", "member-recnos", "link-key",
        "node-added", "node-reordered", "node-links", "node-field"])
def test_a_change_a_sweep_does_not_make_is_refused_and_named(sandbox, capsys, mutate, needles):
    # the badge-only night links nothing, so the project that differs has no new link to explain it
    _night(sandbox, mutate=mutate, after=7 if mutate is _badge_only else 30)
    _refused(sandbox, capsys, *needles)


@pytest.mark.parametrize("kw, needle", [({"published": "2026-12-03"}, "published_date"),
                                        ({"source": "another.pdf"}, "source")])
def test_a_changed_gazette_date_or_source_is_refused(sandbox, capsys, kw, needle):
    _night(sandbox, **kw)
    _refused(sandbox, capsys, needle)


# --- 2.7 / 2.8 other owned paths and the second payload file -------------------------------------

@pytest.mark.parametrize("path", ["viewer/index.html", "viewer/patched_values.data.js"])
def test_another_owned_path_that_changed_is_refused_and_named(sandbox, capsys, path):
    """A sweep reads no PDF, so it never writes the file of the patched values either."""
    _night(sandbox)
    sandbox.write(path, "someone's edit")
    _refused(sandbox, capsys, path)


def test_the_same_rules_apply_to_the_second_payload_file(sandbox, capsys):
    def only_in_data(ps):
        ps[20]["implementation"] = {"x": 1}
    _night(sandbox, json_mutate=only_in_data)
    _refused(sandbox, capsys, "data/projects.json", "implementation")


def test_the_same_rules_apply_to_the_viewer_file_when_the_data_file_is_clean(sandbox, capsys):
    _night(sandbox)
    viewer_text = (sandbox.repo / "viewer/projects.data.js").read_text(encoding="utf-8")
    body = json.loads(viewer_text[viewer_text.index("{"):viewer_text.rindex("}") + 1])
    body["projects"][20]["rewards"] = {"x": 1}
    sandbox.write("viewer/projects.data.js", "window.PROJECTS = " + json.dumps(body) + ";")
    _refused(sandbox, capsys, "viewer/projects.data.js", "rewards")


# --- 2.10 / 2.11 dry run and a staged foreign file ---------------------------------------------

def test_a_dry_run_names_the_first_violation_and_an_explained_one_names_the_commit(sandbox, capsys):
    _night(sandbox, mutate=_outside_project_field)
    assert pub.main(SWEEP + ["--dry-run"]) == 2
    assert "implementation" in capsys.readouterr().err
    sandbox.git("checkout", "-q", "--", *PAYLOADS)
    _write_world(sandbox, [_proj(i, i < 30) for i in range(30)])
    assert pub.main(SWEEP + ["--dry-run"]) == 0
    assert "23" in capsys.readouterr().out


def test_a_refusal_leaves_a_staged_foreign_file_staged(sandbox, capsys):
    _night(sandbox, mutate=_outside_project_field)
    sandbox.write("docs/other_session.md", "their work")
    sandbox.git("add", "docs/other_session.md")
    _refused(sandbox, capsys, "implementation")
    assert sandbox.git("diff", "--cached", "--name-only").stdout.split() == ["docs/other_session.md"]


# --- 2.12 / 2.13 the order, and the default mode ---------------------------------------------------

def test_an_unparsable_committed_data_file_does_not_stop_a_no_op(sandbox, monkeypatch):
    sandbox.write("data/projects.json", "{not json")
    sandbox.git("add", "data/projects.json")
    sandbox.git("commit", "-qm", "an unparsable committed data file")
    sandbox.git("push", "-q", "origin", "main")
    before = _head(sandbox)
    monkeypatch.setattr(pub, "push", lambda: pytest.fail("a push was attempted"))
    assert pub.main(SWEEP) == 0
    assert _head(sandbox) == before


def test_the_default_mode_does_not_run_the_guard(sandbox):
    """A reordered project list is a gazette-day change: the default mode publishes it as before."""
    _night(sandbox, mutate=_swap_first_two)
    assert pub.main([]) == 0
    assert _remote_head(sandbox) == _head(sandbox)
