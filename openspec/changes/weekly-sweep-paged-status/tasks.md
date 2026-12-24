## 1. Tests first (red before any implementation)

- [x] 1.1 The page: the order of the sections, 60 runs, pages of 10, the sweep warning at 8 days, the other warnings at 36 hours
- [x] 1.2 The pending lane: a read that passes its limit is a failed run with a record, and the old files stay
- [x] 1.3 Confirm that 1.1 and 1.2 are red for the right reason

## 2. Implementation

- [x] 2.1 `scripts/cycle_status.py`
- [x] 2.2 `scripts/pending_applications.py`

## 3. Proof and close

- [x] 3.1 The page over the live records in a browser, written to a temporary folder
- [x] 3.2 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html`, the board
- [ ] 3.3 Full suite; both `sync_*.py --check`; `openspec validate --strict`
- [ ] 3.4 The three Windows tasks, with a backup of their XML

## 4. Observed

- [ ] 4.1 The first night of the new schedule (2026-12-25) and the first weekly sweep (Tuesday 2026-12-29)
