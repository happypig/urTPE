"""Single-writer lock tests.

Task 11.5 of robust-gazette-ingestion. The 2026-08-24 incident wiped 47 project
caches because four runs wrote concurrently; the rule is enforced structurally here.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from urtpe import cli
from urtpe.lock import LockHeld, LockInfo, SingleWriterLock
from tests.gazette_fixtures import ROC_ROWS, write_gazette

REPO = Path(__file__).resolve().parents[1]


def test_lock_is_acquirable_and_released(tmp_path):
    lock = SingleWriterLock(tmp_path)
    lock.acquire()
    assert lock.path.exists()
    lock.release()
    assert not lock.path.exists()


def test_second_acquisition_is_refused(tmp_path):
    first = SingleWriterLock(tmp_path)
    first.acquire()
    try:
        with pytest.raises(LockHeld):
            SingleWriterLock(tmp_path).acquire()
    finally:
        first.release()


def test_context_manager_releases_on_error(tmp_path):
    with pytest.raises(RuntimeError):
        with SingleWriterLock(tmp_path):
            raise RuntimeError("boom")
    assert not SingleWriterLock(tmp_path).path.exists()


def test_lock_from_a_dead_process_is_reclaimed(tmp_path):
    """A crashed run must not block the next one forever."""
    from urtpe.lock import _hostname, _process_alive

    lock = SingleWriterLock(tmp_path)
    lock.root.mkdir(parents=True, exist_ok=True)
    lock.path.write_text(json.dumps({"pid": 999_999_999, "started_at": time.time(),
                                     "host": _hostname()}), encoding="utf-8")
    lock.acquire()
    assert lock._held


def test_process_probe_does_not_kill_the_probee(tmp_path):
    """A liveness probe must never signal the process it inspects.

    `os.kill(pid, 0)` is the POSIX idiom but on Windows CPython implements it as
    TerminateProcess(handle, 0), which would kill the holder — including pytest
    itself when the holder is this process.
    """
    import subprocess
    import sys

    from urtpe.lock import _process_alive

    code = "import time,sys; sys.stdout.write('up'); sys.stdout.flush(); time.sleep(30)"
    proc = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE)
    try:
        assert proc.stdout is not None
        assert proc.stdout.read(2) == b"up"
        assert _process_alive(proc.pid) is True
        assert proc.poll() is None, "the probe must not have terminated the process"
    finally:
        proc.kill()
        proc.wait(timeout=10)


def test_process_probe_reports_a_dead_pid():
    from urtpe.lock import _process_alive

    assert _process_alive(999_999_999) is False
    assert _process_alive(0) is False
    assert _process_alive(-1) is False


def test_lock_older_than_stale_after_is_reclaimed(tmp_path):
    lock = SingleWriterLock(tmp_path, stale_after=1.0)
    lock.root.mkdir(parents=True, exist_ok=True)
    lock.path.write_text(json.dumps({"pid": os.getpid(), "started_at": time.time() - 10,
                                     "host": ""}), encoding="utf-8")
    lock.acquire()
    assert lock._held


def test_corrupt_lock_file_is_reclaimed(tmp_path):
    lock = SingleWriterLock(tmp_path)
    lock.root.mkdir(parents=True, exist_ok=True)
    lock.path.write_text("{garbage", encoding="utf-8")
    lock.acquire()
    assert lock._held


def test_foreign_host_lock_is_respected_until_stale(tmp_path):
    lock = SingleWriterLock(tmp_path, stale_after=3600.0)
    lock.root.mkdir(parents=True, exist_ok=True)
    lock.path.write_text(json.dumps({"pid": 4242, "started_at": time.time(),
                                     "host": "some-other-machine"}), encoding="utf-8")
    with pytest.raises(LockHeld):
        lock.acquire()


def test_cli_refuses_a_concurrent_run_and_writes_nothing(tmp_path):
    pdf = tmp_path / "g.pdf"
    write_gazette(str(pdf), ROC_ROWS, published="統計至115年8月11日")
    out = tmp_path / "out"
    out.mkdir()

    held = SingleWriterLock(out)
    held.acquire()
    try:
        assert cli.main([str(pdf), "-o", str(out)]) == 5
        assert not (out / "raw.tsv").exists()
        assert not (out / "projects.json").exists()
    finally:
        held.release()

    # With the lock released the same run succeeds.
    assert cli.main([str(pdf), "-o", str(out)]) == 0
    assert (out / "projects.json").exists()


def test_lock_records_the_writing_process(tmp_path):
    lock = SingleWriterLock(tmp_path)
    lock.acquire()
    info = json.loads(lock.path.read_text(encoding="utf-8"))
    assert info["pid"] == os.getpid()
    assert info["started_at"] > 0
    lock.release()


def test_lock_info_age_is_monotonic(tmp_path):
    info = LockInfo(pid=1, started_at=time.time() - 60)
    assert info.age() >= 60

# --- looking at a lock (openspec sweep-waits-for-its-turn): it must change nothing ------------

def _put(lock, **over):
    lock.root.mkdir(parents=True, exist_ok=True)
    info = {"pid": os.getpid(), "started_at": time.time(), "host": ""}
    info.update(over)
    lock.path.write_text(json.dumps(info), encoding="utf-8")
    return lock.path.read_bytes()


def test_the_holder_of_a_held_lock_is_named(tmp_path):
    held = SingleWriterLock(tmp_path).acquire()
    try:
        assert SingleWriterLock(tmp_path).holder().pid == os.getpid()
    finally:
        held.release()
    assert SingleWriterLock(tmp_path).holder() is None


@pytest.mark.parametrize("over", [{"pid": 999_999_999}, {"started_at": 1.0}],
                         ids=["dead process", "stale"])
def test_a_lock_that_could_be_reclaimed_reads_as_free_and_stays(tmp_path, over):
    lock = SingleWriterLock(tmp_path)
    before = _put(lock, **over)
    assert lock.holder() is None
    assert lock.path.read_bytes() == before, "looking must not reclaim the lock"


def test_an_unreadable_lock_reads_as_free_and_stays(tmp_path):
    lock = SingleWriterLock(tmp_path)
    lock.path.write_text("{garbage", encoding="utf-8")
    assert lock.holder() is None
    assert lock.path.read_text(encoding="utf-8") == "{garbage"


def test_looking_at_a_tree_that_does_not_exist_creates_nothing(tmp_path):
    assert SingleWriterLock(tmp_path / "no" / "tree").holder() is None
    assert list(tmp_path.iterdir()) == []


def test_another_machines_lock_reads_as_held_until_it_is_stale(tmp_path):
    lock = SingleWriterLock(tmp_path, stale_after=3600.0)
    _put(lock, pid=4242, host="some-other-machine")
    assert lock.holder().pid == 4242


# -- a release beside a reader (2026-12-30) ------------------------------------------------
# Windows refuses to delete a file that another program has open. `release()` ignored that, so the
# file stayed and named a process that lived on: the sweep and the cycle then refused their own child
# with exit 5. A person who looks at the lock (`holder()`) is such a reader.


def _reader_for(path, seconds):
    """Hold the lock file open for a moment, as a look at the lock or a virus scanner does."""
    opened = threading.Event()

    def read():
        with path.open(encoding="utf-8"):
            opened.set()
            time.sleep(seconds)

    thread = threading.Thread(target=read)
    thread.start()
    assert opened.wait(5)
    return thread


def test_a_lock_that_is_read_at_the_release_is_gone_after_it(tmp_path, capsys):
    lock = SingleWriterLock(tmp_path).acquire()
    reader = _reader_for(lock.path, 0.4)
    lock.release()
    assert not lock.path.exists() and SingleWriterLock(tmp_path).holder() is None
    reader.join()
    assert capsys.readouterr().err == ""


def test_a_child_gets_the_tree_after_a_release_beside_a_reader(tmp_path):
    lock = SingleWriterLock(tmp_path).acquire()
    reader = _reader_for(lock.path, 0.4)
    lock.release()
    child = subprocess.run([sys.executable, "-c", "import sys; from urtpe.lock import run_exclusive; "
                            "sys.exit(run_exclusive(sys.argv[1], lambda: 0))", str(tmp_path)],
                           cwd=REPO, capture_output=True, text=True)
    reader.join()
    assert child.returncode == 0, child.stderr


def test_a_lock_file_that_stays_is_named_and_stops_nothing(tmp_path, monkeypatch, capsys):
    """The release gives up after its time, says which file stays, and does not hide the result of the run."""
    lock = SingleWriterLock(tmp_path).acquire()
    waits = []
    monkeypatch.setattr(Path, "unlink", lambda self, missing_ok=False: (_ for _ in ()).throw(PermissionError(13, "in use")))
    monkeypatch.setattr("urtpe.lock.time.sleep", waits.append)
    lock.release()
    said = capsys.readouterr().err
    assert str(lock.path) in said and "pid %d" % os.getpid() in said
    assert 1 <= sum(waits) <= 3                                     # it tried for a while, and not for ever
    lock.release()                                                  # not held any more: a second call does nothing
    assert capsys.readouterr().err == ""


def test_a_lock_file_that_is_gone_already_needs_no_second_try(tmp_path, monkeypatch, capsys):
    lock = SingleWriterLock(tmp_path).acquire()
    lock.path.unlink()
    monkeypatch.setattr("urtpe.lock.time.sleep", lambda s: pytest.fail("it waited for a file that is not there"))
    lock.release()
    assert capsys.readouterr().err == ""
