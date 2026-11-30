## 1. Tests first: the sweep table and the warning (`tests/test_cycle_status.py`)

The generator is pure over records and a clock. Tests build sweep records in memory or in `tmp_path`. Nothing touches the real archive, the real sweep record or the repository.

- [x] 1.1 A record with `publish: failed` and `publish_exit: 2` renders as a stopped row that shows the exit code 2 and the publication result
- [x] 1.2 A record with `status: rebuild_failed` renders as a stopped row
- [x] 1.3 A record with `updated: 13`, `rebuild: ok`, `publish: published` renders as a finished row showing 13
- [x] 1.4 A record with `status: no_candidates` and `updated: 0` renders as a quiet row, not a failure
- [x] 1.5 A record with `status: lock_held` renders as a waiting row
- [x] 1.6 A record with no `publish` field renders with an empty publication cell and no failure mark
- [x] 1.7 A record with an unknown status word renders as stopped (an unknown state is never hidden)
- [x] 1.8 With 20 records, the page lists the newest 14, newest first
- [x] 1.9 A sweep record whose newest `started_at` is older than 36 hours turns the sweep warning on; one that is 8 hours old does not; the cycle warning is unaffected in both cases
- [x] 1.10 A sweep time with no offset is read as local time (the expected value is computed with `astimezone()`), and the embedded `data-newest` of the sweep carries the time as written
- [x] 1.11 No sweep record, an empty one and a missing file each give a sweep table that says there is no run record, and turn the sweep warning on
- [x] 1.12 A line that is not valid JSON is skipped and the other runs are listed

## 2. Tests first: reading changes nothing (`tests/test_cycle_status.py`)

- [x] 2.1 `write_page` leaves the sweep record byte-for-byte unchanged and writes only its own file
- [x] 2.2 A missing sweep record leaves the cycle table and the cycle warning exactly as the page rendered before this change (the existing cycle tests pass untouched)
- [x] 2.3 The page with sweep runs in it contains no external script, stylesheet or font, and `write_page` still refuses a path inside the repository
- [x] 2.4 The page's sweep-record path equals the sweep's own (`ROOT / RUN_LOG_NAME` from `scripts/fetch_remaining_national_portal.py`, loaded as `tests/test_sweep_lock.py` loads it), so the two cannot drift
- [x] 2.5 `run_cycle`'s call is unchanged: `cycle_status.write_page(root)` with the archive root only still produces a page with the sweep table
- [x] 2.6 Run the new tests and confirm they fail for the stated reasons before any implementation starts (2026-11-29: 24 of 24 new tests fail - `render()` takes no `sweep_records`, `write_page()` takes no `sweep_log`, and `_read_sweep_records`, `_parse_time`, `SWEEP_LOG`, `SWEEP_LOG_REL` do not exist; the 29 existing tests pass)

## 3. The generator (implementation)

- [x] 3.1 `scripts/cycle_status.py`: add the sweep-record path constant, a reader that skips damaged lines and returns an empty list for a missing file
- [x] 3.2 Add the sweep style mapping (finished, quiet, stopped, waiting; an unknown status is stopped) and the 14-row limit
- [x] 3.3 Render the sweep table and the separate `stale-sweep` banner; extend the inline script to compare the sweep's newest time with the clock when the page opens
- [x] 3.4 Read naive times as local time in both the Python check and the script
- [x] 3.5 `render(records, now_iso, sweep_records=None)` and `write_page(..., sweep_log=None)` keep their current behaviour when the new arguments are absent
- [x] 3.6 Update the module docstring: the second source, why it is read from the repository, the pin to the sweep's path
- [x] 3.7 Groups 1 and 2 pass

## 4. Documentation

- [x] 4.1 `docs/pipeline/etl_process.md` (the sweep and the status page) and `AGENTS.md`: one sentence each, naming the sweep table and the stale-sweep banner; regenerate `docs/etl_process.html` with `python scripts/sync_etl_process.py`
- [x] 4.2 `docs/inspections/optimization-part1.md`: mark U11, A10 and U-D11 implemented, with the validation result from group 5
- [x] 4.3 `python scripts/sync_etl_process.py --check`, `python scripts/sync_domain_model.py --check` and `python -m pytest tests/test_documentation_sync.py` pass

## 5. Validation (read-only on the real record; the page goes outside the repository)

- [x] 5.1 Generate the page from the real sweep record with `--out` set to a file in the scratchpad directory. The real `cycle_status.html` and the real sweep record stay untouched (compare hashes before and after)
- [x] 5.2 Read the generated page: the nights of 2026-11-27 (quiet), 2026-11-28 (finished, 13 updated) and 2026-11-29 (finished, 10 updated) appear in that order, newest first; no failure mark on any of them
- [x] 5.3 After the first unattended `--publish` night (2026-11-30 00:30): the 04:00 cycle's real `cycle_status.html` shows that night with a `publish` result (observed 2026-11-30 08:03: the page was rewritten at 04:00:08; its sweep table has the row `2026-11-30T00:30:03`, `no_candidates`, 0 updated, `publish: skipped`, styled quiet; the 04:00 cycle ended `nothing_new`, exit 0. The night had no update, so the row shows `skipped`, not `published`; the `failed` display is covered by drill 5.4)
- [x] 5.4 Drill, in a scratch copy of the record: append a line with `publish: failed, publish_exit: 2` and confirm the page shows it as stopped; append a line older than 36 hours as the newest and confirm the banner turns on
- [x] 5.5 Record the measured results in the change, not in memory (`validation.md`)

## 6. Close

- [x] 6.1 (2026-11-29: after re-pinning `tests/test_national_badge.py` to 1,229 / 832 for the 23 sweep links of `6a67faf`, which were not caused by this change: 1933 passed, 1 skipped, 4 xfailed, 1938 collected; AGENTS.md counts updated) The full suite passes (`python -m pytest`); the count and the named skip/xfails are as in `AGENTS.md`
- [x] 6.2 `openspec validate a10-cycle-status-sweep-record` passes
- [x] 6.3 Do not edit `urtpe/cycle.py`, `scripts/run_cycle.py`, `scripts/fetch_remaining_national_portal.py` or a Windows task
- [x] 6.4 (2026-11-30: `py_compile` clean, 53 passed in `tests/test_cycle_status.py`, no dirty tracked file under `scripts/` or `urtpe/`; the edit is committed as `8c97fd1`) Timing: do not leave `scripts/cycle_status.py` edited overnight (the sweep's publisher refuses on a dirty tracked file under `scripts/`). Before stopping, run `python -m py_compile scripts/cycle_status.py` and `python -m pytest tests/test_cycle_status.py`, and either commit or revert the edit
- [x] 6.5 (the user gave the word to tick, archive, commit and push on 2026-11-30) Do not archive, commit or push without the user's word
