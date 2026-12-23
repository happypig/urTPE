# -*- coding: utf-8 -*-
"""former-parcels-are-own (board step 5l, M6 fix 1): the 原 parcels of the anchor 案名 are the unit's own.

萬隆623 is named "623地號1筆(原519地號等23筆)" and its 地號 cell holds 623 only, so the refresh gate
refused the unit's own cases, which the city still names 519地號等23筆.
"""
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from urtpe import links as L

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

# Every anchor 案名 of the payload of 2026-12-23 that names a parcel after 原, with the unit's section.
NAMES = [
    ("變更臺北市中正區中正段一小段44地號1筆(原5筆)及臨沂段二小段227地號等3筆(原224-1地號等18筆)土地都市更新事業計畫案", "中正段一小段", []),
    ("變更(第二次)臺北市南港區玉成段三小段545地號等4筆(原8筆土地及南港段四小段474-1地號等12筆)土地都市更新事業計畫案", "玉成段三小段", []),
    ("擬訂臺北市大同區雙連段三小段689地號(原726地號)等40筆(原35筆)土地都市更新權利變換計畫案", "雙連段三小段", ["726"]),
    ("變更臺北市大安區金華段四小段455-3地號等12筆(原508地號等11筆)土地都市更新事業計畫及擬訂權利變換計畫案", "金華段四小段", ["508"]),
    ("擬訂臺北市大安區龍泉段一小段217-7地號等21筆(原217-6地號等20筆)土地都市更新事業計畫案", "龍泉段一小段", ["217-6"]),
    ("變更臺北市文山區萬隆段二小段461地號1筆土地都市更新事業計畫案(原468地號等58筆)", "萬隆段二小段", ["468"]),
    ("變更(第二次)臺北市文山區萬隆段二小段623地號1筆(原519地號等23筆)土地都市更新事業計畫案", "萬隆段二小段", ["519"]),
    ("變更臺北市萬華區華江段三小段274地號(原215-2地號)1筆(原22筆)土地都市更新事業計畫案", "華江段三小段", ["215-2"]),
]


@pytest.mark.parametrize("name, section, want", NAMES)
def test_the_former_parcels_of_a_name(name, section, want):
    assert L.former_parcels_of_name(name, section) == want


@pytest.mark.parametrize("name, want", [
    ("變更臺北市士林區甲段一小段5地號（原 7、8-1 地號等 3 筆）土地案", ["7", "8-1"]),
    ("變更臺北市士林區甲段一小段5地號(原甲段一小段7地號)等2筆土地案", ["7"]),
    ("變更臺北市士林區甲段一小段5地號(原乙段7地號)等2筆土地案", []),
    ("變更臺北市士林區甲段一小段5地號等13筆(原11筆)土地案", []),
    ("擬訂臺北市士林區甲段一小段5地號等2筆土地(原則同意)案", []),
    ("", []),
])
def test_width_spaces_sections_and_counts(name, want):
    assert L.former_parcels_of_name(name, "甲段一小段") == want


def test_a_name_without_a_unit_section_gives_nothing():
    assert L.former_parcels_of_name(NAMES[6][0], "") == []


NAME, SECTION = NAMES[6][0], NAMES[6][1]


def _project(parcels=("623",)):
    return {"project_id": "p", "anchor_recno": 1, "nodes": [
        {"recno": 1, "section": SECTION, "first_parcel": parcels[0], "parcels": list(parcels),
         "case_name": NAME, "land": ""}]}


@pytest.mark.parametrize("parcels, want", [(("623",), ["623", "519"]), (("623", "519", "7"), ["623", "519", "7"])])
def test_every_builder_puts_the_former_parcels_last_and_once(parcels, want):
    import backfill_own_parcels as bf
    record = SimpleNamespace(first_parcel=parcels[0], parcels=list(parcels), name=NAME, section=SECTION)
    assert L.own_parcels_of(record) == want
    assert L.anchor_search_key(_project(parcels))[3] == want
    assert bf.anchor_parcels(_project(parcels)) == want


CORE = "文山區萬隆段二小段623地號等1筆"
OWN23 = "變更臺北市文山區萬隆段二小段519地號等23筆土地都市更新權利變換計畫案"


@pytest.mark.parametrize("policy", ["gate", "search_guard"])
def test_the_units_older_case_passes_and_a_foreign_count_does_not(policy):
    def verdict(name, own):
        return L.membership_verdict(name, L.Unit(CORE, tuple(own), (1, 23), ""), policy, searched_parcel="623").accept
    own = L.anchor_search_key(_project())[3]
    assert not verdict(OWN23, ["623"]) and verdict(OWN23, own)
    assert not verdict(OWN23.replace("23筆", "9筆"), own)


def test_the_emission_writes_the_longer_list_and_keeps_the_file_time(tmp_path):
    """No case is read, so the last-write time ("when the cases were last read") must not move."""
    d = L.DiscoveryResult(project_id="p", land_core=CORE, own_parcels=["623"], own_counts=[23], status="resolved")
    L.save_project_cache(tmp_path, "p", d)
    f = tmp_path / "p" / "result.json"
    os.utime(f, (1_700_000_000, 1_700_000_000))
    record = SimpleNamespace(recno=1, first_parcel="623", parcels=["623"], name=NAME, section=SECTION,
                             district="文山區", district_land="文山區", land_count=23, orig_count=None, date="112/6/15")
    project = SimpleNamespace(project_id="p", anchor_recno=1, members=[record])
    got = L.discover_project_links(project, cache_dir=tmp_path)
    assert got.own_parcels == ["623", "519"]
    assert json.loads(f.read_text(encoding="utf-8"))["own_parcels"] == ["623", "519"]
    assert f.stat().st_mtime == 1_700_000_000
