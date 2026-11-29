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
    ("publish_failed", "stopped"),
])
def test_every_outcome_has_a_style(cs, outcome, klass):
    html = cs.render([_rec(T3, outcome)], NOW_FRESH)
    assert 'class="run %s" data-outcome="%s"' % (klass, outcome) in html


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

def test_the_newest_14_nights_are_listed_newest_first(cs):
    days = ["2026-11-%02dT00:30:05" % d for d in range(1, 21)]            # 20 nights
    html = cs.render([], _at(200), sweep_records=[_sw(t) for t in days])
    rows = re.findall(r'<tr class="sweep [a-z]+"[^>]*>(.*?)</tr>', html, re.S)
    assert len(rows) == 14
    assert "2026-11-20" in rows[0] and "2026-11-07" in rows[-1]
    assert "2026-11-06" not in html


# --- 1.9-1.11 the sweep warning -------------------------------------------------------------------

def test_a_sweep_older_than_36_hours_turns_its_warning_on_and_leaves_the_cycle_warning_alone(cs):
    cycle_fresh = [_rec(_at(39), "nothing_new")]                           # 1 h before the clock
    html = cs.render(cycle_fresh, _at(40), sweep_records=[_sw()])
    assert _shown(html, "stale-sweep")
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
    assert "newest-sweep" in script and "stale-sweep" in script and "36" in script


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
