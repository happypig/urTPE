# -*- coding: utf-8 -*-
"""A project names the building licence of each of its buildings.

openspec building-licence-numbers (board step 8v), capability `official-link-discovery`. The page named a case and a row number
of the gazette beside 建照核發日期, and that row number changes with each gazette. The numbers, days and lots below are those of
the real licences; where a licence has more lots than the test needs, the list is shortened.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.gazette_fixtures import ROC_ROWS, write_gazette  # noqa: E402
from urtpe import building_licences as B  # noqa: E402
from urtpe import cli  # noqa: E402
from urtpe import links as L  # noqa: E402
from urtpe import permit_sources as P  # noqa: E402
from urtpe.models import CleanRecord, Project  # noqa: E402

PAST, CURRENT = B.LICENCE_FILES.past, B.LICENCE_FILES.current


def lots(place, *numbers):
    """`lots("信義區？和段三小段", "89", "89-1")` in the form of the files."""
    return ["臺北市%s%04d-%04d號" % (place, *(int(x) for x in (n.split("-") + ["0"])[:2])) for n in map(str, numbers)]


def licence(no, day, where, kind="新建"):
    return ("<Data><執照年度>%s</執照年度><執照號碼>%s</執照號碼><發照日期>%s</發照日期><建造類別>%s</建造類別>"
            "<建物資訊><棟數>1</棟數><戶數>35</戶數></建物資訊><地段地號>%s</地段地號><注意事項><事項>已領得拆除執照。</事項></注意事項></Data>"
            % (no[:3], no, day, kind, "".join("<地段號>%s</地段號>" % lot for lot in where)))


def permit(no, licence_no, where, day="1141220", start=""):
    return ("<Data><執照號碼>%s</執照號碼><發照日期>%s</發照日期><原核發執照>%s</原核發執照><開工日期>%s</開工日期>"
            "<地段地號>%s</地段地號></Data>" % (no, day, licence_no, start, "".join("<地段號>%s</地段號>" % lot for lot in where)))


def doc(*rows):
    """The files begin with a byte order mark, and each record stands between stray quotation marks."""
    return ('﻿<?xml version="1.0" encoding="UTF-8"?>\n<Datas>\n%s\n</Datas>' % "\n".join('"%s"' % r for r in rows)).encode("utf-8")


def project(place, parcels, approval, pid=None):
    """`place`: 中山區榮星段六小段."""
    district, section = place.split("區", 1)
    district += "區"
    parcels = [str(n) for n in parcels]
    row = CleanRecord(recno=1, date=approval, iso_date=approval, ymd=tuple(int(x) for x in approval.split("-")), district=district,
                      district_land=district, name="擬訂臺北市%s%s地號等%d筆土地都市更新事業計畫案" % (place, parcels[0], len(parcels)), name_raw="",
                      land="", section=section, section_land="", first_parcel=parcels[0], parcels=parcels, aliases={}, land_count=len(parcels),
                      orig_count=None, named_anchor="", area_section="", stage="擬訂", stage_index=0, track="事業計畫", implementer="",
                      planner="", auto_fixes=[], review_flags=[])
    return Project(project_id=pid or parcels[0], anchor_recno=1, members=[row])


def index(*licences):
    return B.build_licence_index(B.licence_records(doc(*licences)))


def emit(projects, licences, permits=(), city=None, **kw):
    """{project: its licences} after the link step. `city`: {project: 建照核發日期}."""
    found = {}
    for p in projects:
        dates = {"建照核發日期": city[p.project_id]} if city and p.project_id in city else {}
        found[p.project_id] = L.DiscoveryResult(project_id=p.project_id, status="resolved", land_core=p.project_id, city_case_ids=["case"],
                                                taipei_milestones=dates, case_milestones={"case": dates}, national_milestones={})
    # a permit of nobody: an empty list of use permits reads as "no use-permit file"
    held = P.permit_records(doc(permit("090使字第0001號", "088建字第0001號", lots("南港區無人段一小段", 1)), *permits))
    kw.setdefault("permit_index_getter", lambda: P.build_permit_index(held))
    L.attach_links_to_projects(projects, found, licence_index=licences, **kw)
    return {p.project_id: p.links.get("licences") for p in projects}


def one(p, licences, permits=(), **kw):
    """The licences of a single project, as (number, way)."""
    got = emit([p], index(*licences), permits, **kw)[p.project_id]
    return [(e["no"], e["by"]) for e in got] if got else got


# --- 1.1 the reader ---------------------------------------------------------------------------------------

RONG = "中山區榮星段六小段"
R313 = licence("095建字第0313號", "0950705", lots(RONG, "57-1", "57-8", 53, 54, 62, 57))
R327 = licence("095建字第0327號", "0950711", lots(RONG, "57-22", "69-2", "57-6", 58))


@pytest.mark.parametrize("as_file", [False, True], ids=["bytes", "file"])
def test_a_licence_file_gives_number_day_kind_and_parcels(tmp_path, as_file):
    source = doc(R313, licence("097建字第0456號", "0971017", ["臺北市中山區長安段一小段0579-0000號"], "改建"))
    if as_file:
        (tmp_path / "f.xml").write_bytes(source)
        source = tmp_path / "f.xml"
    a, b = B.licence_records(source)
    assert (a.licence_no, a.date, a.kind) == ("095建字第0313號", "2006-07-05", "新建")
    assert set(a.parcels) == {("中山區", "榮星段六小段", n) for n in ("57-1", "57-8", "53", "54", "62", "57")}
    assert (b.kind, b.parcels) == ("改建", [("中山區", "長安段一小段", "579")])


@pytest.mark.parametrize("body", [b"<html><body>busy</body></html>", doc(R313)[:-30], doc(), b"", b'{"error": "busy"}',
                                  doc(permit("096使字第0497號", "095建字第0313號", lots(RONG, 53)))],
                         ids=["error page", "cut", "no licence", "empty", "json", "a file of the use permits"])
def test_an_answer_without_licences_is_no_licence_file(body):
    with pytest.raises(ValueError):
        B.licence_records(body)


def test_a_lot_of_another_form_is_left_out_and_the_licence_stays():
    (r,) = B.licence_records(doc(licence("095建字第0327號", "0950711", ["臺北市中山區 地號不明", *lots(RONG, 58)])))
    assert r.parcels == [("中山區", "榮星段六小段", "58")]


# --- 1.2 through the use permit ------------------------------------------------------------------------------

RONG53 = lambda: project(RONG, [53, 54, 57, "57-1", "57-6", "57-8", "57-22", 58, 62, "69-2"], "2005-11-03")  # noqa: E731


def test_the_use_permit_names_the_licence():
    p = project("中山區吉林段三小段", [811, 813, 814], "2010-09-02")
    where = lots("中山區吉林段三小段", 813, 814)
    got = emit([p], index(licence("100建字第0008號", "1000107", where)), [permit("102使字第0186號", "100建字第0008號", where, "1021112")])
    assert got == {"811": [{"no": "100建字第0008號", "date": "2011-01-07", "by": "permit"}]}


def test_the_use_permit_counts_also_with_few_parcels_and_for_another_kind():
    """崇仁新村711-3 holds a quarter of the parcels of its licence, and 579 has a licence for a rebuilding (改建)."""
    p = project("萬華區青年段一小段", ["711-3"], "2004-10-01")
    where = lots("萬華區青年段一小段", 711, "711-3", 18, "18-39")
    assert one(p, [licence("094建字第0162號", "0940411", where)], [permit("097使字第0005號", "094建字第0162號", where, "0970103")]) == [("094建字第0162號", "permit")]
    p = project("中山區長安段一小段", [579], "2005-01-01")
    where = lots("中山區長安段一小段", 579)
    assert one(p, [licence("097建字第0456號", "0971017", where, "改建")], [permit("098使字第0100號", "097建字第0456號", where, "0980601")]) == [("097建字第0456號", "permit")]


def test_two_use_permits_name_two_licences():
    """懷生16: one use permit for each half, with equal parcels, so the page shows both numbers."""
    p, place = project("大安區懷生段二小段", [16, 17, 18, 19], "2014-01-01"), "大安區懷生段二小段"
    got = one(p, [licence("106建字第0121號", "1060711", lots(place, 16, 17)), licence("106建字第0120號", "1060711", lots(place, 18, 19))],
              [permit("111使字第0039號", "106建字第0120號", lots(place, 18, 19), "1110324"), permit("111使字第0040號", "106建字第0121號", lots(place, 16, 17), "1110324")])
    assert got == [("106建字第0120號", "permit"), ("106建字第0121號", "permit")]


def test_a_licence_that_the_files_do_not_hold_gives_no_entry():
    """Its day would be missing: the use permit states the number only."""
    where = lots(RONG, 53, 54)
    assert one(RONG53(), [licence("090建字第0001號", "0900105", lots(RONG, 9))], [permit("096使字第0497號", "095建字第0313號", where, "0961129")]) is None


# --- 1.3 through the parcels ------------------------------------------------------------------------------------

LI = "信義區犁和段二小段"
LI_LOTS = ("261-4", "261-5", 265, 266, "266-1", 267, 268, 269)


def test_a_building_under_construction_has_its_licence_from_the_parcels():
    """犁和段二小段261-4: no use permit yet. The files write 犂 and the gazette 犁."""
    got = emit([project(LI, LI_LOTS, "2025-09-25")], index(licence("114建字第0212號", "1141223", lots(LI.replace("犁", "犂"), *LI_LOTS))))
    assert got == {"261-4": [{"no": "114建字第0212號", "date": "2025-12-23", "by": "parcels"}]}


@pytest.mark.parametrize("held,of,found", [(4, 4, True), (2, 4, True), (2, 5, False), (1, 3, False)], ids=["all", "half", "two of five", "a third"])
def test_a_project_holds_at_least_half_of_the_parcels_of_its_licence(held, of, found):
    """南港274 holds a third of the parcels of its neighbour's licence."""
    where = [58, "57-6", "69-2", "57-22", "57-23"][:of]
    assert one(project(RONG, where[:held] + [900], "2005-11-03"), [licence("095建字第0327號", "0950711", lots(RONG, *where))]) == (
        [("095建字第0327號", "parcels")] if found else None)


@pytest.mark.parametrize("day,kind,found", [("0941103", "新建", True), ("0941102", "新建", False), ("0950711", "增建", False), ("0950711", "修建", False),
                                            ("0950711", "改建", False), ("", "新建", False)],
                         ids=["day of the approval", "a day before it", "增建", "修建", "改建", "no day"])
def test_a_licence_of_the_old_building_is_not_taken(day, kind, found):
    assert one(RONG53(), [licence("095建字第0327號", day, lots(RONG, 58), kind)]) == ([("095建字第0327號", "parcels")] if found else None)


def test_the_full_parcel_number_counts():
    assert one(project(RONG, [57], "2005-11-03"), [licence("095建字第0327號", "0950711", lots(RONG, "57-6"))]) is None


def test_a_section_fits_without_its_leading_place_name():
    p = project("萬華區崇仁新村青年段一小段", ["711-3"], "2004-10-01")
    p.members[0].name = "擬訂臺北市萬華區崇仁新村土地都市更新事業計畫及權利變換計畫案"
    assert one(p, [licence("094建字第0162號", "0940411", lots("萬華區青年段一小段", "711-3"))]) == [("094建字第0162號", "parcels")]


# --- 1.4 several buildings ---------------------------------------------------------------------------------------

YUAN = "大同區圓環段一小段"
YUAN_LICENCES = [("107建字第0091號", "1070523", ("103-2", 219, "104-2")), ("106建字第0221號", "1061212", (221, 326)),
                 ("106建字第0215號", "1061130", ("321-2", 334)), ("106建字第0210號", "1061127", (215, 216))]


def test_each_building_has_its_licence_in_the_order_of_the_days():
    p = project(YUAN, [n for *_, where in YUAN_LICENCES for n in where], "2016-08-10")
    got = one(p, [licence(no, day, lots(YUAN, *where)) for no, day, where in YUAN_LICENCES])
    assert got == [(no, "parcels") for no in ("106建字第0210號", "106建字第0215號", "106建字第0221號", "107建字第0091號")]


@pytest.mark.parametrize("day", ["2006/07/11", "2006/07/05", "2012/01/01", None])
def test_the_date_of_the_city_takes_no_part(day):
    """榮星53: the city states the day of the second building, and the use permit is of the first one. A date can take the use permit
    away (permit-after-approval), and then the parcels find the same licence."""
    p = RONG53()
    got = one(p, [R313, R327], [permit("096使字第0497號", "095建字第0313號", lots(RONG, 53, 54, 57, 62), "0961129")], city={"53": day} if day else None)
    assert got == [("095建字第0313號", "parcels" if day == "2012/01/01" else "permit"), ("095建字第0327號", "parcels")]
    assert p.links["milestones_taipei"].get("建照核發日期") == day


def test_no_licence_no_field():
    p = RONG53()
    emit([p], index(licence("095建字第0327號", "0950711", lots("中山區榮星段五小段", 58))))
    assert "licences" not in p.links


# --- 1.5 a replaced licence ----------------------------------------------------------------------------------------

ZHENG = "中山區正義段四小段"
WEST, EAST = (187, 188, 191), (228, 233, 235)


def zheng(*permits):
    p = project(ZHENG, WEST + EAST, "2013-10-03")
    return emit([p], index(licence("107建字第0212號", "1071030", lots(ZHENG, *reversed(WEST))), licence("107建字第0130號", "1070712", lots(ZHENG, *EAST)),
                           licence("108建字第0173號", "1080920", lots(ZHENG, *WEST)), licence("109建字第0175號", "1090810", lots(ZHENG, *EAST))), permits)["187"]


def test_a_later_licence_on_the_same_parcels_replaces_the_older_one():
    assert zheng(permit("113使字第0170號", "108建字第0173號", lots(ZHENG, *WEST), "1130925")) == [
        {"no": "108建字第0173號", "date": "2019-09-20", "by": "permit", "replaces": ["107建字第0212號"]},
        {"no": "109建字第0175號", "date": "2020-08-10", "by": "parcels", "replaces": ["107建字第0130號"]}]


def test_an_older_licence_with_a_use_permit_was_built_and_stays():
    got = zheng(permit("110使字第0001號", "107建字第0212號", lots(ZHENG, *WEST), "1100105"))
    assert [e["no"] for e in got] == ["107建字第0212號", "108建字第0173號", "109建字第0175號"] and "replaces" not in got[1]


def test_each_older_licence_is_named_by_the_one_that_stands():
    """No case yet: two licences lapsed, and a third one was built."""
    a, b, c = (licence("%d建字第0001號" % y, "%d0601" % y, lots(RONG, 58)) for y in (100, 102, 104))
    got = emit([RONG53()], index(c, a, b))["53"]
    assert got == [{"no": "104建字第0001號", "date": "2015-06-01", "by": "parcels", "replaces": ["100建字第0001號", "102建字第0001號"]}]


def test_the_licence_that_was_built_names_the_older_one():
    a, b, c = (licence("%d建字第0001號" % y, "%d0601" % y, lots(RONG, 58)) for y in (100, 102, 104))
    got = emit([RONG53()], index(a, b, c), [permit("103使字第0001號", "102建字第0001號", lots(RONG, 58), "1031201")])["53"]
    assert [(e["no"], e.get("replaces")) for e in got] == [("102建字第0001號", ["100建字第0001號"]), ("104建字第0001號", None)]


def test_two_licences_of_one_day_are_two_buildings():
    got = one(RONG53(), [licence("113建字第0158號", "1130801", lots(RONG, 58)), licence("113建字第0159號", "1130801", lots(RONG, 58))])
    assert got == [("113建字第0158號", "parcels"), ("113建字第0159號", "parcels")]


def test_other_parcels_are_another_building():
    """吉林508: 14 parcels in 2024, 3 other ones in 2025. One parcel more or less is another set too."""
    a = licence("113建字第0123號", "1130621", lots(RONG, 53, 54))
    for where in ((57, 58), (53,), (53, 54, 58)):
        got = emit([RONG53()], index(a, licence("114建字第0176號", "1141015", lots(RONG, *where))))["53"]
        assert [e["no"] for e in got] == ["113建字第0123號", "114建字第0176號"] and not any("replaces" in e for e in got)


def test_two_licences_without_a_readable_lot_do_not_replace_each_other():
    where = lots(RONG, 53)
    got = one(RONG53(), [licence("095建字第0313號", "0950705", []), licence("096建字第0001號", "0960105", [])],
              [permit("097使字第0001號", "095建字第0313號", where, "0970105"), permit("097使字第0002號", "096建字第0001號", where, "0970105")])
    assert got == [("095建字第0313號", "permit"), ("096建字第0001號", "permit")]


# --- 1.6 the lost letter ---------------------------------------------------------------------------------------------

def test_the_lost_letter_of_one_section_is_read():
    """Each use permit of a licence on ？和段 writes 犂和段."""
    p3 = project("信義區犁和段三小段", [89, "89-1", "89-2", 90], "2019-03-21", "三")
    p1 = project("信義區犁和段一小段", [102, 159, 161], "2009-01-15", "一")
    got = emit([p3, p1], index(licence("109建字第0089號", "1090427", lots("信義區？和段三小段", 89, "89-1", "89-2", 90)),
                               licence("108建字第0111號", "1080625", lots("信義區？和段一小段", 102, 159, 161, "144-22"))))
    assert {k: [(e["no"], e["date"]) for e in v] for k, v in got.items()} == {
        "三": [("109建字第0089號", "2020-04-27")], "一": [("108建字第0111號", "2019-06-25")]}


@pytest.mark.parametrize("gazette,files", [("信義區祥和段三小段", "信義區？和段三小段"), ("大安區犁和段三小段", "大安區？和段三小段"),
                                           ("信義區三興段三小段", "信義區？興段三小段"), ("信義區犁和段三小段", "信義區？？段三小段"),
                                           ("信義區犁和段三小段", "信義區？犁和段三小段")],
                         ids=["the other 和段", "another district", "another name", "two letters", "a letter more"])
def test_no_other_lost_letter_is_read(gazette, files):
    text = licence("109建字第0089號", "1090427", lots(files, 89))
    assert one(project(gazette, [89], "2019-03-21"), [text]) is None
    if not files.startswith("信義區？和段"):
        assert B.licence_records(doc(text))[0].parcels == [(files[:3], files[3:], "89")], "the text stays as it is printed"


# --- 1.7 no comparison between projects -----------------------------------------------------------------------------------

def test_both_halves_of_a_split_unit_keep_the_licence():
    """A gazette can split one unit into two projects (萬隆519 with 萬隆623)."""
    halves = [project(RONG, [58, "57-6", "57-22", "69-2"], "2005-11-03", "a"), project(RONG, [58, "57-6"], "2004-01-01", "b")]
    assert {k: [e["no"] for e in v] for k, v in emit(halves, index(R327)).items()} == {"a": ["095建字第0327號"], "b": ["095建字第0327號"]}


# --- 1.8 the emission: assigned, and kept when a file cannot be read ---------------------------------------------------------

HELD = [{"no": "095建字第0327號", "date": "2006-07-11", "by": "parcels"}]


def held_project():
    p = RONG53()
    p.licences = [dict(e) for e in HELD]
    return p


def test_a_held_value_that_is_no_longer_true_goes():
    assert emit([held_project()], index(R313))["53"] == [{"no": "095建字第0313號", "date": "2006-07-05", "by": "parcels"}]
    p = held_project()
    emit([p], index(licence("095建字第0327號", "0950711", lots("中山區榮星段五小段", 58))))
    assert "licences" not in p.links


@pytest.mark.parametrize("missing", ["licences", "use permits"])
def test_without_one_of_the_files_the_held_value_stays(missing):
    kw = {"permit_index_getter": lambda: None} if missing == "use permits" else {}
    p = held_project()
    assert emit([p], None if missing == "licences" else index(R313), **kw)["53"] == HELD


class _Links:
    """The link step without a cache: every project has one case."""

    def __init__(self, cache_dir, *a, **k):
        pass

    def run(self, projects, fresh=False, use_playwright=False):
        return {p.project_id: L.DiscoveryResult(project_id=p.project_id, status="resolved", land_core="x", city_case_ids=["11300001"]) for p in projects}

    def write_crawl_log(self, results, out_path):
        pass


ZHENXING = "北投區振興段四小段"
OF_166 = [{"no": "115建字第0200號", "date": "2026-09-30", "by": "parcels"}]


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    """The real command, with the files in a folder of the test. Any request fails the test (tests/offline)."""
    monkeypatch.setattr(cli.links_mod, "LinksDiscovery", _Links)
    root, out, pdf = tmp_path / "gazettes", tmp_path / "out", tmp_path / "gazette.pdf"
    write_gazette(str(pdf), ROC_ROWS, published="統計至115年8月11日")
    current = licence("115建字第0200號", "1150930", lots(ZHENXING, 166, 168, "168-2"))
    for folder, files in (("licences", {PAST: doc(R313), CURRENT: doc(current)}),
                          ("permits", {rid: doc(permit("090使字第0001號", "088建字第0001號", lots("南港區無人段一小段", 1)))
                                       for rid in (P.PERMIT_DATASET_HISTORIC, P.PERMIT_DATASET_CURRENT)})):
        (root / folder).mkdir(parents=True)
        for rid, body in files.items():
            (root / folder / (rid + ".xml")).write_bytes(body)

    def go(*source):
        capsys.readouterr()
        assert cli.main([*(source or [str(pdf)]), "-o", str(out), "--viewer", str(out / "viewer"), "--links", "--archive-root", str(root), "--ledger", ""]) == 0
        said = capsys.readouterr().out
        doc_ = json.loads((out / "projects.json").read_text(encoding="utf-8"))
        return {p["project_id"]: p["links"].get("licences") for p in doc_["projects"]}, [x for x in said.splitlines() if "[WARN] licences" in x or "[WARN] permits" in x]
    go.root, go.payload = root, str(out / "viewer" / "projects.data.js")
    return go


def test_an_ingest_and_a_rebuild_read_the_held_files(run):
    for source in ((), ("--from-js", run.payload)):
        found, warned = run(*source)
        assert [v for v in found.values() if v] == [OF_166] and len(found) == 5 and warned == []
    (run.root / "licences" / (CURRENT + ".xml")).write_bytes(doc(licence("115建字第0201號", "1151001", lots(ZHENXING, 166))))
    found, _ = run("--from-js", run.payload)
    assert [v for v in found.values() if v] == [[{"no": "115建字第0201號", "date": "2026-10-01", "by": "parcels"}]]


@pytest.mark.parametrize("folder,rid", [("licences", PAST), ("licences", CURRENT), ("permits", P.PERMIT_DATASET_CURRENT)], ids=["past", "current", "use permits"])
def test_a_rebuild_with_a_damaged_file_keeps_the_numbers_and_warns_once(run, folder, rid):
    run()
    (run.root / folder / (rid + ".xml")).write_bytes(b"<html>busy</html>")
    found, warned = run("--from-js", run.payload)
    assert [v for v in found.values() if v] == [OF_166]
    assert len(warned) == 1 and rid in warned[0]


def test_an_absent_file_is_not_asked_for_and_no_folder_is_made(run):
    run()
    for f in (run.root / "licences").iterdir():
        f.unlink()
    (run.root / "licences").rmdir()
    found, warned = run("--from-js", run.payload)
    assert [v for v in found.values() if v] == [OF_166] and len(warned) == 1
    assert not (run.root / "licences").exists()


def test_an_ingest_without_the_files_has_no_number_and_the_next_rebuild_gives_them(run):
    body = (run.root / "licences" / (PAST + ".xml")).read_bytes()
    (run.root / "licences" / (PAST + ".xml")).unlink()
    found, warned = run()
    assert set(found.values()) == {None} and len(warned) == 1
    (run.root / "licences" / (PAST + ".xml")).write_bytes(body)
    assert [v for v in run("--from-js", run.payload)[0].values() if v] == [OF_166]


# --- 1.9 the guard of the sweep --------------------------------------------------------------------------------------------------

def test_the_sweep_may_not_change_a_licence():
    from scripts import publish_emission as pub
    old = {"projects": [{"project_id": "p", "links": {"twur": "", "licences": HELD}, "nodes": []}]}
    new = json.loads(json.dumps(old))
    new["projects"][0]["links"]["twur"] = "https://twur.nlma.gov.tw/zh/urban/rebuild/view/1"
    assert pub.explain_change(old, new) == []
    new["projects"][0]["links"]["licences"] = []
    assert any("licences" in v for v in pub.explain_change(old, new))
