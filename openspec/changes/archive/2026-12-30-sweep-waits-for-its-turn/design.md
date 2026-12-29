## Context

Actors: the maintainer, who reads the status page and starts tools by hand; Windows Task Scheduler, which starts `urtpe-cycle` (daily 00:30, 2 h), `urtpe-pending` (daily 03:00, 10 min) and `urtpe-nightly-sweep` (Wednesday 03:30). Events: a job starts on time; a job starts late with others; a writer finds a lock held; Windows ends a job at its limit.

Pipeline: PDF -> `raw.tsv` -> `clean.tsv` -> `merged.tsv` -> `projects.json` and the viewer payload. The sweep works beside it: it reads the payload, writes `data/.link_cache/`, and starts a rebuild and the publisher when a project changed.

Two locks matter, both files of `urtpe/lock.py`:

| Lock | Held by | For how long |
|---|---|---|
| `data/.pipeline.lock` | each writer of the output tree | the sweep: its whole crawl. The cycle: only inside each child command |
| `.pipeline.lock` in the archive root | the cycle | the whole run |

Measured from the logs on 2026-12-24: 33 sweeps, the longest 31.9 minutes. A cycle with a new gazette took 23.8 to 28.9 minutes on three nights, before `find_new_cases` joined it with up to 45 minutes. A cycle without a gazette takes about 10 seconds.

## Goals / Non-Goals

**Goals:** a lock that is held for a short time does not cost a week; the gazette goes first; a run that did nothing cannot look like a good run; every run ends with a record; every writer of the cache takes the lock.

**Non-Goals:** no change to `run_cycle.py`; no queue and no service; no finer locking inside the crawl; the pending lane keeps its own lock and does not wait (O-D4). After a late start it may read the payload of the day before, and the next run corrects that.

## Decisions

**D1. The sweep waits, the cycle does not.** A gazette is what readers wait for, and the cycle already keeps its hash for the next night. *Alternative:* both wait. Then the two-hour limit of the cycle would include the waiting time.

**D2. The sweep looks at the lock of the cycle and never takes it.** If it held that lock, a cycle that starts during a crawl would end as `another_cycle`, before it polls. *Alternative:* the cycle holds `data/` for its whole run. The design of A4 rejected that: its children take the same lock.

**D3. Take, then look again.** The order is: look at the cycle's lock, take the lock of `data/`, look at the cycle's lock again, and give back if a cycle came in between. The cycle takes its own lock first and looks at `data/` some seconds later, after its polls. So a sweep that gives back at once is out of the way.

**D4. One minute at the start, only when waiting is allowed.** On 2026-12-17 the two jobs started 2 seconds apart, and the order is not fixed. Without the minute, a sweep that is 1 second faster would hold `data/` for the whole crawl, and the gazette would wait until the next night. The price is one minute a week. A hand run without `--wait-minutes` does not pay it.

**D5. The duration starts when the lock is held.** Otherwise a wait of 75 minutes leaves 45 minutes of crawl. The scheduled run uses `--wait-minutes 90 --max-minutes 120 --deadline 00:15`. 90 minutes cover a cycle with a gazette (about 75). `00:15` is the last stop, so that a very late run does not meet the cycle of 00:30.

**D6. The limit of the Windows task becomes 4 hours** (now 2 h 30): 1 minute + 90 + 120 + the last project + the rebuild and the publication, a few minutes. An on-time run still ends its crawl at about 05:31. `--deadline 05:30` leaves the task.

**D7. Good means finished or quiet.** `_sweep_style` in `scripts/cycle_status.py` already sorts a record into finished, quiet, stopped and waiting. The warning counts the first two. The pending lane works the same way. A failed publication then also leads to the warning after 8 days, which is right: the payload is not published. Two records of today read `ok` although the run reached nothing, and must become "stopped": a run that asked nobody (its stop time had passed), and a run in which every search failed. The second one leaves no trace now: the branch of `OUTCOME_ERROR` writes the ledger and counts nothing. *Not chosen:* a share of failed searches as the limit. One weekly run asks about 25 projects, and a few errors are normal.

**D8. New fields, no new status word.** `waited_s` in every record of a run that was allowed to wait; `blocked_by` (`cycle` or `writer`) with `lock_held`; `stop_at` and `errors` in every record of a crawl. A record without `errors` counts as 0, so the 33 old records keep their style. The status words stay, so the page and the publisher need no change for them.

**D9. A public, read-only `holder()` on `SingleWriterLock`.** It uses the same private rules as `acquire`, so "held" has one meaning. The waiting loop is a small pure function that gets its clock and its sleep as arguments: the tests then need no real time and no second process.

**D10. The seven tools take the lock at the start of `main`.** They are short and hand-run, so the simplest form is enough: exit 5, no waiting. Each takes the lock of the tree that it writes: the parent of its cache directory, which is relative to the current directory in three of them and an option in two (`--cache`, `--out`). `repair_wiped_caches.py` has no `main` today: it runs when it is imported, on `data/.link_cache` of the current directory. So its first test runs it as a process of its own in a temporary tree and never imports it, and the change gives it a `main`.

The list is a measurement of 2026-12-24, made two times. The first search took every undated script under `scripts/` that names the cache, has a write call and does not use `SingleWriterLock`: five. It missed two that write through `LinksDiscovery` and hold no write call themselves, `run_links_from_js.py` and `validate_poc.py` (which also ran on import). The second search, during the implementation, took every caller of a function of `urtpe/links.py` that writes the cache. The others write elsewhere (`build_project_aliases.py`, `coverage_report.py`, `cycle_status.py`, `doc_measurements.py`, `explore_twurless_status.py`, `poll_p168.py`, `temp_unjoined_projects.py`). Dated one-off scripts and `probe_*.py` were left out.

**D11. The waiting also ends at the stop time.** `--deadline` is resolved from the start of the process, so a wait can outlast it. A crawl that starts after its stop time asks nobody. `lock_held` is the true word for that run.

## Risks / Trade-offs

- [A sweep that runs when a cycle starts still blocks a new gazette for one night] -> only after a late start of the sweep. `--deadline 00:15` makes the window at 00:30 narrow but does not close it: a sweep that starts between 00:15 and 00:30 reads 00:15 as the next day. The minute of D4 and the look at the cycle's lock cover the last part of that window. The hash stays, and the next cycle resumes it.
- [The sweep waits for a cycle that hangs] -> the wait ends after 90 minutes with `lock_held`, and the page warns after 8 days.
- [A stale lock of a dead process] -> `holder()` reads it as free, and `acquire` reclaims it as today.
- [`weekly-sweep-paged-status` stays open until its review in January 2027, and two deltas here build on it] -> archive it first. Its open review has a row of its own on the board ("Interval of the national sweep"), so its archive need not wait for that date.
- [The task limit of 4 hours is longer than the gap to another job] -> no other job starts between 03:30 and 00:30 today. The nightly city refresh (step 8) does not run on Wednesdays.

## Migration Plan

1. Merge the code. The task still runs with its old arguments, and the sweep behaves as before, except for the new check for a running cycle.
2. Save the XML of the task, then change its arguments and its limit (needs the user's word).
3. Observe the first weekly run.

Roll back: restore the XML; revert the commit.

## Open Questions

None that changes what is built. The numbers 90, 120 and 1 are read again at the review of the sweep's interval.
