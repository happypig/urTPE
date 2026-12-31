# -*- coding: utf-8 -*-
"""A4 — the cycle status page (`scripts/cycle_status.py`).

openspec change a4-pdf-cycle-coordinator, capability `cycle-status-page` (optional: delete
that spec and task group 4 and the coordinator does not notice). The page lets the operator
see the last runs without reading JSON. It is read-only and local: it reads the cycle record,
writes only its own file, and that file sits outside the repository, so an operational log is
never committed or served by GitHub Pages.

A stopped schedule writes no new page, so a warning computed only when the page is generated
would never appear. The newest record's time is therefore embedded, and a small inline script
compares it with the clock when the page is OPENED.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import cycle  # noqa: E402

SCRIPT = ROOT / "scripts" / "cycle_status.py"


@pytest.fixture(scope="module")
def cs():
    spec = importlib.util.spec_from_file_location("cycle_status_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod            # dataclasses looks its own module up here
    spec.loader.exec_module(mod)
    return mod


def _rec(time, outcome, **kw):
    return cycle.make_record(time, kw.pop("polls", {"gazette": "unchanged", "p168": "unchanged"}),
                             outcome, **kw)


T1 = "2026-11-21T06:00:00+08:00"
T2 = "2026-11-22T06:00:00+08:00"
T3 = "2026-11-23T06:00:00+08:00"
NOW_FRESH = "2026-11-23T07:00:00+08:00"
NOW_OLD = "2026-11-25T08:00:00+08:00"          # 50 h after T3


# --- 1.18 the runs ----------------------------------------------------------------------------

def test_runs_are_listed_newest_first_with_every_field(cs):
    records = [
        _rec(T1, "nothing_new"),
        _rec(T2, "refused", sha256="b" * 64, gazette_id="2026-11-19", last_stage="detect",
             failed_stage="ingest", exit_code=4, reason="tripwire"),
        _rec(T3, "ingested", sha256="c" * 64, gazette_id="2026-11-26", last_stage="viewer_smoke"),
    ]
    html = cs.render(records, NOW_FRESH)
    assert html.index(T3) < html.index(T2) < html.index(T1)
    row = re.search(r'<tr class="run [a-z]+" data-outcome="refused".*?</tr>', html, re.S).group(0)
    for needle in (T2, "refused", "detect", "ingest", "4"):
        assert needle in row, needle


def test_a_stopped_run_looks_different_from_a_finished_one_and_a_quiet_one(cs):
    html = cs.render([_rec(T1, "nothing_new"), _rec(T2, "stopped", failed_stage="refresh", exit_code=1),
                      _rec(T3, "ingested")], NOW_FRESH)
    assert 'class="run quiet" data-outcome="nothing_new"' in html
    assert 'class="run stopped" data-outcome="stopped"' in html
    assert 'class="run finished" data-outcome="ingested"' in html


@pytest.mark.parametrize("outcome,klass", [
    ("ingested", "finished"), ("nothing_new", "quiet"), ("already_done", "quiet"),
    ("refused", "stopped"), ("stopped", "stopped"), ("awaiting_diagnosis", "stopped"),
    ("locked", "waiting"), ("dirty_tree", "waiting"), ("another_cycle", "waiting"),
    ("publish_failed", "stopped"), ("city_unavailable", "waiting"),
])
def test_every_outcome_has_a_style(cs, outcome, klass):
    html = cs.render([_rec(T3, outcome)], NOW_FRESH)
    assert 'class="run %s" data-outcome="%s"' % (klass, outcome) in html


def test_a_night_that_waited_for_the_city_says_what_did_not_answer(cs):
    html = cs.render([_rec(T3, "city_unavailable", exit_code=7, reason="parcel search: URLError")], NOW_FRESH)
    row = re.search(r'<tr class="run waiting" data-outcome="city_unavailable".*?</tr>', html, re.S).group(0)
    assert "市府主機沒有回應" in row and "parcel search: URLError" in row


def test_a_quiet_day_is_not_shown_as_a_failure(cs):
    html = cs.render([_rec(T3, "nothing_new")], NOW_FRESH)
    row = re.search(r'<tr class="run [a-z]+" data-outcome="nothing_new"', html).group(0)
    assert "stopped" not in row


def test_the_stopped_cycle_names_its_failed_stage_and_exit_code(cs):
    html = cs.render([_rec(T3, "locked", failed_stage="refresh", exit_code=5)], NOW_FRESH)
    row = re.search(r'<tr class="run waiting" data-outcome="locked".*?</tr>', html, re.S).group(0)
    assert "refresh" in row and ">5<" in row.replace(" ", "")


# --- the newest record and the stale warning -----------------------------------------------------

def test_the_time_of_the_newest_record_is_shown_and_embedded(cs):
    html = cs.render([_rec(T1, "nothing_new"), _rec(T3, "nothing_new")], NOW_FRESH)
    assert 'id="newest"' in html
    assert 'data-newest="%s"' % T3 in html


def test_an_old_newest_record_shows_the_warning(cs):
    html = cs.render([_rec(T3, "nothing_new")], NOW_OLD)
    assert re.search(r'id="stale"[^>]*class="[^"]*\bshow\b', html) or \
        re.search(r'class="[^"]*\bshow\b[^"]*"[^>]*id="stale"', html)


def test_a_fresh_newest_record_shows_no_warning_when_generated(cs):
    html = cs.render([_rec(T3, "nothing_new")], NOW_FRESH)
    assert not re.search(r'id="stale"[^>]*class="[^"]*\bshow\b', html)
    assert not re.search(r'class="[^"]*\bshow\b[^"]*"[^>]*id="stale"', html)


def test_the_page_compares_the_newest_record_with_the_clock_when_it_is_opened(cs):
    """A stopped schedule writes no new page, so the check must run in the browser."""
    html = cs.render([_rec(T3, "nothing_new")], NOW_FRESH)
    script = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    assert "data-newest" in script or "dataset.newest" in script
    assert "36" in script
    assert "Date" in script


def test_an_empty_record_says_so_and_warns(cs):
    html = cs.render([], NOW_FRESH)
    assert "沒有" in html or "no run" in html.lower()
    assert re.search(r'id="stale"[^>]*class="[^"]*\bshow\b', html) or \
        re.search(r'class="[^"]*\bshow\b[^"]*"[^>]*id="stale"', html)


# --- 1.19 read-only, local, self-contained --------------------------------------------------------

def test_the_page_makes_no_external_request(cs):
    html = cs.render([_rec(T3, "nothing_new")], NOW_FRESH)
    assert not re.search(r'<script[^>]+src=', html)
    assert not re.search(r'<link[^>]+href=', html)
    assert "@import" not in html
    assert not re.search(r'url\(\s*[\'"]?https?:', html)
    assert not re.search(r'(?:src|href)\s*=\s*["\']https?:', html)


def test_generating_the_page_writes_only_its_own_file_and_leaves_the_record_alone(cs, tmp_path):
    root = tmp_path / "gazettes"
    root.mkdir()
    log = root / "cycle_log.jsonl"
    log.write_text("\n".join(json.dumps(_rec(t, "nothing_new")) for t in (T1, T2, T3)) + "\n",
                   encoding="utf-8")
    (root / "poll_log.jsonl").write_text("{}\n", encoding="utf-8")
    before_log = log.read_bytes()
    before = sorted(p.name for p in root.iterdir())
    out = cs.write_page(root, now_iso=NOW_FRESH)
    after = sorted(p.name for p in root.iterdir())
    assert out == root / "cycle_status.html"
    assert after == sorted(before + ["cycle_status.html"])
    assert log.read_bytes() == before_log


def test_the_default_output_sits_in_the_archive_root_outside_the_repository(cs, tmp_path):
    assert cs.default_output_path(tmp_path) == tmp_path / "cycle_status.html"
    from urtpe.archive import DEFAULT_ARCHIVE_ROOT
    cs.assert_outside_repo(Path(DEFAULT_ARCHIVE_ROOT) / "cycle_status.html")      # must not raise


@pytest.mark.parametrize("rel", ["docs/cycle_status.html", "viewer/cycle_status.html",
                                 "cycle_status.html", "data/cycle_status.html"])
def test_a_path_inside_the_repository_is_refused(cs, rel):
    with pytest.raises(ValueError):
        cs.assert_outside_repo(ROOT / rel)


def test_write_page_refuses_a_path_in_the_repository_and_writes_nothing(cs, tmp_path):
    root = tmp_path / "gazettes"
    root.mkdir()
    target = ROOT / "docs" / "cycle_status_must_not_exist.html"
    with pytest.raises(ValueError):
        cs.write_page(root, now_iso=NOW_FRESH, out=target)
    assert not target.exists()


def test_a_missing_record_gives_an_empty_page_not_an_error(cs, tmp_path):
    out = cs.write_page(tmp_path, now_iso=NOW_FRESH)
    assert out.is_file()
    assert "stale" in out.read_text(encoding="utf-8")


def test_the_page_is_light_only_with_the_project_cream_ground(cs):
    html = cs.render([], NOW_FRESH)
    assert "#fff8f4" in html
    assert "prefers-color-scheme: dark" not in html
    assert 'lang="zh-Hant"' in html


# =============================================================================================
# A10 - the sweep table (openspec change a10-cycle-status-sweep-record, capability
# `cycle-status-page`). Since A9 a refused sweep publication leaves the payload dirty, and a quiet
# morning records `nothing_new` exit 0, so the cycle table stays green until the next gazette day.
# The page therefore also reads the newest nightly sweep records (`sweep_runs.jsonl`), read-only.
# Every record below is built in memory or in tmp_path: nothing touches the real sweep record.
# =============================================================================================

from datetime import datetime, timedelta  # noqa: E402

SWEEP_BASE = "2026-11-29T00:30:05"                    # the sweep writes naive LOCAL times
_LOCAL = datetime.fromisoformat(SWEEP_BASE).astimezone()


def _at(hours):
    """A clock `hours` after the sweep's base time, with the machine's own offset."""
    return (_LOCAL + timedelta(hours=hours)).isoformat(timespec="seconds")


def _sw(started=SWEEP_BASE, **kw):
    """A sweep record as `fetch_remaining_national_portal.py` writes it."""
    rec = {"started_at": started, "finished_at": started, "status": "ok", "candidates": 37,
           "skipped": 3, "processed": 34, "updated": 10, "failed": 0, "rebuild": "ok",
           "publish": "published"}
    rec.update(kw)
    return rec


def _sweep_row(html, klass):
    m = re.search(r'<tr class="sweep %s"[^>]*>.*?</tr>' % klass, html, re.S)
    assert m, "no %s sweep row in the page" % klass
    return m.group(0)


def _shown(html, ident):
    return bool(re.search(r'id="%s"[^>]*class="[^"]*\bshow\b' % ident, html)
                or re.search(r'class="[^"]*\bshow\b[^"]*"[^>]*id="%s"' % ident, html))


def _write_sweep_log(path, records, raw_lines=()):
    lines = [json.dumps(r) for r in records] + list(raw_lines)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# --- 1.1-1.7 how a night looks -----------------------------------------------------------------

def test_a_failed_publication_is_a_stopped_row_with_its_exit_code(cs):
    html = cs.render([], _at(2), sweep_records=[_sw(publish="failed", publish_exit=2)])
    row = _sweep_row(html, "stopped")
    assert "failed" in row
    assert re.search(r">\s*2\s*<", row), "the publisher's exit code 2 is not shown"


def test_a_failed_rebuild_is_a_stopped_row(cs):
    html = cs.render([], _at(2), sweep_records=[_sw(status="rebuild_failed", rebuild="failed",
                                                     publish="skipped")])
    _sweep_row(html, "stopped")


def test_a_productive_published_night_is_a_finished_row_showing_the_count(cs):
    html = cs.render([], _at(2), sweep_records=[_sw(updated=13)])
    row = _sweep_row(html, "finished")
    assert re.search(r">\s*13\s*<", row)
    assert "published" in row


def test_a_night_that_found_nothing_is_a_quiet_row_not_a_failure(cs):
    rec = _sw(status="no_candidates", updated=0, processed=0, rebuild="skipped", publish="skipped")
    html = cs.render([], _at(2), sweep_records=[rec])
    _sweep_row(html, "quiet")
    assert 'class="sweep stopped"' not in html


def test_a_night_with_misses_only_is_quiet(cs):
    html = cs.render([], _at(2), sweep_records=[_sw(updated=0, rebuild="skipped", publish="skipped")])
    _sweep_row(html, "quiet")


def test_a_held_lock_is_a_waiting_row_not_a_stopped_one(cs):
    rec = {"started_at": SWEEP_BASE, "status": "lock_held", "candidates": 0, "processed": 0,
           "updated": 0, "failed": 0, "rebuild": "skipped", "publish": "skipped"}
    html = cs.render([], _at(2), sweep_records=[rec])
    _sweep_row(html, "waiting")
    assert 'class="sweep stopped"' not in html


def test_a_record_from_before_the_publication_field_is_not_a_failure(cs):
    rec = _sw(updated=13)
    del rec["publish"]
    html = cs.render([], _at(2), sweep_records=[rec])
    row = _sweep_row(html, "finished")
    assert "failed" not in row


def test_an_unknown_status_word_is_never_hidden(cs):
    html = cs.render([], _at(2), sweep_records=[_sw(status="something_new")])
    _sweep_row(html, "stopped")


# --- 1.8 order and limit -------------------------------------------------------------------------

def test_the_newest_60_sweeps_are_listed_newest_first(cs):
    days = [(datetime(2026, 9, 1, 0, 30, 5) + timedelta(days=d)).isoformat() for d in range(70)]
    html = cs.render([], _at(200), sweep_records=[_sw(t) for t in days])
    rows = re.findall(r'<tr class="sweep [a-z]+"[^>]*>(.*?)</tr>', html, re.S)
    assert len(rows) == 60
    assert days[-1] in rows[0] and days[10] in rows[-1]
    assert days[9] not in html


# --- 1.9-1.11 the sweep warning -------------------------------------------------------------------

@pytest.mark.parametrize("days,stale", [(2, False), (7, False), (7.9, False), (8.1, True)])
def test_the_weekly_sweep_warns_after_8_days_and_leaves_the_cycle_warning_alone(cs, days, stale):
    now = _at(days * 24)
    html = cs.render([_rec(now, "nothing_new")], now, sweep_records=[_sw()])
    assert _shown(html, "stale-sweep") is stale
    assert not _shown(html, "stale")


def test_a_fresh_sweep_shows_no_warning(cs):
    html = cs.render([_rec(_at(8), "nothing_new")], _at(8), sweep_records=[_sw()])
    assert not _shown(html, "stale-sweep")


def test_the_cycle_warning_is_unaffected_by_a_fresh_sweep(cs):
    fresh_naive = (_LOCAL + timedelta(hours=49)).replace(tzinfo=None).isoformat(timespec="seconds")
    html = cs.render([_rec(_at(0), "nothing_new")], _at(50), sweep_records=[_sw(fresh_naive)])
    assert _shown(html, "stale")
    assert not _shown(html, "stale-sweep")


def test_the_sweeps_newest_time_is_embedded_as_written_and_checked_when_the_page_opens(cs):
    html = cs.render([], _at(2), sweep_records=[_sw()])
    assert 'id="newest-sweep"' in html
    assert 'data-newest="%s"' % SWEEP_BASE in html
    script = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    assert "['newest', 'stale', 36]" in script and "['newest-pending', 'stale-pending', 36]" in script
    assert "['newest-sweep', 'stale-sweep', 192]" in script


# --- a run that reached nothing (openspec sweep-waits-for-its-turn) ---------------------------------

_HELD = {"status": "lock_held", "candidates": 0, "skipped": 0, "processed": 0, "updated": 0,
         "rebuild": "skipped", "publish": "skipped", "blocked_by": "writer", "waited_s": 5400}
_QUIET = {"updated": 0, "rebuild": "skipped", "publish": "skipped"}
_NOT_GOOD = {
    "lock held": _HELD,
    "failed rebuild": {"status": "rebuild_failed", "rebuild": "failed", "publish": "skipped"},
    "failed publication": {"publish": "failed", "publish_exit": 2},
    "unknown word": {"status": "something_new"},
    "asked nobody": {**_QUIET, "candidates": 25, "skipped": 0, "processed": 0, "errors": 0},
    "portal down": {**_QUIET, "candidates": 25, "skipped": 20, "processed": 5, "errors": 5},
}


def _later(days):
    return (datetime.fromisoformat(SWEEP_BASE) + timedelta(days=days)).isoformat()


@pytest.mark.parametrize("over", _NOT_GOOD.values(), ids=_NOT_GOOD)
def test_a_run_that_is_not_good_does_not_clear_the_warning(cs, over):
    """The newest good sweep is 8 days and 1 hour old; the other one ran 1 day ago."""
    now = _at(8 * 24 + 1)
    html = cs.render([_rec(now, "nothing_new")], now, sweep_records=[_sw(), _sw(_later(7), **over)])
    assert _shown(html, "stale-sweep")
    assert 'data-newest="%s"' % SWEEP_BASE in html, "the page must name the newest good run"
    assert _later(7) in html, "the table still lists the newer run"
    assert not _shown(html, "stale")


@pytest.mark.parametrize("what", ["asked nobody", "portal down"])
def test_a_run_that_reached_nothing_is_a_stopped_row(cs, what):
    html = cs.render([], _at(2), sweep_records=[_sw(**_NOT_GOOD[what])])
    _sweep_row(html, "stopped")
    assert 'class="sweep quiet"' not in html


@pytest.mark.parametrize("over", [
    {**_QUIET, "candidates": 25, "skipped": 20, "processed": 5, "errors": 1},     # a few errors are normal
    {**_QUIET, "candidates": 25, "skipped": 24, "processed": 1, "failed": 0},     # a record before `errors`
    {**_QUIET, "status": "no_candidates", "candidates": 25, "skipped": 25, "processed": 0, "errors": 0},
    {**_QUIET, "candidates": 25, "skipped": 25, "processed": 0},                  # nobody to ask
], ids=["some errors", "old record", "no candidates", "all skipped"])
def test_a_quiet_run_stays_quiet_and_is_good(cs, over):
    html = cs.render([], _at(2), sweep_records=[_sw(**over)])
    _sweep_row(html, "quiet")
    assert not _shown(html, "stale-sweep")


def test_records_without_a_good_one_warn_and_say_so(cs):
    html = cs.render([], _at(2), sweep_records=[_sw(**_HELD), _sw(_later(0.01), publish="failed")])
    assert _shown(html, "stale-sweep")
    assert re.search(r'id="newest-sweep" data-newest="">沒有成功的掃描<', html)


def test_a_time_with_no_offset_is_read_as_local_time(cs):
    parsed = cs._parse_time(SWEEP_BASE)
    assert parsed.tzinfo is not None
    assert parsed == _LOCAL, "a naive sweep time must be the machine's local time, not UTC"
    assert cs._parse_time("2026-11-29T04:00:09+08:00").utcoffset() == timedelta(hours=8)


@pytest.mark.parametrize("records", [None, []])
def test_no_sweep_record_says_so_and_warns(cs, records):
    html = cs.render([_rec(_at(1), "nothing_new")], _at(2), sweep_records=records)
    assert 'class="sweep-empty"' in html
    assert _shown(html, "stale-sweep")
    assert not _shown(html, "stale")


def test_a_damaged_line_is_skipped_and_the_other_runs_are_listed(cs, tmp_path):
    log = tmp_path / "sweep_runs.jsonl"
    _write_sweep_log(log, [_sw("2026-11-27T00:30:05", updated=0, rebuild="skipped"),
                           _sw("2026-11-28T00:30:05", updated=13)], raw_lines=["{not json", ""])
    records = cs._read_sweep_records(log)
    assert [r["started_at"] for r in records] == ["2026-11-27T00:30:05", "2026-11-28T00:30:05"]


def test_a_missing_sweep_file_reads_as_no_records(cs, tmp_path):
    assert cs._read_sweep_records(tmp_path / "does_not_exist.jsonl") == []


# --- 2.1-2.5 reading the sweep record changes nothing ----------------------------------------------

def test_the_page_leaves_the_sweep_record_unchanged_and_writes_only_itself(cs, tmp_path):
    root = tmp_path / "gazettes"
    root.mkdir()
    sweep_log = tmp_path / "sweep_runs.jsonl"
    _write_sweep_log(sweep_log, [_sw("2026-11-28T00:30:05", updated=13), _sw()])
    before_log, before = sweep_log.read_bytes(), sorted(p.name for p in tmp_path.rglob("*"))
    out = cs.write_page(root, now_iso=_at(2), sweep_log=sweep_log)
    assert sweep_log.read_bytes() == before_log
    assert sorted(p.name for p in tmp_path.rglob("*")) == sorted(before + ["cycle_status.html"])
    assert out == root / "cycle_status.html"


def test_a_sweep_record_leaves_the_cycle_table_as_it_was(cs):
    records = [_rec(T1, "nothing_new"), _rec(T3, "ingested", gazette_id="2026-11-26")]
    plain = cs.render(records, NOW_FRESH)
    with_sweep = cs.render(records, NOW_FRESH, sweep_records=[_sw()])

    def cycle_rows(html):
        return re.search(r"<tbody>(.*?)</tbody>", html, re.S).group(1)
    assert cycle_rows(plain) == cycle_rows(with_sweep)
    assert 'data-newest="%s"' % T3 in plain


def test_the_page_with_sweep_runs_makes_no_external_request(cs):
    html = cs.render([_rec(T3, "nothing_new")], NOW_FRESH, sweep_records=[_sw(), _sw(publish="failed")])
    assert not re.search(r'<script[^>]+src=', html)
    assert not re.search(r'<link[^>]+href=', html)
    assert "@import" not in html
    assert not re.search(r'(?:src|href)\s*=\s*["\']https?:', html)


def test_a_path_in_the_repository_is_still_refused_with_sweep_runs(cs, tmp_path):
    sweep_log = tmp_path / "sweep_runs.jsonl"
    _write_sweep_log(sweep_log, [_sw()])
    target = ROOT / "docs" / "cycle_status_must_not_exist.html"
    with pytest.raises(ValueError):
        cs.write_page(tmp_path, now_iso=_at(2), out=target, sweep_log=sweep_log)
    assert not target.exists()


def test_the_pages_sweep_record_path_is_the_sweeps_own(cs):
    """The page's path is a copy of the sweep's (`ROOT / RUN_LOG_NAME`). Importing the sweep from
    the page would reconfigure stdout and load the network adapters, so a test pins the two
    together, as the A5 test does for OWNED_PATHS."""
    spec = importlib.util.spec_from_file_location(
        "sweep_for_path_pin", ROOT / "scripts" / "fetch_remaining_national_portal.py")
    sweep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sweep)
    assert Path(cs.SWEEP_LOG_REL) == sweep.ROOT / sweep.RUN_LOG_NAME
    assert cs.SWEEP_LOG == ROOT / cs.SWEEP_LOG_REL


def test_the_coordinators_call_with_the_archive_root_only_still_shows_the_sweep(cs, tmp_path, monkeypatch):
    """`run_cycle.py` calls `cycle_status.write_page(root)` and nothing else (line 461)."""
    sweep_log = tmp_path / "sweep_runs.jsonl"
    _write_sweep_log(sweep_log, [_sw(updated=13)])
    monkeypatch.setattr(cs, "SWEEP_LOG", sweep_log)
    root = tmp_path / "gazettes"
    root.mkdir()
    out = cs.write_page(root, now_iso=_at(2))
    assert 'class="sweep finished"' in out.read_text(encoding="utf-8")


# =============================================================================================
# a12-cache-age-on-status-page (capability `cycle-status-page`)
#
# Measured 2026-12-13: 620 of 651 live national pages were last fetched 30 or more days ago, and
# nothing on the page showed it. last-asked-record (2026-12-24): the ages come from the record of the
# last answer and never from a file time, so every cache below is written "now". Nothing touches the
# real cache.
# =============================================================================================

FRESH_NOW = datetime.fromisoformat("2026-12-13T04:00:00").astimezone()
FRESH_NOW_ISO = FRESH_NOW.isoformat(timespec="seconds")


def _slug(project_id):
    """The cache directory name rule of `urtpe.links._project_cache_dir`."""
    return re.sub(r"[^\w\-]", "_", project_id)


def _payload(path, ids):
    doc = {"projects": [{"project_id": i} for i in ids]}
    path.write_text("window.PROJECTS_DATA = " + json.dumps(doc, ensure_ascii=False) + ";\n",
                    encoding="utf-8")


def _ago(days):
    return (datetime.fromisoformat(FRESH_NOW_ISO) - timedelta(days=days)).isoformat(timespec="seconds")


def _cache_for(cache, project_id, *, linked, answered=None, **result):
    """A cache folder that was written today. `answered`: {source: days ago}."""
    d = cache / _slug(project_id)
    d.mkdir(parents=True)
    (d / "result.json").write_text(json.dumps({"project_id": project_id, "twur_view_id": "664" if linked else "", **result},
                                              ensure_ascii=False), encoding="utf-8")
    (d / "view.html").write_text("<html></html>", encoding="utf-8")
    if answered:
        (d / "last_answered.json").write_text(json.dumps({k: _ago(v) for k, v in answered.items()}), encoding="utf-8")
    return d


def _fresh(tmp_path, projects, stranded=()):
    """projects: (project_id, linked, days since the national page, days since the headers) in the payload, None = no
    record; stranded: (project_id, days) cache directories the payload does not name."""
    cache = tmp_path / "cache"
    cache.mkdir()
    for pid, linked, page_days, header_days in projects:
        _cache_for(cache, pid, linked=linked, answered={
            k: v for k, v in (("national_page", page_days), ("headers", header_days)) if v is not None})
    for pid, page_days in stranded:
        _cache_for(cache, pid, linked=True, answered={"national_page": page_days, "headers": 60})
    payload = tmp_path / "projects.data.js"
    _payload(payload, [p[0] for p in projects])
    return cache, payload


def _fig(html, ident):
    m = re.search(r'<(?:tr|p) id="%s"([^>]*)>' % ident, html)
    assert m, "no %s element in the page" % ident
    return dict(re.findall(r'data-([a-z]+)="([^"]*)"', m.group(1)))


def _tbodies(html):
    return re.findall(r"<tbody>.*?</tbody>", html, re.S)[:2]       # the cycle and the sweep table


# --- 1 the figures -----------------------------------------------------------------------------

def _figures(projects, recorded, oldest, median, stale):
    return {"projects": projects, "recorded": recorded, "missing": projects - recorded, "oldest": oldest, "median": median, "stale": stale}


def _source(cs, cache, payload, source):
    return cs.cache_freshness(cache, payload, FRESH_NOW_ISO)["sources"][source]


def test_old_national_pages_are_counted(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 0), ("P2", True, 40, 0), ("P3", True, 100, 0),
                                       ("中山區-中山段-1地號等2筆", True, 100, 0)])
    f = cs.cache_freshness(cache, payload, FRESH_NOW_ISO)
    assert f["available"] is True and f["projects"] == 4
    assert f["sources"]["national_page"] == _figures(4, 4, 100, 70, 3)


def test_the_threshold_is_30_days_or_more(cs, tmp_path):
    assert cs.CACHE_STALE_DAYS == 30
    cache, payload = _fresh(tmp_path, [("P1", True, 30, 0), ("P2", True, 29.9, 0)])
    assert _source(cs, cache, payload, "national_page")["stale"] == 1


def test_a_project_without_a_link_is_not_an_old_page(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 0),
                                       ("P2", False, 90, 0),        # an answer from before the link went
                                       ("P3", True, None, 0)])      # linked, no record
    assert _source(cs, cache, payload, "national_page") == _figures(2, 1, 3, 3, 0)
    assert _source(cs, cache, payload, "national_search") == _figures(1, 0, None, None, 0)


def test_a_stranded_directory_stays_out_of_the_figures(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 2)], stranded=[("OLD1", 90), ("OLD2", 120)])
    f = cs.cache_freshness(cache, payload, FRESH_NOW_ISO)
    assert f["stranded"] == 2
    assert f["sources"]["national_page"] == _figures(1, 1, 3, 3, 0)
    assert f["sources"]["headers"] == _figures(1, 1, 2, 2, 0)       # not the 60-day strays


def test_the_age_is_the_age_of_the_answer_and_not_of_the_file(cs, tmp_path):
    """Both files were written now: an offline script did that to 543 caches in 49 seconds (2026-11-15)."""
    cache, payload = _fresh(tmp_path, [("P1", True, 5, 28), ("P2", False, None, None)])
    f = cs.cache_freshness(cache, payload, FRESH_NOW_ISO)
    assert f["sources"]["headers"] == _figures(2, 1, 28, 28, 0)
    html = cs.render([_rec(T3, "nothing_new")], NOW_FRESH, freshness=f)
    assert _fig(html, "fresh-headers") == {"projects": "2", "recorded": "1", "missing": "1", "oldest": "28", "median": "28", "stale": "0"}
    assert "最後寫入" not in html and "不是檔案時間" in html


def test_a_finished_project_does_not_wait_for_a_permit(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 0)])
    approved = {"case_milestones": {"1": {"核定日期": "2021/01/05"}}}
    _cache_for(cache, "P2", linked=True, implementation={"1": {"Ulic_Date": "2022/01/01"}}, **approved)
    _cache_for(cache, "P3", linked=True, implementation={"1": {"Eng_Start_Date": "2022/01/01"}}, answered={"permits": 7}, **approved)
    _payload(payload, ["P1", "P2", "P3"])
    assert _source(cs, cache, payload, "permits") == _figures(1, 1, 7, 7, 0)


def test_every_source_has_a_row(cs, tmp_path):
    from urtpe import answers
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 0), ("P2", True, 40, 0)], stranded=[("OLD1", 90)])
    html = cs.render([_rec(T3, "nothing_new")], NOW_FRESH, freshness=cs.cache_freshness(cache, payload, FRESH_NOW_ISO))
    assert [m for m in re.findall(r'<tr id="fresh-([a-z_]+)"', html)] == list(answers.SOURCES)
    assert _fig(html, "fresh-national_page")["oldest"] == "40"
    assert _fig(html, "fresh-stranded") == {"count": "1"}


def test_a_damaged_result_file_is_skipped_and_the_others_are_counted(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [("P1", True, 10, 10), ("P2", True, 50, 50), ("P3", True, 20, 20)])
    (cache / "P2" / "result.json").write_text("{not json", encoding="utf-8")
    (cache / "P3" / "last_answered.json").write_text("{not json", encoding="utf-8")
    assert _source(cs, cache, payload, "national_page") == _figures(2, 1, 10, 10, 0)


def test_a_missing_cache_or_an_unreadable_payload_means_no_reading_and_no_error(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 0)])
    assert cs.cache_freshness(tmp_path / "nope", payload, FRESH_NOW_ISO) == {"available": False}
    assert cs.cache_freshness(cache, tmp_path / "nope.js", FRESH_NOW_ISO) == {"available": False}
    bad = tmp_path / "bad.js"
    bad.write_text("window.X = {broken", encoding="utf-8")
    assert cs.cache_freshness(cache, bad, FRESH_NOW_ISO) == {"available": False}
    plain = cs.render([_rec(T3, "nothing_new")], NOW_FRESH)               # no freshness argument at all
    shown = cs.render([_rec(T3, "nothing_new")], NOW_FRESH, freshness={"available": False})
    for html in (plain, shown):
        assert 'id="fresh-unavailable"' in html and 'id="fresh-headers"' not in html
    assert _tbodies(plain) == _tbodies(shown)


def test_no_project_at_all_gives_zero_figures_and_no_error(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [])
    f = cs.cache_freshness(cache, payload, FRESH_NOW_ISO)
    assert f["sources"]["national_page"] == _figures(0, 0, None, None, 0)
    html = cs.render([_rec(T3, "nothing_new")], NOW_FRESH, freshness=f)
    assert _fig(html, "fresh-headers")["oldest"] == ""


# --- 2 reading changes nothing -----------------------------------------------------------------

def _snapshot(*roots):
    out = []
    for root in roots:
        files = [root] if root.is_file() else [p for p in root.rglob("*") if p.is_file()]
        out += [(str(p), p.read_bytes(), p.stat().st_mtime_ns) for p in files]
    return sorted(out)


def test_generating_the_page_leaves_the_cache_and_the_payload_untouched(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 0), ("P2", True, 100, 28)], stranded=[("OLD1", 90)])
    sweep_log = tmp_path / "sweep_runs.jsonl"
    _write_sweep_log(sweep_log, [_sw()])
    root = tmp_path / "gazettes"
    root.mkdir()
    before = _snapshot(cache, payload, sweep_log)
    out = cs.write_page(root, now_iso=FRESH_NOW_ISO, sweep_log=sweep_log, cache_dir=cache, payload=payload)
    assert _snapshot(cache, payload, sweep_log) == before
    assert sorted(p.name for p in root.iterdir()) == ["cycle_status.html"] and out.parent == root


def test_the_section_leaves_the_cycle_and_sweep_tables_and_their_warnings_as_they_were(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 0), ("P2", True, 100, 28)])
    f = cs.cache_freshness(cache, payload, FRESH_NOW_ISO)
    recs = [_rec(T1, "nothing_new"), _rec(T3, "ingested", gazette_id="2026-11-26")]
    without = cs.render(recs, NOW_FRESH, sweep_records=[_sw()])
    with_section = cs.render(recs, NOW_FRESH, sweep_records=[_sw()], freshness=f)
    assert _tbodies(without) == _tbodies(with_section)
    for ident in ("stale", "stale-sweep"):
        assert _shown(without, ident) == _shown(with_section, ident)
    assert not _shown(with_section, "fresh-unavailable")
    assert 'class="warn show"' not in re.sub(r'id="stale(-sweep)?"[^>]*', "", with_section.split("<h2")[-1])


def test_the_page_with_the_section_makes_no_external_request_and_refuses_a_path_in_the_repo(cs, tmp_path):
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 0)])
    html = cs.render([_rec(T3, "nothing_new")], NOW_FRESH,
                     freshness=cs.cache_freshness(cache, payload, FRESH_NOW_ISO))
    assert not re.search(r'<script[^>]+src=', html) and not re.search(r'<link[^>]+href=', html)
    assert "@import" not in html and not re.search(r'(?:src|href)\s*=\s*["\']https?:', html)
    target = ROOT / "docs" / "cycle_status_must_not_exist.html"
    with pytest.raises(ValueError):
        cs.write_page(tmp_path, now_iso=FRESH_NOW_ISO, out=target, cache_dir=cache, payload=payload)
    assert not target.exists()


def test_the_coordinators_call_with_the_archive_root_only_still_shows_the_section(cs, tmp_path, monkeypatch):
    """`run_cycle.py` calls `cycle_status.write_page(root)` and nothing else."""
    cache, payload = _fresh(tmp_path, [("P1", True, 3, 0), ("P2", True, 100, 0)])
    sweep_log = tmp_path / "sweep_runs.jsonl"
    _write_sweep_log(sweep_log, [_sw()])
    monkeypatch.setattr(cs, "CACHE_DIR", cache)
    monkeypatch.setattr(cs, "PAYLOAD", payload)
    monkeypatch.setattr(cs, "SWEEP_LOG", sweep_log)
    root = tmp_path / "gazettes"
    root.mkdir()
    out = cs.write_page(root, now_iso=FRESH_NOW_ISO)
    assert _fig(out.read_text(encoding="utf-8"), "fresh-national_page")["recorded"] == "2"


def test_the_pages_cache_and_payload_paths_are_the_sweeps_own(cs):
    """Both are copies of the sweep's locations, pinned together as the sweep record's path is."""
    spec = importlib.util.spec_from_file_location(
        "sweep_for_cache_pin", ROOT / "scripts" / "fetch_remaining_national_portal.py")
    sweep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sweep)
    # the sweep's `ROOT` is relative to the working directory (the task sets it to the repository)
    assert cs.CACHE_DIR.relative_to(cs.ROOT) == sweep.ROOT == Path("data/.link_cache")
    assert cs.CACHE_DIR == ROOT / "data" / ".link_cache"
    assert cs.PAYLOAD == sweep.REPO_ROOT / "viewer" / "projects.data.js" == ROOT / "viewer" / "projects.data.js"


# =============================================================================================
# pending-daily-run (capability `cycle-status-page`)
#
# The cycle writes the page before the pending lane runs (00:30 and 03:00). A page of the cycle that is opened
# in the evening knows only the run of the day before, so the task of the lane writes the page again.
# =============================================================================================

def _pend(time="2026-12-24T06:30:00+08:00", result="unchanged", **kw):
    return {"time": time, "finished_at": time, "result": result, "exit_code": 0, "reason": "", "reading": "unchanged",
            "dataset": "unchanged", "changes": {"new": 0, "gone": 0, "changed": 0},
            "data_observed_at": "2026-12-14T06:30:00+08:00", "data_confirmed_at": time, "data_age_hours": 0.0, **kw}


def _pending_stale(html):
    return "show" in re.search(r'<div id="stale-pending" class="([^"]*)"', html).group(1)


def _pending_rows(html):
    return re.findall(r'<tr class="pending ([a-z]+)" data-result="([a-z]*)">(.*?)</tr>', html, re.S)


def test_the_pending_runs_have_a_style_and_their_figures(cs):
    records = [_pend("2026-12-20T06:30:00+08:00", "updated", dataset="built", changes={"new": 2, "gone": 1, "changed": 7}),
               _pend("2026-12-21T06:30:00+08:00", "rebuilt", dataset="built"), _pend("2026-12-22T06:30:00+08:00"),
               _pend("2026-12-23T06:30:00+08:00", "failed", exit_code=1, changes=None, reason="TimeoutError: <timed out>"),
               _pend("2026-12-24T06:30:00+08:00", "locked", exit_code=5), _pend("2026-12-25T06:30:00+08:00", "refused", exit_code=1),
               _pend("2026-12-26T06:30:00+08:00", "strange")]
    found = _pending_rows(cs.render([], NOW_FRESH, pending=records))
    assert [(k, r) for k, r, _ in found] == [("stopped", "strange"), ("stopped", "refused"), ("waiting", "locked"), ("stopped", "failed"),
                                             ("quiet", "unchanged"), ("finished", "rebuilt"), ("finished", "updated")]
    assert "TimeoutError: &lt;timed out&gt;" in found[3][2]
    assert re.findall(r'class="num">(\d*)<', found[3][2]) == ["1", "", "", ""]
    assert re.findall(r'class="num">(\d+)<', found[-1][2]) == ["0", "2", "1", "7"]


def test_a_pending_run_names_the_rows_that_it_set_aside(cs):
    """wrong-case-number-row: the run is good, and a person must see the row, because nothing else shows it."""
    row = {"district": "北投區", "case_id": "517-1", "case_name": "擬訂臺北市北投區振興段四小段656地號等24筆<案>", "status": "業申請幹事會審查"}
    records = [_pend("2026-12-28T03:00:00+08:00"), _pend("2026-12-29T03:00:00+08:00", "updated", set_aside=[row]),
               _pend("2026-12-30T03:00:00+08:00", "updated", set_aside="damaged"), _pend("2026-12-31T03:00:00+08:00", "updated", set_aside=[None, {}])]
    found = _pending_rows(cs.render([], NOW_FRESH, pending=records))
    assert [(k, r) for k, r, _ in found] == [("finished", "updated")] * 3 + [("quiet", "unchanged")]
    assert "北投區 517-1" in found[2][2] and "656地號等24筆&lt;案&gt;" in found[2][2] and "案件編號有誤" in found[2][2]
    assert "案件編號有誤" not in found[3][2] + found[1][2]


def test_the_newest_60_pending_runs_are_listed(cs):
    days = [(datetime(2026, 9, 1, 3) + timedelta(days=d)).isoformat() + "+08:00" for d in range(70)]
    records = [_pend(t) for t in days]
    html = cs.render([], NOW_FRESH, pending=records)
    assert len(_pending_rows(html)) == 60 and days[-1] in _pending_rows(html)[0][2]


@pytest.mark.parametrize("now,runs,stale", [
    ("2026-12-24T04:00:00+08:00", [("23", "unchanged")], False),
    ("2026-12-24T20:00:00+08:00", [("23", "unchanged")], True),             # a page that nobody wrote again
    ("2026-12-24T20:00:00+08:00", [("23", "unchanged"), ("24", "updated")], False),
    ("2026-12-24T07:00:00+08:00", [("22", "updated"), ("23", "failed"), ("24", "refused")], True),
    ("2026-12-24T07:00:00+08:00", [("23", "rebuilt"), ("24", "locked")], False),
    ("2026-12-24T07:00:00+08:00", [], True)])
def test_the_pending_warning_counts_from_the_newest_good_run(cs, now, runs, stale):
    html = cs.render([_rec(now, "nothing_new")], now, pending=[_pend(f"2026-12-{d}T06:30:00+08:00", r) for d, r in runs])
    assert _pending_stale(html) is stale
    good = [d for d, r in runs if r in ("updated", "rebuilt", "unchanged")]
    newest = re.search(r'id="newest-pending" data-newest="([^"]*)"', html).group(1)
    assert newest == (f"2026-12-{good[-1]}T06:30:00+08:00" if good else "")
    assert "['newest-pending', 'stale-pending', 36]" in html                    # and again when the page is opened
    assert 'id="stale" class="warn"' in html                                # the cycle's own warning is another one


def test_the_age_of_the_pending_data_counts_to_the_time_of_the_page(cs):
    html = cs.render([], "2026-12-24T08:30:00+08:00", pending=[
        _pend("2026-12-24T06:30:00+08:00", "failed", data_confirmed_at="2026-12-22T06:30:00+08:00", data_age_hours=48)])
    line = re.search(r'<p id="pending-data"[^>]*>.*?</p>', html, re.S).group(0)
    assert 'data-age-hours="50"' in line and "2026-12-22T06:30" in line and "2026-12-14T06:30" in line


def test_a_damaged_pending_record_does_not_hurt_the_page(cs, tmp_path):
    root = tmp_path / "gazettes"
    root.mkdir()
    log = tmp_path / "runs.jsonl"
    log.write_text(json.dumps(_pend()) + '\n{"cut\n[1]\n' + json.dumps({"time": 5, "changes": 3, "data_confirmed_at": "x"}) + "\n", encoding="utf-8")
    before = log.read_bytes()
    html = cs.write_page(root, now_iso="2026-12-24T08:00:00+08:00", pending_log=log).read_text(encoding="utf-8")
    assert len(_pending_rows(html)) == 2 and log.read_bytes() == before and not _pending_stale(html)
    html = cs.write_page(root, pending_log=tmp_path / "none.jsonl").read_text(encoding="utf-8")
    assert _pending_rows(html) == [] and _pending_stale(html) and 'id="freshness"' in html


def test_the_pending_section_leaves_the_other_sections_as_they_were(cs):
    records = [_rec(T3, "ingested")]
    without, with_runs = (cs.render(records, NOW_FRESH, [_sw()], pending=p) for p in ([], [_pend()]))
    def but(html):
        return re.sub(r'<h2 id="pending">.*?(?=<h2 id="freshness">)', "", html, flags=re.S)
    assert without != with_runs and but(without) == but(with_runs)


def test_the_pages_pending_path_and_words_are_those_of_the_lane(cs):
    from scripts import pending_applications
    from urtpe import pending_daily
    assert cs.PENDING_LOG == ROOT / "pending" / pending_applications.RUNS
    assert set(cs.PENDING_GOOD) == set(pending_daily.GOOD)


def test_the_coordinators_call_still_shows_the_pending_runs(cs, tmp_path, monkeypatch):
    log = tmp_path / "runs.jsonl"
    log.write_text(json.dumps(_pend()) + "\n", encoding="utf-8")
    monkeypatch.setattr(cs, "PENDING_LOG", log)
    root = tmp_path / "gazettes"
    root.mkdir()
    assert _pending_rows(cs.write_page(root).read_text(encoding="utf-8"))


# =============================================================================================
# applications-publication: a good reading and a publication are two results
# =============================================================================================

def _pub(day, publish, reason="", **kw):
    return _pend(f"2026-12-{day}T03:01:00+08:00", kw.pop("result", "updated"), publish=publish, publish_reason=reason, **kw)


def _publish_stale(html):
    found = re.search(r'<div id="stale-publish" class="([^"]*)"', html)
    return None if found is None else "show" in found.group(1)


def test_the_page_is_the_same_while_nothing_is_published(cs):
    """Also the platform's figures of part A are in the record and not on the page."""
    runs = [_pend(f"2026-12-{d}T03:01:00+08:00", "updated") for d in (24, 25)]
    asked = [{**r, "platform": {"due": 68, "requests": 68, "answers": 0, "not_reached": 68, "unreadable_lines": 0, "stopped": "x"}} for r in runs]
    now = "2026-12-25T04:00:00+08:00"
    html = cs.render([], now, pending=asked)
    assert html == cs.render([], now, pending=runs) and "publish" not in html and "發布資料" not in html


def test_a_good_reading_that_was_not_published_is_marked(cs):
    html = cs.render([], "2026-12-28T04:00:00+08:00", pending=[
        _pend("2026-12-23T03:01:00+08:00", "updated"), _pub(24, "published"), _pub(25, "skipped", "no time"),
        _pub(26, "refused", "the gazette <cycle> runs", exit_code=1), _pub(27, "failed", "git push failed", exit_code=1),
        _pend("2026-12-28T03:01:00+08:00", "failed", reason="URLError")])
    rows = _pending_rows(html)
    assert [k for k, _, _ in rows] == ["stopped", "stopped", "stopped", "waiting", "finished", "finished"]
    assert [r for _, r, _ in rows] == ["failed", "updated", "updated", "updated", "updated", "updated"]
    assert [re.search(r'<td class="publish">(.*?)</td>', body).group(1) for _, _, body in rows] == ["", "發布失敗", "未發布（被拒絕）", "略過", "已發布", ""]
    assert "git push failed" in rows[1][2] and "the gazette &lt;cycle&gt; runs" in rows[2][2] and "no time" in rows[3][2]
    assert 'id="newest-publish" data-newest="2026-12-24T03:01:00+08:00"' in html


@pytest.mark.parametrize("now,runs,stale", [
    ("2026-12-26T19:00:00+08:00", [(25, "published"), (26, "refused"), (27, "skipped")], True),      # two gazette nights
    ("2026-12-26T04:00:00+08:00", [(25, "published"), (26, "refused")], False),
    ("2026-12-26T04:00:00+08:00", [(26, "failed")], True)])
def test_the_publication_has_a_warning_of_its_own(cs, now, runs, stale):
    html = cs.render([], now, pending=[_pub(d, p) for d, p in runs])
    assert _publish_stale(html) is stale and not _pending_stale(html)
    assert "['newest-publish', 'stale-publish', 36]" in html                    # and again when the page is opened


def test_publication_that_was_switched_off_gives_no_warning(cs):
    html = cs.render([], "2026-12-30T04:00:00+08:00", pending=[_pub(25, "published"), _pend("2026-12-30T03:01:00+08:00", "unchanged")])
    assert _publish_stale(html) is None and "已發布" in html


def test_a_failed_reading_does_not_switch_the_warning_off(cs):
    html = cs.render([], "2026-12-27T04:00:00+08:00", pending=[_pub(25, "published"), _pend("2026-12-27T03:01:00+08:00", "failed")])
    assert _publish_stale(html) is True


def test_the_publication_leaves_the_other_sections_as_they_were(cs):
    without, with_it = (cs.render([_rec(T3, "ingested")], NOW_FRESH, [_sw()], pending=[p]) for p in (_pend(), _pub(24, "published")))
    def but(html):
        html = re.sub(r'<h2 id="pending">.*?(?=<h2 id="freshness">)', "", html, flags=re.S)
        return html.replace(", ['newest-publish', 'stale-publish', 36]", "")
    assert without != with_it and but(without) == but(with_it)


def test_the_words_of_the_publication_are_those_of_the_lane(cs):
    source = (ROOT / "scripts" / "pending_applications.py").read_text(encoding="utf-8")
    assert set(cs.PUBLISH_STYLE) == {"published", "skipped", "refused", "failed"} and all(f'"{w}"' in source for w in cs.PUBLISH_STYLE)


# =============================================================================================
# weekly-sweep-paged-status: the order of the schedule, and 10 records at a time
# =============================================================================================

def test_the_sections_follow_the_order_of_the_schedule(cs):
    html = cs.render([], NOW_FRESH)
    places = [html.index(x) for x in ("<h1>", 'id="new-cases"', 'id="pending"', 'id="nightly"', 'id="sweep"', 'id="freshness"')]
    assert places == sorted(places)


def test_the_tables_of_records_have_pages_and_the_file_holds_every_row(cs):
    html = cs.render([_rec("2026-11-%02dT00:30:00+08:00" % d, "nothing_new") for d in range(1, 26)], NOW_FRESH,
                     sweep_records=[_sw()], pending=[_pend()], new_cases={"run": {}, "review": [{"case_id": "1"}]}, nightly=[_night()])
    assert cs.PAGE_SIZE == 10
    assert re.findall(r'<table class="([a-z]+)-table paged">', html) == ["run", "review", "pending", "nightly", "sweep"]
    assert len(re.findall(r'<tr class="run ', html)) == 25
    assert not re.search(r"<tr[^>]* hidden", html)                          # without a script every row is visible
    script = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    assert "table.paged" in script and "size = 10" in script


# =============================================================================================
# poll-168-not-fatal: a failed poll of the 168 list on its row, and since when there is no good one
# =============================================================================================

_P168_GOOD_AT = "2026-11-21T22:00:03+00:00"           # UTC, as the poller writes it


def _bad(time, outcome="nothing_new", word="failed", cause="URLError: reset", **kw):
    rec = _rec(time, outcome, polls={"gazette": "unchanged", "p168": word}, **kw)
    rec["poll_causes"] = {"p168": cause} if cause else {}
    return rec


def _local(iso):
    return datetime.fromisoformat(iso).astimezone().isoformat(timespec="seconds")


def _run_row(html, time):
    return next(r for r in re.findall(r'<tr class="run .*?</tr>', html, re.S) if time in r)


def _p168_line(html):
    return re.search(r'<p id="p168-good"[^>]*>(.*?)</p>', html, re.S).group(1)


@pytest.mark.parametrize("outcome,klass", [("nothing_new", "quiet"), ("ingested", "finished"),
                                           ("dirty_tree", "waiting"), ("refused", "stopped")])
def test_a_failed_168_poll_is_on_its_row_and_the_row_keeps_its_style(cs, outcome, klass):
    html = cs.render([_bad(T3, outcome, reason="a reason of its own")], NOW_FRESH)
    row = _run_row(html, T3)
    assert row.startswith('<tr class="run %s" data-outcome="%s">' % (klass, outcome))
    mark = re.search(r'<span class="p168-failed">(.*?)</span>', row, re.S).group(1)
    assert "168" in mark and "failed" in mark and "URLError: reset" in mark
    assert "a reason of its own" in row


@pytest.mark.parametrize("word", ["timeout", "malformed", "something_new"])
def test_any_word_that_is_not_a_good_poll_is_marked(cs, word):
    assert word in re.search(r'<span class="p168-failed">.*?</span>',
                             cs.render([_bad(T3, word=word)], NOW_FRESH), re.S).group(0)


def test_a_record_from_before_the_causes_is_marked_without_one(cs):
    rec = _bad(T3, "stopped", cause="", failed_stage="poll_p168", exit_code=1, reason="poll_p168: failed")
    del rec["poll_causes"]
    row = _run_row(cs.render([rec], NOW_FRESH), T3)
    assert 'class="p168-failed"' in row and "poll_p168: failed" in row


def test_a_good_poll_and_a_run_that_did_not_ask_are_not_marked(cs):
    records = [_rec(T1, "nothing_new"), _rec(T2, "stopped", polls={"gazette": "failed"}, failed_stage="poll_gazette"),
               _rec(T3, "ingested", polls={})]
    html = cs.render(records, NOW_FRESH, p168_state={"checked_at": _P168_GOOD_AT})
    assert 'class="p168-failed"' not in html and not _shown(html, "p168-stale")


def test_the_page_says_since_when_there_is_no_good_168_poll(cs):
    """T1 is older than the good poll of the state; the two runs after it failed."""
    records = [_bad(T1), _bad("2026-11-22T06:30:00+08:00"), _bad(T3)]
    html = cs.render(records, NOW_FRESH, p168_state={"checked_at": _P168_GOOD_AT})
    warning = re.search(r'<div id="p168-stale" class="warn show">(.*?)</div>', html, re.S).group(1)
    assert _local(_P168_GOOD_AT) in warning and " 2 " in warning
    assert _local(_P168_GOOD_AT) in _p168_line(html)
    assert not _shown(html, "stale")


def test_a_later_good_poll_by_hand_ends_the_warning_and_the_rows_keep_their_mark(cs):
    html = cs.render([_bad(T1), _bad(T2), _bad(T3)], NOW_FRESH,
                     p168_state={"checked_at": "2026-11-22T23:00:00+00:00"})       # T3 is 22:00 UTC
    assert not _shown(html, "p168-stale") and html.count('class="p168-failed"') == 3


@pytest.mark.parametrize("state", [None, {}, {"checked_at": "not a time"}, {"checked_at": 5}, ["x"]])
def test_without_a_state_the_newest_good_run_counts(cs, state):
    html = cs.render([_rec(T1, "nothing_new"), _rec(T2, "nothing_new"), _bad(T3)], NOW_FRESH, p168_state=state)
    assert _shown(html, "p168-stale") and _local(T2) in _p168_line(html)


def test_no_good_168_poll_at_all_says_so(cs):
    html = cs.render([_bad(T3)], NOW_FRESH)
    assert _shown(html, "p168-stale") and "沒有" in _p168_line(html)
    html = cs.render([], NOW_FRESH)
    assert not _shown(html, "p168-stale") and "沒有" in _p168_line(html)


def test_markup_in_a_cause_is_escaped(cs):
    html = cs.render([_bad(T3, cause="<script>alert(1)</script>")], NOW_FRESH)
    assert "<script>alert" not in html and "&lt;script&gt;alert" in html


@pytest.mark.parametrize("raw", [None, "", '{"cut', "[1]", '{"checked_at": "%s"}' % _P168_GOOD_AT])
def test_the_page_reads_the_state_of_the_poller_and_never_writes_it(cs, tmp_path, raw):
    root = tmp_path / "gazettes"
    root.mkdir()
    (root / "cycle_log.jsonl").write_text(json.dumps(_rec(T2, "nothing_new")) + "\n" + json.dumps(_bad(T3)) + "\n",
                                          encoding="utf-8")
    state = root / "p168_state.json"
    if raw is not None:
        state.write_text(raw, encoding="utf-8")
    before = {p.name: p.read_bytes() for p in root.iterdir()}
    html = cs.write_page(root, now_iso=NOW_FRESH).read_text(encoding="utf-8")
    assert _shown(html, "p168-stale") and 'id="freshness"' in html
    assert _local(_P168_GOOD_AT if raw and _P168_GOOD_AT in raw else T2) in _p168_line(html)
    assert {p.name: p.read_bytes() for p in root.iterdir() if p.name != "cycle_status.html"} == before


def test_the_168_state_file_is_the_one_of_the_poller(cs):
    text = (ROOT / "scripts" / "poll_p168.py").read_text(encoding="utf-8")
    assert 'STATE_NAME = "%s"' % cs.P168_STATE_NAME in text


# =============================================================================================
# nightly-city-refresh: the runs of the nightly city refresh, and the projects that wait for a person
# =============================================================================================

_P1, _P2 = "大安區-測試段一小段-1地號等3筆", "大安區-測試段一小段-2地號等3筆"


def _night(started="2027-01-11T03:30:05+08:00", result="published", **kw):
    return {"started_at": started, "finished_at": started, "result": result, "exit_code": 0, "cause": "", "asked": 29, "due": 29,
            "answered": [_P1, _P2], "changed": [_P1], "held_back": [], "failed": {}, "silent": [], **kw}


def _nightly_section(html):
    return re.search(r'<h2 id="nightly">.*?(?=<h2 id="sweep">)', html, re.S).group(0)


def _night_rows(html):
    return re.findall(r'<tr class="nightly ([a-z]+)" data-result="([a-z_]*)">(.*?)</tr>', html, re.S)


def _warned(html, ident):
    return "show" in re.search(r'<div id="%s" class="([^"]*)"' % ident, html).group(1)


@pytest.mark.parametrize("result,style", [
    ("published", "finished"), ("unchanged", "quiet"), ("lock_held", "waiting"), ("city_unavailable", "waiting"), ("not_published", "waiting"),
    ("foreign_change", "stopped"), ("unpushed_work", "stopped"), ("refused", "stopped"), ("dirty_tree", "stopped"),
    ("rebuild_failed", "stopped"), ("publish_failed", "stopped"), ("another word", "stopped")])
def test_each_ending_of_a_night_has_its_style(cs, result, style):
    html = cs.render([], NOW_FRESH, nightly=[_night(result=result, cause="why it ended")])
    m = re.search(r'<tr class="nightly ([a-z]+)" data-result="%s">(.*?)</tr>' % result, html, re.S)
    assert m.group(1) == style and "why it ended" in m.group(2)


def test_every_result_of_the_job_has_a_word_on_the_page(cs):
    from urtpe import nightly
    assert set(cs.NIGHTLY_STYLE) == set(nightly.EXIT)
    assert {r for r, (style, _) in cs.NIGHTLY_STYLE.items() if style in ("finished", "quiet")} == set(nightly.GOOD)


def test_the_row_of_a_night_shows_its_numbers(cs):
    html = cs.render([], NOW_FRESH, nightly=[_night(asked=31, changed=[_P1, _P2], held_back=[{"project_id": _P1, "reason": "r"}])])
    (_, _, row), = _night_rows(html)
    assert re.findall(r'<td class="num">(.*?)</td>', row) == ["31", "2", "1"]


def test_the_newest_60_nights_are_listed_newest_first(cs):
    days = [(datetime(2026, 10, 1, 3, 30) + timedelta(d)).isoformat() + "+08:00" for d in range(70)]
    rows = _night_rows(cs.render([], NOW_FRESH, nightly=[_night(d) for d in days]))
    assert len(rows) == 60 and days[-1] in rows[0][2] and days[10] in rows[-1][2]


def test_a_project_that_waits_for_a_person_is_named_until_it_is_settled(cs):
    held = _night(held_back=[{"project_id": _P1, "reason": "the case 11000002 is gone"}])
    section = _nightly_section(cs.render([], NOW_FRESH, nightly=[held]))
    line = re.search(r'<div id="nightly-held" class="warn show">.*?</div>', section, re.S).group(0)
    assert _P1 in line and "11000002" in line and _night_rows(section)[0][0] == "finished"
    settled = _night("2027-01-12T03:30:05+08:00", "unchanged", answered=[_P1], changed=[])
    assert "nightly-held" not in cs.render([], NOW_FRESH, nightly=[held, settled])


def test_a_project_that_never_answers_is_named_also_after_a_night_without_a_turn(cs):
    records = [_night(silent=[_P2]), _night("2027-01-12T03:30:05+08:00", "lock_held", asked=0, answered=[], silent=[])]
    line = re.search(r'<p id="nightly-silent".*?</p>', cs.render([], NOW_FRESH, nightly=records), re.S).group(0)
    assert _P2 in line
    assert "nightly-silent" not in cs.render([], NOW_FRESH, nightly=[_night()])


@pytest.mark.parametrize("now,runs,stale", [
    ("2027-01-14T03:00:00+08:00", [("12", "unchanged")], False),                                 # no run on Wednesday
    ("2027-01-14T16:31:00+08:00", [("12", "published")], True),
    ("2027-01-15T04:00:00+08:00", [("11", "published"), ("12", "lock_held"), ("14", "lock_held"), ("15", "lock_held")], True),
    ("2027-01-15T04:00:00+08:00", [("11", "published"), ("14", "refused"), ("15", "city_unavailable")], True),
    ("2027-01-15T04:00:00+08:00", [], True)], ids=["Wednesday", "61 hours", "no turn", "other endings", "no run"])
def test_the_nightly_warning_counts_from_the_newest_good_run(cs, now, runs, stale):
    html = cs.render([], now, nightly=[_night("2027-01-%sT03:30:00+08:00" % d, r) for d, r in runs])
    assert _warned(html, "stale-nightly") is stale
    newest = re.search(r'id="newest-nightly" data-newest="([^"]*)"', html).group(1)
    assert newest == next(("2027-01-%sT03:30:00+08:00" % d for d, r in reversed(runs) if r in ("published", "unchanged")), "")
    assert "['newest-nightly', 'stale-nightly', 60]" in html                    # and again when the page is opened


LIVE_CASES = {"case_milestones": {"11000001": {"核定日期": "2021/01/05"}}}


def _city_cache(tmp_path, answered):
    """answered: the days since the dates, the headers and the permits of each project; None = never."""
    cache = tmp_path / "cache"
    cache.mkdir()
    for pid, days in answered.items():
        _cache_for(cache, pid, linked=False, answered={k: v for k, v in zip(("dates", "headers", "permits"), days) if v is not None}, **LIVE_CASES)
    payload = tmp_path / "projects.data.js"
    _payload(payload, list(answered))
    return cache, payload


def test_a_project_that_the_city_was_not_asked_about_in_time_is_counted(cs, tmp_path):
    cache, payload = _city_cache(tmp_path, {"p%d" % i: (2, 30, 2) for i in range(4)} | {"fresh": (28, 3, 1), "never": (2, 2, None)})
    fresh = cs.cache_freshness(cache, payload, FRESH_NOW_ISO)
    assert fresh["city"] == {"late": 5, "oldest": 30}
    html = cs.render([], FRESH_NOW_ISO, freshness=fresh)
    assert _warned(html, "late-nightly")
    line = re.search(r'<div id="late-nightly".*?</div>', html, re.S).group(0)
    assert " 5 " in line and "28" in line and 'data-oldest-days="30"' in _nightly_section(html)


def test_no_late_project_gives_no_second_warning(cs, tmp_path):
    cache, payload = _city_cache(tmp_path, {"a": (28, 28, 28), "b": (1, 1, 1)})
    html = cs.render([], FRESH_NOW_ISO, freshness=cs.cache_freshness(cache, payload, FRESH_NOW_ISO))
    assert "late-nightly" not in html and 'data-oldest-days="28"' in html
    assert "late-nightly" not in cs.render([], FRESH_NOW_ISO)                   # no reading, no claim


def test_the_page_counts_the_age_with_the_rule_of_the_job(cs, tmp_path, monkeypatch):
    from urtpe import nightly
    seen, rule = [], nightly.last_asked
    monkeypatch.setattr(nightly, "last_asked", lambda record, result: seen.append(record) or rule(record, result))
    cs.cache_freshness(*_city_cache(tmp_path, {"a": (1, 2, 3)}), FRESH_NOW_ISO)
    assert len(seen) == 1


def test_a_damaged_nightly_record_does_not_hurt_the_page(cs, tmp_path):
    root, log = tmp_path / "gazettes", tmp_path / "nightly_runs.jsonl"
    root.mkdir()
    log.write_text(json.dumps(_night(), ensure_ascii=False) + "\n{cut\n[1]\n" + json.dumps({"started_at": 5, "changed": 7, "held_back": "x",
                   "silent": 3, "answered": None, "failed": []}) + "\n", encoding="utf-8")
    before = log.read_bytes()
    html = cs.write_page(root, now_iso="2027-01-11T08:00:00+08:00", nightly_log=log).read_text(encoding="utf-8")
    assert len(_night_rows(html)) == 2 and log.read_bytes() == before and not _warned(html, "stale-nightly")


def test_without_a_record_the_section_says_so_and_the_rest_is_the_same(cs, tmp_path):
    root = tmp_path / "gazettes"
    root.mkdir()
    html = cs.write_page(root, nightly_log=tmp_path / "none.jsonl").read_text(encoding="utf-8")
    assert "沒有任何執行紀錄" in _nightly_section(html) and _night_rows(html) == []
    without, with_runs = (cs.render([_rec(T3, "ingested")], NOW_FRESH, [_sw()], pending=[_pend()], nightly=n) for n in ([], [_night()]))
    assert without.replace(_nightly_section(without), "") == with_runs.replace(_nightly_section(with_runs), "")


def test_markup_in_a_nightly_record_is_escaped(cs):
    html = cs.render([], NOW_FRESH, nightly=[_night(cause="<b>x</b>", held_back=[{"project_id": "<i>", "reason": "<u>"}], silent=["<s>"])])
    assert not re.search(r"<(b|i|u|s)>", _nightly_section(html))


def test_the_pages_nightly_path_is_the_one_of_the_job(cs):
    from scripts import refresh_nightly
    assert cs.NIGHTLY_LOG == refresh_nightly.Place(ROOT, ROOT).record == ROOT / "data" / ".link_cache" / "nightly_runs.jsonl"


def test_the_coordinators_call_still_shows_the_nightly_runs(cs, tmp_path, monkeypatch):
    root, log = tmp_path / "gazettes", tmp_path / "nightly_runs.jsonl"
    root.mkdir()
    log.write_text(json.dumps(_night()) + "\n", encoding="utf-8")
    monkeypatch.setattr(cs, "NIGHTLY_LOG", log)
    assert _night_rows(cs.write_page(root).read_text(encoding="utf-8"))


# --- the renewal of the permit files (openspec permit-files-renewed) ------------------------------------------

def _permits(status="renewed", **kw):
    return {"status": status, "cause": "", "new": 0, "numbers": [], "newest": "2026-11-25", **kw}


def _permit_cell(cs, permit_files, outcome="ingested"):
    row = _run_row(cs.render([_rec(T3, outcome, permit_files=permit_files)], NOW_FRESH), T3)
    got = re.search(r'<span class="(permits|permits-failed)">(.*?)</span>', row, re.S)
    return row, got and got.group(1), got and got.group(2)


def test_new_permits_are_counted_on_the_row_of_the_run(cs):
    row, klass, text = _permit_cell(cs, _permits(new=36, numbers=["115使字第0206號"]))
    assert row.startswith('<tr class="run finished" data-outcome="ingested">') and klass == "permits"
    assert "36" in text and "2026-11-25" in text


@pytest.mark.parametrize("status", ["renewed", "unchanged"])
def test_a_renewal_without_a_new_permit_says_so(cs, status):
    _, klass, text = _permit_cell(cs, _permits(status))
    assert klass == "permits" and "沒有新的使照" in text


@pytest.mark.parametrize("found", [_permits("refused", cause="184 held permits would be lost"),
                                   _permits("failed", cause="URLError: reset"),
                                   {"status": "timeout", "cause": "no answer within 600 s"},
                                   {"status": "malformed", "cause": "unreadable answer, exit 1"}],
                         ids=["refused", "failed", "timeout", "malformed"])
@pytest.mark.parametrize("outcome,style", [("ingested", "finished"), ("stopped", "stopped")])
def test_files_that_were_not_renewed_are_marked_with_the_cause_and_the_row_keeps_its_style(cs, found, outcome, style):
    row, klass, text = _permit_cell(cs, found, outcome)
    assert row.startswith('<tr class="run %s" data-outcome="%s">' % (style, outcome))
    assert klass == "permits-failed" and found["status"] in text and found["cause"] in text


def test_a_cause_of_the_renewal_is_escaped(cs):
    row, _, _ = _permit_cell(cs, _permits("failed", cause="<script>alert(1)</script>"))
    assert "<script>alert" not in row and "&lt;script&gt;alert" in row


@pytest.mark.parametrize("old", [None, {}, "x"])
def test_a_run_without_a_renewal_shows_nothing_about_the_permits(cs, old):
    rec = _rec(T3, "ingested")
    rec.pop("permit_files", None)                  # a record from before the change
    if old is not None:
        rec["permit_files"] = old
    assert "使照" not in _run_row(cs.render([rec], NOW_FRESH), T3)


# --- the licence files, and a dataset that is not updated any more (openspec building-licence-numbers) --------------

def _licence_cell(cs, found):
    row = _run_row(cs.render([_rec(T3, "ingested", licence_files=found, permit_files=_permits(new=3))], NOW_FRESH), T3)
    got = re.search(r'<span class="(licences|licences-failed)">(.*?)</span>', row, re.S)
    assert "新增 3 件使照" in row, "the use permits have a line of their own"
    return got and got.group(1), got and got.group(2)


def test_new_licences_are_counted_apart_from_the_use_permits(cs):
    klass, text = _licence_cell(cs, _permits(new=9, numbers=["115建字第0142號"]))
    assert klass == "licences" and "建照檔案" in text and "新增 9 件建照" in text and "2026-11-25" in text
    assert "沒有新的建照" in _licence_cell(cs, _permits("unchanged"))[1]


def test_licence_files_that_were_not_renewed_show_the_word_and_the_cause(cs):
    klass, text = _licence_cell(cs, _permits("refused", cause="141 held licences <b>"))
    assert klass == "licences-failed" and "refused" in text and "141 held licences &lt;b&gt;" in text


@pytest.mark.parametrize("old", [None, {}, "x"])
def test_a_run_without_a_result_shows_nothing_about_the_licences(cs, old):
    rec = _rec(T3, "ingested")
    rec.pop("licence_files", None)
    if old is not None:
        rec["licence_files"] = old
    page = cs.render([rec], NOW_FRESH)
    assert "建照" not in _run_row(page, T3) and "files-old" not in page


def _files_on(day, field="licence_files", status="unchanged", newest="2026-11-27", **kw):
    return _rec(day + "T01:20:00+08:00", "ingested", **{field: _permits(status, newest=newest, **kw)})


def _old_files(cs, *records):
    """The warnings about files that are not updated any more, as {pair: text}."""
    page = cs.render(list(records), NOW_FRESH)
    return dict(re.findall(r'<div id="files-old-(permits|licences)" class="warn show">(.*?)</div>', page, re.S))


@pytest.mark.parametrize("field,pair,name", [("permit_files", "permits", "使照"), ("licence_files", "licences", "建照")])
def test_a_dataset_that_is_not_updated_any_more_is_named_with_its_newest_day(cs, field, pair, name):
    """The title of the current dataset names the year. When 2027 gets a dataset of its own, the old one says `unchanged` for ever."""
    got = _old_files(cs, _files_on("2027-03-25", field))
    assert set(got) == {pair} and name in got[pair] and "2026-11-27" in got[pair] and "2027-03-25" in got[pair]


@pytest.mark.parametrize("day,warns", [("2027-03-07", False), ("2027-03-08", True)], ids=["100 days", "101 days"])
def test_the_limit_is_100_days_before_the_day_of_the_run(cs, day, warns):
    assert bool(_old_files(cs, _files_on(day))) == warns


def test_the_day_of_the_page_does_not_count(cs):
    """The held files change on gazette nights only: a quiet month is no old file."""
    page = cs.render([_files_on("2026-12-31")], "2027-06-01T08:00:00+08:00")
    assert "files-old" not in page


def test_the_refused_weeks_after_new_year_cause_no_warning(cs):
    weeks = [_files_on(d, status="refused", newest="", cause="141 held licences") for d in ("2027-01-13", "2027-02-10", "2027-03-20")]
    assert _old_files(cs, _files_on("2026-12-31"), *weeks) == {}


def test_the_last_good_result_counts_and_the_order_of_the_records_does_not(cs):
    old, new = _files_on("2027-03-25"), _files_on("2027-04-08", newest="2027-03-30", status="renewed")
    assert _old_files(cs, old, new) == _old_files(cs, new, old) == {}
    assert set(_old_files(cs, _files_on("2027-04-08"), _files_on("2027-03-25", newest="2027-03-20"))) == {"licences"}


@pytest.mark.parametrize("newest", ["", None, "soon", 5])
def test_a_result_without_a_readable_day_causes_no_warning(cs, newest):
    assert _old_files(cs, _files_on("2027-03-25", newest=newest)) == {}
