## 1. Measurement (read-only)

- [x] 1.1 Read the form of every table row of the 12 saved pages of 2026-12-24 (`design.md`)

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 The lost application: the new number of the exact name, with its uid, beside the other case of the old number
- [x] 2.2 The page and the reading: a cut page, another column, another district, a missing district, a changed row count, too few held cases
- [x] 2.3 The dataset: every application once, the labels counted, the mark, the date and its flag, the ledger before the rule, the pending units, the pairs
- [x] 2.4 The command with stubbed pages: read then build, a refusal keeps the old file, the lock, nothing outside its tree
- [x] 2.5 Confirm that 2.1 to 2.4 are red for the right reason

## 3. Domain

- [x] 3.1 `urtpe/applications.py`: the lost application
- [x] 3.2 `urtpe/pending_dataset.py`: the page, the reading, the dataset

## 4. Adapter

- [x] 4.1 `scripts/pending_applications.py`, `.gitignore`

## 5. Checks and close

- [x] 5.1 Build the dataset from the saved pages of 2026-12-24, with no request, and compare with O5
- [x] 5.2 Full suite; both `sync_*.py --check`; nothing under `data/` or `viewer/` changed
- [x] 5.3 `docs/portals/urotpe_district_pages.md`, `AGENTS.md`, the board
- [x] 5.4 `openspec validate --strict`; rehearse the archive on a copy
