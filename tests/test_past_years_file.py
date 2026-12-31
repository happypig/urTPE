# -*- coding: utf-8 -*-
"""An unchanged file of the past years is not loaded again (openspec past-years-file-unchanged).

From New Year until the past years hold 2026, each gazette night asked for 68 and 91 MB that were held already. The header of
the answer is the one of 2026-12-31. Only the publisher is a double; no test reaches the network."""
from __future__ import annotations

import io

import pytest

from tests import test_building_licences as LT
from tests import test_licence_files_renewed as L
from tests import test_permit_files_renewed as T
from urtpe import building_licences as B
from urtpe import permit_sources as P

YEARS = "90%E5%B9%B4%E8%87%B3{}%E5%B9%B4"


def header(year=114, stem="Taipei02_"):
    name = stem + YEARS.format(year) + ".xml"
    return f"attachment; filename=\"{name}\";filename*=UTF-8''{name}"


HELD = P.permit_records(T.OLD_PAST)             # its newest permit is of 114
SIZE = len(T.OLD_PAST)


@pytest.mark.parametrize("disposition", [
    header(), header(stem="Taipei01_"), "attachment; filename*=UTF-8''x" + YEARS.format(114) + ".xml", 'attachment; filename="Taipei02_90年至114年.xml"',
    'attachment; filename="Taipei02_90年至114年.xml"'.encode().decode("latin-1")], ids=["as received", "licences", "one form", "plain text", "raw bytes"])
def test_the_held_file(disposition):
    assert P.same_past_file(disposition, str(SIZE), SIZE, HELD)


@pytest.mark.parametrize("disposition,length,records", [
    (header(115), str(SIZE), HELD), (header(113), str(SIZE), HELD), (header(), str(SIZE + 1), HELD), (header(), None, HELD), (header(), "", HELD), (header(), "many", HELD),
    (None, str(SIZE), HELD), ("", str(SIZE), HELD), ('attachment; filename="Taipei02.xml"', str(SIZE), HELD), ("attachment", str(SIZE), HELD), (header(), str(SIZE), []),
    (header(), str(SIZE), P.permit_records(T.doc(T.permit(114, 1, day="9999")))), (header(), str(SIZE), P.permit_records(T.doc(T.permit(114, 1), T.permit(115, 1))))],
    ids=["a year was added", "a year went away", "another length", "no length", "an empty length", "no number", "no header", "an empty header", "a name without a year", "no name",
         "nothing held", "no readable day", "the held file is newer"])
def test_every_doubt_loads(disposition, length, records):
    assert not P.same_past_file(disposition, length, SIZE, records)


class Site:
    """data.taipei behind `urlopen`: the header and the body of each file, and which bodies were read."""

    def __init__(self, current, past, year=114, **headers):
        self.says, self.opened, self.read, self.open = {T.CURRENT: current, T.PAST: past, LT.CURRENT: current, LT.PAST: past}, [], [], 0
        self.year, self.headers = year, headers

    def __call__(self, url, timeout=None):
        rid, site = url.rsplit("=", 1)[1], self
        body = self.says[rid]
        self.opened.append(rid)
        self.open += 1

        class Answer(io.BytesIO):
            headers = {"Content-Length": str(len(body)), "Content-Disposition": header(site.year), **site.headers}

            def read(self, *a):
                site.read.append(rid)
                return super().read(*a)

            def close(self):
                site.open -= not self.closed
                super().close()
        return Answer(body)


@pytest.fixture
def files(tmp_path):
    return T.Files(tmp_path / "gazettes")


def renew(files, site, monkeypatch, **kw):
    monkeypatch.setattr("urllib.request.urlopen", site)
    out = P.renew_permit_files(files.root, write=True, **kw)
    assert site.open == 0, "each answer is closed"
    return out


def test_the_night_after_new_year_reads_the_small_file_only(files, monkeypatch):
    site = Site(T.YEAR_2027, T.OLD_PAST)
    out = renew(files, site, monkeypatch)
    assert site.opened == [T.CURRENT, T.PAST] and site.read == [T.CURRENT], "one request, and no body"
    assert out["status"] == "refused" and "2 held permits" in out["cause"] and out["cause"].endswith("the file of the past years did not change")
    assert files.held() == (T.OLD_CURRENT, T.OLD_PAST)


@pytest.mark.parametrize("year,extra", [(115, {}), (114, {"Content-Length": None}), (114, {"Content-Disposition": None})], ids=["the name has the new year", "no length", "no name"])
def test_the_new_file_is_loaded(files, monkeypatch, year, extra):
    site = Site(T.YEAR_2027, T.PAST_WITH_2026, year, **extra)
    assert renew(files, site, monkeypatch)["status"] == "renewed"
    assert site.read == [T.CURRENT, T.PAST] and files.held() == (T.YEAR_2027, T.PAST_WITH_2026)


def test_a_loaded_file_that_does_not_help_is_no_unchanged_one(files, monkeypatch):
    out = renew(files, Site(T.YEAR_2027, T.OLD_PAST, 115), monkeypatch)
    assert out["status"] == "refused" and "did not change" not in out["cause"]


def test_a_normal_night_opens_the_small_file_only(files, monkeypatch):
    site = Site(T.NEWER, T.OLD_PAST)
    assert renew(files, site, monkeypatch)["status"] == "renewed" and site.opened == site.read == [T.CURRENT]


@pytest.mark.parametrize("broken", [T.CUT, None], ids=["cut", "absent"])
def test_without_a_readable_held_file_the_body_is_loaded(files, monkeypatch, broken):
    files.put(T.OLD_CURRENT, broken)
    site = Site(T.OLD_CURRENT, T.OLD_PAST)
    assert renew(files, site, monkeypatch)["status"] == "renewed" and site.read == [T.CURRENT, T.PAST]


def test_the_building_licences_follow_the_same_rule(tmp_path, monkeypatch):
    folder = tmp_path / "gazettes" / "licences"
    folder.mkdir(parents=True)
    for rid, body in ((LT.CURRENT, L.OLD_CURRENT), (LT.PAST, L.OLD_PAST)):
        (folder / (rid + ".xml")).write_bytes(body)
    site = Site(L.YEAR_2027, L.OLD_PAST)
    monkeypatch.setattr("urllib.request.urlopen", site)
    out = P.renew_permit_files(tmp_path / "gazettes", pair=B.LICENCE_FILES, write=True)
    assert out["status"] == "refused" and "did not change" in out["cause"] and site.read == [LT.CURRENT]
