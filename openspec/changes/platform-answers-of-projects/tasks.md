"The operator" marks a task that needs the operator's word on that day. No test counts live data (U-D12), no test reads the live `pending/`, the live link cache or the published files, and no test reaches the network. Red tests never go to `main`.

The branch `platform-answers-of-projects` starts from `main` (`7d0eb85`, with step 28).

## 1. Measurement (read-only, done before the design)

- [x] 1.1 The cases that nobody asks about, the parts that the cache lacks, the words of the platform, the speed of the questions (`design.md`, "Measured")

## 2. Tests first (offline; red before 3)

- [x] 2.1 Domain, `tests/test_platform_answers.py`: which word is open; the open cases with a case that only the platform calls open (a project, a unit, a case for a person; approved in the list; on a gazette row); a held case is asked about; the order of a night and the limit of the first round; a deferred case is asked in a later night; seven quiet nights ask each case once
- [x] 2.2 Domain, `tests/test_application_records.py`: the newer reading of each part, in both directions and with times of two offsets; the plan of an open case has no known time; another case and an unknown number take nothing away; a corrected number; the name of the platform; a case that only the platform calls open has its data and keeps its group
- [x] 2.3 Adapter, `tests/test_pending_platform.py`: the daily command with a link cache: the first night, the limit, the nights after it, a night that is cut, a slow city, a damaged cache
- [x] 2.4 Confirm that they are red for the right reason, and name the ones that are green because they hold what must not change *(2026-12-30: 74 red: no `is_open()`, no `to_ask()`, no limit, a held case is never asked, the cache always wins. Green: a held case that the lane never asked about gives the record of today; an answer that does not name the case takes nothing away; a case that the list calls approved is not open)*

## 3. Domain

- [ ] 3.1 `urtpe/platform_answers.py`: `is_open()`, `leads()`, `wanted()`, `due()`
- [ ] 3.2 `urtpe/application_records.py`: the newer reading, `to_ask()`

## 4. Adapter

- [ ] 4.1 `scripts/pending_applications.py`

## 5. Proof and documents

- [ ] 5.1 On copies, through the real command with a stub of the city: the questions and the end of each of ten nights, also with a slow city; which published records change on the day of the merge, and which ones after the first round
- [ ] 5.2 The page code of step 29 on the new records: each open section has its data
- [ ] 5.3 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html` (English and zh_TW), the board rows of step 26
- [ ] 5.4 Full suite (one at a time in all sessions, a turn from the session O9), both `sync_*.py --check`, `check_board.py --check`, `openspec validate --all --strict`, a rehearsal of the archive on a copy

## 6. Release

- [ ] 6.1 The operator: merge by day, not on a Tuesday evening
- [ ] 6.2 Observe the first five nights: `platform` in `pending/runs.jsonl` (no `stopped`), the commit of each night, and the cases without a plan in the daily file
- [ ] 6.3 Step 29 takes over the closed words of `platform_answers` (D5), before its merge
- [ ] 6.4 The operator: archive after `project-uid-on-the-page`; rehearse it on a copy first
