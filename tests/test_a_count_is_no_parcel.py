"""The number in 等21筆 is a count, not parcel 21.

Measured 2026-12-23: 雅祥段一小段6's own parcels hold a parcel 21 and the unit declares 21 parcels, so
the name of the neighbour 228-5 (等21筆, 1,054 m² against 8,850 m²) passed both halves of the unit rule
through one number, and find-new-cases joined 11510012 to it. It was the only one of 3,156 name
verdicts that rested on a count.
"""
from __future__ import annotations

import pytest

from urtpe import links as L
from urtpe import new_cases

CORE = "信義區雅祥段一小段6地號等21筆"
OWN = ("6", "10", "16", "16-8", "19", "20", "20-1", "21", "22", "293", "295")
NEIGHBOUR = "擬訂臺北市信義區雅祥段一小段228-5地號等21筆土地都市更新事業計畫及權利變換計畫案"
UNIT = L.Unit(CORE, OWN, (16, 21), "")


@pytest.mark.parametrize("policy", ["gate", "search_guard"])
def test_a_neighbour_with_the_same_count_is_refused(policy):
    kw = {"searched_parcel": "6"} if policy == "search_guard" else {}
    assert not L.membership_verdict(NEIGHBOUR, UNIT, policy, **kw).accept


def test_the_neighbour_fits_no_project():
    assert list(new_cases.Units({"6": UNIT}).fits(NEIGHBOUR)) == []


@pytest.mark.parametrize("count", ["等21筆", "等 21 筆", "等3筆(原21筆)", "等21(原23)筆", "等23(原21)筆", "21筆"])
def test_no_spelling_of_a_count_is_a_parcel(count):
    name = f"擬訂臺北市信義區雅祥段一小段228-5地號{count}土地都市更新事業計畫案"
    assert L._parcel_rule(name, "21", OWN) == ""


@pytest.mark.parametrize("cell", ["21地號等21筆", "21等21筆", "228-5、21地號等21筆", "21、228-5地號等2筆", "21地號1筆"])
def test_the_parcel_itself_still_counts(cell):
    name = f"擬訂臺北市信義區雅祥段一小段{cell}土地都市更新事業計畫案"
    assert L._parcel_rule(name, "21", OWN) == "exact"
