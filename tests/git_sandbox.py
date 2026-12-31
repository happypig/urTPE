# -*- coding: utf-8 -*-
"""A small real Git repository with a bare remote, built once and copied for each test.

One Git command takes 0.05 to 0.2 s on Windows, and the gazette night runs the suite inside a limit of 30 minutes. So a test
copies the finished folders and pays only for its own commands. The remote has a relative address, so a copy needs no edit.
"""
from __future__ import annotations

import shutil
import subprocess
import types
from pathlib import Path


def box_of(root: Path) -> types.SimpleNamespace:
    """The helpers of the repository in `root/repo`, whose remote is `root/remote.git`."""
    repo = root / "repo"

    def git(*args, cwd=None):
        return subprocess.run(["git", *args], cwd=str(cwd or repo), capture_output=True, text=True, encoding="utf-8", errors="replace")

    def write(rel, text):
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return types.SimpleNamespace(repo=repo, git=git, write=write, remote=root / "remote.git")


def build(root: Path, files: dict[str, str]) -> types.SimpleNamespace:
    """A repository whose branch `main` holds `files` in one commit that is pushed."""
    box = box_of(root)
    box.repo.mkdir(parents=True)
    box.git("init", "-q", "--template=")
    box.git("config", "user.email", "test@example.invalid")
    box.git("config", "user.name", "test")
    for rel, text in files.items():
        box.write(rel, text)
    box.git("add", ".")
    box.git("commit", "-qm", "base")
    box.git("branch", "-M", "main")
    box.git("init", "-q", "--bare", "--template=", str(box.remote))
    box.git("config", "receive.autogc", "false", cwd=box.remote)      # a push runs it there, where the setting of conftest.py does not reach
    box.git("remote", "add", "origin", "../remote.git")
    box.git("push", "-q", "origin", "main")
    assert box.git("ls-remote", "origin", "refs/heads/main").stdout.split()[0] == box.git("rev-parse", "HEAD").stdout.strip()
    return box


def copy_of(template: types.SimpleNamespace, root: Path) -> types.SimpleNamespace:
    for name in ("repo", "remote.git"):
        shutil.copytree(template.repo.parent / name, root / name)
    return box_of(root)
