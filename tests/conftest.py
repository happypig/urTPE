# -*- coding: utf-8 -*-
"""Test-session isolation for state that lives outside the working tree.

The gazette archive and the correction ledger default to a sibling of the repository,
so they are shared by every process that imports urtpe — including the test suite.
Fixture PDFs can carry a real publication's 統計至 date (the sample fixtures use
115年8月11日, which is a genuine gazette date), so an unisolated test run writes a
20 KB test PDF over a real archive member and appends its record count to the live
index.

Pointing both at a temporary directory for the whole session makes that impossible
rather than merely discouraged, without needing every test to remember a flag.

It also keeps the session off the network (``tests/offline/offline_guard.py``): recorded
answers are replayed, and a test that asks for anything else fails and names the request.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

_SESSION_ROOT = Path(tempfile.mkdtemp(prefix="urtpe-test-state-"))


_NET_LOG = _SESSION_ROOT / "refused_requests.log"
_OFFLINE = Path(__file__).resolve().parent / "offline"
sys.path.insert(0, str(_OFFLINE))

import offline_guard  # noqa: E402


def _cheap_git():
    """The gazette night runs the suite inside a limit of 30 minutes, and some hundred tests use a real repository. A Windows task
    finds `Git/cmd/git.exe`, which only starts the real program: 0.19 s for each command and not 0.09 s (measured 2026-12-29). And
    the automatic maintenance after each commit and push has nothing to do in a repository that lives for one test."""
    os.environ.update(GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="maintenance.auto", GIT_CONFIG_VALUE_0="false",
                      GIT_CONFIG_KEY_1="gc.auto", GIT_CONFIG_VALUE_1="0")
    found = Path(shutil.which("git") or "")
    if found.name.lower() == "git.exe" and found.parent.name.lower() == "cmd":
        for folder in ("mingw64", "clangarm64", "mingw32"):
            direct = found.parents[1] / folder / "bin"
            if (direct / "git.exe").is_file():
                os.environ["PATH"] = str(direct) + os.pathsep + os.environ["PATH"]
                break


def pytest_configure(config):
    _cheap_git()
    os.environ["URTPE_NET_LOG"] = str(_NET_LOG)
    os.environ["PYTHONPATH"] = os.pathsep.join(
        p for p in (str(_OFFLINE), os.environ.get("PYTHONPATH", "")) if p)
    offline_guard.install()
    os.environ.setdefault("URTPE_ARCHIVE_ROOT", str(_SESSION_ROOT / "gazettes"))
    os.environ.setdefault("URTPE_LEDGER", str(_SESSION_ROOT / "corrections.jsonl"))
    os.environ.setdefault("URTPE_IDENTITY_LEDGER", str(_SESSION_ROOT / "identities.jsonl"))


@pytest.fixture(scope="session", autouse=True)
def _isolate_external_state():
    """Fail loudly if any test wrote outside the temporary state directory."""
    from urtpe.archive import GazetteArchive
    from urtpe.identity_store import IdentityLedger
    from urtpe.ledger import CorrectionLedger

    archive_root = Path(GazetteArchive().root)
    ledger_path = Path(CorrectionLedger().path)
    identity_path = Path(IdentityLedger().path)
    repo_root = Path(__file__).resolve().parents[1]
    for path, label in ((archive_root, "archive"), (ledger_path, "ledger"),
                        (identity_path, "identity ledger")):
        assert repo_root not in path.parents, f"{label} escaped the session temp dir: {path}"
        assert not path.exists() or _SESSION_ROOT in path.parents or path.parent == _SESSION_ROOT, (
            f"{label} wrote outside the session temp dir: {path}")


@pytest.fixture(autouse=True)
def _no_unrecorded_request():
    """Fail the test that asked the network for something no answer is recorded for."""
    before = _NET_LOG.stat().st_size if _NET_LOG.exists() else 0
    yield
    if _NET_LOG.exists() and _NET_LOG.stat().st_size > before:
        with _NET_LOG.open(encoding="utf-8") as fh:
            fh.seek(before)
            asked = sorted(set(fh.read().split("\n")) - {""})
        pytest.fail("the test reached for the network: " + "; ".join(asked[:5]), pytrace=False)
