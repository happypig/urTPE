# -*- coding: utf-8 -*-
"""A correction finds its approval by the land core of the 案名 and the printed date (openspec change stable-ledger-key).

The key was the whole text of the 地號 cell. That text changes when an ingest completes a cut cell from another source:
17 approvals in nine payloads, and the land core of the 案名 for none (2026-12-30). 萬隆519 and 萬隆623 were two projects
from 2026-12-16 to 2026-12-27 for this reason.
"""
from __future__ import annotations

import inspect
import json

import pytest

from scripts import cycle_status, publish_release_diff
from scripts import release_diff_report as report
from tests.gazette_fixtures import ROC_ROWS, write_gazette
from urtpe import cli, ledger as ledger_mod, links
from urtpe.cleanse import cleanse
from urtpe.ledger import Correction, CorrectionLedger, normalize_land
from urtpe.models import RawRecord

NAME = "擬訂臺北市文山區萬隆段二小段519地號等56筆土地都市更新事業計畫案"
CORE = "文山區萬隆段二小段519地號等56筆"
FULL = "臺北市文山區萬隆段二小段468、519、520、521地號等56筆土地"
CUT = "臺北市文山區萬隆段二小段468、519、"
DAY = "2013-02-07"
NAME_2, CORE_2, LAND_2, DAY_2 = ("變更臺北市文山區萬隆段二小段519地號等23筆土地都市更新事業計畫案", "文山區萬隆段二小段519地號等23筆",
                                 "臺北市文山區萬隆段二小段519、520地號等23筆土地", "2017-08-01")


def row(recno, name=NAME, land=FULL, day=DAY):
    return cleanse(RawRecord(recno, day.replace("-", "/"), "文山區", name, land, "甲公司", "乙規劃"))


def fix(land=CORE, day=DAY, **kw):
    return Correction(**{"match_land_core": land, "match_iso_date": day, "field": "stage", "to": "變更(第九次)", "why": "read in the case",
                         "by": "a person", "at": "2026-12-30T10:00:00+08:00", **kw})


def join(land=CORE, other=CORE_2, day=DAY, other_day=DAY_2, **kw):
    return fix(land, day, **{"field": "", "to": None, "confirm_merge": True, "with_land_core": other, "with_iso_date": other_day,
                             "why": "one unit", **kw})


@pytest.fixture
def apply(tmp_path):
    def run(records, *corrections):
        book = CorrectionLedger(tmp_path / "corrections.jsonl")
        for c in corrections:
            book.append(c)
        return book.apply(records)
    return run


def rows_of(outcome):
    """How many rows each key of each entry that was not applied fits."""
    return [[k["rows"] for k in e["keys"]] for e in outcome.unmatched_entries]


# ── the key ──────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("cell", [FULL, CUT, "", "臺北市文山區萬隆段二小段 468 、519地號等56筆土地"])
def test_a_line_that_states_the_land_core_does_not_depend_on_the_cell(apply, cell):
    record = row(1221, land=cell)
    outcome = apply([record], fix())
    assert record.stage == "變更(第九次)" and len(outcome.applied) == 1 and outcome.unmatched == []


def test_a_confirmation_that_states_the_land_cores_joins_the_two_rows(apply):
    outcome = apply([row(1221, land=CUT), row(740, NAME_2, LAND_2, DAY_2)], join())
    assert outcome.confirmed_pairs == [(740, 1221)] and outcome.unmatched == []


def test_the_date_is_a_part_of_the_key(apply):
    record = row(1, day="2013-02-08")
    assert rows_of(apply([record], fix())) == [[0]] and record.stage != "變更(第九次)"


@pytest.mark.parametrize("cell", [FULL, CUT])
def test_a_line_with_a_text_that_the_table_does_not_know_is_matched_by_the_cell(apply, cell):
    """A person can still copy a cell. It works until the city or the ingest gives another text."""
    record = row(1)
    outcome = apply([record], fix(cell))
    assert (record.stage == "變更(第九次)", rows_of(outcome)) == ((True, []) if cell == FULL else (False, [[0]]))


def test_no_land_core_is_computed_from_a_cell(apply):
    """The first parcel of a cell can be another one than the parcel of the 案名, so it proves nothing."""
    cell = "臺北市文山區萬隆段二小段519地號等56筆土地"
    assert links.extract_landcore_from_case_name(cell) == CORE
    assert rows_of(apply([row(1)], fix(cell))) == [[0]]


# ── a 案名 without a land core ────────────────────────────────────────────────

PLACE = "擬訂臺北市文山區萬隆車站都市更新事業計畫案"


def test_a_row_without_a_land_core_keeps_its_cell(apply):
    record = row(1, PLACE)
    assert links.extract_landcore_from_case_name(record.name) == ""
    assert len(apply([record, row(2, land=CUT)], fix(FULL)).applied) == 1
    assert record.stage == "變更(第九次)"


# ── exactly one row ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("land, second", [(CORE, dict(land=CUT)), (FULL, {}), (FULL, dict(name=PLACE))],
                         ids=["the land core", "the cell", "the cell of a row without a land core"])
def test_a_field_correction_that_fits_two_rows_is_set_on_neither(apply, land, second):
    """It was set on both: in the gazettes of August 2026 two rows of 景美501 got the stage of one."""
    records = [row(1), row(2, **second)]
    before = [r.stage for r in records]
    outcome = apply(records, fix(land))
    assert [r.stage for r in records] == before and [r.patches for r in records] == [[], []]
    assert outcome.applied == [] and rows_of(outcome) == [[2]]
    assert outcome.unmatched == [f"{fix(land).describe()} [ambiguous: matches 2 records]"]


def test_the_status_page_names_it_with_its_two_rows(apply):
    doc = ledger_mod.outcome_document(apply([row(1), row(2)], fix()), {"gazette_id": "2026-12-23"})
    page = cycle_status.render([], "2026-12-30T12:00:00+08:00", ledger_record=doc)
    assert "對應 2 列" in page and CORE in page


def test_a_correction_that_fits_no_row_is_reported_as_before(apply):
    outcome = apply([row(1)], fix(CORE_2))
    assert outcome.unmatched == [fix(CORE_2).describe()] and rows_of(outcome) == [[0]]


# ── the keys are read before any correction ──────────────────────────────────

RENAME = dict(field="name", to="擬訂臺北市文山區萬隆段二小段700地號等9筆土地都市更新事業計畫案")
REDATE = dict(field="iso_date", to="2014-02-07")


@pytest.mark.parametrize("change", [RENAME, REDATE], ids=["the 案名", "the date"])
@pytest.mark.parametrize("last", [False, True])
def test_a_correction_of_the_key_does_not_hide_the_row(apply, change, last):
    record, other = row(1221), row(740, NAME_2, LAND_2, DAY_2)
    lines = [fix(**change), fix(), join()]
    outcome = apply([record, other], *(reversed(lines) if last else lines))
    assert outcome.unmatched == [] and len(outcome.applied) == 3 and outcome.confirmed_pairs == [(740, 1221)]
    assert record.stage == "變更(第九次)" and getattr(record, change["field"]) == change["to"]


def test_a_corrected_row_does_not_take_the_line_of_another_one(apply):
    """The first row gets the date of the second one. The line for the second one still fits one row."""
    first, second = row(1), row(2, day="2014-02-07")
    outcome = apply([first, second], fix(**REDATE), fix(day="2014-02-07"))
    assert outcome.unmatched == [] and second.stage == "變更(第九次)" and first.stage != "變更(第九次)"


# ── the lines that hold the text of a cell ───────────────────────────────────

def table():
    return json.loads(ledger_mod.LAND_CORES_PATH.read_text(encoding="utf-8"))


def test_each_name_of_the_table_is_a_land_core_and_stands_once():
    names = table()
    assert names and all(set(n) == {"land", "iso_date", "land_core"} for n in names)
    assert all(n["land"] == normalize_land(n["land"]) and ledger_mod._ISO_DAY.match(n["iso_date"]) for n in names)
    assert all(links.extract_landcore_from_case_name(n["land_core"]) == n["land_core"] for n in names)
    assert len({(n["land"], n["iso_date"]) for n in names}) == len(names)


def test_both_lines_of_萬隆519_find_the_row_with_the_cell_of_the_other_one(apply, tmp_path):
    """The cut text of 2026-11-10 and the full text of 2026-12-23 name one approval."""
    cells = [n["land"] for n in table() if n["land_core"] == CORE and n["iso_date"] == DAY]
    [second] = [n["land"] for n in table() if n["land_core"] == CORE_2]
    assert len(cells) == 2
    for number, (written, printed) in enumerate([cells, cells[::-1]]):
        book = CorrectionLedger(tmp_path / f"{number}.jsonl")
        book.append(join(written, second))
        assert book.apply([row(1221, land=printed), row(740, NAME_2, LAND_2, DAY_2)]).confirmed_pairs == [(740, 1221)]


def test_two_approvals_with_one_cell_are_told_apart(apply):
    """萬大519-2: the 案名 of 2017 misprints the section, and both approvals print one cell."""
    old, new = "萬華區萬華段一小段519-2地號等35筆", "萬華區萬大段一小段519-2地號等35筆"
    named = {n["land_core"]: n for n in table() if n["land_core"] in (old, new)}
    cell = named[old]["land"]
    assert cell == named[new]["land"] and named[old]["iso_date"] != named[new]["iso_date"]
    records = [row(n, f"擬訂臺北市{core}土地都市更新事業計畫案", cell, named[core]["iso_date"]) for n, core in enumerate((new, old), 1)]
    assert apply(records, join(cell, cell, named[new]["iso_date"], named[old]["iso_date"])).confirmed_pairs == [(1, 2)]


def test_a_line_with_a_known_land_core_does_not_take_a_row_by_its_cell(apply):
    """The cell and the date fit, and the 案名 says that it is another approval."""
    known = next(n for n in table() if n["land_core"] == CORE)
    assert rows_of(apply([row(1, NAME_2, known["land"])], fix(known["land"]))) == [[0]]


def test_a_known_line_and_a_row_without_a_land_core(apply):
    """Such a row has no other name than its cell. With the row of the land core there are two, and nobody guesses."""
    known = next(n for n in table() if n["land_core"] == CORE)
    assert len(apply([row(1, PLACE, known["land"])], fix(known["land"])).applied) == 1


def test_a_known_line_that_fits_a_row_by_its_name_and_another_by_its_cell_is_not_applied(apply):
    known = next(n for n in table() if n["land_core"] == CORE)
    assert rows_of(apply([row(1, PLACE, known["land"]), row(2)], fix(known["land"]))) == [[2]]


def test_an_accepted_removal_keeps_the_text_of_its_cell(tmp_path):
    """It names a row of the gazette before, which reconcile compares cell by cell."""
    book = CorrectionLedger(tmp_path / "corrections.jsonl")
    book.append(fix(normalize_land(FULL), field="", to=None, accept_removal=True))
    assert book.accepted_removals() == {ledger_mod.key_from_raw({"land": FULL, "date": "2013/2/7"})}


# ── every reader has the same key ────────────────────────────────────────────

def test_no_caller_can_choose_another_key():
    assert list(inspect.signature(CorrectionLedger.apply).parameters) == ["self", "records"]


def test_an_uncommitted_table_stops_the_publication_of_the_report():
    assert ledger_mod.LAND_CORES_PATH.relative_to(report.ROOT).as_posix() in publish_release_diff.GENERATOR_PATHS


def test_the_release_diff_report_joins_by_the_land_core(tmp_path):
    book = CorrectionLedger(tmp_path / "corrections.jsonl")
    book.append(join("中正區永昌段三小段159地號等113筆", "北投區立農段五小段163-2地號等4筆", "2026-08-11", "2026-08-19"))
    rows = [dict(zip(("recno", "date", "district", "name", "land", "implementer", "planner"), map(str, r)), page="1", row_index="0")
            for r in REPRINTED]
    clean, projects, outcome = report.merge_rows(rows, book)
    assert outcome.unmatched == [] and len(projects) == len(clean) - 1


LAST = ROC_ROWS[-1]
REPRINTED = [*ROC_ROWS[:-1], (*LAST[:4], LAST[4].replace("162", "162、163"), *LAST[5:])]


def test_a_joined_project_stays_one_when_the_city_prints_a_cell_in_another_way(tmp_path):
    """The case of 2026-12-16, through the ingest."""
    book, out = tmp_path / "corrections.jsonl", tmp_path / "out"
    out.mkdir()
    CorrectionLedger(book).append(join("中正區永昌段三小段159地號等113筆", "北投區立農段五小段163-2地號等4筆", "2026-08-11", "2026-08-19"))
    for number, (rows, published) in enumerate([(ROC_ROWS, "統計至115年8月27日"), (REPRINTED, "統計至115年9月24日")]):
        pdf = tmp_path / f"{number}.pdf"
        write_gazette(str(pdf), rows, published=published)
        assert cli.main([str(pdf), "-o", str(out), "--archive-root", str(tmp_path / "archive"), "--ledger", str(book)]) == 0
        assert json.loads((out / "ledger_outcome.json").read_text(encoding="utf-8"))["unmatched"] == []
        assert len(json.loads((out / "projects.json").read_text(encoding="utf-8"))["projects"]) == len(rows) - 1
