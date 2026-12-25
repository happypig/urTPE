## 1. Measurement (read-only, on copies)

- [x] 1.1 The kinds of damage, the readers of the ledger, the live file *(2026-12-25: `design.md`)*

## 2. Tests first (offline; red before any implementation)

- [ ] 2.1 The reader: each kind of damage, two lines at once, blank lines, a separator character inside a text, a superseding line, a readable file
- [ ] 2.2 The append after a line without its end
- [ ] 2.3 The ingest: exit 8, the message, no file changed, no PDF read; a rebuild from the payload goes on; the opt-out goes on
- [ ] 2.4 The release-diff report: exit code, message, the old report stays, no gazette read
- [ ] 2.5 The cycle: refused, the reason, the resume, no message
- [ ] 2.6 The page: the warning, markup, a readable and a missing ledger, only the page is written
- [ ] 2.7 Confirm that 2.1 to 2.6 are red for the right reason

## 3. Domain

- [ ] 3.1 `urtpe/ledger.py`: `read_ledger`, `UnreadableLedgerError`, `entries()`, `append()`
- [ ] 3.2 `urtpe/cycle.py`: the reason of a refused ingest

## 4. Adapters

- [ ] 4.1 `urtpe/cli.py`: the check and exit 8
- [ ] 4.2 `scripts/release_diff_report.py`, `scripts/run_cycle.py`, `scripts/cycle_status.py`

## 5. Proof and documents

- [ ] 5.1 On copies: the live ledger is read whole; the page of today does not change
- [ ] 5.2 `AGENTS.md` (exit codes), `docs/pipeline/etl_process.md` and `docs/etl_process.html` (both languages), the board
- [ ] 5.3 Full suite; both `sync_*.py --check`; `check_board.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy

## 6. After the merge

- [ ] 6.1 The next gazette is ingested with the whole ledger. Then archive
