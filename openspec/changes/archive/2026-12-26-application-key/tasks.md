## 1. Measurement (read-only, on copies)

- [x] 1.1 The keys, the numbers printed twice, the old members, the names that differ between the page and the payload (`design.md`)

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 The key: a changed name, a changed space, a name without a 行政區, two 行政區, a call in the old form
- [x] 2.2 The ledger: the new form in the file, an old member, an old member without a clear 行政區, a mixed file, an entry without a name, a meeting label, an old draft that is appended
- [x] 2.3 Two names under one key: one flagged application, for a person, no uid by the rule or the ledger, no draft, a label beside a case
- [x] 2.4 The same and other land: a new stage, another count, another first parcel, a name without a land core; the dataset, the draft, the confirmation by a person
- [x] 2.5 The daily comparison: a changed name, other land, a corrected number, a number that is used again, a case that moved to another 行政區
- [x] 2.6 The tests of O2, O6 and O9 that hold the old key say the new one
- [x] 2.7 Confirm that 2.1 to 2.6 are red for the right reason *(2026-12-25: 37 of 45 new tests and 22 changed ones red, on the missing district, names and land; the 8 green ones hold what stays refused)*

## 3. Domain

- [x] 3.1 `urtpe/identity.py`: the member, the reader of the old form, the name of the latest entry
- [x] 3.2 `urtpe/applications.py`: the key, two names, the same land, the lost application
- [x] 3.3 `urtpe/pending.py`: the placement of two names, the draft, the confirmation
- [x] 3.4 `urtpe/pending_dataset.py`, `urtpe/pending_daily.py`

## 4. Adapters

- [x] 4.1 `scripts/pending_applications.py`: the output of `build`; `scripts/identity_ledger.py`: the help text

## 5. Proof and documents

- [x] 5.1 On copies: the number of applications and of keys, the unit of each old member, a dataset of the old and of the new code, `status`, a mixed ledger after a draft and an append *(2026-12-25: 3,667 and 3,667; 38 of 38; 3,667 entries, 1,070 units and 24 pairs equal but for the ids; clean; 1,328 entries appended to the copy, no conflict and no spread)*
- [x] 5.2 `AGENTS.md`, `docs/pipeline/etl_process.md` and `docs/etl_process.html` (both languages), the board
- [x] 5.3 Full suite; both `sync_*.py --check`; `check_board.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy, `pending-daily-run` first *(2026-12-25: 3,132 passed, 1 skipped, 2 xfailed, and 3,133 passed after the fix of the draft for a unit on no project; the files without git in one process; the board and 45 OpenSpec items valid; after `pending-daily-run` the rehearsal renames 1, modifies 7 and adds 3 requirements, and before it OpenSpec refuses; only the two test counts of `docs/etl_process.html` are stale, and the merge sets them)*

## 6. After the merge

- [x] 6.1 A person runs `build` in the main folder; the next daily run is good. Then archive, after `pending-daily-run` *(2026-12-26, 03:00: exit 0 in 37 seconds, 3,670 rows, no application new, gone or changed. The live dataset holds 3,667 applications with 3,667 ids, none in the old form, and a new `build` on copies gives the same file but for the time)*
