## 1. Measurement first

- [x] 1.1 The nine payloads in Git: 17 cell texts changed, no land core changed. The 24 sides of the 15 lines need 19 names, and each name is the same in every payload that holds the cell *(2026-12-30)*
- [x] 1.2 The land core cannot be computed from the cell for five sides of the 15 lines (table in `design.md`); so the change needs a table

## 2. Tests first (`tests/test_ledger_key.py`; offline; red before any implementation)

- [x] 2.1 The key: another cell text, a line that states the land core, a row without a land core, a row with the same cell and another 案名, a cell text that the table does not know, no land core computed from a cell
- [x] 2.2 Two rows for a field correction: nothing is set, and the outcome names it with 2 rows
- [x] 2.3 Before any correction: a line that corrects the 案名 or the date, with a second line for the same row
- [x] 2.4 The table: its form, one name for each cell and date, both lines of 萬隆519
- [x] 2.5 Acceptance through the CLI: the same gazette with another cell text keeps the joined project; the release-diff report joins the same rows
- [x] 2.6 Confirm that 2.1 to 2.5 are red for the right reason *(2026-12-30: 24 red, on a row that is not found, a field that is set on two rows, and the missing table. 7 were green, because they hold what must not change)*

## 3. Domain

- [ ] 3.1 `urtpe/ledger.py`: the key, exactly one row, `key_of` and `default_key()` go away
- [ ] 3.2 `urtpe/ledger_land_cores.json` and the dated script that made it

## 4. Adapters

- [ ] 4.1 `urtpe/cli.py` and `scripts/release_diff_report.py` call `apply(records)`; `scripts/publish_release_diff.py` names the table as a source of the report

## 5. Proof and documents

- [ ] 5.1 All 15 lines of a copy of the live ledger, superseded ones too: each side fits exactly one row in each of the nine payloads and in the newest gazette
- [ ] 5.2 An ingest of the newest gazette on two equal copies, with the code of `main` and of the branch: the same payload byte for byte, and the same record of the ledger
- [ ] 5.3 The release-diff report with both codes over all archived gazettes: the same, or each difference is named here
- [ ] 5.4 `docs/pipeline/etl_process.md`, `docs/pipeline/domain_model.md`, the board; the text for `AGENTS.md` goes to the user as a patch
- [ ] 5.5 Full suite; `openspec validate --all --strict`; rehearse the archive on a copy

## 6. After the merge (each step on the user's word)

- [ ] 6.1 The first ingest of a new gazette after the merge: `data/ledger_outcome.json` says that every entry in force was applied
- [ ] 6.2 Archive
