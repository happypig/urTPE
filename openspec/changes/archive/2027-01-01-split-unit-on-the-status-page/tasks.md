## 1. Tests first (`tests/test_split_unit_on_the_status_page.py`; offline; made-up units, no count of live data)

- [x] 1.1 The comparison: a split, a join, a merged uid, uids without a project, a project without a uid
- [x] 1.2 What cannot be compared: a damaged line, a missing ledger, a missing or damaged payload, a fault inside the comparison
- [x] 1.3 The page: both warnings and their names, the good line, markup, the other parts unchanged, the place, only the page is written, the call of the coordinator, the import of the page loads no adapter
- [x] 1.4 Confirm that 1.1 to 1.3 are red for the right reason *(2026-12-31: 26 red on the missing names. One was green, because it holds what must not change: the import of the page loads no adapter)*

## 2. Adapter (`scripts/cycle_status.py`; the rule itself, `identity.compare`, exists and does not change)

- [x] 2.1 Take `main` with step 8 in, because it changes the same file
- [x] 2.2 Read and compare
- [x] 2.3 Show it

## 3. Proof and documents

- [x] 3.1 On copies: the payload of the gazette of 2026-12-09 names 萬隆519 and 萬隆623, and the newest one names nothing; the time of the page *(2026-12-31: the split pair and no other name; the payloads of 2026-12-27 and 2026-12-31 name nothing; the check takes 0.5 s, the first time 2.7 s with the import)*
- [x] 3.2 `docs/pipeline/etl_process.md`, `docs/etl_process.html` (both languages), `AGENTS.md`
- [x] 3.3 Full suite; both `sync_*.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-31, on the joined tree of 20b, 8w and 8t with `main` 718235f (`ae93d25`): 4,834 passed, 1 skipped, 2 xfailed of 4,837; the checks and the rehearsal are good)*

## 4. Observation

- [x] 4.1 After the first cycle on `main`: the live page shows the line, and its number of projects is the one of the payload. Then archive *(2027-01-01: the status page shows the line for 681 projects, no unit split)*
