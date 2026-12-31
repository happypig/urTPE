# -*- coding: utf-8 -*-
"""The page shows the uid of a project, finds it and opens a link with it (openspec change project-uid-on-the-page, O18).

A `project_id` moves when a gazette adds an approval, and a kept link then opens nothing. The uid stays. The data is the
frozen one of `test_viewer_applications.py`; the uids are made here."""
from __future__ import annotations

import json
import re
import shutil
from urllib.parse import quote

import pytest

from tests.test_viewer_applications import FROM_FILE, LATE, PLATFORM, SHOW_ALL, SPLIT, UNIT, Page, _own, _payload, _text, _titles

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not available")

U, V, OLD, OLDER = "u-0123456789", "u-99887abcde", "u-aaaaaaaaaa", "u-bbbbbbbbbb"
GONE = "南港區-玉成段一小段-371地號等2筆"               # the name of LATE before a gazette changed it
STATE = "return [page.byId.detail.innerHTML, page.rows().filter(r => /active/.test(r.cls)).map(r => r.text)];"


@pytest.fixture
def page(tmp_path) -> Page:
    return Page(tmp_path)


def own(uids=None, retired=None) -> dict:
    """The daily file with a list."""
    return {**_own(), "project_uids": {LATE: U, FROM_FILE: V} if uids is None else uids, "retired_uids": retired or {}}


def link(pid="", uid="") -> str:
    return "#" + "&".join([*([f"project={quote(pid, safe='')}"] if pid else []), *([f"uid={uid}"] if uid else [])])


def opened(page, at, data=None, **more) -> str:
    """The title of the project that a link opens, whose row must be the only active one; or the text of an empty detail."""
    detail, active = page(STATE, link=at, applications=own() if data is None else data, **more)
    head = re.search(r"<h2>(.*?)</h2>", detail, re.S)
    if not head:
        assert active == [], "a row is selected and no project is open"
        return _text(detail)
    title = re.match(r"\S+?筆", _text(head[1]))[0]
    assert len(active) == 1 and active[0].startswith(title)
    return title


# ── the title ────────────────────────────────────────────────────────────────

def test_the_uid_stands_beside_the_title(page):
    detail = page.detail(LATE, applications=own())
    head = re.search(r"<h2>(.*?)</h2>", detail, re.S)[1]
    (mark,) = re.findall(r"<a [^>]*>[^<]*</a>", head)
    assert 'class="uid"' in mark and f'href="#uid={U}"' in mark and mark.endswith(f">{U}</a>")
    assert "本站的永久編號，不是市府的編號" in mark                                       # nobody must take it for a case number
    assert "這個編號原則上不變。" in mark                                               # a merge of two units retires one number (the user's words, 2026-12-29)
    assert head.index(LATE) < head.index(U) and detail.count(U) == 2


def test_no_row_of_the_list_shows_it(page):
    assert not any(U in r["html"] or V in r["html"] for r in page.rows(SHOW_ALL, applications=own()))


def test_a_project_without_a_uid_and_a_unit_look_as_before(page):
    for title in (PLATFORM, SPLIT, UNIT):
        assert page.detail(title, applications=own()) == page.detail(title, applications=_own()), title


def test_a_uid_of_a_project_that_the_page_does_not_have_shows_nowhere(page):
    """After a gazette the payload is newer than the list, until the next run of 03:00."""
    data = own({GONE: U})
    seen = page(SHOW_ALL + "return page.items().map(i => { i.onclick({}); return i.innerHTML + page.byId.detail.innerHTML; });", applications=data)
    before = page(SHOW_ALL + "return page.items().map(i => { i.onclick({}); return i.innerHTML + page.byId.detail.innerHTML; });", applications=_own())
    assert seen == before


# ── the search ───────────────────────────────────────────────────────────────

def found(page, text, data=None) -> list[str]:
    return _titles(page.rows(SHOW_ALL + f"page.byId.filter.value = {json.dumps(text)}; page.byId.filter.listeners.input();",
                             applications=own() if data is None else data))


@pytest.mark.parametrize("text", [U, "u-01234", f" {U} "])
def test_the_search_finds_a_uid(page, text):
    assert found(page, text) == [LATE]


def test_the_search_finds_a_retired_uid(page):
    data = own(retired={OLD: U, OLDER: U})
    assert found(page, OLD, data) == found(page, OLDER, data) == [LATE] and found(page, "u-cccccccccc", data) == []


def test_a_number_never_finds_a_project_by_its_uid(page):
    """Ten random digits: in 680 uids a text of two digits stands about 24 times, and the row would not say why it is there."""
    assert found(page, "0123456789") == [] and found(page, "99887") == []
    assert found(page, "玉成段一小段") == [LATE]


# ── the link that is written ─────────────────────────────────────────────────

def test_a_selection_writes_both_names(page):
    urls = page(SHOW_ALL + "".join(f"page.open({json.dumps(t)});" for t in (LATE, PLATFORM, UNIT)) + "return page.urls;", applications=own())
    assert urls[:2] == [link(LATE, U), link(PLATFORM)] and urls[2].startswith("#application=") and "uid" not in urls[2]
    assert opened(page, urls[0]) == LATE


# ── the link that is read ────────────────────────────────────────────────────

def test_a_link_opens_the_project_after_a_gazette_renamed_it(page):
    assert opened(page, link(GONE, U)) == LATE


def test_a_link_with_only_the_uid(page):
    assert opened(page, link(uid=U)) == LATE


def test_a_link_with_a_retired_uid(page):
    data = own(retired={OLD: U, OLDER: "u-dddddddddd"})
    assert opened(page, link(uid=OLD), data) == opened(page, link(GONE, OLD), data) == LATE
    assert "找不到" in opened(page, link(uid=OLDER), data)                                # its unit is not on the page


def test_an_unknown_uid_leaves_the_project_of_the_link(page):
    assert opened(page, link(LATE, "u-cccccccccc")) == LATE
    assert opened(page, link(LATE, U), _own()) == LATE                                   # a file without a list


def test_the_uid_decides_when_the_two_differ(page):
    """An old id can name another unit one day. The uid cannot."""
    assert opened(page, link(FROM_FILE, U)) == LATE


def test_nothing_is_found_and_no_other_project_opens(page):
    both, alone = opened(page, link(GONE, "u-cccccccccc")), opened(page, link(uid="u-cccccccccc"))
    for said in (both, alone):
        assert "找不到連結指定的單元" in said and "u-cccccccccc" in said and "請改用搜尋" in said
    assert "專案代碼會隨新的核定表改變" not in alone                                          # this link holds no 專案代碼
    assert "專案代碼會隨新的核定表改變" in opened(page, link(GONE))


def test_an_old_link_opens_as_before(page):
    assert opened(page, link(LATE)) == LATE


def test_the_link_of_an_application_goes_first(page):
    a = next(a for a in _own()["applications"] if a.get("project_id") == FROM_FILE)
    assert opened(page, f"#application={quote(a['id'], safe='')}&uid={U}") == FROM_FILE


def test_without_the_application_file_the_link_opens_by_its_name(page):
    """The two states without a daily file: a payload that holds applications, and the page of the approvals."""
    plain = _payload()
    plain.pop("applications_observed_at")
    for doc in (_payload(), plain):
        detail, active = page(STATE, link=link(LATE, U), projects=doc, applications=None)
        assert LATE in detail and U not in detail and len(active) == 1
    state = "return [(page.byId.detail || {}).innerHTML || null, page.rows()];"
    assert page(state, link=link(uid=U), projects=plain, applications=None) == page(state, link="", projects=plain, applications=None)


def test_the_uid_is_escaped(page):
    evil = '"><img src=x onerror=alert(1)>'
    detail = page.detail(LATE, applications=own({LATE: evil}))
    assert "<img src=x" not in detail and _text(detail).count("onerror") == 1
    assert "<img src=x" not in page(STATE, link=link(uid=quote(evil, safe="")), applications=own())[0]
