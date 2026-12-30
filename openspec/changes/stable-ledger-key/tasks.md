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

- [x] 3.1 `urtpe/ledger.py`: the key, exactly one row, `key_of` and `default_key()` go away
- [x] 3.2 `urtpe/ledger_land_cores.json` and the dated script that made it

## 4. Adapters

- [x] 4.1 `urtpe/cli.py` and `scripts/release_diff_report.py` call `apply(records)`; `scripts/publish_release_diff.py` names the table as a source of the report

## 5. Proof and documents

- [x] 5.1 All 15 lines of a copy of the live ledger, superseded ones too: each side fits exactly one row in each of the nine payloads and in the newest gazette *(2026-12-30: 24 of 24 sides in all nine, also the six field corrections. By the cell, line 15 loses a side in the six payloads before 2026-12-09, and line 3 in the three since)*
- [x] 5.2 An ingest of the newest gazette on two equal copies, with the code of `main` and of the branch: the same payload byte for byte, and the same record of the ledger *(2026-12-30, gazette 2026-12-23, `main` 06c3c24, the flags of the nightly cycle, no request needed: 3,406 files with the same bytes, 14 entries applied, 1,459 records in 681 projects, and each project equals the live payload)*
- [x] 5.2a Control: the same ingest with a ledger without line 15, which is the state of 2026-12-16 *(`main`: 13 applied, 682 projects, 萬隆519 and 萬隆623 apart. The branch: 14 applied, 681 projects, one)*
- [x] 5.3 The release-diff report with both codes over all archived gazettes: the same, or each difference is named here *(2026-12-30, 14 releases: the page is the same line for line, with the same members of each project. One difference below it, in the gazettes of 2026-08-11, -20 and -27: the city printed both approvals of 景美501 with the date 2005-03-18. Lines 10 and 11 fit two rows and are not applied there any more; before, they set 擬訂 on both rows, also on the 變更. Lines 12 and 13 matched no row there before, and match none now. The code that this proof reads did not change with the later merges of `main`)*
- [x] 5.4 `docs/pipeline/etl_process.md`, `docs/pipeline/domain_model.md`, the board; the text for `AGENTS.md` goes to the user as a patch (`docs/temp.agents-md-step8s.patch`, not tracked)
- [x] 5.5 Full suite; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-30 on `9b70946` with `main` b4c4f93: 3,943 passed, 4 skipped, 2 xfailed of 3,949; three of the skips were missing local files of the new worktree, and the three tests pass with them. 43 items valid after the rehearsal, + 1, ~ 3, and no text lost. The two test counts of `AGENTS.md` and `docs/etl_process.html` are set at the merge)*
- [x] 5.6 The full suite of a trial tree, `main` a6ca849 with step 22 and this change *(2026-12-30, `trial-22-with-8s` `c73b5c8`: 4,031 passed, 1 skipped, 2 xfailed of 4,034; `scripts/` holds 200 files. The merge of step 22 first and of this change second gives the same tree; `git diff` against the trial tree proves it on the day, apart from `docs/` and `openspec/`)*

## 6. After the merge (each step on the user's word)

- [ ] 6.1 The first ingest of a new gazette after the merge: `data/ledger_outcome.json` says that every entry in force was applied
- [ ] 6.2 Archive
