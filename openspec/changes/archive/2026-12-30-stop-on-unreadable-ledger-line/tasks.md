## 1. Measurement (read-only, on copies)

- [x] 1.1 The kinds of damage, the readers of the ledger, the live file *(2026-12-25: `design.md`)*

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 The reader: each kind of damage, two lines at once, blank lines, a separator character inside a text, a superseding line, a readable file
- [x] 2.2 The append after a line without its end
- [x] 2.3 The ingest: exit 8, the message, no file changed, no PDF read; a rebuild from the payload goes on; the opt-out goes on
- [x] 2.4 The release-diff report: exit code, message, the old report stays, no gazette read
- [x] 2.5 The cycle: refused, the reason, the resume, no message
- [x] 2.6 The page: the warning, markup, a readable and a missing ledger, only the page is written
- [x] 2.7 Confirm that 2.1 to 2.6 are red for the right reason *(2026-12-25: 30 of 38 red; the 8 green ones hold what must not change)*

## 3. Domain

- [x] 3.1 `urtpe/ledger.py`: `read_ledger`, `UnreadableLedgerError`, `entries()`, `append()`
- [x] 3.2 `urtpe/cycle.py`: the reason of a refused ingest

## 4. Adapters

- [x] 4.1 `urtpe/cli.py`: the check and exit 8
- [x] 4.2 `scripts/release_diff_report.py`, `scripts/run_cycle.py`, `scripts/cycle_status.py`

## 5. Proof and documents

- [x] 5.1 On copies: the live ledger is read whole; the page of today does not change *(2026-12-25: 15 lines, 15 entries; the page is byte-for-byte the same as without a ledger; with line 4 cut it gains the warning and nothing else)*
- [x] 5.2 `AGENTS.md` (exit codes), `docs/pipeline/etl_process.md` and `docs/etl_process.html` (both languages), the board
- [x] 5.3 Full suite; both `sync_*.py --check`; `check_board.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-25: 3,197 passed, 1 skipped, 2 xfailed; 46 OpenSpec items valid; the rehearsal adds 4 requirements, alone and after the open changes; only the two test counts of `docs/etl_process.html` are stale, and the merge sets them)*

## 6. After the merge

- [x] 6.1 The next gazette is ingested with the whole ledger. Then archive *(2026-12-30: the scheduled cycle ingested the gazette of 2026-12-23 (`cd60c7c`) and ended with 0; of the 15 lines, 14 entries were applied, 1 is superseded and 0 did not match, and the status page says so. No line was damaged, so the refusal itself has its proof in the tests only)*
