# -*- coding: utf-8 -*-
"""The first section of the release-diff report: from the rows of the gazette to the counts of the viewer.

openspec change gazette-count-chain (optimization board, O10, step 19). On 2026-12-24 the report read 680 projects where the
viewer had 681, and its note could only say that recovery does not explain it. The rows here are synthetic, and each test
renders the report from them: no archive, no payload of the repository and no request.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import release_diff_report as report  # noqa: E402
from release_diff import ReleaseFamily, ReleaseRecord, diff_releases, payload_gap  # noqa: E402

DAY = "2026-12-17"
INGEST = "2026-12-23T04:02:51+08:00"
LATER = "2026-12-23T21:45:40+08:00"


def row(recno, parcel, date, count=2, section="長春段一小段", recovery=False):
    """One approval. Its land core is (section, parcel, count)."""
    land = "臺北市中山區%s%d、%d地號等%d筆土地" % (section, parcel, parcel + 1, count)
    return {"recno": recno, "date": date, "land": land, "district": "中山區",
            "name": "擬訂臺北市中山區%s%d地號等%d筆土地都市更新事業計畫案" % (section, parcel, count), "recovery": recovery}


A1, A2 = row(4, 100, "2010-01-01"), row(3, 100, "2015-01-01")
B1, B2 = row(2, 500, "2012-02-02", section="正義段四小段"), row(1, 700, "2018-02-02", section="正義段四小段")


def family(*rows):
    return ReleaseFamily(rows[0]["name"], tuple(
        ReleaseRecord(recno=r["recno"], iso_date=r["date"], land=r["land"], name=r["name"], district=r["district"]) for r in rows))


def project(pid, *rows):
    nodes = []
    for r in rows:
        node = {"recno": r["recno"], "date": r["date"], "land": r["land"], "case_name": r["name"], "district": r["district"]}
        nodes.append({**node, "recovery": {"cases": ["1"]}} if r["recovery"] else node)
    return {"project_id": pid, "nodes": nodes}


def payload(*projects, day=DAY, generated_at=INGEST):
    return {"generated_at": generated_at, "published_date": day, "projects": list(projects),
            "counts": {"projects": len(projects), "records": sum(len(p["nodes"]) for p in projects)}}


@pytest.fixture
def world(tmp_path, monkeypatch):
    """`render(families, doc)` gives the text of the report; the payload and the ledger are files of the test."""
    monkeypatch.setattr(report, "ROOT", tmp_path)
    (tmp_path / "viewer").mkdir()

    def render(families, doc, *, excluded=(), printed=None, ledger=None, records=()):
        path = tmp_path / "viewer" / "projects.data.js"
        if isinstance(doc, str):
            path.write_text(doc, encoding="utf-8")
        elif doc is not None:
            path.write_text("window.PROJECTS = %s;" % json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        elif path.exists():
            path.unlink()
        pdf = tmp_path / "g.pdf"
        pdf.write_bytes(b"x")
        r = report.Release(DAY, pdf, [])
        r.published_date, r.families, r.ingested = DAY, list(families), True
        r.record_dicts, r.excluded_recnos, r.excluded = list(records), [str(n) for n in excluded], len(excluded)
        r.records_read = r.record_count
        r.printed_rows = printed if printed is not None else r.record_count + len(excluded)
        ledger_path = tmp_path / "corrections.jsonl"
        if ledger is not None:
            ledger_path.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in ledger), encoding="utf-8")
        diffs = [diff_releases("", DAY, [], r.families)]
        return report.render_html([r], diffs, "2026-12-25T02:00:00+08:00", ledger_path=ledger_path)
    return render


def section(html):
    found = re.findall(r'<section id="chain">.*?</section>', html, re.S)
    assert len(found) == 1
    return found[0]


def chain(html):
    """The rows of the drawn chain as (projects, records), or None when it is not drawn."""
    table = re.search(r'<table class="chain">.*?</table>', section(html), re.S)
    if table is None:
        return None
    return [tuple(re.findall(r"<td class='num[^']*'>([^<]*)</td>", tr)) for tr in re.findall(r"<tr.*?</tr>", table.group(0), re.S)
            if "<td" in tr]


def text(html):
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", section(html)))


READ = [family(A1, A2), family(B1), family(B2)]
SAME = [project("長春100", A1, A2), project("正義500", B1), project("正義700", B2)]


# --- 1.1 the comparison ---------------------------------------------------------

def test_the_same_groups_in_another_order_hold():
    gap = payload_gap(READ, [project("b", B2), project("a", A2, A1), project("c", B1)])
    assert gap.holds and (gap.only_in_read, gap.only_in_payload) == (0, 0)


def test_a_recovered_row_that_the_read_lacks_is_put_aside():
    """One such row is alone in its project, the other is in a project of the read."""
    lone = row(9, 900, "2020-01-01", recovery=True)
    joined = row(8, 100, "2021-01-01", recovery=True)
    gap = payload_gap(READ, [project("長春100", A1, A2, joined), *SAME[1:], project("長春900", lone)])
    assert gap.holds and gap.created == ["長春900"] and gap.joined_rows == 1


def test_equal_totals_with_other_groups_do_not_hold():
    """The read has {A1,A2} {B1} {B2}; the payload has {A1} {A2} {B1,B2}. Three projects and four records on both sides."""
    gap = payload_gap(READ, [project("a", A1), project("b", A2), project("c", B1, B2)])
    assert (gap.projects, gap.records) == (0, 0) and (gap.unexplained_projects, gap.unexplained_records) == (0, 0)
    assert not gap.holds and (gap.only_in_read, gap.only_in_payload) == (3, 3)


@pytest.mark.parametrize("read, projects, sides", [
    (READ, SAME[:2], (1, 0)),
    (READ[:2], SAME, (0, 1)),
    ([family(A1, A1)], [project("a", A1)], (1, 1)),
])
def test_a_row_on_one_side_only_does_not_hold(read, projects, sides):
    gap = payload_gap(read, projects)
    assert not gap.holds and (gap.only_in_read, gap.only_in_payload) == sides


# --- 1.2 the section ------------------------------------------------------------

def test_recovered_rows_make_projects(world):
    """The shape of the gazette of 2026-11-12: excluded by the read, recovered at the ingest."""
    lone, joined = row(5, 900, "2020-01-01", recovery=True), row(6, 100, "2021-01-01", recovery=True)
    html = world(READ, payload(project("長春100", A1, A2, joined), *SAME[1:], project("長春900", lone)), excluded=(5, 6))
    assert chain(html) == [("", "6"), ("", "−2"), ("3", "4"), ("+1", "+2"), ("4", "6")]
    assert "編號5、6" in text(html) and "長春900" in text(html)
    assert "無法" not in text(html) and "不明" not in text(html)


def test_nothing_was_recovered(world):
    html = world(READ, payload(*SAME))
    assert chain(html) == [("", "4"), ("", "0"), ("3", "4"), ("+0", "+0"), ("3", "4")]
    assert "recovery pass" not in html and "差距的來源" not in html


def test_an_excluded_row_that_was_not_recovered_is_named(world):
    html = world(READ, payload(*SAME), excluded=(5,))
    assert chain(html) == [("", "5"), ("", "−1"), ("3", "4"), ("+0", "+0"), ("3", "4")]
    assert "編號5" in text(html) and "兩邊的數字都不含" in text(html)


def test_a_recovered_row_is_not_named_as_missing(world):
    lone = row(5, 900, "2020-01-01", recovery=True)
    html = world(READ, payload(*SAME, project("長春900", lone)), excluded=(5,))
    assert chain(html) and "兩邊的數字都不含" not in text(html)


def test_the_totals_agree_and_the_projects_do_not(world):
    html = world(READ, payload(project("a", A1), project("b", A2), project("c", B1, B2)))
    assert chain(html) is None
    assert "總數相同" in text(html) and "原因不明" in text(html)


def test_the_printed_numbers_have_a_gap(world):
    html = world(READ, payload(*SAME), printed=6, excluded=(5,))
    assert chain(html) is None
    assert "印到編號6" in text(html) and "讀到4筆" in text(html) and "排除1筆" in text(html)


def test_the_section_is_the_first_one_and_the_numbers_follow(world):
    html = world(READ, payload(*SAME))
    assert re.findall(r'<section id="(\w+)">', html) == ["chain", "releases", "headline", "transitions", "method"]
    assert re.findall(r'<h2><span class="n">(\d)</span>', html) == ["1", "2", "3", "4", "5"]


def test_a_project_id_is_escaped(world):
    lone = row(5, 900, "2020-01-01", recovery=True)
    html = world(READ, payload(*SAME, project("<b>x</b>", lone)), excluded=(5,))
    assert "<b>x</b>" not in section(html) and "&lt;b&gt;x" in section(html)


# --- 1.3 the reason -------------------------------------------------------------

def printed_row(r):
    """The row as the reader gives it to the merge."""
    return {"recno": str(r["recno"]), "name": r["name"], "land": r["land"], "date": r["date"].replace("-", "/"),
            "implementer": "某建設股份有限公司", "page": "1", "row_index": "0"}


def confirm(first, second, at):
    return {"match_land_core": first["land"], "match_iso_date": first["date"], "field": "", "to": None, "why": "one unit", "by": "user",
            "at": at, "confirm_merge": True, "with_land_core": second["land"], "with_iso_date": second["date"]}


ROWS = [printed_row(r) for r in (B2, B1, A2, A1)]
MERGED = [family(A1, A2), family(B1, B2)]


def test_a_correction_later_than_the_ingest_is_the_reason(world):
    """The case of 2026-12-24: the report applies the confirmation, and the payload is older than it."""
    html = world(MERGED, payload(*SAME), records=ROWS, ledger=[confirm(B1, B2, LATER)])
    assert chain(html) is None
    said = text(html)
    assert "2個核定單元/4筆" in said and "3個核定單元/4筆" in said
    assert "確認合併" in said and "2012-02-02" in said and "2018-02-02" in said and "2026-12-23" in said
    assert "下一次匯入" in said and "原因不明" not in said


def test_a_correction_that_does_not_explain_it_is_not_named(world):
    """The payload lacks a project, too: without the confirmation the groups still differ."""
    html = world(MERGED, payload(*SAME[1:]), records=ROWS, ledger=[confirm(B1, B2, LATER)])
    assert chain(html) is None
    assert "原因不明" in text(html) and "確認合併" not in text(html)


@pytest.mark.parametrize("ledger", [
    None,
    [confirm(B1, B2, "2026-11-10T02:54:12+08:00")],
    [confirm(B1, B2, "yesterday")],
    [confirm(B1, B2, "2026-12-24")],
], ids=["no file", "older than the ingest", "no time", "a day without a time zone"])
def test_without_a_later_correction_the_cause_is_not_known(world, ledger):
    html = world(MERGED, payload(*SAME), records=ROWS, ledger=ledger)
    assert chain(html) is None and "原因不明" in text(html)


def test_a_payload_without_a_time_gives_no_reason(world):
    html = world(MERGED, payload(*SAME, generated_at=""), records=ROWS, ledger=[confirm(B1, B2, LATER)])
    assert chain(html) is None and "原因不明" in text(html)


def test_the_second_merge_leaves_the_read_as_it_is(world):
    before = json.dumps(ROWS, ensure_ascii=False)
    world(MERGED, payload(*SAME), records=ROWS, ledger=[confirm(B1, B2, LATER)])
    assert json.dumps(ROWS, ensure_ascii=False) == before


# --- 1.4 the whole report -------------------------------------------------------

def test_another_generation_time_gives_the_same_text(world):
    for rows, families in ((None, READ), (ROWS, MERGED)):
        ledger = [confirm(B1, B2, LATER)] if rows else None
        one = world(families, payload(*SAME), records=rows or (), ledger=ledger)
        two = world(families, payload(*SAME, generated_at="2026-12-23T05:00:00+08:00"), records=rows or (), ledger=ledger)
        assert one == two


@pytest.mark.parametrize("doc, words", [
    (None, "讀不到viewer的資料"),
    ("window.PROJECTS = {broken", "讀不到viewer的資料"),
    ("window.PROJECTS = [];", "讀不到viewer的資料"),
    ("window.PROJECTS = {\"published_date\": \"2026-12-17\"};", "讀不到viewer的資料"),
    (payload(*SAME, day="2020-01-01"), "2020-01-01"),
], ids=["missing", "damaged", "no document", "no projects", "another gazette"])
def test_without_a_payload_of_a_release_the_section_says_so(world, doc, words):
    html = world(READ, doc)
    assert chain(html) is None and words in text(html)
    assert '<section id="releases">' in html and html.rstrip().endswith("</html>")


def test_the_text_under_the_releases_does_not_promise_the_count_of_the_ingest(world):
    html = world(READ, payload(*SAME))
    assert "與管線匯入該版時的數字一致" not in html
    assert "匯入之後才新增的修正" in html


def test_the_highest_number_comes_from_the_rows_and_not_from_a_sum():
    assert report.highest_recno([{"recno": "1"}, {"recno": "7"}, {"recno": ""}], ["9", "x"]) == 9
    assert report.highest_recno([], []) == 0


# --- the way to the other chain ------------------------------------------------

def test_the_section_names_the_chain_of_the_applications(world):
    """The page of the viewer explains the applications (openspec pending-count-chain). The link stands also when this chain is not drawn."""
    for doc in (payload(*SAME), None):
        assert '<a href="../viewer/index.html">' in section(world(READ, doc)) and "怎麼算的？" in section(world(READ, doc))
