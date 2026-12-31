# -*- coding: utf-8 -*-
"""`publish_emission.py --asked FILE`: the publication of the nightly city refresh.

openspec nightly-city-refresh, capability `asked-payload-publication`. A real temporary repository with a bare remote, as in
`test_publish_emission.py`. The rule itself is tested in `test_nightly_rules.py`; here it must reach the commit.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.test_nightly_rules import A, ALLOWED, B, C, CITY, REFUSED, full, pair, payload  # noqa: E402
from tests import git_sandbox  # noqa: E402
from tests.test_publish_emission import _head, _remote_head, pub, sandbox_template  # noqa: E402,F401

JS, JSON = "viewer/projects.data.js", "data/projects.json"
APPLICATIONS = ("viewer/applications.data.js", "viewer/applications.stamp.js")


def write(box, doc, json_doc=None):
    box.write(JS, "window.PROJECTS = %s;\n" % json.dumps(doc, ensure_ascii=False))
    box.write(JSON, json.dumps(json_doc if json_doc is not None else doc, ensure_ascii=False, indent=1))


@pytest.fixture(scope="session")
def asked_template(sandbox_template, tmp_path_factory):
    box = git_sandbox.copy_of(sandbox_template, tmp_path_factory.mktemp("asked"))
    write(box, payload(full(A), full(B), full(C)))
    box.git("commit", "-qam", "published")
    box.git("push", "-q", "origin", "main")
    return box


@pytest.fixture
def night(asked_template, tmp_path, monkeypatch):
    """Published: three projects. `night.change(...)` writes what tonight gives, `night.publish(...)` runs the mode."""
    box = git_sandbox.copy_of(asked_template, tmp_path)
    monkeypatch.setattr(pub, "ROOT", box.repo)
    box.base = payload(full(A), full(B), full(C))
    box.list = tmp_path / "asked_projects.json"

    def change(names=(ALLOWED["a new status"],), json_only=None):
        doc = copy.deepcopy(box.base)
        for mutate, project in zip(names, doc["projects"]):
            mutate(project)
        other = copy.deepcopy(doc)
        if json_only:
            json_only(other["projects"][0])
        write(box, doc, other)

    def publish(asked, *flags):
        if asked is not None:
            box.list.write_text(asked if isinstance(asked, str) else json.dumps(
                {p: {"scopes": sorted(s), "at": "2027-01-11T03:40:00+08:00"} for p, s in asked.items()}, ensure_ascii=False), encoding="utf-8")
        return pub.main(["--asked", str(box.list), *flags])

    def refused(capsys, asked, *words, flags=()):
        before, tree = _head(box), box.git("status", "--porcelain").stdout
        capsys.readouterr()
        assert publish(asked, *flags) == 2
        said = capsys.readouterr().err
        assert all(w in said for w in words), said
        assert _head(box) == before == _remote_head(box) or box.ahead, "a refusal commits and pushes nothing"
        assert box.git("status", "--porcelain").stdout == tree
    box.change, box.publish, box.refused, box.ahead = change, publish, refused, False
    return box


EVERYBODY = {A: CITY, B: CITY, C: CITY}


def test_the_changes_of_asked_projects_are_committed_and_pushed(night):
    night.change([ALLOWED["a new use permit"], ALLOWED["a new status"]])
    listed = {**EVERYBODY, **{"大安區-測試段一小段-%d地號等3筆" % i: CITY for i in range(10, 36)}}
    assert night.publish(listed) == 0
    assert set(night.git("show", "--name-only", "--format=", "HEAD").stdout.split()) == {JS, JSON}
    assert _remote_head(night) == _head(night)
    subject = night.git("log", "-1", "--format=%s").stdout.strip()
    assert subject == "chore: nightly city refresh (2 projects changed, 29 asked)"
    assert night.git("status", "--porcelain").stdout == ""


def test_the_list_is_read_and_never_written(night):
    night.change()
    assert night.publish({A: CITY}) == 0
    before = night.list.read_bytes()
    assert night.publish(None) == 0 and night.list.read_bytes() == before


def test_a_project_that_nobody_asked_is_refused_and_named(night, capsys):
    night.change([ALLOWED["a new status"], ALLOWED["a new status"]])
    night.refused(capsys, {A: CITY}, B, "not asked")


@pytest.mark.parametrize("name", ["a parcel list of a node", "a case is gone", "the link names another page"])
def test_a_change_that_no_question_makes_is_refused(night, capsys, name):
    mutate, words = REFUSED[name]
    night.change([mutate])
    night.refused(capsys, EVERYBODY, A, *words)


def test_the_second_payload_file_is_read_too(night, capsys):
    night.change(json_only=REFUSED["a name"][0])
    night.refused(capsys, EVERYBODY, JSON, A, "name")


@pytest.mark.parametrize("asked", [{}, "", "{", "[]"], ids=["empty", "an empty file", "damaged", "another form"])
def test_a_list_that_names_nobody_allows_nothing(night, capsys, asked):
    night.change()
    night.refused(capsys, asked, A)


def test_a_missing_list_allows_nothing(night, capsys):
    night.change()
    night.refused(capsys, None, A)


def test_a_payload_that_cannot_be_read_is_refused(night, capsys):
    night.change()
    night.write(JSON, "{")
    night.refused(capsys, EVERYBODY, JSON)


def test_another_owned_path_is_not_the_change_of_a_refresh(night, capsys):
    night.change()
    night.write("data/raw.tsv", "other")
    night.refused(capsys, EVERYBODY, "data/raw.tsv")


def test_uncommitted_code_is_refused(night, capsys):
    night.change()
    night.write("scripts/tool.py", "y = 2\n")
    night.refused(capsys, EVERYBODY, "scripts/tool.py")


# --- the work of others that is not pushed --------------------------------------------------------------

def test_an_unpushed_commit_of_somebody_else_is_named_and_not_pushed(night, capsys):
    night.write("docs/note.md", "waits for a word")
    night.git("add", "docs/note.md")
    night.git("commit", "-qm", "docs: a note that waits")
    night.change()
    night.ahead = True
    remote = _remote_head(night)
    night.refused(capsys, EVERYBODY, "docs: a note that waits")
    assert _remote_head(night) == remote


def test_a_merge_that_waits_for_a_word_is_not_pushed(night, capsys):
    """Its own diff is empty, so the paths alone would let it pass."""
    night.git("checkout", "-qb", "work")
    night.git("commit", "-qm", "nothing", "--allow-empty")
    night.git("checkout", "-q", "main")
    night.git("merge", "-q", "--no-ff", "-m", "Merge branch work", "work")
    night.change()
    night.ahead = True
    night.refused(capsys, EVERYBODY, "Merge branch work")


def test_the_commit_of_the_pending_lane_waits_for_its_own_push(night, capsys):
    for rel in APPLICATIONS:
        night.write(rel, "x")
    night.git("add", *APPLICATIONS)
    night.git("commit", "-qm", "chore: publish the applications")
    night.change()
    night.ahead = True
    night.refused(capsys, EVERYBODY, "chore: publish the applications")
    night.git("push", "-q", "origin", "main")                      # the next run of the lane
    assert night.publish(EVERYBODY) == 0 and _remote_head(night) == _head(night)


def test_the_check_comes_before_the_payload_is_compared(night, capsys):
    """Also a quiet night pushes nothing of somebody else."""
    night.write("docs/note.md", "waits")
    night.git("add", "docs/note.md")
    night.git("commit", "-qm", "docs: waits")
    night.ahead = True
    night.refused(capsys, EVERYBODY, "docs: waits")


def test_another_branch_is_refused(night, capsys):
    night.git("checkout", "-qb", "work")
    night.change()
    night.refused(capsys, EVERYBODY, "work")


def test_a_failed_push_is_pushed_by_the_next_run_with_and_without_news(night):
    night.change()
    night.git("remote", "set-url", "origin", str(night.repo.parent / "no-such-remote.git"))
    assert night.publish(EVERYBODY) == 1
    night.git("remote", "set-url", "origin", str(night.remote))
    assert _remote_head(night) != _head(night)
    assert night.publish({}) == 0 and _remote_head(night) == _head(night)      # nothing new, an empty list


# --- the modes stay apart -------------------------------------------------------------------------------

def test_both_modes_at_once_are_a_wrong_call(night, monkeypatch):
    night.change()
    monkeypatch.setattr(pub, "_parse_payload", lambda text: pytest.fail("a payload was read"))
    with pytest.raises(SystemExit) as stop:
        night.publish(EVERYBODY, "--sweep-triggered")
    assert stop.value.code == 2


def test_a_sweep_refuses_a_change_of_a_refresh_whatever_the_list_says(night, capsys):
    night.change()
    night.publish(EVERYBODY, "--dry-run")                          # the list on disk names it
    capsys.readouterr()
    assert pub.main(["--sweep-triggered"]) == 2
    assert A in capsys.readouterr().err


def test_a_dry_run_says_what_it_would_commit_and_refuses_the_same(night, capsys):
    night.change()
    before = _head(night)
    assert night.publish(EVERYBODY, "--dry-run") == 0
    assert "nightly city refresh (1 projects changed, 3 asked)" in capsys.readouterr().out
    assert _head(night) == before and night.git("diff", "--cached", "--name-only").stdout == ""
    night.refused(capsys, {}, A, flags=("--dry-run",))


# --- real pairs, through the command --------------------------------------------------------------------

def commit_pair(box, name):
    old, new, changed = pair(name)
    write(box, old)
    box.git("commit", "-qam", "published")
    box.git("push", "-q", "origin", "main")
    write(box, new)
    return new, changed


def test_the_full_refresh_of_8c_is_published_and_not_without_one_of_its_projects(night, capsys):
    new, changed = commit_pair(night, "full refresh of 8c")
    everybody = {p["project_id"]: {"city", "page"} for p in new["projects"]}
    night.refused(capsys, {k: v for k, v in everybody.items() if k != changed[7]}, changed[7])
    night.refused(capsys, {k: CITY for k in everybody}, "links.milestones_national")
    night.refused(capsys, {}, changed[0])
    assert night.publish(everybody) == 0
    assert "(115 projects changed, 125 asked)" in night.git("log", "-1", "--format=%s").stdout


def test_a_real_sweep_belongs_to_the_mode_of_the_sweep(night, capsys):
    new, _ = commit_pair(night, "a sweep")
    night.refused(capsys, {p["project_id"]: {"city", "page"} for p in new["projects"]}, "links.twur")
