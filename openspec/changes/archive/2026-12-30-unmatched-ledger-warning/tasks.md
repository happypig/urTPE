## 1. Tests first (`tests/test_unmatched_ledger_warning.py`; offline; red before any implementation)

- [x] 1.1 The outcome of the ledger: a correction and a confirmation that match nothing, an ambiguous key, an accepted removal, a superseded entry; the printed text stays as it was
- [x] 1.2 The document: all matched, some not, the ledger switched off
- [x] 1.3 Acceptance through the CLI: an ingest writes it; the same row printed in another way; `--from-js` keeps it and makes none; exit 2 keeps it; `--ledger ""` replaces it; the payload holds nothing of it
- [x] 1.4 The page: the warning and its text, no warning, the ledger switched off, no record and each kind of damage, markup, the other warnings, the order of the sections, only the page is written, the call of the coordinator
- [x] 1.5 Confirm that 1.1 to 1.4 are red for the right reason *(2026-12-24: 35 red, on the missing names and the missing file. Two were green, because they hold what must not change: the printed report, and that no publisher owns the file)*

## 2. Domain

- [x] 2.1 `urtpe/ledger.py`: the entries that were not applied, with the rows of each key; the document

## 3. Adapters

- [x] 3.1 `urtpe/cli.py`: write it in the PDF branch, with the emission
- [x] 3.2 `scripts/cycle_status.py`: read the record and show it

## 4. Proof and documents

- [x] 4.1 Ingest a copy of the gazette of 2026-12-17 in a scratch tree, with a copy of the ledger before and after the entry of 2026-12-23: the record names the lost confirmation, then nothing; the other files are as without this change *(2026-12-24, without `--links` and `--recover-truncated`, so no request: 14 entries give 13 applied and one unmatched with 1 and 0 rows, 681 projects; 15 give 14 applied and none unmatched, 680; no ledger gives `ledger_applied: false`, 688)*
- [x] 4.2 `docs/pipeline/etl_process.md` and `docs/etl_process.html` (both languages), `AGENTS.md`, the board
- [x] 4.3 Full suite; both `sync_*.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-24: 3030 passed, 1 skipped, 2 xfailed, the files without git in one process; 43 items valid; the rehearsal added 2 requirements and changed no live line; only the two test counts of `docs/etl_process.html` are stale, and the merge sets them)*

## 5. Observation

- [x] 5.1 After the first cycle with a new gazette: `data/ledger_outcome.json` is in the live tree, its `generated_at` is the one of the payload, and the page shows what the ingest printed. Then archive *(observed 2026-12-30: `generated_at` is the one of the payload, 2026-12-30T00:33:08; the page says that all 14 entries were applied; 0 without a match)*
