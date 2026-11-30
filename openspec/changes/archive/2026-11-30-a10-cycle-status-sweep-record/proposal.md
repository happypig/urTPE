## Why

The cycle status page (`cycle_status.html`, archive root, local) is built from `cycle_log.jsonl` only and never shows the nightly sweep. Since A9 the sweep (`urtpe-nightly-sweep`, 00:30) can publish its rebuilt payload. If its publisher refuses (`publish_exit: 2`, for example after an edit under `scripts/`), the payload stays dirty. On a quiet morning `dirty_decision` (`urtpe/cycle.py:302`) refuses only when a gazette is ready, so the 04:00 cycle records `nothing_new`, exit 0, and the page stays green. The failure surfaces as `dirty_tree`, exit 6, on the next gazette day. Today only Task Scheduler's "last result" and a manual read of `sweep_runs.jsonl` show it. The board records this as U11, A10 and U-D11 (`docs/inspections/optimization-part1.md`).

## What Changes

- `scripts/cycle_status.py` also reads the newest records of `data/.link_cache/sweep_runs.jsonl` and shows them in a second table on the same page: start and finish time, `status`, `updated`, `rebuild`, `publish` and `publish_exit`. The newest 14 nights, newest first.
- A night with `publish: failed` or `status: rebuild_failed` shows as stopped. A held lock shows as waiting. A night that updated nothing shows as quiet, not as a failure. A record written before A9, with no `publish` field, shows without a failure mark.
- A second warning shows when no sweep record is newer than 36 hours, separate from the cycle's warning. Sweep times carry no time zone and are read as the machine's local time, as the sweep wrote them.
- The page stays read-only: it reads the sweep record, writes only its own file, makes no network request and stays outside the repository. A missing or damaged sweep record gives an empty sweep table, never an error, and never changes the cycle's result.
- Not changed: `urtpe/cycle.py`, `scripts/run_cycle.py`, `scripts/fetch_remaining_national_portal.py`, the Windows tasks, the cycle table and its warning, the page's output path.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cycle-status-page`: three ADDED requirements (the sweep table, the sweep staleness warning, reading the sweep record changes nothing). No MODIFIED requirement. The existing requirement "The page is read-only, local and self-contained" limits what the generator writes, not what it reads, so it stays true word for word and no scenario can be dropped.

## Impact

- `scripts/cycle_status.py`: a sweep-record reader, a second table, a second warning.
- `tests/test_cycle_status.py`: new scenarios (test-first). One test pins that the page's sweep-log path equals the sweep's own (`scripts/fetch_remaining_national_portal.py`), as the A5 test does for `OWNED_PATHS`.
- `docs/pipeline/etl_process.md` and `AGENTS.md`: one sentence each. No payload, cache or schedule change.
- **Timing:** `scripts/cycle_status.py` is tracked code under `scripts/`. An uncommitted edit there at 00:30 makes the sweep's publisher refuse with exit 2. The implementation starts after the first unattended `--publish` night (2026-11-30 00:30) is observed, or it is finished, tested and committed in one sitting.
