## Context

Actors: the nightly sweep (`scripts/fetch_remaining_national_portal.py`, task `urtpe-nightly-sweep`, 00:30, stops at 03:30), the PDF-cycle coordinator (`scripts/run_cycle.py`, `urtpe-cycle`, 04:00), the status page generator (`scripts/cycle_status.py`), and the person who reads the page. The coordinator calls `cycle_status.write_page(root)` from `_finish` (`scripts/run_cycle.py:201`) on every outcome, best effort: an exception in the page never changes the cycle's result. The page is `cycle_status.html` in the archive root, outside the repository on purpose (`assert_outside_repo`).

The sweep writes one line per run to `data/.link_cache/sweep_runs.jsonl` (fields `started_at`, `finished_at`, `status`, `candidates`, `skipped`, `processed`, `updated`, `failed`, `rebuild`, and since A9 `publish` and, when failed, `publish_exit`). Its times are naive local time (`datetime.now().isoformat(timespec="seconds")`). The cycle's times carry an offset (`2026-11-29T04:00:09+08:00`). The proposal's "Why" gives the failure this change makes visible.

## Goals / Non-Goals

**Goals:**
- A failed or missing sweep night is visible on the page the person already opens.
- Nothing new runs: no new writer, no new schedule, no new file.

**Non-Goals:**
- No change to `urtpe/cycle.py`, `scripts/run_cycle.py` or the sweep. The cycle still decides nothing from the sweep record.
- No write to `sweep_runs.jsonl`, and no alert outside the page (no mail, no notification).
- No change to the cycle table, its warning or its tests.

## Decisions

**D1. Read the sweep record in the page generator, not in the coordinator.** `cycle_status.py` already knows the repository root (`ROOT`) and already renders from records. The coordinator passes only the archive root, and the sweep record is under the repository, so the generator resolves it as `ROOT / "data/.link_cache/sweep_runs.jsonl"`. `render(records, now_iso)` stays pure: it gains an optional `sweep_records` argument (default none, which renders the pre-change page plus an empty sweep table). `write_page` gains an optional `sweep_log` path for tests and for a person. Alternative rejected: the cycle records dirty owned paths on `nothing_new` runs (U-D11, board U11). It fixes the masking at its source but edits `urtpe/cycle.py`, which A9 listed as a non-goal, and it changes what the cycle log means.

**D2. The path is pinned to the sweep's own constants by a test.** The sweep's record path is `ROOT / RUN_LOG_NAME` in `scripts/fetch_remaining_national_portal.py` (relative to the working directory, which the task sets to the repository). The page's constant is a copy, so a test loads the sweep module as `tests/test_sweep_lock.py` does and asserts the two paths agree, as the A5 test does for `OWNED_PATHS`. Importing the sweep module from the page was rejected: it reconfigures stdout and imports the network adapters.

**D3. Naive times are local times.** The page converts a sweep time with no offset by attaching the machine's local zone (`datetime.astimezone()`), because the sweep wrote local time. The staleness check in Python and the script that runs when the page is opened use the same reading: `Date.parse("2026-11-29T00:30:05")` treats a time with no offset as local, which matches. The embedded `data-newest` attribute for the sweep carries the time as written. The cycle's own warning is not touched.

**D4. Style words for a night.** Four styles, the cycle table's own: `finished` (rebuild ok, and publication published or skipped, with at least one project updated), `quiet` (no candidate, or nothing updated), `stopped` (`publish: failed`, `status: rebuild_failed`, or any status word the page does not know, so an unknown state is never hidden), `waiting` (`lock_held`). A record with no `publish` field is shown with an empty cell and is not stopped for that reason.

**D5. One table, newest 14.** The sweep runs once a night, so 14 rows are two weeks. The cycle table keeps its 60.

**D6. Sweep warning is separate.** A second banner with its own id, `stale-sweep`, shows when the newest sweep `started_at` is older than 36 hours or there is no record. It is computed at generation time and again when the page opens, as the cycle's is. The 36 hours reuse `STALE_HOURS`.

**D7. A missing or damaged record is an empty table.** The reader skips lines that are not valid JSON and returns an empty list for a missing file, as `_read_records` does for the cycle log.

## Risks / Trade-offs

- **Edit timing.** `scripts/cycle_status.py` is tracked code under `scripts/`. An uncommitted edit there at 00:30 makes the sweep's publisher refuse with exit 2 (`check_code_clean`) and the night's payload stays uncommitted. The implementation starts after the first unattended `--publish` night is observed, or is finished, tested and committed in one sitting.
- **The page only helps a person who opens it.** It refreshes at 04:00 and shows a stale-sweep banner on opening. It sends nothing. Accepted: the cycle's own page has the same limit.
- **The sweep record is outside git.** Its content is the machine's own history. A reinstalled machine starts with no sweep record, and the page then shows the warning, which is true.
- **The path copy can drift** if the sweep moves its log. The D2 test fails the day that happens.
- **A 04:00 cycle can start while a late sweep still rebuilds** (the rebuild can run to its 1,800 s limit past 03:30). The page then shows the previous night's last record or a record with no `finished_at`. The row shows an empty finish time and is not an error.

## Open Questions

None that change what is built. Two choices are recorded for review: the 14-row limit (D5) and reusing 36 hours for the sweep (D6).
