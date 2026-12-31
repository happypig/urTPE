# -*- coding: utf-8 -*-
"""The patched values in a file that the page can load (openspec patched-values-on-the-page, board step 20b, part 1).

An ingest writes `viewer/patched_values.data.js` from the entries of `data/patched_values.json`, without our notes, and
the emission publisher commits it with the payload. The page draws its marks from it (`test_patched_values_marks.py`).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.gazette_fixtures import ROC_ROWS, write_gazette
from tests.test_patched_values import ABBREVIATED, COMPLETED, DEHUI, META, patched_rows, raw
from urtpe import cli
from urtpe.cleanse import cleanse
from urtpe.ledger import Correction, CorrectionLedger
from urtpe.lock import SingleWriterLock
from urtpe.models import Patch
from urtpe.patched_values import FILENAME, build

ROOT = Path(__file__).resolve().parents[1]
PAGE_FILE = "patched_values.data.js"
SCRIPT = ROOT / "scripts" / "write_patched_values_js.py"
FIELDS = {"case_name", "date", "field", "source", "original", "original_recorded", "new"}
NOTE = "user-confirmed, see docs/inspection-batchD.md"


def published(*records) -> list[dict]:
    from urtpe.patched_values import for_page
    return for_page(build(list(records), META))["entries"]


def read_js(path: Path) -> dict:
    """The way the page reads it: one assignment to one global."""
    match = re.fullmatch(r"window\.PATCHED_VALUES = (\{.*\});\n", path.read_text(encoding="utf-8"), re.S)
    assert match, "the file is not one assignment"
    return json.loads(match.group(1))


def payload_of(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


# ── the entries ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("source, field, before, new", [
    ("completion", "land", "士林區測試段 501、502、", "士林區測試段 501、502、503地號等3筆土地"),
    ("recovery", "date", "", "2026-10-15"),
    ("auto_fix", "parcels", ["1"], ["615"]),
    ("ledger", "land_count", 1, 18),
])
def test_each_source_gives_the_old_value_and_the_new_one_and_no_note(source, field, before, new):
    record = cleanse(raw(*DEHUI))
    record.patches.append(Patch(field=field, original=before, before=before, new=new, reason=NOTE, source=source, date="2026-11-05"))
    [entry] = published(record)
    assert entry == {"case_name": record.name, "date": record.iso_date, "field": field, "source": source,
                     "original": before, "original_recorded": True, "new": new}


def test_the_internal_number_of_the_stage_is_left_out_and_every_other_field_stays():
    record = cleanse(raw(*DEHUI))
    for field, before, new in (("stage", "擬訂", "變更"), ("stage_index", 0, 1), ("a_later_field", "a", "b")):
        record.patches.append(Patch(field=field, original=before, before=before, new=new, reason=NOTE, source="ledger", date=""))
    assert [e["field"] for e in published(record)] == ["stage", "a_later_field"]


def test_the_steps_of_one_field_keep_their_order():
    record = cleanse(raw(ABBREVIATED, "臺北市中正區河堤段四小段263-19地號等25筆土地", district="中正區"))
    record.patches.append(Patch(field="case_name", original=COMPLETED, before=COMPLETED, new="丁", reason=NOTE, source="ledger", date=""))
    assert [(e["source"], e["original"], e["new"]) for e in published(record)] == [
        ("auto_fix", ABBREVIATED, COMPLETED), ("ledger", ABBREVIATED, "丁")]


def test_an_original_that_nobody_recorded_stays_an_entry_without_a_value():
    record = cleanse(raw(*DEHUI))
    record.auto_fixes.append("a later rule")
    [entry] = published(record)
    assert (entry["original_recorded"], entry["field"], entry["original"], entry["new"]) == (False, None, None, None)
    assert "a later rule" not in entry.values()


def test_the_document_names_its_dataset_and_can_be_empty():
    from urtpe.patched_values import for_page
    doc = for_page(build([cleanse(raw(*DEHUI))], META))
    assert doc == {"schema_version": 1, "generated_at": META["generated_at"], "published_date": META["published_date"], "entries": []}


# ── the CLI ──────────────────────────────────────────────────────────────────

@pytest.fixture
def tree(tmp_path):
    """A tree like the repository: `data/`, `viewer/` with a page, and a private archive and ledger."""
    (tmp_path / "data").mkdir()
    (tmp_path / "viewer").mkdir()
    (tmp_path / "viewer" / "index.html").write_text('<script src="projects.data.js?v=x"></script>', encoding="utf-8")
    return tmp_path


def ingest(tree: Path, *flags, rows=None, day="統計至115年8月27日") -> int:
    rows = patched_rows() if rows is None else rows
    write_gazette(str(tree / "g.pdf"), rows, published=day)
    return cli.main([str(tree / "g.pdf"), "-o", str(tree / "data"), "--archive-root", str(tree / "archive"),
                     "--ledger", str(tree / "corrections.jsonl"), *flags])


def test_an_ingest_writes_the_file_beside_the_payload_of_the_viewer(tree):
    """The scheduled ingest names the viewer; an ingest by hand can leave it out (`_repo_viewer_dir`)."""
    assert ingest(tree) == 0
    doc, payload = read_js(tree / "viewer" / PAGE_FILE), payload_of(tree / "viewer" / "projects.data.js")
    assert (doc["generated_at"], doc["published_date"]) == (payload["generated_at"], payload["published_date"])
    [entry] = doc["entries"]
    assert set(entry) == FIELDS and entry["original"] == patched_rows()[0][3] and entry["source"] == "auto_fix"
    [node] = [n for p in payload["projects"] for n in p["nodes"] if (n["case_name"], n["date"]) == (entry["case_name"], entry["date"])]
    assert node[entry["field"]] == entry["new"]
    # the payload stays what the dataset is: the patched values have a file of their own (O-D7)
    assert payload == json.loads((tree / "data" / "projects.json").read_text(encoding="utf-8"))
    other = tree / "elsewhere"
    assert ingest(tree, "--viewer", str(other)) == 0
    assert read_js(other / PAGE_FILE)["entries"] == doc["entries"]


def test_a_gazette_without_a_patch_gives_an_empty_list(tree):
    assert ingest(tree, rows=ROC_ROWS) == 0
    assert read_js(tree / "viewer" / PAGE_FILE)["entries"] == []


def test_no_note_of_the_ledger_is_published(tree):
    """The notes hold paths and names that are for us. The sidecar keeps them; the published file has the values."""
    assert ingest(tree) == 0
    header, first = (tree / "data" / "clean.tsv").read_text(encoding="utf-8").splitlines()[:2]
    row = dict(zip(header.split("\t"), first.split("\t")))
    CorrectionLedger(tree / "corrections.jsonl").append(Correction(
        match_land_core=row["land"], match_iso_date=row["iso_date"], field="implementer", to="丁公司", by="jeffw",
        why=NOTE, at="2026-11-05T10:09:00+08:00"))
    assert ingest(tree) == 0
    assert NOTE in (tree / "data" / FILENAME).read_text(encoding="utf-8"), "the correction did not apply"
    text = (tree / "viewer" / PAGE_FILE).read_text(encoding="utf-8")
    assert "丁公司" in text and NOTE not in text and "reason" not in text


def test_a_commit_shows_which_value_changed(tree):
    """One entry on each line, and LF: Git and the site must see the same bytes on every machine."""
    rows = patched_rows()
    rows[1] = (*rows[1][:3], rows[1][3].replace("事業計畫", "計畫", 1), *rows[1][4:])
    assert ingest(tree, rows=rows) == 0
    data = (tree / "viewer" / PAGE_FILE).read_bytes()
    count = len(read_js(tree / "viewer" / PAGE_FILE)["entries"])
    assert count and b"\r" not in data
    assert sum(1 for line in data.decode("utf-8").splitlines() if '"case_name"' in line) == count


def test_a_rebuild_keeps_the_file_and_makes_none(tree):
    """The sweep and the repairs read no PDF. A rebuild keeps `generated_at`, so the file still fits."""
    assert ingest(tree) == 0
    page, js = tree / "viewer" / PAGE_FILE, tree / "viewer" / "projects.data.js"
    before = page.read_bytes()
    rebuild = ["--from-js", str(js), "-o", str(tree / "data"), "--viewer", str(tree / "viewer")]
    assert cli.main(rebuild) == 0
    assert page.read_bytes() == before and read_js(page)["generated_at"] == payload_of(js)["generated_at"]
    other = tree / "other"
    other.mkdir()
    assert cli.main(["--from-js", str(js), "-o", str(other), "--viewer", str(other)]) == 0
    assert (other / "projects.data.js").exists() and not (other / PAGE_FILE).exists()


def test_a_refused_ingest_keeps_the_file(tree):
    assert ingest(tree) == 0
    before = (tree / "viewer" / PAGE_FILE).read_bytes()
    with pytest.raises(SystemExit) as stop:  # the list shrank
        ingest(tree, rows=patched_rows()[:-1], day="統計至115年9月24日")
    assert stop.value.code == 2 and (tree / "viewer" / PAGE_FILE).read_bytes() == before


# ── the command ──────────────────────────────────────────────────────────────

def command(tree: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), "--data", str(tree / "data"), "--viewer", str(tree / "viewer")],
                          capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def test_the_command_writes_what_the_ingest_writes(tree):
    """For the first file: the live record is older than this code."""
    assert ingest(tree) == 0
    page = tree / "viewer" / PAGE_FILE
    before = page.read_bytes()
    index = (tree / "viewer" / "index.html").read_bytes()
    page.unlink()
    done = command(tree)
    assert done.returncode == 0, done.stderr
    assert page.read_bytes() == before and (tree / "viewer" / "index.html").read_bytes() == index
    assert "commit" in done.stdout  # an uncommitted owned path stops the next gazette


@pytest.mark.parametrize("fault", ["missing", "damaged", "no entries", "another ingest", "no payload"])
def test_the_command_refuses_a_record_that_it_cannot_trust(tree, fault):
    assert ingest(tree) == 0
    sidecar, page = tree / "data" / FILENAME, tree / "viewer" / PAGE_FILE
    page.write_text("the old file", encoding="utf-8")
    doc = json.loads(sidecar.read_text(encoding="utf-8"))
    if fault == "missing":
        sidecar.unlink()
    elif fault == "damaged":
        sidecar.write_text(sidecar.read_text(encoding="utf-8")[:80], encoding="utf-8")
    elif fault == "no entries":
        sidecar.write_text(json.dumps({k: v for k, v in doc.items() if k != "entries"}), encoding="utf-8")
    elif fault == "another ingest":
        sidecar.write_text(json.dumps({**doc, "generated_at": "2020-01-01T00:00:00+08:00"}), encoding="utf-8")
    else:
        (tree / "viewer" / "projects.data.js").unlink()
    done = command(tree)
    assert done.returncode == 2 and "Traceback" not in done.stderr and "[ERROR]" in done.stderr
    if fault == "another ingest":
        assert "2020-01-01" in done.stderr and doc["generated_at"] in done.stderr
    assert page.read_text(encoding="utf-8") == "the old file"


def test_the_command_writes_the_new_version_into_the_page(tree):
    """Without that a browser keeps the old file, and nobody runs `python -m urtpe.viewer` after a data command."""
    page = tree / "viewer" / "index.html"
    page.write_text(page.read_text(encoding="utf-8") + f'<script src="{PAGE_FILE}?v=x"></script>', encoding="utf-8")
    assert ingest(tree) == 0
    after = page.read_text(encoding="utf-8")
    assert f"{PAGE_FILE}?v=x" not in after
    page.write_text(re.sub(re.escape(PAGE_FILE) + r"\?v=\w+", f"{PAGE_FILE}?v=old", after), encoding="utf-8")
    assert command(tree).returncode == 0
    assert page.read_text(encoding="utf-8") == after


def test_the_command_waits_for_nobody_and_writes_beside_nobody(tree):
    """An ingest writes both files under the lock of the output tree."""
    assert ingest(tree) == 0
    (tree / "viewer" / PAGE_FILE).unlink()
    with SingleWriterLock(tree / "data"):
        assert command(tree).returncode == 5
    assert not (tree / "viewer" / PAGE_FILE).exists()


# ── the publication ──────────────────────────────────────────────────────────

def test_the_file_goes_with_the_payload_and_is_checked_after_a_deployment():
    from scripts import publish_emission
    from urtpe import cycle

    path = "viewer/" + PAGE_FILE
    assert path in publish_emission.OWNED_PATHS and path in cycle.OWNED_PATHS
    assert path not in publish_emission.SWEEP_PAYLOADS, "a sweep never writes it, so a changed one is a refusal"
    assert path in json.loads((ROOT / "viewer" / "deploy.json").read_text(encoding="utf-8"))["artifacts"]
    assert subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT).returncode == 1
