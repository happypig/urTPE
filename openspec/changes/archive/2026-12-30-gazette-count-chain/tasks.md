## 1. Tests first (`tests/test_count_chain.py`; offline, synthetic rows; red before any implementation)

- [x] 1.1 The comparison: equal partitions, recovered rows put aside, equal totals with other groups, a row on one side only
- [x] 1.2 The section: each scenario of the requirement; the numbers in the order of the chain; the section is the first one and appears once; markup is escaped
- [x] 1.3 The reason: proved with a second merge, not proved, an entry without a usable time, no ledger file
- [x] 1.4 The whole report: the same text for another generation time; no payload; a payload of another gazette; the text under the table of releases
- [x] 1.5 Confirm that 1.1 to 1.4 are red for the right reason *(2026-12-25: 29 red, on the missing names)*

## 2. Domain

- [x] 2.1 `scripts/release_diff.py`: the groups that only one side holds

## 3. Generator

- [x] 3.1 `scripts/release_diff_report.py`: the highest 編號 of a release; the merge as a function of its own, with the ledger as it was at a time
- [x] 3.2 The section, with the present note in it; the numbers of the other sections; the text under the table of releases

## 4. Proof and documents

- [x] 4.1 Scratch copies, no request: the gazette of 2026-11-12 with the payload of `a17a880` (chain with recovery); the gazette of 2026-12-17 with a payload of today's ledger (chain with 0) and with the payload in the repository (the reason) *(2026-12-25: 1,448 − 4 → 674 / 1,444 → +2 / +4 → 676 / 1,448; 680 / 1,457 on both sides; 680 against 681, with the confirmation of 2026-12-23 proved as the reason. The section takes 1 to 2 seconds)*
- [x] 4.2 `AGENTS.md` (the report), `docs/inspections/optimization-part3.md` (O10), the board
- [x] 4.3 Full suite; both `sync_*.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-25: 3082 passed, 1 skipped, 2 xfailed, the files without git in one process, and 1 failed: the test that refuses an uncommitted generator, which was not committed yet; it passes on the commit. 44 items valid; the rehearsal adds 1 requirement and changes no live line; only the two test counts of `docs/etl_process.html` are stale, and the merge sets them)*

## 5. Observation

- [x] 5.1 After the next published report: the served page holds the section, and its last line is the count of the viewer. Then archive *(observed 2026-12-30 on the served page: 1459 printed, 0 excluded, read 681 / 1459, 0 recovered, viewer 681 / 1459)*
