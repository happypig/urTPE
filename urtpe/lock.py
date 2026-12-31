"""Single-writer lock for pipeline runs.

The 2026-08-24 incident: four concurrent runs each treated a partially-populated
cache as authoritative and 47 project caches were wiped. The rule that prevents a
recurrence is structural rather than advisory — one run at a time per output tree.

The lock is a file holding the writer's pid and start time. A lock whose holder is
gone, or whose start is older than ``stale_after``, is reclaimable, because a
crashed run must not block the next one forever. The lock covers every path a run
mutates, including the gazette archive and the correction ledger, which is why it
is taken before the first read as well as before the first write.
"""

from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

LOCK_NAME = ".pipeline.lock"
#: The turn of a job that asks a portal and publishes what it found: the weekly sweep and the nightly city refresh. Each
#: holds it for its WHOLE run. The lock of the tree is free during its rebuild, and a second job that entered there would
#: publish the changes of the first, which its guard refuses (openspec nightly-city-refresh, D8).
PORTAL_JOB_LOCK = ".portal-job.lock"
EXIT_LOCK_HELD = 5  # the contract of urtpe.cli and of every tool that takes this lock
RELEASE_TRIES = 40  # a release tries to delete the file this often ...
RELEASE_PAUSE_S = 0.05  # ... with this pause between two tries: two seconds in all


class LockHeld(RuntimeError):
    """Another run holds the lock for this output tree."""


@dataclass
class LockInfo:
    pid: int
    started_at: float
    host: str = ""

    def age(self) -> float:
        return time.time() - self.started_at


class SingleWriterLock:
    """Exclusive, stale-reclaimable lock over one output tree."""

    def __init__(self, root: Path | str, *, stale_after: float = 6 * 3600.0,
                 name: str = LOCK_NAME):
        self.root = Path(root)
        self.path = self.root / name
        self.stale_after = stale_after
        self._held = False

    def _read(self) -> LockInfo | None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        try:
            return LockInfo(pid=int(data["pid"]), started_at=float(data["started_at"]),
                            host=str(data.get("host", "")))
        except (KeyError, TypeError, ValueError):
            return None

    def _alive(self, info: LockInfo) -> bool:
        if info.host and info.host != _hostname():
            # Another machine's lock; we cannot judge its liveness, so respect it
            # until it goes stale rather than stealing it.
            return info.age() < self.stale_after
        if info.age() >= self.stale_after:
            return False
        return _process_alive(info.pid)

    def holder(self) -> LockInfo | None:
        """Who holds this lock now, or None. READ ONLY: it creates nothing and it reclaims
        nothing. A lock that `acquire` would reclaim (stale, a dead process, an unreadable
        file) reads as not held, so "held" has one meaning in this module."""
        info = self._read()
        return info if info is not None and self._alive(info) else None

    def acquire(self) -> "SingleWriterLock":
        if self._held:
            return self  # idempotent for the holder: the file is ours already
        self.root.mkdir(parents=True, exist_ok=True)
        existing = self._read()
        if existing is not None and self._alive(existing):
            raise LockHeld(
                f"another run holds {self.path} "
                f"(pid {existing.pid} on {existing.host or 'this host'}, "
                f"{existing.age() / 60:.0f} min old). "
                "The single-writer rule forbids concurrent runs over one output tree.")
        # Create the final lock atomically (P2.1): O_CREAT|O_EXCL is the one
        # call that is exclusive on every platform. The previous
        # tmp-write-then-os.replace scheme raced — two simultaneous acquirers
        # both passed the liveness check, and on Windows the loser crashed with
        # PermissionError instead of getting the LockHeld contract.
        while True:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                break
            except FileExistsError:
                # Lost the race: re-check liveness, then either respect the
                # winner or reclaim a stale lock and try once more.
                existing = self._read()
                if existing is not None and self._alive(existing):
                    raise LockHeld(
                        f"another run holds {self.path} "
                        f"(pid {existing.pid} on {existing.host or 'this host'}, "
                        f"{existing.age() / 60:.0f} min old). "
                        "The single-writer rule forbids concurrent runs over one "
                        "output tree.")
                try:
                    self.path.unlink()
                except OSError:
                    pass
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"pid": os.getpid(), "started_at": time.time(),
                                 "host": _hostname()}))
        self._held = True
        return self

    def release(self) -> None:
        """Delete the lock file, and try again while another program has it open.

        Windows refuses to delete an open file, and each look at a lock (`holder()`) opens it for a
        moment. A file that stays names a process that lives on, so the sweep and the cycle, which
        release the tree and then start a child for it, were refused by their own lock (found on
        2026-12-30: 291 of 529 releases beside a fast reader left the file). While the file is
        there it names this process, so no other run takes the tree between two tries. After two
        seconds the release gives up and says so: it must not hide how the run itself ended."""
        if not self._held:
            return
        self._held = False
        for attempt in range(RELEASE_TRIES + 1):
            if attempt:
                time.sleep(RELEASE_PAUSE_S)
            try:
                self.path.unlink()
                return
            except FileNotFoundError:
                return
            except OSError as exc:
                error = exc
        print(f"[WARN] the lock file {self.path} could not be deleted ({error}); it still names this run "
              f"(pid {os.getpid()}) and reads as held until this process ends.", file=sys.stderr)

    def __enter__(self) -> "SingleWriterLock":
        return self.acquire()

    def __exit__(self, *exc) -> None:
        self.release()


@dataclass
class Turn:
    """How `take_turn` ended. `blocked_by` is "" when the caller now holds its lock. `holder` is
    the run that was in the way at the last look; None when it left at that moment."""

    waited_s: float
    blocked_by: str = ""
    holder: LockInfo | None = None


def take_turn(lock: SingleWriterLock, first: SingleWriterLock, *, wait_s: float = 0.0,
              settle_s: float = 60.0, poll_s: float = 30.0, stop_at: float | None = None,
              clock: Callable[[], float] = time.time,
              sleep: Callable[[float], None] = time.sleep) -> Turn:
    """Take `lock` when nobody holds it AND nobody holds `first`, the lock of a job that goes first.

    The gazette cycle leaves the lock of the output tree free between two of its steps, because
    each step takes it. So a free tree does not say that the cycle has ended; the lock that the
    cycle holds for its whole run does. This function only LOOKS at that one: a sweep that took
    it would make the next cycle stop before it polls. After `lock` is taken it looks again, and
    gives `lock` back when a cycle came in between (openspec sweep-waits-for-its-turn, D2/D3).

    With `wait_s` it first leaves `settle_s` for a job that starts at the same moment: Windows
    starts missed jobs together (2026-12-17: 2 seconds apart, in no fixed order). It gives up
    after `wait_s`, or at `stop_at` if that is earlier: a crawl that starts at its stop time asks
    nobody. Without `wait_s` it tries once."""
    start = clock()
    if wait_s > 0 and settle_s > 0:
        sleep(min(settle_s, wait_s))
    while True:
        blocked_by, held_by = "cycle", first.holder()
        if held_by is None:
            try:
                lock.acquire()
            except LockHeld:
                blocked_by, held_by = "writer", lock.holder()
            else:
                held_by = first.holder()
                if held_by is None:
                    return Turn(clock() - start)
                lock.release()
        left = start + wait_s - clock()
        if stop_at is not None:
            left = min(left, stop_at - clock())
        if left <= 0:
            return Turn(clock() - start, blocked_by, held_by)
        sleep(min(poll_s, left))
        if stop_at is not None and clock() >= stop_at:
            return Turn(clock() - start, blocked_by, held_by)


def take_job_turn(job: SingleWriterLock, tree: SingleWriterLock, first: SingleWriterLock, *, wait_s: float = 0.0,
                  settle_s: float = 60.0, poll_s: float = 30.0, stop_at: float | None = None,
                  clock: Callable[[], float] = time.time,
                  sleep: Callable[[float], None] = time.sleep) -> Turn:
    """Take both locks of a portal job, in this order: `job` (PORTAL_JOB_LOCK), then `tree`. One waiting time for both.

    `blocked_by` reads "job" when the other portal job runs. When the turn does not come, neither lock is held."""
    start = clock()
    turn = take_turn(job, first, wait_s=wait_s, settle_s=settle_s, poll_s=poll_s, stop_at=stop_at, clock=clock, sleep=sleep)
    if turn.blocked_by:
        return Turn(turn.waited_s, "job" if turn.blocked_by == "writer" else turn.blocked_by, turn.holder)
    try:
        turn = take_turn(tree, first, wait_s=max(0.0, start + wait_s - clock()), settle_s=0.0, poll_s=poll_s, stop_at=stop_at,
                         clock=clock, sleep=sleep)
    except BaseException:
        job.release()
        raise
    if turn.blocked_by:
        job.release()
    return Turn(clock() - start, turn.blocked_by, turn.holder)


def run_exclusive(root: Path | str, work: Callable[[], int | None]) -> int:
    """Run `work` with the lock over `root`: the simple form for a tool that a person starts.
    A held lock is exit 5 with the holder named, and `work` does not run. The lock goes back
    also when `work` raises."""
    lock = SingleWriterLock(root)
    try:
        lock.acquire()
    except LockHeld as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return EXIT_LOCK_HELD
    try:
        return work() or 0
    finally:
        lock.release()


def _hostname() -> str:
    import socket

    try:
        return socket.gethostname()
    except OSError:
        return ""


def _process_alive(pid: int) -> bool:
    """Whether ``pid`` names a live process, without signalling it.

    ``os.kill(pid, 0)`` is the POSIX idiom but is unsafe on Windows, where CPython
    implements it as ``TerminateProcess(handle, 0)`` — a zero-signal probe would
    *kill* the holder. The Windows path therefore opens a query handle instead.
    """
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return code.value == STILL_ACTIVE
            return False
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return True
    return True