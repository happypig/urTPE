# -*- coding: utf-8 -*-
"""The page shows the uid of a unit without an approval, finds it and opens a link with it (openspec change
uid-for-pending-units, O13). The data is the frozen one of `test_viewer_applications.py`; the uids are made here."""
from __future__ import annotations

import json
import re
import shutil
from urllib.parse import quote

import pytest

from tests.test_project_uid_page import V, found, link, opened, own
from tests.test_viewer_applications import FROM_FILE, LATE, SHOW_ALL, UNIT, Page, _own, _text

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not available")

W, OLD = "u-1234567890", "u-cccccccccc"


@pytest.fixture
def page(tmp_path) -> Page:
    return Page(tmp_path)


def data(uid=W, **more) -> dict:
    """The daily file of step 28, and a uid for UNIT."""
    out = own(**more)
    next(u for u in out["units"] if u["name"] == UNIT)["uid"] = uid
    return out


def members() -> list[str]:
    return next(u for u in _own()["units"] if u["name"] == UNIT)["members"]


def app(i, uid="") -> str:
    return f"#application={quote(i, safe='')}" + (f"&uid={uid}" if uid else "")


def head(page, applications) -> str:
    return re.search(r"<h2>(.*?)</h2>", page.detail(UNIT, applications=applications), re.S)[1]


def test_the_uid_stands_beside_the_title_of_a_unit(page):
    title = head(page, data())
    (mark,) = re.findall(r"<a [^>]*>[^<]*</a>", title)
    assert 'class="uid"' in mark and f'href="#uid={W}"' in mark and mark.endswith(f">{W}</a>")
    assert "本站的永久編號，不是市府的編號" in mark and "核定" in mark and "更正" in mark
    assert "專案代碼" not in mark, "a unit has no 專案代碼"
    assert "這個編號原則上不變" in mark, "a merge of two units retires one number (the user's words, 2026-12-29)"


def test_the_text_of_a_project_promises_no_more(page):
    """A merge can retire the uid of a project too (the user's words, 2026-12-29)."""
    detail = page.detail(LATE, applications=data())
    (mark,) = re.findall(r'<a class="uid"[^>]*>', detail)
    assert "專案代碼會隨新的核定表改變，這個編號原則上不變。" in mark


def test_without_a_uid_a_unit_looks_as_before(page):
    assert page.detail(UNIT, applications=own()) == page.detail(UNIT, applications=_own())
    assert "uid" not in head(page, own())


def test_no_row_of_the_list_shows_the_uid_of_a_unit(page):
    assert not any(W in r["html"] for r in page.rows(SHOW_ALL, applications=data()))


@pytest.mark.parametrize("text, hit", [(W, True), ("u-1234", True), (OLD, True), ("1234567890", False)])
def test_the_search_for_the_uid_of_a_unit(page, text, hit):
    assert found(page, text, data(retired={OLD: W})) == ([UNIT] if hit else [])


def test_a_selection_writes_the_application_and_the_uid(page):
    js = SHOW_ALL + f"page.open({json.dumps(UNIT)}); return page.urls;"
    (url,), (plain,) = page(js, applications=data()), page(js, applications=own())
    assert url == f"{plain}&uid={W}" and plain.startswith("#application=") and "uid" not in plain
    assert opened(page, url, data()) == opened(page, plain, data()) == UNIT


def test_the_uid_opens_the_unit_when_the_number_was_corrected(page):
    assert opened(page, app("a-0000000000", W), data()) == opened(page, link(uid=W), data()) == UNIT
    assert opened(page, link(uid=OLD), data(retired={OLD: W})) == UNIT


def test_after_the_approval_the_uid_opens_the_project(page):
    """The kept link of a unit. The application is gone from the list, and the file names a project for the uid."""
    after = own({FROM_FILE: W})
    assert opened(page, app("a-0000000000", W), after) == opened(page, link(uid=W), after) == FROM_FILE


def test_the_application_goes_before_the_uid(page):
    """The two can differ after a split. The application is what the reader looked at."""
    assert opened(page, app(members()[-1], V), data()) == UNIT


def test_neither_the_application_nor_the_uid_is_known(page):
    said = opened(page, app("a-0000000000", "u-dddddddddd"), data())
    assert "找不到連結指定的申請案" in said and "請改用搜尋" in said


def test_a_link_inside_the_page_still_names_one_application(page):
    """The links in the notes and in the table are of one application, so they hold no uid."""
    assert f"&amp;uid={W}" not in page.detail(UNIT, applications=data()) and f"&uid={W}" not in page.detail(UNIT, applications=data())


def test_the_uid_of_a_unit_is_escaped(page):
    title = head(page, data('u-"><img src=x>'))
    assert "<img" not in title and _text(title).count("u-") == 1
