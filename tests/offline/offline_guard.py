# -*- coding: utf-8 -*-
"""No test reaches the network: recorded answers are replayed, everything else is refused.

Measured 2026-12-23: 33 tests in 10 files asked gis.uro.taipei, twur.nlma.gov.tw or
data.taipei on every run, and 21 of them failed without a network. The nightly cycle runs
the suite between an ingest and its publication, so a stall of the city site could stop a
gazette that had nothing wrong with it (board step 5g).

``urllib.request.urlopen`` is the only door the package uses. The guard answers it from
``tests/fixtures/network_answers.json``, keyed on the address and the sorted form fields.
A request with no recorded answer is refused AND written to ``URTPE_NET_LOG``. The log is
what fails the test (``tests/conftest.py``): the callers catch a network error and go on, so
the refusal alone would leave the test green for the wrong reason.

A child process gets the same guard through ``sitecustomize.py`` in this directory, which
conftest puts on PYTHONPATH.

Record the answers of a new test (this asks the live sites, and adds to the named file):

    URTPE_RECORD_ANSWERS=tests/fixtures/network_answers.json python -m pytest tests/test_new.py
"""
from __future__ import annotations

import gzip
import io
import json
import os
import socket
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ANSWERS = Path(__file__).resolve().parents[1] / "fixtures" / "network_answers.json"
LOCAL = ("127.0.0.1", "::1", "localhost", "", None)

_real_urlopen = urllib.request.urlopen
_real_connect = socket.socket.connect
_real_getaddrinfo = socket.getaddrinfo


def recording() -> str:
    """The file that new answers go to, or "" in a normal run."""
    return os.environ.get("URTPE_RECORD_ANSWERS", "")


def request_key(req) -> str:
    """The address and the form fields in a fixed order, so a dict reorder is no new request."""
    url = req if isinstance(req, str) else req.full_url
    data = None if isinstance(req, str) else req.data
    if not data:
        return url
    fields = urllib.parse.parse_qsl(data.decode("utf-8"), keep_blank_values=True)
    return url + " " + urllib.parse.urlencode(sorted(fields), encoding="utf-8")


def _load(path=ANSWERS) -> dict:
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _log(what: str) -> None:
    path = os.environ.get("URTPE_NET_LOG")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(what + "\n")


class _Answer(io.BytesIO):
    status = 200
    code = 200

    def __init__(self, body: bytes, url: str):
        super().__init__(body)
        self.url = url
        self.headers = {}

    def getcode(self):
        return 200

    def geturl(self):
        return self.url

    def info(self):
        return self.headers


def _urlopen(req, *args, **kwargs):
    url = req if isinstance(req, str) else req.full_url
    if urllib.parse.urlsplit(url).hostname in LOCAL:
        return _real_urlopen(req, *args, **kwargs)
    key = request_key(req)
    if recording():
        body = _real_urlopen(req, *args, **kwargs).read()
        if body[:2] == b"\x1f\x8b":     # the city compresses some answers; the readers take both
            body = gzip.decompress(body)
        answers = _load(recording())
        answers[key] = body.decode("utf-8")
        Path(recording()).write_text(
            json.dumps(dict(sorted(answers.items())), ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8", newline="\n")
        return _Answer(body, url)
    answers = _load()
    if key in answers:
        return _Answer(answers[key].encode("utf-8"), url)
    _log(key)
    raise urllib.error.URLError(f"no recorded answer for {key} (tests/offline/offline_guard.py)")


def _connect(self, address, *args, **kwargs):
    if not isinstance(address, tuple) or address[0] in LOCAL or recording():
        return _real_connect(self, address, *args, **kwargs)
    _log(f"connect {address[0]}")
    raise OSError(f"the test suite refuses the network: {address[0]}")


def _getaddrinfo(host, *args, **kwargs):
    if host in LOCAL or recording():
        return _real_getaddrinfo(host, *args, **kwargs)
    _log(f"resolve {host}")
    raise socket.gaierror(f"the test suite refuses the network: {host}")


def install() -> None:
    urllib.request.urlopen = _urlopen
    socket.socket.connect = _connect
    socket.getaddrinfo = _getaddrinfo
