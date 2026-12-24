# -*- coding: utf-8 -*-
"""The two portals behind ``urllib.request.urlopen``, in memory (last-asked-record).

The record of the last answer counts real connections only, so its tests must replace the connection and
not the adapters: a double of an adapter must never look like an answer of a portal.
"""
import json
import urllib.parse

BLOCK = "<html><body>Request rejected. Your support ID is 1234</body></html>"
SERVICES = {"Get_updcase_list.ashx": "search", "Get_project168_second.ashx": "dates", "get_project168_top.ashx": "headers",
            "Get_project168_third.ashx": "permits", "Get_project168_fourth.ashx": "rewards", "Get_project168.ashx": "list"}


def view_page(name="擬訂臺北市測試案", dates=(("事業計畫核定日期", "110.01.05"),), cases=(), updated="114.12.31"):
    """A national page with the parts that the pipeline reads, in the form of the live pages."""
    rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in dates)
    links = "".join(f'<a href="https://gis.uro.taipei/r_progress_detail.aspx?case_id={c}">案件</a>' for c in cases)
    return (f"<html><head><title>{name}-都更查詢</title></head><body><table><tr><td>項目</td><td>日期</td></tr>{rows}</table>"
            f'<div class="data_table_box">縣市政府案件連結{links}</div>'
            f"<p>本專案資料最後更新於 {updated}</p></body></html>")


class _Reply:
    headers: dict = {}

    def __init__(self, body):
        self.body = body.encode("utf-8")

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakePortals:
    """``say[(service, case id)]`` or ``say[service]``: rows, a text, or an exception to raise. Without an entry the
    city answers ``[]`` ("nothing") and the national portal does not answer."""

    def __init__(self):
        self.say, self.asked, self.slept = {}, [], []

    def urlopen(self, req, timeout=None):
        url = req if isinstance(req, str) else req.full_url
        fields = dict(urllib.parse.parse_qsl((getattr(req, "data", None) or b"").decode("utf-8")))
        name = url.rsplit("/", 1)[1]
        if name in SERVICES:
            service, what = SERVICES[name], fields.get("case_id") or fields.get("monobuf") or ""
        else:
            service, what = ("page", name) if "/view/" in url else ("titles", name)
        self.asked.append((service, what))
        reply = self.say.get((service, what), self.say.get(service))
        if callable(reply):
            reply = reply(fields)
        if reply is None:
            reply = OSError("no answer") if service in ("page", "titles") else []
        if isinstance(reply, BaseException):
            raise reply
        return _Reply(reply if isinstance(reply, str) else json.dumps(reply, ensure_ascii=False))

    def count(self, service):
        return sum(s == service for s, _ in self.asked)

    def install(self, monkeypatch):
        import time
        import urllib.request

        from urtpe import links
        monkeypatch.setattr(urllib.request, "urlopen", self.urlopen)
        monkeypatch.setattr(time, "sleep", self.slept.append)     # the waits between two attempts
        monkeypatch.setattr(links, "LAST_TAIPEI_API_ERROR", "")   # restored after the test: the poller tests read it
        return self
