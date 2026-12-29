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
- [x] 3.3 Full suite; both `sync_*.py --check`; `openspec validate --strict` *(2026-12-24, in a temporary clone: 2,676 passed, 1 skipped, 2 xfailed; every check passed)*
- [x] 3.4 The three Windows tasks, with a backup of their XML *(2026-12-24; the backup is in `urtpe-gazettes/scheduler_backup_20261224/`)*

## 4. Observed

- [x] 4.1 The first night of the new schedule (2026-12-25) and the first weekly sweep (Wednesday 2026-12-30) *(observed: the nights from 2026-12-25 kept their order; 2026-12-30: cycle 00:30 to 01:21, pending lane 03:00, sweep 03:30 to 03:43, 23 of 27 projects asked, 1 link added (振興128), published `3d00f60`)*
- [ ] 4.2 Review the interval and the day of the sweep after four weekly runs (U-D13; register row "Interval of the national sweep") *(open on purpose: it stays the register row "Interval of the national sweep" of the board, after four weekly runs)*
