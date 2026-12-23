# -*- coding: utf-8 -*-
"""The suite stays off the network (board step 5g; ``tests/offline/offline_guard.py``).

The nightly cycle runs the suite between an ingest and its publication, so a test that asks
the city's site can stop a gazette. These tests hold the guard itself; the guard holds the rest.
"""
from __future__ import annotations

import http.server
import json
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.request

import offline_guard
import pytest

UNKNOWN = "https://gis.uro.taipei/ashx/no_such_answer.ashx"


@pytest.fixture
def own_log(tmp_path, monkeypatch):
    """A log of its own: a refusal in here is the expected result, not a fault of the session."""
    path = tmp_path / "refused.log"
    monkeypatch.setenv("URTPE_NET_LOG", str(path))
    return path


def test_a_request_with_no_recorded_answer_is_refused_and_logged(own_log):
    with pytest.raises(urllib.error.URLError, match="no recorded answer"):
        urllib.request.urlopen(urllib.request.Request(UNKNOWN, data=b"case_id=1"), timeout=5)
    assert own_log.read_text(encoding="utf-8").strip() == UNKNOWN + " case_id=1"


def test_a_plain_socket_is_refused_too(own_log):
    with pytest.raises(OSError, match="refuses the network"):
        socket.create_connection(("twur.nlma.gov.tw", 443), timeout=5)
    with pytest.raises(OSError, match="refuses the network"):
        socket.create_connection(("192.0.2.1", 80), timeout=5)
    assert len(own_log.read_text(encoding="utf-8").splitlines()) == 2


def test_a_child_process_is_refused_too(own_log):
    out = subprocess.run(
        [sys.executable, "-c", f"import urllib.request; urllib.request.urlopen({UNKNOWN!r})"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert out.returncode != 0 and "no recorded answer" in out.stderr
    assert UNKNOWN in own_log.read_text(encoding="utf-8")


def test_a_recorded_answer_is_replayed_whatever_the_order_of_the_fields(own_log, tmp_path, monkeypatch):
    answers = tmp_path / "answers.json"
    monkeypatch.setattr(offline_guard, "_load", lambda path=answers: json.loads(answers.read_text(encoding="utf-8")))
    answers.write_text(json.dumps({UNKNOWN + " a=1&b=%E6%AE%B5": "回答"}), encoding="utf-8")
    req = urllib.request.Request(UNKNOWN, data="b=%E6%AE%B5&a=1".encode())
    with urllib.request.urlopen(req, timeout=5) as resp:
        assert resp.status == 200 and resp.read().decode("utf-8") == "回答"
    assert not own_log.exists()


def test_a_local_address_is_served(own_log):
    class Hello(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"hello")

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Hello)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/", timeout=5) as resp:
            assert resp.read() == b"hello"
    finally:
        server.shutdown()
        server.server_close()
    assert not own_log.exists()


def test_the_guard_fails_a_test_that_swallows_the_refusal(tmp_path):
    """The callers catch a network error and go on, so the refusal alone would pass."""
    root = offline_guard.ANSWERS.parents[2]
    test = root / "tests" / "conftest.py"
    child = tmp_path / "test_child.py"
    child.write_text(
        "import urllib.request\n"
        "def test_swallows():\n"
        "    try:\n"
        f"        urllib.request.urlopen({UNKNOWN!r})\n"
        "    except OSError:\n"
        "        pass\n", encoding="utf-8")
    (tmp_path / "conftest.py").write_text(
        "import importlib.util, sys\n"
        f"sys.path.insert(0, {str(root)!r})\n"
        f"spec = importlib.util.spec_from_file_location('suite_conftest', {str(test)!r})\n"
        "suite = importlib.util.module_from_spec(spec); spec.loader.exec_module(suite)\n"
        "pytest_configure = suite.pytest_configure\n"
        "_no_unrecorded_request = suite._no_unrecorded_request\n", encoding="utf-8")
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(child)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tmp_path)
    assert out.returncode == 1, out.stdout + out.stderr
    assert "reached for the network" in out.stdout and UNKNOWN in out.stdout
