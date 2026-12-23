The measurement that a POC would give is done (2026-12-23): 126 live searches, and all 1,457 rows offline.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 The parcel list of each cell shape: 、, 及, ， and a repeated 臺北市X區 before the second section; the parcel at the joint; the same number in both sections; a 原 list; `(B區段)`; the same section named twice
- [x] 1.2 The parcel count and the repair rule on a two-section cell
- [x] 1.3 The loader corrects a two-section cell and leaves every other list as emitted
- [x] 1.4 中正446-1 matches no permit of 中正段一小段 21, and the unit rule refuses a neighbour's case there
- [x] 1.5 Confirm that 1.1 to 1.4 are red for the right reason

## 2. Domain (`urtpe/cleanse.py`)

- [x] 2.1 The own part of a cell, and the parcel list from it
- [x] 2.2 The repair rule

## 3. Adapter (`urtpe/cli.py`)

- [x] 3.1 The loader

## 4. Re-emit (one sitting with the code)

- [x] 4.1 The corpus merged with the old and the new list: the same project ids and members
- [x] 4.2 Rebuild and compare: only the parcels of the six rows change, and the permit of 中正446-1 goes; explain any other difference
- [x] 4.3 The caches of the changed projects hold the new `own_parcels`, and their last-write times stay

## 5. Checks and close

- [x] 5.1 Full suite, viewer smoke test, `post_ingest_check.py --check-only`, `baseline_silent_failures.py`, the sweep guard's dry run
- [x] 5.2 The release-diff report keeps its counts
- [x] 5.3 `docs/portals/urotpe_api.md` §10.15, `AGENTS.md`, the board (step 5i and the new permit row)
- [x] 5.4 `openspec validate --strict`; rehearse the archive on a copy; commit path by path; archive
