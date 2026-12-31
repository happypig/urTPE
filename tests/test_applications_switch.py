# -*- coding: utf-8 -*-
"""The switch: the public page loads the daily file of the applications (openspec `applications-publication`, part B2).

`viewer/index.html` loads the stamp first and then the data file that the stamp names. A page without the two files is
the page of the approvals, as before. No test here reads the published files of the live tree (D10): the gazette cycle
runs this suite, and directly after an ingest they still belong to the payload of the day before.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import publish_applications
from urtpe import cycle, viewer

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / "viewer"
FIXTURES = ROOT / "tests" / "fixtures" / "viewer"
PROJECTS = FIXTURES / "applications_projects_fixture.data.js"
DATA = FIXTURES / "applications_fixture.data.js"
CONFIRMED = "2026-12-26T03:04:05+08:00"

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node not available")


def _index() -> str:
    return (VIEWER / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")


def _loader() -> list[str]:
    """The inline scripts of the page, in its order."""
    return re.findall(r"<script>(.*?)</script>", _index(), re.S)


def _written(now: int, stamp) -> list[str]:
    """What the loader writes into the page at this time, when the stamp file gives this value (None: no such file)."""
    prog = ("const vm = require('vm'), out = [], window = {}; window.window = window; window.document = { write: s => out.push(s) };\n"
            f"window.Date = {{ now: () => {now} }}; vm.createContext(window);\nconst [first, ...rest] = {json.dumps(_loader())};\n"
            f"vm.runInContext(first, window); const stamp = {json.dumps(stamp)}; if (stamp) window.APPLICATIONS_STAMP = stamp;\n"
            "for (const s of rest) vm.runInContext(s, window); console.log(JSON.stringify(out));")
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# --- the loader ---------------------------------------------------------------------------------------------------

def test_the_loader_stands_before_the_scripts_that_ask_for_the_data():
    page = _index()
    assert len(_loader()) == 2
    places = [page.index(x) for x in ("applications.stamp.js", "applications.data.js", '<script src="ui.js', '<script src="applications.js')]
    assert places == sorted(places)
    assert not re.search(r'(?:src|href)="applications\.(?:data|stamp)\.js', page), "a fixed tag has no hour and no digest"


@needs_node
def test_the_time_is_never_older_than_one_hour_and_the_data_is_the_one_that_it_names():
    hour, digest = 3_600_000, hashlib.sha256(b"one").hexdigest()
    at = lambda now, stamp=None: _written(now, stamp)
    assert at(500_000 * hour) == at(500_001 * hour - 1) == ["<script src='applications.stamp.js?t=500000'></script>"]
    assert at(500_002 * hour) == ["<script src='applications.stamp.js?t=500002'></script>"]
    first, second = at(500_000 * hour, {"data_sha256": digest})
    assert "stamp" in first and second == f"<script src='applications.data.js?v={digest[:16]}'></script>"


@needs_node
@pytest.mark.parametrize("stamp", [None, {}, {"data_sha256": None}, {"data_sha256": "abc"}, {"data_sha256": "'></script><b>" + "0" * 64}, {"data_sha256": 5}])
def test_without_a_digest_no_data_file_is_asked_for(stamp):
    assert len(_written(1, stamp)) == 1


def test_the_stamper_of_the_pages_leaves_the_loader_alone(tmp_path):
    """`?v=` of the data comes from the stamp. A rebuild that wrote a version there would change index.html every night."""
    for name in ("index.html", "dashboard.html", *viewer._SITE_ASSETS):
        shutil.copy(VIEWER / name, tmp_path)
    before = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert viewer.stamp_assets(str(tmp_path)) is False and viewer._stamp_pages(str(tmp_path), "20990101abcd") is True
    after = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert after != before and re.findall(r"<script>.*?</script>", after, re.S) == re.findall(r"<script>.*?</script>", before, re.S)
    assert len(re.findall(r"<script>", after)) == 2


# --- the four states of the files ---------------------------------------------------------------------------------

def _smoke(projects: Path, folder: Path | None) -> str:
    r = subprocess.run(["node", str(ROOT / "scripts" / "viewer_smoke.js"), str(projects), *([str(folder)] if folder else [])],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    return r.stdout


@pytest.fixture
def published(tmp_path):
    """A folder with the two files, as the publisher writes them."""
    data = DATA.read_text(encoding="utf-8")
    (tmp_path / "applications.data.js").write_text(data, encoding="utf-8", newline="")
    (tmp_path / "applications.stamp.js").write_text("window.APPLICATIONS_STAMP = " + json.dumps(
        {"schema_version": 1, "confirmed_at": CONFIRMED, "observed_at": "2026-12-24T07:33:09+08:00",
         "data_sha256": hashlib.sha256(data.encode("utf-8")).hexdigest()}) + ";\n", encoding="utf-8")
    return tmp_path


@pytest.fixture
def approvals(tmp_path):
    """The payload of today: it holds no application."""
    doc = json.loads(PROJECTS.read_text(encoding="utf-8")[len("window.PROJECTS = "):].rstrip().rstrip(";"))
    doc.pop("applications_observed_at")
    for p in doc["projects"]:
        p["links"].pop("applications", None)
    path = tmp_path / "approvals.data.js"
    path.write_text("window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    return path


OLD_HEADER = r"\d+ 個專案 / \d+ 筆記錄 · 統計至 2026-12-17"


def _header(out: str) -> str:
    return re.search(r"header shows the dataset counts  — (.*)", out).group(1)


@needs_node
def test_with_both_files_the_page_shows_the_applications(published, approvals):
    out = _smoke(approvals, published)
    assert "applications: both files loaded" in out
    assert "更新審議辦理情形：" in _header(out) and "2026-12-26 03:04 確認" in _header(out)


@needs_node
def test_without_the_files_the_page_is_the_one_of_the_approvals(published, approvals):
    out = _smoke(approvals, None)
    assert "applications: no stamp file" in out and re.search(OLD_HEADER, _header(out)) and "更新審議辦理情形" not in _header(out)
    (published / "applications.stamp.js").unlink()                      # the data alone has no time, so it is not asked for
    assert _smoke(approvals, published) == out


@needs_node
@pytest.mark.parametrize("fault", ["missing", "damaged", "a damaged stamp"])
def test_a_file_that_is_missing_or_damaged_leaves_the_projects(published, approvals, fault):
    data, stamp = published / "applications.data.js", published / "applications.stamp.js"
    if fault == "missing":
        data.unlink()
    else:
        broken = data if fault == "damaged" else stamp
        broken.write_text(broken.read_text(encoding="utf-8")[:60], encoding="utf-8")
    out = _smoke(approvals, published)
    assert "both files loaded" not in out and re.search(OLD_HEADER, _header(out)) and "更新審議辦理情形" not in _header(out)


@needs_node
def test_the_applications_of_the_payload_need_no_file(published):
    out = _smoke(PROJECTS, None)
    assert "（只含核定單元內的案件）" in _header(out) and "2026-12-24 07:33 讀取" in _header(out)
    assert "both files loaded" in _smoke(PROJECTS, published)


def test_the_check_of_the_gazette_night_reads_no_published_file():
    """The cycle calls the check without a folder, so a damaged daily file never stops a gazette (O-D4)."""
    (step,) = [s for s in cycle.build_steps() if s.name == "viewer_smoke"]
    assert step.argv == ("node", "scripts/viewer_smoke.js")


# --- what is served -----------------------------------------------------------------------------------------------

def test_the_two_files_are_compared_after_a_deployment():
    listed = json.loads((VIEWER / "deploy.json").read_text(encoding="utf-8"))["artifacts"]
    assert set(publish_applications.FILES) <= set(listed) and len(set(listed)) == len(listed)
    assert not set(publish_applications.FILES) & set(cycle.OWNED_PATHS)


def test_the_dashboard_counts_no_application():
    """The projects and the statistics hold approved cases only; the about page says so."""
    for name in ("dashboard.html", "dashboard.js"):
        assert not re.search(r"APPLICATIONS|applications\.(?:data|stamp)?\.?js", (VIEWER / name).read_text(encoding="utf-8")), name
