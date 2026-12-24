# -*- coding: utf-8 -*-
"""A correction that matched no row is named on the status page (openspec change unmatched-ledger-warning).

The gazette of 2026-12-09 prints one 地號 cell in full that the ledger holds as cut text. The confirmed merge of
萬隆519 and 萬隆623 matched nothing from then on, the ingest printed it, and nobody read that output for a week.
An ingest now keeps the outcome beside the dataset, and the page reads it.
"""
from __future__ import annotations

import html as _html
import json
import re
from pathlib import Path

import pytest

from scripts import cycle_status as cs
from tests.gazette_fixtures import ROC_ROWS, write_gazette
from urtpe import cli, cycle, ledger as ledger_mod
from urtpe.cleanse import cleanse
from urtpe.ledger import Correction, CorrectionLedger
from urtpe.models import RawRecord

ROOT = Path(__file__).resolve().parents[1]
NAME = "ledger_outcome.json"
META = {"generated_at": "2026-12-16T00:45:10+08:00", "gazette_id": "2026-12-09", "published_date": "2026-12-09"}
WHOLE, OTHER = "臺北市文山區萬隆段二小段519、520、521地號等56筆土地", "臺北市文山區萬隆段二小段623地號等8筆土地"
CUT = "臺北市文山區萬隆段二小段519、520、"


def rec(recno, land, iso="2013-02-07"):
    return cleanse(RawRecord(recno, iso.replace("-", "/"), "文山區", "擬訂" + land + "都市更新事業計畫案", land, "甲公司", "乙規劃"))


def fix(land=WHOLE, iso="2013-02-07", **kw):
    return Correction(**{"match_land_core": land, "match_iso_date": iso, "field": "land_count", "to": 56, "why": "read in the case",
                         "by": "a person", "at": "2026-11-10T10:00:00+08:00", **kw})


def join(land=CUT, other=OTHER, **kw):
    return fix(land, **{"field": "", "to": None, "confirm_merge": True, "with_land_core": other, "with_iso_date": "2010-05-06",
                        "why": "one unit, 09611281 names both", **kw})


@pytest.fixture
def apply(tmp_path):
    def run(records, *corrections):
        book = CorrectionLedger(tmp_path / "corrections.jsonl")
        for c in corrections:
            book.append(c)
        return book.apply(records)
    return run


def listed(outcome):
    return ledger_mod.outcome_document(outcome, META)["unmatched"]


# ── the outcome of the ledger ────────────────────────────────────────────────

def test_a_confirmation_says_which_of_its_rows_is_lost(apply):
    [entry] = listed(apply([rec(1221, WHOLE), rec(1290, OTHER, "2010-05-06")], join()))
    assert entry["kind"] == "confirm_merge" and entry["why"] == "one unit, 09611281 names both"
    assert entry["keys"] == [{"land": CUT, "iso_date": "2013-02-07", "rows": 0}, {"land": OTHER, "iso_date": "2010-05-06", "rows": 1}]


def test_a_correction_that_matches_nothing_is_listed_with_what_it_does(apply):
    [entry] = listed(apply([rec(1, WHOLE)], fix(CUT)))
    assert (entry["kind"], entry["field"], entry["to"]) == ("correction", "land_count", 56)
    assert entry["keys"] == [{"land": CUT, "iso_date": "2013-02-07", "rows": 0}]
    assert "1221" not in json.dumps(entry)


def test_an_ambiguous_key_is_listed_with_its_two_rows(apply):
    [entry] = listed(apply([rec(1, WHOLE), rec(2, WHOLE), rec(3, OTHER, "2010-05-06")], join(WHOLE)))
    assert [k["rows"] for k in entry["keys"]] == [2, 1]


def test_an_applied_a_removed_and_a_superseded_entry_are_not_listed(apply):
    old = join()
    outcome = apply([rec(1221, WHOLE), rec(1290, OTHER, "2010-05-06")], old, join(WHOLE, supersedes=old.describe()),
                    fix(), fix("臺北市某處1地號", field="", to=None, accept_removal=True))
    doc = ledger_mod.outcome_document(outcome, META)
    assert (doc["applied"], doc["superseded"], doc["unmatched"]) == (2, 1, [])


def test_the_printed_report_does_not_change(apply):
    outcome = apply([rec(1, OTHER, "2010-05-06")], join(), fix(CUT))
    assert outcome.report().splitlines()[1:] == [
        "unmatched corrections: 2",
        f"  - unmatched: {join().describe()} [a named record matches no record in this gazette]",
        f"  - unmatched: {fix(CUT).describe()}"]


def test_the_document_names_its_dataset(apply):
    doc = ledger_mod.outcome_document(apply([rec(1, WHOLE)], fix()), META)
    assert {k: doc[k] for k in META} == META
    assert (doc["ledger_applied"], doc["applied"], doc["unmatched"]) == (True, 1, [])


def test_a_ledger_that_was_switched_off_is_not_a_ledger_with_nothing_to_say():
    doc = ledger_mod.outcome_document(None, META)
    assert (doc["ledger_applied"], doc["applied"], doc["unmatched"]) == (False, 0, [])


# ── the ingest ───────────────────────────────────────────────────────────────

LAST = "臺北市中正區永昌段三小段159、161、162地號等113筆土地"      # row 5, 2026-08-11
FIRST = "臺北市北投區立農段五小段163-2、171-2、172、173地號等4筆土地"  # row 4, 2026-08-19


@pytest.fixture
def ingest(tmp_path):
    out, book = tmp_path / "out", tmp_path / "corrections.jsonl"
    out.mkdir()
    CorrectionLedger(book).append(fix(LAST, "2026-08-11", confirm_merge=True, field="", to=None,
                                      with_land_core=FIRST, with_iso_date="2026-08-19"))

    def run(rows, published, *flags, ledger=str(book)):
        pdf = tmp_path / ("%s.pdf" % abs(hash((published, len(rows)))))
        write_gazette(str(pdf), rows, published=published)
        return cli.main([str(pdf), "-o", str(out), "--archive-root", str(tmp_path / "archive"), "--ledger", ledger, *flags])
    run.out = out
    run.record = lambda: json.loads((out / NAME).read_text(encoding="utf-8"))
    run.payload = lambda: json.loads((out / "projects.json").read_text(encoding="utf-8"))
    return run


AUGUST, SEPTEMBER = "統計至115年8月27日", "統計至115年9月24日"


def reprinted():
    """The same five rows, but the cell of the last one has a parcel more."""
    return [*ROC_ROWS[:-1], (*ROC_ROWS[-1][:4], LAST.replace("162", "162、163"), *ROC_ROWS[-1][5:])]


@pytest.mark.parametrize("flags", [(), ("--no-tsv",)])
def test_an_ingest_writes_the_record_of_its_own_dataset(ingest, flags):
    assert ingest(ROC_ROWS, AUGUST, *flags) == 0
    doc, payload = ingest.record(), ingest.payload()
    assert (doc["ledger_applied"], doc["applied"], doc["unmatched"]) == (True, 1, [])
    assert (doc["generated_at"], doc["published_date"]) == (payload["generated_at"], payload["published_date"])
    assert "ledger" not in json.dumps(payload)


def test_a_cell_that_the_city_prints_in_another_way_is_named(ingest):
    """2026-12-09: nothing failed, and one unit was two projects."""
    assert ingest(ROC_ROWS, AUGUST) == 0
    before = len(ingest.payload()["projects"])
    assert ingest(reprinted(), SEPTEMBER) == 0
    [entry] = ingest.record()["unmatched"]
    assert [k["rows"] for k in entry["keys"]] == [0, 1]
    assert len(ingest.payload()["projects"]) == before + 1
    assert _names(cs.render([], NOW, ledger_record=ingest.record())) == [LAST, FIRST]


def test_a_rebuild_from_the_payload_keeps_the_record(ingest, tmp_path):
    """The sweep and the repairs rebuild so. They read no PDF and apply no ledger."""
    assert ingest(reprinted(), AUGUST, "--viewer", str(tmp_path / "viewer")) == 0
    before = (ingest.out / NAME).read_bytes()
    assert json.loads(before)["unmatched"]
    js = str(tmp_path / "viewer" / "projects.data.js")
    assert cli.main(["--from-js", js, "-o", str(ingest.out)]) == 0
    assert (ingest.out / NAME).read_bytes() == before
    assert ingest.payload()["generated_at"] == json.loads(before)["generated_at"]

    other = tmp_path / "other"
    other.mkdir()
    assert cli.main(["--from-js", js, "-o", str(other)]) == 0
    assert (other / "projects.json").exists() and not (other / NAME).exists()


def test_a_refused_ingest_keeps_the_record(ingest):
    assert ingest(ROC_ROWS, AUGUST) == 0
    before = (ingest.out / NAME).read_bytes()
    with pytest.raises(SystemExit) as stop:  # the list shrank, and the lost row is one of the entry
        ingest(ROC_ROWS[:-1], SEPTEMBER)
    assert stop.value.code == 2 and (ingest.out / NAME).read_bytes() == before


def test_an_ingest_without_the_ledger_replaces_the_record(ingest):
    assert ingest(ROC_ROWS, AUGUST) == 0 and ingest.record()["ledger_applied"]
    assert ingest(ROC_ROWS, AUGUST, ledger="") == 0
    assert ingest.record()["ledger_applied"] is False


def test_git_ignores_the_record_and_no_publisher_owns_it():
    from scripts import publish_emission, publish_release_diff
    rules = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
    assert "data/*" in rules and not [r for r in rules if r.startswith("!") and NAME in r]
    for owned in (cycle.OWNED_PATHS, publish_emission.OWNED_PATHS, publish_release_diff.OWNED_PATHS):
        assert f"data/{NAME}" not in owned


# ── the page ─────────────────────────────────────────────────────────────────

NOW = "2026-12-24T07:00:00+08:00"
LOST = {"kind": "confirm_merge", "field": "", "to": None, "why": "one unit", "at": "2026-11-10T10:00:00+08:00",
        "keys": [{"land": CUT, "iso_date": "2013-02-07", "rows": 0}, {"land": OTHER, "iso_date": "2010-05-06", "rows": 1}]}
UNSET = {"kind": "correction", "field": "stage", "to": "變更", "why": "the case says 變更", "at": "2026-11-13T02:00:00+08:00",
         "keys": [{"land": WHOLE, "iso_date": "2013-02-07", "rows": 0}]}


def _record(*entries, **kw):
    return {"schema_version": 1, **META, "ledger_applied": True, "applied": 14, "superseded": 1, "unmatched": list(entries), **kw}


def _part(html):
    """The part of the page about the ledger, as a reader sees it, and whether it warns."""
    found = re.search(r'<div id="ledger" class="([^"]*)">(.*?)</div>', html, re.S)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", found.group(2)))), "show" in found.group(1).split()


def _names(html):
    return [_html.unescape(x) for x in re.findall(r'<code class="land">(.*?)</code>', html, re.S)]


def _without(html):
    return re.sub(r'<div id="ledger" .*?</div>', "", html, flags=re.S)


def test_the_page_names_a_confirmation_that_lost_a_row():
    html = cs.render([], NOW, ledger_record=_record(LOST))
    text, warns = _part(html)
    assert warns and "1 筆" in text and "one unit" in text
    assert _names(html) == [CUT, OTHER]
    assert re.search(r"2013-02-07.*?對應 0 列.*?2010-05-06.*?對應 1 列", text)
    assert "2026-12-09" in text and META["generated_at"] in text and "下一次匯入" in text


def test_the_page_names_every_entry_and_what_it_does():
    text, warns = _part(cs.render([], NOW, ledger_record=_record(LOST, UNSET)))
    assert warns and "2 筆" in text and "stage" in text and "變更" in text and "the case says 變更" in text


def test_a_ledger_with_every_entry_applied_does_not_warn():
    text, warns = _part(cs.render([], NOW, ledger_record=_record()))
    assert not warns and "14 筆" in text and "2026-12-09" in text


def test_the_page_warns_when_the_ledger_was_switched_off():
    text, warns = _part(cs.render([], NOW, ledger_record=_record(ledger_applied=False, applied=0)))
    assert warns and "沒有套用" in text and "全部" not in text


@pytest.mark.parametrize("content", [None, "", "{not json", "[]", "7", "{}", '{"unmatched": {}, "ledger_applied": true}',
                                     '{"unmatched": [], "applied": 3}'])
def test_no_record_is_not_every_entry_matched(tmp_path, content):
    path = tmp_path / NAME
    if content is not None:
        path.write_text(content, encoding="utf-8")
    html = cs.render([], NOW, ledger_record=cs.read_ledger_record(path))
    text, warns = _part(html)
    assert not warns and "沒有" in text and "紀錄" in text and "全部" not in text
    assert html.rstrip().endswith("</html>")


@pytest.mark.parametrize("entry", ["text", None, {}, {"keys": 3}, {"keys": [None, "x", {}]}])
def test_a_damaged_entry_still_counts_and_the_page_renders(tmp_path, entry):
    """Leaving it out would read as one correction fewer that is lost."""
    path = tmp_path / NAME
    path.write_text(json.dumps(_record(LOST, entry)), encoding="utf-8")
    html = cs.render([], NOW, ledger_record=cs.read_ledger_record(path))
    text, warns = _part(html)
    assert warns and "2 筆" in text and html.count('<li class="ledger-entry">') == 2


def test_text_of_the_ledger_is_shown_as_text():
    html = cs.render([], NOW, ledger_record=_record({**LOST, "why": "<img src=x onerror=1>"}, gazette_id="<b>"))
    assert "<img" not in html and "<b>" not in html and "<img src=x onerror=1>" in _part(html)[0]


def test_the_rest_of_the_page_is_as_it_was():
    runs = [cycle.make_record("2026-12-24T00:30:00+08:00", {"gazette": "unchanged", "p168": "failed"}, "nothing_new")]
    pages = [cs.render(runs, NOW, ledger_record=r) for r in (None, _record(), _record(LOST))]
    assert len(set(pages)) == 3 and len({_without(p) for p in pages}) == 1


def test_it_stands_in_the_part_of_the_cycle():
    html = cs.render([], NOW, ledger_record=_record(LOST))
    places = [html.index(x) for x in ("<h1>", 'id="ledger"', 'class="run-table', 'id="new-cases"', 'id="pending"', 'id="sweep"')]
    assert places == sorted(places)


def test_the_page_makes_no_external_request():
    html = cs.render([], NOW, ledger_record=_record(LOST))
    assert not re.search(r"(?:src|href)\s*=|@import|url\(", html)


def test_only_the_page_is_written(tmp_path):
    root, data = tmp_path / "gazettes", tmp_path / "data"
    root.mkdir(), data.mkdir()
    (data / NAME).write_text(json.dumps(_record(LOST), ensure_ascii=False), encoding="utf-8")
    before = (data / NAME).read_bytes()
    page = cs.write_page(root, now_iso=NOW, ledger_record=data / NAME)
    assert _part(page.read_text(encoding="utf-8"))[1]
    assert (data / NAME).read_bytes() == before
    assert sorted(p.name for p in tmp_path.rglob("*") if p.is_file()) == sorted([cs.PAGE_NAME, NAME])


def test_the_call_of_the_coordinator_shows_it(tmp_path, monkeypatch):
    """`run_cycle.py` passes the archive root and no more."""
    path = tmp_path / NAME
    path.write_text(json.dumps(_record(LOST)), encoding="utf-8")
    assert cs.LEDGER_RECORD == ROOT / "data" / ledger_mod.OUTCOME_FILENAME == ROOT / "data" / NAME
    monkeypatch.setattr(cs, "LEDGER_RECORD", path)
    assert _part(cs.write_page(tmp_path).read_text(encoding="utf-8"))[1]
