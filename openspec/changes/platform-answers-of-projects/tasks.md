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

- [x] 3.1 `urtpe/platform_answers.py`: `is_open()`, `leads()`, `wanted()`, `due()`
- [x] 3.2 `urtpe/application_records.py`: the newer reading, `to_ask()`
- [x] 3.3 The number that the project holds, when the list prints the number of another case (three more red tests first). The simulation of 5.1 found it: two of the 18 sections had no figures after the round

## 4. Adapter

- [x] 4.1 `scripts/pending_applications.py`

## 5. Proof and documents

- [x] 5.1 On copies, through the real command with a stub of the city: the questions and the end of each night, also with a slow city; which published records change on the day of the merge, and which ones after the first round *(2026-12-30, 3,672 records: on the day of the merge one record changes (`11506010` gets its data). After five nights the 18 cases have an answer, and with a city that says what the cache says no other value changes, only the times. What the city really says about the 100 cases is not known)*
  - *The names of the platform: the link cache holds them for all 100 cases, and `same_case()` says yes for each. 98 names are equal; `11510009` and `11506010` have another name, so their records name it (`platform_name`), and the page shows it.*
  - *The whole night: the live nights need 39 to 53 s before the first question, 1.07 to 1.16 s for each question and 14 to 15 s after the last one, the publication included. So a night of the first round (163 questions) ends after about 260 s. With a slow city the last question starts before 300 s and ends before 320 s, so the publication ends at about 335 s of the 510.*
- [x] 5.2 The page code of step 29 on the new records: each open section has its data *(1,154 rows, 574 open sections: 19 with a part that nobody read before, 18 on the day of the merge, 0 after the first night, also with the names of the platform)*
- [x] 5.3 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html` (English and zh_TW), the board rows of step 26
- [x] 5.4 Full suite (one at a time in all sessions, a turn from the session O9), both `sync_*.py --check`, `check_board.py --check`, `openspec validate --all --strict`, a rehearsal of the archive on a copy *(2026-12-30: 3,967 passed, 1 skipped, 2 xfailed; all checks are good. Again on 2026-12-31 with `main` `eb1d284`: 4,108 collected, 4,105 passed, 1 skipped, 2 xfailed. One test of step 8s failed at first, because its path depends on the first file that imports `urtpe`; `LAND_CORES_PATH` is resolved now)*

## 6. Release

- [x] 6.1 The operator: merge by day, not on a Tuesday evening *(2026-12-31)*
- [ ] 6.2 Observe the first five nights: `platform` in `pending/runs.jsonl` (no `stopped`), the commit of each night, and the cases without a plan in the daily file
- [x] 6.3 Step 29 takes over the closed words of `platform_answers` (D5), before its merge. `PLATFORM_SHUT` of its page misses the short words 已核定, 已核准, 施工中, 已完工 and 完成成果備查; no row of today shows it *(on `main` with step 29, 2026-12-31: the page reads all five words as closed)*
- [ ] 6.5 The branch `uid-for-units` (step 22) conflicts with this one in one place of `scripts/pending_applications.py`; the branch that comes second resolves it, and takes the side of this branch: `_questions()` there gives `wanted()` the link cache as its third parameter. Here that parameter is the set of open cases, so the old call gives no error, but it loses the cases that only the platform calls open and the limit of the first round
- [ ] 6.4 The operator: archive after `project-uid-on-the-page`; rehearse it on a copy first
