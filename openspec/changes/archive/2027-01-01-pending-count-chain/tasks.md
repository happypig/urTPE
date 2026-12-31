The operator answered the open questions on 2026-12-31 (`design.md`). "The operator" marks a task that needs the operator's word on that day. No test counts live data (U-D12).

## 1. Measurement (read-only)

- [x] 1.1 The chain on the page and the data of 2026-12-31 (`design.md`)
- [x] 1.2 Measure again on `main` before the code, after steps 31 and 32 part A when they are there (2026-12-31: the same numbers; those steps are not on `main` yet, so measure again if they go first)

## 2. Tests first (offline; red before 3)

- [x] 2.1 Domain: the counts of a reading with a row set aside, a meeting row, a repeated row, two names under one number, and none of them; a reading that was kept before
- [x] 2.2 Domain: a row that a fault drops makes the chain fail
- [x] 2.3 Page: each line is the sum of its parts and agrees with the header; three parts under review; a line with 0 is left out
- [x] 2.4 Page: counts that do not add up, missing counts, damaged counts, a project that is gone, no application data
- [x] 2.5 Page: closed at first; mouse, keyboard and tap; the header keeps its height
- [x] 2.6 Confirm that 2.1 to 2.5 are red for the right reason

## 3. Implementation

- [x] 3.1 Domain: `urtpe/pending_dataset.py`, the three counts
- [x] 3.2 Page: one function in `viewer/applications.js`, its call, its styles behind `.with-applications`; `python -m urtpe.viewer`
- [x] 3.3 The link from the release-diff report, in the generator only
- [x] 3.4 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html` (both languages), `docs/viewer/applications-page-design.md` (its chain is of 2026-12-24)

## 4. Proof

- [x] 4.1 On a copy of the live state: `build` gives the same dataset as before, except the three counts
- [x] 4.2 Full suite, smoke check, `openspec validate --all --strict`; look at the page in a browser, wide and narrow; a copy of the page for the operator

## 5. After the merge

- [x] 5.1 The operator: the merge (2026-12-31, `82d00e1`). No `build` by hand: the payload and the identity ledger changed on that day, so the run of 03:00 builds (D5)
- [x] 5.2 Observe the first daily file with the counts: the block draws the whole chain. Then archive *(2027-01-01: the run of 03:37 by hand gave the counts; 3,676 printed to 3,672 applications on the public page)*
