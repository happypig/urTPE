## 1. Measurement (read-only)

- [x] 1.1 List every case name without a land core, and every name with a meeting word, over the 3,670 rows of 2026-12-23 (`design.md`)

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 The label: the three real names, white space and wide digits, a name that only contains the words, the real names without a land core
- [x] 2.2 The parting: every application in one group, the summary, both sides of a conflict
- [x] 2.3 The ledger refuses a label
- [x] 2.4 Confirm that 2.1 to 2.3 are red for the right reason

## 3. Domain

- [x] 3.1 `urtpe/identity.py`: the label rule and the refusal
- [x] 3.2 `urtpe/applications.py`: the mark, the parting and the summary

## 4. Checks and close

- [x] 4.1 Run the parting on the 3,670 rows of 1.1: 3 labels, 9 for a person
- [x] 4.2 Full suite; both `sync_*.py --check`; nothing under `data/` or `viewer/` changed
- [x] 4.3 `docs/portals/urotpe_district_pages.md`, `AGENTS.md`, the board
- [x] 4.4 `openspec validate --strict`; rehearse the archive on a copy
