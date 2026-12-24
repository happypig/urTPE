# -*- coding: utf-8 -*-
"""The original value of each patched field (openspec change patched-value-sidecar, board O11 part 1).

Four sources change a value of the gazette: the reader's completion of a cut 地號 cell from another
gazette, the API recovery, the cleanser's `auto_fixes` and the field corrections of the ledger. An
ingest writes what the PDF gave for each of them to `patched_values.json`, beside `projects.json`
and never inside it.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.gazette_fixtures import ROC_ROWS, write_gazette
from urtpe import cli, identity, recovery_pass
from urtpe.cleanse import cleanse
from urtpe.extract import extract_pdf_with_meta, to_raw_records
from urtpe.graph import build_project_graph
from urtpe.ledger import Correction, CorrectionLedger
from urtpe.models import Project, RawRecord
from urtpe.patched_values import FILENAME, build

ROOT = Path(__file__).resolve().parents[1]
META = {"generated_at": "2026-12-24T00:31:00+08:00", "gazette_id": "2026-12-17", "published_date": "2026-12-17"}

ABBREVIATED = "擬訂臺北市中正區河堤段四小段263-19地號等25筆土地都市更新計畫案"
COMPLETED = "擬訂臺北市中正區河堤段四小段263-19地號等25筆土地都市更新事業計畫案"
DEHUI = ("變更臺北市中山區德惠段二小段813-1地號等6筆土地都市更新事業計畫及權利變換計畫案",
         "臺北市中山區德惠段二小段 813-1、814、814-1、814-3、815、816 地號等 6筆土地")
JILIN = ("變更臺北市中山區吉林段四小段676地號1筆土地都市更新事業計畫案", "臺北市中山區吉林段四小段676地號等1筆土地")


def raw(name: str, land: str, date: str = "2017/5/10", district: str = "中山區", recno: int = 7, **kw) -> RawRecord:
    return RawRecord(recno, date, district, name, land, "甲公司", "乙規劃", **kw)


def entries(*records) -> list[dict]:
    return build(list(records), META)["entries"]


def values(entry: dict) -> tuple:
    return entry["field"], entry["original"], entry["new"]


def node_of(record) -> dict:
    return build_project_graph(Project("p", record.recno, [record]), "", "")["nodes"][0]


@pytest.fixture
def ledger(tmp_path):
    def correct(record, *corrections):
        book = CorrectionLedger(tmp_path / "corrections.jsonl")
        for c in corrections:
            book.append(Correction(**{"match_land_core": record.land, "match_iso_date": record.iso_date, "by": "jeffw",
                                      "why": "read in the city's case", "at": "2026-11-13T02:37:51+08:00", **c}))
        return book.apply([record])
    return correct


# ── the cleanser ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("record, expected, note", [
    (raw(ABBREVIATED, "臺北市中正區河堤段四小段 263-19 、263-20 地號等25筆土地", district="中正區"),
     ("case_name", ABBREVIATED, COMPLETED), "案名補事業(都市更新計畫案簡寫)"),
    (raw("擬訂臺北市北投區大業段三小段184-1地號等10筆土地都市更新事業換計畫案", "臺北市北投區大業段三小段184-1地號等10筆土地",
         district="北投區"),
     ("case_name", "擬訂臺北市北投區大業段三小段184-1地號等10筆土地都市更新事業換計畫案",
      "擬訂臺北市北投區大業段三小段184-1地號等10筆土地都市更新事業計畫案"), "案名錯字→事業計畫"),
    (raw("擬訂臺北市松化區敦化段一小段510地號1筆土地都市更新事業計畫案", "臺北市松山區敦化段一小段 510 地號1筆土地",
         district="松化區"),
     ("district", "松化區", "松山區"), "行政區錯字→松山區"),
    (raw("擬訂臺北市內湖區文德段二小段615地號1筆土地都市更新事業計畫案", "臺北市內湖區文德段二小段 1 地號1筆土地",
         district="內湖區"),
     ("parcels", ["1"], ["615"]), "地號欄單筆地號與案名矛盾→依案名"),
])
def test_each_cleansing_fix_keeps_what_the_gazette_printed(record, expected, note):
    clean = cleanse(record)
    [entry] = entries(clean)
    assert values(entry) == expected
    assert (entry["reason"], entry["source"], entry["original_recorded"]) == (note, "auto_fix", True)
    assert entry["date"] == META["generated_at"]  # an ingest makes this patch again each time
    assert node_of(clean)[entry["field"]] == entry["new"]


def test_the_printed_name_is_kept_with_its_spaces():
    """`name_raw` drops them; `raw.tsv` and the city do not."""
    printed = ABBREVIATED.replace("地號等", " 地號等 ")
    [entry] = entries(cleanse(raw(printed, "臺北市中正區河堤段四小段263-19地號等25筆土地", district="中正區")))
    assert values(entry) == ("case_name", printed, COMPLETED)


def test_a_cell_glued_to_the_name_changes_two_fields():
    """編號 1354 (崇仁新村): the 地號 cell is empty and its text ends the 案名."""
    name = "變更臺北市萬華區崇仁新村都市更新事業計畫及權利變換計畫案"
    land = "臺北市萬華區崇仁新村青年段一小段711-3、青年段二小段18地號土地"
    clean = cleanse(raw(name + land, "", district="萬華區"))
    got = {e["field"]: e for e in entries(clean)}
    assert set(got) == {"land", "case_name"}
    assert values(got["land"]) == ("land", "", land) and got["land"]["original_recorded"]
    assert values(got["case_name"]) == ("case_name", name + land, name)


def test_a_fix_note_that_changed_nothing_makes_no_entry():
    """The note is written before the replacement, which needs 土地 in front."""
    clean = cleanse(raw("擬訂臺北市中正區河堤段四小段263-19 地號等25筆都市更新計畫案",
                        "臺北市中正區河堤段四小段263-19地號等25筆土地", district="中正區"))
    assert clean.auto_fixes and entries(clean) == []


def test_a_review_flag_is_no_patch():
    clean = cleanse(raw("擬訂臺北市中山區中山段二小段125地號1筆土地都市更新權利變換計畫案", "臺北市中山區中山段二小段1251筆土地"))
    assert clean.review_flags and entries(clean) == []


# ── the ledger ───────────────────────────────────────────────────────────────

def test_a_correction_finds_its_original_in_the_gazette(ledger):
    """No person supplies it: the ledger has no field for the old value and needs none."""
    clean = cleanse(raw(*JILIN, date="2010/3/25"))
    ledger(clean, dict(field="land_count", to=18, why="case 09703184 names 18", at="2026-11-05T10:09:00+08:00"))
    [entry] = entries(clean)
    assert values(entry) == ("land_count", 1, 18)
    assert (entry["reason"], entry["source"], entry["date"]) == (
        "case 09703184 names 18", "ledger", "2026-11-05T10:09:00+08:00")


def test_a_corrected_date_is_the_date_of_the_key(ledger):
    """德惠813-1: the node holds the corrected day only, so a key with the printed day finds nothing."""
    clean = cleanse(raw(*DEHUI))
    ledger(clean, dict(field="iso_date", to="2018-05-10"), dict(field="implementer", to="丙公司"))
    first, second = entries(clean)
    assert values(first) == ("date", "2017-05-10", "2018-05-10")
    assert {(e["land_core"], e["iso_date"]) for e in (first, second)} == {("中山區德惠段二小段813-1地號等6筆", "2018-05-10")}
    assert ("approval", first["land_core"], first["iso_date"]) == identity.approval(node_of(clean))


def test_a_value_that_the_city_prints_by_now_is_no_patch(ledger):
    clean = cleanse(raw(*DEHUI))
    outcome = ledger(clean, dict(field="land_count", to=6))
    assert len(outcome.applied) == 1 and entries(clean) == []


def test_a_merge_confirmation_changes_no_value(ledger):
    clean = cleanse(raw(*JILIN, date="2010/3/25"))
    ledger(clean, dict(field="", to=None, confirm_merge=True, with_land_core="x", with_iso_date="2008-12-31"))
    assert entries(clean) == []


def test_a_corrected_name_has_the_printed_one_as_its_original(ledger):
    """The cleanser reads 計劃 as 計畫 without a note, so the replaced value is not the printed one."""
    printed = DEHUI[0].replace("計畫", "計劃")
    clean = cleanse(raw(printed, DEHUI[1]))
    ledger(clean, dict(field="name", to="丁"))
    [entry] = entries(clean)
    assert values(entry) == ("case_name", printed, "丁")


def test_two_patches_on_one_field_have_one_original(ledger):
    clean = cleanse(raw(ABBREVIATED, "臺北市中正區河堤段四小段263-19地號等25筆土地", district="中正區"))
    ledger(clean, dict(field="name", to="丁"))
    assert [(e["source"], *values(e)) for e in entries(clean)] == [
        ("auto_fix", "case_name", ABBREVIATED, COMPLETED), ("ledger", "case_name", ABBREVIATED, "丁")]
    assert node_of(clean)["case_name"] == "丁"


# ── the recovery ─────────────────────────────────────────────────────────────

def test_an_empty_date_cell_has_a_known_empty_original():
    """編號 3 of the 2026-10-28 gazette: nothing is printed, which is not the same as not recorded."""
    name = "變更(第二次)臺北市大安區通化段四小段336地號等26筆(原22筆)土地都市更新事業計畫案"

    class Ashx:
        def case_family(self, *_):
            return [{"case_name": name, "api_case_id": "11501034", "case_id": "11501034"}]

        def case_top(self, _):
            return {"uro_chk_date": "2026-10-15T00:00:00"}

    row = {"recno": "3", "date": "", "district": "大安區", "name": name, "land": "臺北市大安區通化段四小段336地號等26筆土地",
           "implementer": "甲", "planner": "乙", "source_fault": "truncated_date_cell", "fault_cause": "empty_date_cell"}
    outcome = recovery_pass.recover_marked_rows([row], Ashx(), object())
    clean = cleanse(to_raw_records(outcome.recovered)[0])
    [entry] = entries(clean)
    assert values(entry) == ("date", "", "2026-10-15")
    assert entry["original_recorded"] and entry["source"] == "recovery" and "11501034" in entry["reason"]
    assert entry["iso_date"] == "2026-10-15" == node_of(clean)["date"]


def test_recovered_cells_through_the_pipeline(tmp_path, monkeypatch):
    """The 15 cut rows of the acceptance gazette: an entry where the cell changed, none where it did not."""
    from tests.fixtures_recovery import build_fixture_pdf
    from tests.test_recovery_acceptance import FakeAshx, FakeGeo

    monkeypatch.setattr(recovery_pass, "default_clients", lambda: (FakeAshx(), FakeGeo()))
    seen = {}
    real = recovery_pass.recover_marked_rows

    def spy(marked, *a, **kw):
        seen["printed"] = {r["recno"]: r["land"] for r in marked}
        seen["outcome"] = real(marked, *a, **kw)
        return seen["outcome"]

    monkeypatch.setattr(recovery_pass, "recover_marked_rows", spy)
    pdf, out = build_fixture_pdf(str(tmp_path / "gazette.pdf")), tmp_path / "out"
    out.mkdir()
    assert cli.main([pdf, "-o", str(out), "--recover-truncated", "--archive-root", str(tmp_path / "archive"),
                     "--ledger", str(tmp_path / "none.jsonl")]) == 0
    nodes = [n for p in json.loads((out / "projects.json").read_text(encoding="utf-8"))["projects"] for n in p["nodes"]]
    recovered = [n for n in nodes if n.get("recovery")]
    changed = {(identity.approval(n)[1:], seen["printed"][str(n["recno"])], n["land"]) for n in recovered
               if n["land"] != seen["printed"][str(n["recno"])]}
    doc = json.loads((out / FILENAME).read_text(encoding="utf-8"))
    assert 0 < len(changed) < len(recovered) == 15
    assert {((e["land_core"], e["iso_date"]), e["original"], e["new"]) for e in doc["entries"]} == changed
    assert {(e["field"], e["source"]) for e in doc["entries"]} == {("land", "recovery")}
    hulin = next(e for e in doc["entries"] if "虎林段四小段38地號等138筆" in e["land_core"])
    assert "GIS tail" in hulin["reason"] and "gis.uro.taipei" in hulin["reason"]
    # the provenance on the node is what it was: nothing of the sidecar reaches the payload
    assert all(set(n["recovery"]) == {"cases", "api_cases", "endpoint", "date_result", "date_field", "list_source", "flags"}
               for n in recovered)


# ── the completion from another gazette ─────────────────────────────────────

CUT = "臺北市士林區測試段一小段 501、502、503、547(部分)"
WHOLE = "臺北市士林區測試段一小段 501、502、503、547(部分)、548、549、550、551地號等8筆土地"
CUT_NAME = "擬訂臺北市士林區測試段一小段501地號等8筆土地都市更新事業計畫案"
CANDIDATE = {"recno": "900", "district": "士林區", "name": CUT_NAME, "land": WHOLE, "section": "測試段一小段",
             "parcel_count": 8, "gazette_id": "2026-08-11"}


def read(tmp_path, *rows):
    pdf = tmp_path / "cut.pdf"
    write_gazette(str(pdf), rows, paginate=False)
    return extract_pdf_with_meta(str(pdf), corpus=[dict(CANDIDATE)], retain_truncated=True)[0]


def test_a_cell_completed_from_another_gazette_keeps_the_cut_text(tmp_path):
    rows = read(tmp_path, (1, "115/8/27", "士林區", CUT_NAME, CUT, "甲公司", "乙顧問"), ROC_ROWS[1])
    completed, printed = [cleanse(r) for r in to_raw_records(rows)]
    [entry] = entries(completed, printed)
    assert values(entry) == ("land", CUT, WHOLE) and entry["original_recorded"]
    assert entry["source"] == "completion" and "2026-08-11" in entry["reason"]
    assert node_of(completed)["land"] == WHOLE
    assert "patches" not in rows[1]  # a row that the city printed whole is read as before


def test_a_recovery_keeps_the_completion_before_it(tmp_path):
    """One row with a cut 地號 cell and an empty date cell: two sources, two entries."""
    [row] = read(tmp_path, (1, "", "士林區", CUT_NAME, CUT, "甲公司", "乙顧問"))
    assert row["source_fault"] == "truncated_date_cell"

    class Ashx:
        def case_family(self, *_):
            return [{"case_name": CUT_NAME, "api_case_id": "11501034", "case_id": "11501034"}]

        def case_top(self, _):
            return {"uro_chk_date": "2026-08-20T00:00:00"}

    [recovered] = recovery_pass.recover_marked_rows([row], Ashx(), object()).recovered
    assert [(e["source"], *values(e)) for e in entries(cleanse(to_raw_records([recovered])[0]))] == [
        ("completion", "land", CUT, WHOLE), ("recovery", "date", "", "2026-08-20")]


# ── the document ─────────────────────────────────────────────────────────────

def test_a_key_that_two_approvals_share_says_so():
    """民生134-6: 擬訂 and 變更 have one land core and one day. The 案名 tells them apart."""
    land = "臺北市松山區民生段134-6地號等5筆土地"
    a = cleanse(raw("擬訂臺北市松山區民生段134-6地號等5筆土地都市更新計畫案", land, date="2017/8/24", district="松山區", recno=1))
    b = cleanse(raw("變更臺北市松山區民生段134-6地號等5筆土地都市更新事業計畫案", land, date="2017/8/24", district="松山區", recno=2))
    [entry] = entries(a, b)
    assert entry["key_records"] == 2 and entry["case_name"] == a.name != b.name
    assert entries(a)[0]["key_records"] == 1


def test_no_entry_holds_a_position_in_the_gazette(ledger):
    clean = cleanse(raw(*DEHUI, recno=986))
    ledger(clean, dict(field="iso_date", to="2018-05-10"))
    [entry] = entries(clean)
    assert set(entry) == {"land_core", "iso_date", "case_name", "key_records", "field", "original", "original_recorded",
                          "new", "reason", "source", "date"}
    assert 986 not in entry.values()


def test_an_original_that_nobody_recorded_is_stated_and_not_inferred():
    """A later rule can note a fix and forget the change; `name_raw` must not stand in for it."""
    clean = cleanse(raw(*DEHUI))
    clean.auto_fixes.append("a later rule")
    [entry] = entries(clean)
    assert entry["original_recorded"] is False
    assert (entry["field"], entry["original"], entry["new"], entry["reason"]) == (None, None, None, "a later rule")


def test_the_document_names_its_dataset_and_what_it_covers():
    doc = build([cleanse(raw(*DEHUI))], META)
    assert doc["entries"] == []
    assert {k: doc[k] for k in META} == META
    assert doc["covers"] == ["completion", "recovery", "auto_fix", "ledger"]


# ── the CLI ──────────────────────────────────────────────────────────────────

@pytest.fixture
def ingest(tmp_path):
    """Ingest rows into one output tree with a private archive and ledger."""
    out = tmp_path / "out"
    out.mkdir()

    def run(rows, published, *flags):
        pdf = tmp_path / f"{len(rows)}.pdf"
        write_gazette(str(pdf), rows, published=published)
        return cli.main([str(pdf), "-o", str(out), "--archive-root", str(tmp_path / "archive"),
                         "--ledger", str(tmp_path / "corrections.jsonl"), *flags])
    run.out = out
    return run


def patched_rows():
    rows = [list(r) for r in ROC_ROWS]
    rows[0][3] = rows[0][3].replace("事業計畫及權利變換計畫案", "計畫案")
    return [tuple(r) for r in rows]


@pytest.mark.parametrize("flags", [(), ("--no-tsv",)])
def test_an_ingest_writes_the_file_beside_the_payload(ingest, flags):
    assert ingest(patched_rows(), "統計至115年8月27日", *flags) == 0
    doc = json.loads((ingest.out / FILENAME).read_text(encoding="utf-8"))
    payload = json.loads((ingest.out / "projects.json").read_text(encoding="utf-8"))
    [entry] = doc["entries"]
    assert entry["field"] == "case_name" and entry["original"] == patched_rows()[0][3]
    assert (doc["generated_at"], doc["published_date"]) == (payload["generated_at"], payload["published_date"])


def test_an_ingest_completes_a_cell_from_the_archive(ingest):
    """The cut row of the second gazette is whole in the first one, as on 2026-11-25."""
    row = (1, "115/8/27", "士林區", CUT_NAME, WHOLE, "甲公司", "乙顧問")

    def node(name=CUT_NAME):
        payload = json.loads((ingest.out / "projects.json").read_text(encoding="utf-8"))
        return next(n for p in payload["projects"] for n in p["nodes"] if n["case_name"] == name)

    assert ingest([row, *ROC_ROWS[1:]], "統計至115年8月27日") == 0
    whole = node()["land"]  # as the first PDF gives it: a wrapped cell loses the space at the break
    assert whole.replace(" ", "") == WHOLE.replace(" ", "")
    assert json.loads((ingest.out / FILENAME).read_text(encoding="utf-8"))["entries"] == []
    assert ingest([(*row[:4], CUT, *row[5:]), *ROC_ROWS[1:]], "統計至115年9月24日") == 0
    [entry] = json.loads((ingest.out / FILENAME).read_text(encoding="utf-8"))["entries"]
    assert (*values(entry), entry["source"]) == ("land", CUT, whole, "completion")
    assert identity.approval(node())[1:] == (entry["land_core"], entry["iso_date"])
    assert node()["land"] == whole and "patches" not in node()


def test_a_rebuild_from_the_payload_keeps_the_file(ingest, tmp_path):
    """The sweep and the repairs rebuild so. They read no PDF, so they know no original."""
    assert ingest(patched_rows(), "統計至115年8月27日", "--viewer", str(tmp_path / "viewer")) == 0
    before = (ingest.out / FILENAME).read_bytes()
    js = str(tmp_path / "viewer" / "projects.data.js")
    assert cli.main(["--from-js", js, "-o", str(ingest.out)]) == 0
    assert (ingest.out / FILENAME).read_bytes() == before
    stamp = json.loads((ingest.out / "projects.json").read_text(encoding="utf-8"))["generated_at"]
    assert stamp == json.loads(before)["generated_at"]  # still the same dataset, and a reader can see it

    other = tmp_path / "other"
    other.mkdir()
    assert cli.main(["--from-js", js, "-o", str(other)]) == 0
    assert (other / "projects.json").exists() and not (other / FILENAME).exists()


def test_a_blocked_ingest_keeps_the_file(ingest):
    assert ingest(patched_rows(), "統計至115年8月27日") == 0
    before = (ingest.out / FILENAME).read_bytes()
    with pytest.raises(SystemExit) as stop:  # the list shrank
        ingest(patched_rows()[:-1], "統計至115年9月24日")
    assert stop.value.code == 2 and (ingest.out / FILENAME).read_bytes() == before


def test_git_ignores_the_file_and_no_publisher_owns_it():
    from scripts import publish_emission
    from urtpe import cycle

    path = f"data/{FILENAME}"
    assert subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT).returncode == 0
    assert path not in cycle.OWNED_PATHS and path not in publish_emission.OWNED_PATHS
