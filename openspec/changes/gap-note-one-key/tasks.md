## 1. Tests first (offline; red before any implementation)

- [x] 1.1 The comparison: two projects made by recovery, two rows joined, and the projects made equal the project difference
- [x] 1.2 The comparison: a cell printed another way, a recovered row that the read holds, a recovered twin, an unexplained part
- [x] 1.3 The note: names the two projects, counts rows as 筆, states the unexplained part, and is empty without a difference
- [x] 1.4 Confirm that 1.1 to 1.3 are red for the right reason

## 2. Domain (`scripts/release_diff.py`)

- [x] 2.1 The comparison of a read with a payload

## 3. Adapter (`scripts/release_diff_report.py`)

- [x] 3.1 The note uses the comparison

## 4. Checks and close

- [x] 4.1 The real gazette of 2026-11-12 against the payload of `a17a880`: 2 projects made, 2 rows joined (652 before)
- [x] 4.2 The report generated again differs from the committed page in its stamp only
- [x] 4.3 Full suite; `baseline_silent_failures.py`
- [x] 4.4 The board (step 19, the fix) and `AGENTS.md` (test counts)
- [x] 4.5 `openspec validate --strict`; rehearse the archive on a copy; commit path by path; archive
