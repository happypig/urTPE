The measurement that a POC would give is done (2026-12-23): 59 candidates from the 12 pages, each read by its header.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 The page: rows, seven-digit ids, the district links; a missing district and a cut page refuse the whole set
- [x] 1.2 The fit: exactly one project; several; a row of another district; a holder that the name does not fit
- [x] 1.3 The decision: approved, under review and newer, under review and older, no status, dead, no such number, another unit
- [x] 1.4 The run: a join writes every layer, a backup and no new file time; the wrong holder loses the case; a look writes nothing
- [x] 1.5 The limits: failures, time and too many joins; a partial run exits 0 and the next one starts with the projects not asked
- [x] 1.6 The record: runs, first day of a review entry, an entry that joined or closed goes; a held lock is exit 5
- [x] 1.7 The cycle's order, its limit against the step's own, and the status page's section
- [x] 1.8 Confirm that 1.1 to 1.7 are red for the right reason

## 2. Domain (`urtpe/new_cases.py`, no I/O)

- [x] 2.1 Page rows and the check of the page set
- [x] 2.2 The fit over all projects, and the decision

## 3. Adapters

- [x] 3.1 `scripts/find_new_cases.py`; the strict form of the two case adapters
- [x] 3.2 The step in `urtpe/cycle.py` and `scripts/run_cycle.py`
- [x] 3.3 The section of `scripts/cycle_status.py`

## 4. Data (one sitting with the code)

- [x] 4.1 A look, compared with the measurement; then the run with `--apply`; one rebuild *(2026-12-23: 18 minutes, 681 of 681 projects, no failed request; 13 joined, of which one was false and is undone, 21 to review, 19 closed, 6 out of date; every find came from the pages, the parcel search added none)*
- [x] 4.2 Compare with the committed payload: only the projects of the record change; explain each node that changes its case *(exactly the 13 projects, 12 after the correction: `11510012` passed the unit rule through the count 等21筆, read as the own parcel 21; the rule is corrected; one node changed: 編號 635 of 陽明291 had no case and now has `10903311`, whose approval is the date of the row; no card value changed)*

## 5. Checks and close

- [x] 5.1 Full suite on the changed caches, smoke, `post_ingest_check.py --check-only`, `baseline_silent_failures.py`, the sweep guard's dry run
- [x] 5.2 Docs: `docs/pipeline/etl_process.md`, `AGENTS.md`, `docs/portals/urotpe_district_pages.md`; the board (step 5m)
- [x] 5.3 `openspec validate --strict`; rehearse the archive on a copy; commit path by path
- [x] 5.4 Observe the first cycle that ingests a gazette: the step's result, its time, and the total against two hours. Archive after that *(observed 2026-12-30, gazette 2026-12-23: 681 of 681 projects asked, no failed request, no page problem; 1 joined (`11512014`, 敦化510), 18 closed, 7 out of date; 00:36 to 00:54, about 18 minutes; the whole cycle 51 minutes of its two hours)*
