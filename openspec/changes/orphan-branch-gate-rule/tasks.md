The measurement that a POC would give is done (2026-12-23, offline, all orphan cases with a name): 15 more are drawn,
none goes, 5 stay refused.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 The emission draws a case whose name starts at another own parcel with a declared count, and its flag goes
- [x] 1.2 The emission refuses and flags a name with an own parcel and a count that the unit never declared, and a name with no own parcel
- [x] 1.3 The hand-checked units: every case of 華中247 and 吳興163-2 passes at the orphan place; the offer step keeps its two expected failures with the decision as their reason
- [x] 1.4 Confirm that 1.1 and 1.3 are red for the right reason

## 2. Domain (`urtpe/links.py`)

- [x] 2.1 The orphan place calls the `gate` policy; the `orphan_name` policy goes

## 3. Re-emit (one sitting with the code)

- [x] 3.1 Measure the list again, rebuild, and compare: only the predicted nodes come and only their flags go
- [x] 3.2 Read the name of each new node against its project *(2026-12-23: 15 nodes in 12 projects; each name starts at a parcel that a gazette row of the project prints, and declares a count of the project. This check found a sixteenth name that passed only through a count read as a parcel: `11510012`, corrected on its own in `tests/test_a_count_is_no_parcel.py`)*

## 4. Checks and close

- [x] 4.1 Full suite, smoke, `post_ingest_check.py --check-only`, `baseline_silent_failures.py`, the sweep guard's dry run
- [x] 4.2 `AGENTS.md` (expected failures, counts); the board (step 7: S5-2 and S3-1)
- [x] 4.3 `openspec validate --strict`; rehearse the archive on a copy; commit path by path; archive
