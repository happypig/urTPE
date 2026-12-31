"""The release-diff report's gap note: its read of a gazette against the viewer's payload.

openspec change gap-note-one-key (optimization board, O10 step 3). The note compared the land core
of the 案名 on one side with the text of the 地號 cell on the other, so for the 2026-11-12 gazette it
named 652 projects as made by the recovery pass. Two were. The shapes here are of that gazette.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import release_diff_report as report  # noqa: E402
from release_diff import ReleaseFamily, ReleaseRecord, payload_gap  # noqa: E402

YONGCHANG = ("中正區", "2024-12-30", "擬訂臺北市中正區永昌段四小段46-4地號等117筆(原116筆)土地都市更新事業計畫案")
NANGANG = ("南港區", "2014-04-25", "擬訂臺北市南港區南港段一小段720地號等105筆土地都市更新事業計畫案")
SHUANGYUAN = ("萬華區", "2017-02-16", "變更臺北市萬華區雙園段二小段505地號等77筆土地都市更新事業計畫案")
SHUANGYUAN_OLD = ("萬華區", "2012-03-01", "擬訂臺北市萬華區雙園段二小段505地號等77筆土地都市更新事業計畫案")
WANLONG = ("文山區", "2013-02-07", "擬訂臺北市文山區萬隆段二小段519地號等56筆土地都市更新事業計畫案")
WANLONG_NEW = ("文山區", "2020-05-05", "變更臺北市文山區萬隆段二小段623地號1筆土地都市更新事業計畫案")
QUIET = ("中山區", "2010-01-01", "擬訂臺北市中山區長春段一小段172-6地號等14筆土地都市更新事業計畫案")


def _node(recno, case, land="臺北市某段1、2地號等2筆土地", recovered=False):
    node = {"recno": recno, "date": case[1], "case_name": case[2], "land": land, "district": case[0]}
    return {**node, "recovery": {"cases": ["1"]}} if recovered else node


def _project(pid, *nodes):
    return {"project_id": pid, "nodes": list(nodes)}


def _family(pid, *rows):
    return ReleaseFamily(pid, tuple(
        ReleaseRecord(recno=r, iso_date=c[1], land=land, name=c[2], district=c[0]) for r, c, land in rows))


CELL = "臺北市某段1、2地號等2筆土地"
READ = [_family("雙園", (1200, SHUANGYUAN_OLD, CELL)), _family("萬隆", (600, WANLONG_NEW, CELL)),
        _family("長春", (1300, QUIET, CELL))]
PAYLOAD = [
    _project("永昌", _node(194, YONGCHANG, recovered=True)),
    _project("南港", _node(1137, NANGANG, recovered=True)),
    _project("雙園", _node(1200, SHUANGYUAN_OLD), _node(1011, SHUANGYUAN, recovered=True)),
    _project("萬隆", _node(1212, WANLONG, recovered=True), _node(600, WANLONG_NEW)),
    # the payload prints this cell another way: spaces, and the last character cut
    _project("長春", _node(1300, QUIET, land="臺北市某段 1 、2 地號等 2 筆土")),
]


# --- the comparison ---------------------------------------------------------

def test_the_projects_made_by_recovery_equal_the_project_difference():
    gap = payload_gap(READ, PAYLOAD)
    assert gap.created == ["永昌", "南港"]
    assert gap.joined_rows == 2
    assert (gap.projects, gap.records) == (2, 4)
    assert len(gap.created) == gap.projects
    assert (gap.unexplained_projects, gap.unexplained_records) == (0, 0)


def test_a_cell_printed_another_way_is_the_same_record():
    gap = payload_gap([READ[2]], [PAYLOAD[4]])
    assert gap.created == [] and gap.rows == [] and (gap.projects, gap.records) == (0, 0)


def test_a_recovered_row_that_the_read_holds_is_no_part_of_the_gap():
    """Later gazettes print 720 and 519 in full, so today's archive completes those cells."""
    read = [*READ, _family("南港", (1137, NANGANG, CELL))]
    gap = payload_gap(read, PAYLOAD)
    assert gap.created == ["永昌"]
    assert ("南港", 1137) not in gap.rows and len(gap.rows) == 3
    assert (gap.unexplained_projects, gap.unexplained_records) == (0, 0)


def test_a_recovered_twin_of_a_read_row_is_absent_from_the_read():
    """Two part approvals share a date and a land core; the read holds one of them."""
    twins = [_project("永昌", _node(195, YONGCHANG, recovered=True), _node(194, YONGCHANG))]
    gap = payload_gap([_family("永昌", (194, YONGCHANG, CELL))], twins)
    assert gap.rows == [("永昌", 195)] and gap.created == [] and gap.joined_rows == 1
    assert gap.unexplained_records == 0


def test_a_project_without_a_recovered_row_is_not_made_by_recovery():
    gap = payload_gap(READ[:2], PAYLOAD[2:])
    assert gap.created == []
    assert (gap.unexplained_projects, gap.unexplained_records) == (1, 1)


# --- the note ---------------------------------------------------------------

def _sentences(read, projects):
    release = SimpleNamespace(published_date="2026-11-12", families=read, project_count=len(read),
                              record_count=sum(len(f.members) for f in read))
    counts = {"projects": len(projects), "records": sum(len(p["nodes"]) for p in projects)}
    return report.gap_sentences(release, {"counts": counts, "projects": projects})


def test_the_note_names_the_projects_and_counts_the_rows():
    text = "".join(_sentences(READ, PAYLOAD))
    assert "3 個核定單元 / 3 筆" in text and "5 個核定單元 / 7 筆" in text
    assert "補齊了 4 筆" in text
    assert "其中 2 個核定單元是復原列自行成立的（永昌、南港）" in text
    assert "另外 2 筆復原列併入既有核定單元" in text
    assert "無法" not in text


def test_the_note_states_what_recovery_does_not_explain():
    text = "".join(_sentences(READ[:2], PAYLOAD[2:]))
    assert "核定單元 +1、案件 +1" in text and "無法以復原說明" in text
    assert "長春" not in text


def test_a_difference_without_recovery_does_not_name_recovery_as_its_cause():
    text = "".join(_sentences(READ[:2], [PAYLOAD[4], _project("雙園", _node(1200, SHUANGYUAN_OLD)),
                                         _project("萬隆", _node(600, WANLONG_NEW))]))
    assert "差距的來源是復原" not in text and "無法以復原說明" in text


def test_no_difference_gives_no_sentence():
    assert _sentences([READ[2]], [PAYLOAD[4]]) == []
