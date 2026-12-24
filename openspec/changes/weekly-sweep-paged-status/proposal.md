## Why

Three scheduled jobs run in an order that does not follow their data. The sweep ran every night at 00:30, before the cycle that brings new projects, and did nothing on most nights: of 33 recorded runs, 24 ended in seconds with no candidate, and the longest took 32 minutes. The pending
lane was to run at 06:30. The user decided on 2026-12-24: the jobs run one after the other from 00:30, each 30 minutes after the limit of the one before it, the sweep runs weekly on Wednesday (first Tuesday, changed the same day), and the status page follows that order with pages of 10 records.

## What Changes

- The schedule: `urtpe-cycle` daily 00:30, two hours at most; `urtpe-pending` daily 03:00, ten minutes at most; `urtpe-nightly-sweep` Wednesday 03:30, stops at 05:30.
- The status page: the order is cycle (with its search for new cases), pending lane, sweep, cache age. Each table of runs, and the review list, shows 10 records at a time. Each run table holds the newest 60 runs.
- The warning about the sweep starts after 8 days, not after 36 hours.
- `pending_applications.py` stops asking the city after 7 minutes and records the run as failed, so that the ten-minute limit of Windows never ends a run without a record.

## Capabilities

### Modified Capabilities

- `cycle-status-page`: the order, the pages of 10, 60 runs, the weekly warning.
- `pdf-cycle-coordinator`: the time of the cycle and its place in the schedule.

### New Capabilities

None. The time limit of the read is added to `pending-dataset`.

## Impact

`scripts/cycle_status.py`, `scripts/pending_applications.py`, their tests, `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html`, the board, and the three Windows tasks. No emitted file, no viewer page and no publisher changes.
