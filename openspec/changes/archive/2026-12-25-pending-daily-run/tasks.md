## 1. Measurement (read-only)

- [x] 1.1 Measure the reading of 2026-12-24 again, its row counts against 2026-11-19, and the change rate of the 168 list (`design.md`)

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 The comparison: status, applicant, place, new, gone, renamed, a conflicting number, a corrected number, an unclear pair, another order, spaces in a name
- [x] 2.2 The limit: a loss, a loss that new rows hide, a renamed case, the accepted number
- [x] 2.3 The reasons to build, and the age of the data
- [x] 2.4 The command with stubbed pages: a day with a change, a day without, a changed payload, a changed ledger, a cut page, a page that lost rows, a failed request, a broken answer, a held lock, a stopped run, a failed build
- [x] 2.5 The status page: the runs, the warning at 04:00, 06:35 and 20:00, a damaged and a missing record, the pinned path and words
- [x] 2.6 Confirm that 2.1 to 2.5 are red for the right reason

## 3. Domain

- [x] 3.1 `urtpe/pending_daily.py`; the structure check of a kept reading in `urtpe/pending_dataset.py`

## 4. Adapters

- [x] 4.1 `scripts/pending_applications.py`: `daily`, `--accept-drop`, the ledger digest, git without optional locks
- [x] 4.2 `scripts/cycle_status.py`: the section and the warning

## 5. Proof and close

- [x] 5.1 Offline, over the saved pages of 2026-12-24
- [x] 5.2 One live run against the copied reading, and one run that finds no change (two readings at most) *(2026-12-24, 11:46 and 11:47: 3,670 rows, no application differed; the first run built the dataset for the missing ledger digest, the second wrote only its record; 40 s and 36 s)*
- [x] 5.3 The task definition, built in memory and not registered
- [x] 5.4 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/portals/urotpe_district_pages.md`, the board
- [x] 5.5 Full suite; `post_ingest_check.py --check-only`; both `sync_*.py --check`; `openspec validate --strict`; rehearse the archive on a copy *(2026-12-24, in a temporary clone with a copy of the git-ignored caches: 2,670 passed, 1 skipped, 2 xfailed; every check exit 0; the rehearsal adds 6 requirements and modifies 3, and the 35 specs stay valid)*

## 6. Observed (after the merge)

- [x] 6.1 Observe the first scheduled run of `urtpe-pending`: its record, the page after it, and the cycle of the same day *(2026-12-25, 03:00:05 to 03:00:42: exit 0, 3,670 rows, no change, dataset built for the changed identity ledger; the page of 03:00:45 shows the run and no warning. The cycle of 00:30 ended at the gazette poll, because the city closed the connection, and its run by hand at 01:20 was good; the two jobs did not meet)*
- [x] 6.2 Review the interval and the limit after four weeks of runs (O-D6) *(not done yet: the review has its own row in the status register, "Interval of the pending lane", so it does not hold the archive; `design.md`)*
