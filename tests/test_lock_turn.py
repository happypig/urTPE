# -*- coding: utf-8 -*-
"""The waiting loop: a job that finds a lock held waits for its turn.

openspec sweep-waits-for-its-turn (board U13, A13). The sweep ended at once on a held lock.
Since it runs once a week that costs a week. The locks here are real and in a temp directory.
The clock and the sleep are not, so no test waits.
"""
from __future__ import annotations

import time

import pytest

from urtpe.lock import PORTAL_JOB_LOCK, SingleWriterLock, run_exclusive, take_job_turn, take_turn


class World:
    """A clock that moves only when the loop sleeps, and things that happen at a given time."""

    def __init__(self, tmp_path):
        self.now, self.events, self.slept = 0.0, [], []
        self.tree = SingleWriterLock(tmp_path / "data")          # what the sweep wants
        self.first = SingleWriterLock(tmp_path / "gazettes")     # what the sweep looks at
        self.writer = SingleWriterLock(tmp_path / "data")
        self.cycle = SingleWriterLock(tmp_path / "gazettes")

    def at(self, when, what):
        self.events.append((when, what))
        self.events.sort(key=lambda e: e[0])

    def sleep(self, seconds):
        assert seconds > 0, "a sleep of nothing would spin"
        self.slept.append(seconds)
        end = self.now + seconds
        while self.events and self.events[0][0] <= end:
            self.now, what = self.events.pop(0)
            what()
        self.now = end

    def turn(self, **kw):
        kw = {"wait_s": 600, "settle_s": 60, "poll_s": 30, **kw}
        return take_turn(self.tree, self.first, clock=lambda: self.now, sleep=self.sleep, **kw)

    def holds(self):
        return self.tree.path.exists() and self.tree._held


@pytest.fixture
def world(tmp_path):
    w = World(tmp_path)
    yield w
    for lock in (w.tree, w.writer, w.cycle):
        lock.release()


def test_a_free_tree_is_taken_after_the_first_minute(world):
    turn = world.turn()
    assert world.holds() and turn.blocked_by == "" and turn.waited_s == 60


def test_without_a_waiting_time_nothing_is_waited_for(world):
    turn = world.turn(wait_s=0)
    assert world.holds() and turn.waited_s == 0 and world.slept == []


def test_a_cycle_that_starts_in_the_first_minute_goes_first(world):
    world.at(2, world.cycle.acquire)
    world.at(200, world.cycle.release)
    turn = world.turn()
    assert world.holds() and 200 <= turn.waited_s <= 230


def test_the_gap_between_two_steps_of_a_cycle_is_not_used(world):
    """The tree is free the whole time; only the cycle's own lock says that it runs."""
    world.cycle.acquire()
    world.at(300, world.cycle.release)
    taken = []
    acquire = world.tree.acquire
    world.tree.acquire = lambda: taken.append(world.now) or acquire()
    world.turn()
    assert taken and min(taken) >= 300


def test_a_cycle_that_comes_between_the_look_and_the_take_gets_the_tree_back(world):
    acquire, tries = world.tree.acquire, []

    def slow_acquire():
        if not tries:
            world.cycle.acquire()                       # it starts in this very moment
            world.at(world.now + 90, world.cycle.release)
            world.at(world.now + 1, lambda: tries.append(world.tree.path.exists()))
        tries.append("take")
        return acquire()
    world.tree.acquire = slow_acquire
    turn = world.turn()
    assert tries[:2] == ["take", False], "the tree must be free a second later"
    assert world.holds() and turn.waited_s >= 150


@pytest.mark.parametrize("who,word", [("cycle", "cycle"), ("writer", "writer")])
def test_the_waiting_ends_and_says_who_was_in_the_way(world, who, word):
    getattr(world, who).acquire()
    turn = world.turn()
    assert turn.blocked_by == word and turn.waited_s == 600
    assert not world.tree._held


def test_a_held_tree_without_a_waiting_time_ends_at_once(world):
    world.writer.acquire()
    turn = world.turn(wait_s=0)
    assert turn.blocked_by == "writer" and turn.waited_s == 0 and world.slept == []


def test_the_waiting_ends_at_the_stop_time_when_that_is_first(world):
    world.writer.acquire()
    world.at(400, world.writer.release)
    turn = world.turn(stop_at=250.0)
    assert turn.blocked_by == "writer" and turn.waited_s == 250 and not world.tree._held


def test_a_tree_that_is_free_in_the_moment_of_the_stop_time_is_not_taken(world):
    """A crawl that starts at its stop time asks nobody."""
    world.writer.acquire()
    world.at(250, world.writer.release)
    assert world.turn(stop_at=250.0).blocked_by == "writer"
    assert not world.tree._held


def test_the_lock_of_the_cycle_is_never_touched(world):
    world.cycle.acquire()
    before = world.cycle.path.read_bytes()
    world.turn()
    assert world.cycle.path.read_bytes() == before
    world.cycle.release()
    world.turn()
    assert not world.cycle.path.exists()


# --- the simple form for tools that a person starts ---------------------------------------------

def test_a_tool_runs_inside_the_lock_and_gives_it_back(tmp_path):
    lock = SingleWriterLock(tmp_path)
    seen = []
    assert run_exclusive(tmp_path, lambda: seen.append(lock.path.exists())) == 0
    assert run_exclusive(tmp_path, lambda: 3) == 3
    assert seen == [True] and not lock.path.exists()


def test_a_tool_that_finds_the_lock_held_does_nothing_and_names_the_holder(tmp_path, capsys):
    with SingleWriterLock(tmp_path):
        assert run_exclusive(tmp_path, lambda: pytest.fail("it ran")) == 5
    assert "pid" in capsys.readouterr().err


def test_a_tool_that_fails_gives_the_lock_back(tmp_path):
    for error in (RuntimeError, SystemExit):
        def boom():
            raise error("no")
        with pytest.raises(error):
            run_exclusive(tmp_path, boom)
        assert not SingleWriterLock(tmp_path).path.exists()


# --- two jobs that ask a portal exclude each other for their whole runs (openspec nightly-city-refresh, D8) ---------

@pytest.fixture
def jobs(world, tmp_path):
    world.job = SingleWriterLock(tmp_path / "data", name=PORTAL_JOB_LOCK)
    world.other = SingleWriterLock(tmp_path / "data", name=PORTAL_JOB_LOCK)

    def turn(**kw):
        kw = {"wait_s": 600, "settle_s": 60, "poll_s": 30, **kw}
        return take_job_turn(world.job, world.tree, world.first, clock=lambda: world.now, sleep=world.sleep, **kw)
    world.job_turn = turn
    yield world
    for lock in (world.job, world.other):
        lock.release()


def test_a_free_way_gives_both_locks(jobs):
    turn = jobs.job_turn()
    assert jobs.job._held and jobs.holds() and turn.blocked_by == "" and turn.waited_s == 60
    assert jobs.job.path.name == ".portal-job.lock" != jobs.tree.path.name


def test_the_other_job_keeps_its_turn_while_the_tree_is_free(jobs):
    """Between its last question and its commit a job holds only its own lock. A sweep that entered there would publish the
    changes of the refresh, and its guard would refuse."""
    jobs.other.acquire()
    jobs.at(200, jobs.other.release)
    turn = jobs.job_turn()
    assert jobs.job._held and jobs.holds() and 200 <= turn.waited_s <= 230


def test_a_cycle_goes_before_both(jobs):
    jobs.cycle.acquire()
    jobs.at(300, jobs.cycle.release)
    assert jobs.job_turn().blocked_by == "" and jobs.now >= 300


@pytest.mark.parametrize("who,word", [("other", "job"), ("writer", "writer"), ("cycle", "cycle")])
def test_a_turn_that_does_not_come_leaves_no_lock_and_waits_no_longer(jobs, who, word):
    getattr(jobs, who).acquire()
    turn = jobs.job_turn()
    assert turn.blocked_by == word and turn.waited_s == 600 and turn.holder is not None
    assert not jobs.job._held and not jobs.tree._held


def test_the_two_waits_share_one_waiting_time(jobs):
    jobs.other.acquire()
    jobs.writer.acquire()
    jobs.at(400, jobs.other.release)
    turn = jobs.job_turn()
    assert turn.blocked_by == "writer" and turn.waited_s == 600 and not jobs.job._held


def test_a_dead_holder_does_not_stop_the_job(jobs):
    jobs.job.path.parent.mkdir(parents=True, exist_ok=True)
    jobs.job.path.write_text('{"pid": 4000000, "started_at": %r, "host": ""}' % time.time(), encoding="utf-8")
    assert jobs.job_turn(wait_s=0).blocked_by == "" and jobs.job._held
