# Validation of a10-cycle-status-sweep-record (measured 2026-11-29)

This file records what group 5 of `tasks.md` measured. The real `cycle_status.html` and the real
`sweep_runs.jsonl` were only read. Every generated page went to the scratchpad directory, outside
the repository.

## Task 5.1: the page from the real sweep record

`python scripts/cycle_status.py --out <scratchpad>/a10_preview.html` exited 0.

| File | SHA-256 (first 16) before | After |
| --- | --- | --- |
| `D:\project\urtpe-gazettes\cycle_status.html` (the real page) | `8d96c16a89740097` | `8d96c16a89740097` |
| `data/.link_cache/sweep_runs.jsonl` (the real sweep record) | `8b0725c83884c6b6` | `8b0725c83884c6b6` |

Neither file changed.

## Task 5.2: the nights it shows

The generated page listed 8 nights, newest first. The sweep warning and the cycle warning were
both off.

| Night (started) | Style | Status | Updated | Rebuild | Publish |
| --- | --- | --- | --- | --- | --- |
| 2026-11-29 00:30 | finished | ok | 10 | ok | (empty: before A9) |
| 2026-11-28 00:30 | finished | ok | 13 | ok | (empty: before A9) |
| 2026-11-27 00:30 | quiet | no_candidates | 0 | skipped | (empty) |
| 2026-11-26 00:30 | quiet | ok | 0 | skipped | (empty) |
| 2026-11-25 00:30 | quiet | no_candidates | 0 | skipped | (empty) |
| 2026-11-24 00:30 | quiet | no_candidates | 0 | skipped | (empty) |
| 2026-11-23 02:00 | quiet | no_candidates | 0 | skipped | (empty) |
| 2026-11-22 13:22 | quiet | no_candidates | 0 | skipped | (empty) |

No row has a failure mark. A record from before A9 has no `publish` field and shows an empty cell.

## Task 5.4: the drills (on a scratch copy of the record)

1. A line with `publish: failed, publish_exit: 2`, started 2026-11-30 00:30, was appended to the
   copy. The page, generated at 2026-11-30 04:00, showed it as the newest row, style `stopped`,
   with the word `failed` and the exit code 2 in its cells. The sweep banner was off.
2. The same copy, read at 2026-12-03 04:00, turned the sweep banner on, because the newest sweep
   started more than 36 hours before.

## Tests

`tests/test_cycle_status.py`: 53 passed (the 29 that existed before this change, untouched, and
24 new). Before the implementation the 24 new tests failed with a missing `sweep_records`
argument, a missing `sweep_log` argument and missing helpers.

## Not yet measured

- **Task 5.3.** The real `cycle_status.html` after the first unattended `--publish` night
  (2026-11-30 00:30) and the 04:00 cycle that follows. The generated page above reads the same
  record, so it should show that night; this has not been observed.
