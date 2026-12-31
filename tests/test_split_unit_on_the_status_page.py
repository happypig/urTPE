# -*- coding: utf-8 -*-
"""The status page names a known unit that an ingest split (openspec change split-unit-on-the-status-page, board step 8t part 1).

On 2026-12-16 the ingest made two projects of 萬隆519 and 萬隆623. Each approval has a uid since then, so the payload and the
identity ledger together say it. The units here are made up.
"""
from __future__ import annotations

import html as _html
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import cycle_status as cs
from urtpe import identity as I
from urtpe import identity_store

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-31T12:00:00+08:00"
MADE = "2026-12-31T00:40:00+08:00"
A, B, C = "u-aaaaaaaaaa", "u-bbbbbbbbbb", "u-cccccccccc"
P519, P623, P7 = "文山區-萬隆段二小段-519地號等23筆", "文山區-萬隆段二小段-623地號等1筆", "大安區-懷生段三小段-7地號等2筆"
X, Y, Z = ("文山區萬隆段二小段519地號等23筆", "2017-08-01"), ("文山區萬隆段二小段623地號等1筆", "2023-06-15"), ("大安區懷生段三小段7地號等2筆", "2020-01-01")


def entry(uid, *members, **kw):
    kw = {"action": "assign", "new_unit": True, "why": "a test", "by": "tester", **kw}
    return I.Entry(project_uid=uid, members=tuple(m if m[0] == "application" else ("approval", *m) for m in members), **kw)


def project(pid, *approvals):
    return {"project_id": pid, "nodes": [{"recno": n, "case_name": f"擬訂臺北市{core}土地都市更新事業計畫案", "land": "", "date": day}
                                         for n, (core, day) in enumerate(approvals, 1)]}


@pytest.fixture
def files(tmp_path):
    """Write a payload and a ledger; each can be left out or given as raw text."""
    def write(projects=None, entries=None):
        payload, ledger = tmp_path / "projects.data.js", tmp_path / "identities.jsonl"
        if projects is not None:
            payload.write_text(projects if isinstance(projects, str) else "window.PROJECTS = %s;\n" % json.dumps(
                {"generated_at": MADE, "projects": projects}, ensure_ascii=False), encoding="utf-8")
        if entries is not None:
            ledger.write_text(entries if isinstance(entries, str) else identity_store.dump_entries(entries), encoding="utf-8")
        return payload, ledger
    return write


def page(files, projects=None, entries=None):
    return cs.render([], NOW, units=cs.compare_units(*files(projects, entries)))


def part(html):
    """The part of the page about the units, as a reader sees it, and whether it warns."""
    found = re.search(r'<div id="units" class="([^"]*)">(.*?)</div>', html, re.S)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", found.group(2)))), "show" in found.group(1).split()


def without(html):
    return re.sub(r'<div id="units" .*?</div>', "", html, flags=re.S)


GOOD = "沒有更新單元被拆開"


# ── the comparison ───────────────────────────────────────────────────────────

def test_a_split_unit_is_named_with_its_projects(files):
    text, warns = part(page(files, [project(P519, X), project(P623, Y), project(P7, Z)], [entry(A, X, Y), entry(B, Z)]))
    assert warns and "1 個更新單元被拆成" in text and GOOD not in text
    assert A in text and P519 in text and P623 in text and B not in text and P7 not in text


def test_two_units_in_one_project_are_named(files):
    text, warns = part(page(files, [project(P519, X, Y), project(P7, Z)], [entry(A, X), entry(B, Y), entry(C, Z)]))
    assert warns and "1 個專案含有不同" in text and GOOD not in text
    assert P519 in text and A in text and B in text and C not in text


def test_both_faults_stand_on_one_page(files):
    text, warns = part(page(files, [project(P519, X, Z), project(P623, Y)], [entry(A, X, Y), entry(B, Z)]))
    assert warns and "1 個更新單元被拆成" in text and "1 個專案含有不同" in text


def test_a_merged_uid_is_the_one_that_survives(files):
    entries = [entry(A, X), entry(B, Y), entry(A, action="merge", new_unit=False, from_uid=B)]
    text, warns = part(page(files, [project(P519, X, Y)], entries))
    assert not warns and GOOD in text
    text, warns = part(page(files, [project(P519, X), project(P623, Y)], entries))
    assert warns and A in text and B not in text


def test_units_under_review_are_no_split(files):
    """Most uids can stand on no project: a unit that no gazette has approved yet, or one whose approval is gone."""
    waiting = [entry(f"u-{n:010x}", I.application(f"1150{n:04d}", "大安區", f"擬訂臺北市大安區懷生段三小段{n}地號等2筆土地都市更新事業計畫案"))
               for n in range(100, 130)]
    gone = entry(C, ("大安區懷生段三小段9地號等4筆", "2019-01-01"))
    text, warns = part(page(files, [project(P519, X)], [entry(A, X), *waiting, gone]))
    assert not warns and GOOD in text and "u-" not in text


def test_a_project_without_a_uid_is_no_split(files):
    text, warns = part(page(files, [project(P519, X), project(P623, Y)], [entry(A, X)]))
    assert not warns and GOOD in text


def test_the_good_line_says_what_was_compared(files):
    text, _ = part(page(files, [project(P519, X), project(P623, Y)], [entry(A, X), entry(B, Y)]))
    assert "2 個專案" in text and MADE in text


# ── what cannot be compared ──────────────────────────────────────────────────

@pytest.mark.parametrize("damage", ["{not json\n", "7\n", '{"action": "assign"}\n', "\x00\n"])
def test_a_damaged_ledger_warns_and_never_says_that_all_is_well(files, damage):
    html = page(files, [project(P519, X)], identity_store.dump_entries([entry(A, X)]) + damage)
    text, warns = part(html)
    assert warns and "無法讀取" in text and GOOD not in text
    assert html.rstrip().endswith("</html>")


def test_a_ledger_that_is_no_text_warns(files, tmp_path):
    payload, ledger = files([project(P519, X)])
    ledger.write_bytes(b"\xff\xfe\x00")
    text, warns = part(cs.render([], NOW, units=cs.compare_units(payload, ledger)))
    assert warns and "無法讀取" in text


@pytest.mark.parametrize("projects, entries", [
    ([project(P519, X)], None), ([project(P519, X)], []), (None, [entry(A, X)]), ("window.PROJECTS = {", [entry(A, X)]), ("", [entry(A, X)]),
    ('window.PROJECTS = {"projects": 3};', [entry(A, X)]), ('window.PROJECTS = {"projects": [{"project_id": "a"}]};', [entry(A, X)]),
    ('window.PROJECTS = [];', [entry(A, X)])])
def test_nothing_to_compare_is_said_and_is_no_warning(files, projects, entries):
    html = page(files, projects, entries)
    text, warns = part(html)
    assert not warns and "沒有核對" in text and GOOD not in text
    assert html.rstrip().endswith("</html>")


def test_a_fault_inside_the_comparison_costs_one_line_and_not_the_page(files, monkeypatch):
    monkeypatch.setattr(I, "compare", lambda *a: 1 / 0)
    text, warns = part(page(files, [project(P519, X)], [entry(A, X)]))
    assert not warns and "沒有核對" in text and "ZeroDivisionError" in text


# ── the page ─────────────────────────────────────────────────────────────────

def test_names_are_shown_as_text(files):
    html = page(files, [project("<img src=x>", X), project(P623, Y)], [entry(A, X, Y)])
    assert "<img" not in html and "<img src=x>" in part(html)[0]
    html = cs.render([], NOW, units={"ledger_fault": "<b>line 3</b>"})
    assert "<b>line" not in html and "<b>line 3</b>" in part(html)[0]


def test_the_rest_of_the_page_is_as_it_was(files):
    split = page(files, [project(P519, X), project(P623, Y)], [entry(A, X, Y)])
    pages = [split, cs.render([], NOW), cs.render([], NOW, units={"ledger_fault": "line 3"})]
    assert len(set(pages)) == 3 and len({without(p) for p in pages}) == 1


def test_it_stands_after_the_correction_ledger_in_the_part_of_the_cycle(files):
    html = page(files, [project(P519, X)], [entry(A, X)])
    places = [html.index(x) for x in ("<h1>", 'id="ledger"', 'id="units"', 'class="run-table', 'id="new-cases"')]
    assert places == sorted(places)


def test_only_the_page_is_written(files, tmp_path):
    payload, ledger = files([project(P519, X), project(P623, Y)], [entry(A, X, Y)])
    before = payload.read_bytes(), ledger.read_bytes()
    root = tmp_path / "gazettes"
    root.mkdir()
    written = cs.write_page(root, now_iso=NOW, payload=payload, identities=ledger)
    assert part(written.read_text(encoding="utf-8"))[1]
    assert (payload.read_bytes(), ledger.read_bytes()) == before
    assert sorted(p.name for p in tmp_path.rglob("*") if p.is_file()) == sorted([cs.PAGE_NAME, payload.name, ledger.name])


def test_the_call_of_the_coordinator_shows_it(files, tmp_path, monkeypatch):
    """`run_cycle.py` passes the archive root and no more."""
    payload, ledger = files([project(P519, X), project(P623, Y)], [entry(A, X, Y)])
    monkeypatch.setattr(cs, "PAYLOAD", payload)
    monkeypatch.setattr(identity_store, "DEFAULT_IDENTITY_PATH", ledger)
    assert part(cs.write_page(tmp_path).read_text(encoding="utf-8"))[1]


def test_the_import_of_the_page_loads_no_adapter():
    code = "import sys; sys.path.insert(0, '.'); from scripts import cycle_status; print('urtpe.links' in sys.modules)"
    out = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert out.stdout.strip() == "False", out.stderr
