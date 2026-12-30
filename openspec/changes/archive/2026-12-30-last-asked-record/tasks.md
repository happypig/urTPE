## 1. Count first (offline, no request)

- [x] 1.1 List the askers from the functions that open a connection, and their callers (design D3)
- [x] 1.2 Count the requests of a gazette night: a replay of the refresh step on a copy of the caches, with a stub for every POST *(2026-12-24: 1,116 today, +178 for goal 2, -306 for the shared list; told to the user before the implementation)*

## 2. Tests first (red before any implementation)

- [x] 2.1 The record (`tests/test_last_answered.py`): round trip, missing, damaged, no new directory, `result.json` untouched, a time never goes back
- [x] 2.2 The refresh writes it, with a stub for `urlopen`: all answered; the third case fails; a block page; a stored page; an empty search; a double writes nothing; an additional parcel that fails does not touch the search
- [x] 2.3 First discovery, the search for new cases (with and without `--apply`), the sweep (match, miss, error), `harvest_case_names.py`, `repair_wiped_caches.py`
- [x] 2.4 The status page: the figures of each source, no record, stranded, finished project, no file time
- [x] 2.5 The second reading (`tests/test_refresh_rederive.py`, `tests/test_permit_reread.py`): the rule; the use permit arrives; closed, 無 and finished cases; empty reply; block page; failure; the limit; no rewards; the refresh step exits 0
- [x] 2.6 The 168 list: once in a run in both tools; an empty list; three times at most
- [x] 2.7 The whole-corpus tool: reset, dry run, the delay in a retry, a failed project, `--national` with a changed page, a page with the same data and a block page, the guard, the lock around the reset
- [x] 2.8 `refresh_rederive_pass.py` takes the lock of the output tree
- [x] 2.9 Confirm that 2.1 to 2.8 are red for the right reason *(seen first as an import error; the tests of goals 2 and 3 were then run on the code of goal 1: 31 failed. The four tests of design D9 were red before their fix)*

## 3. Domain

- [x] 3.1 `urtpe/answers.py`: the record, the sources, `permit_can_change`, which source applies to a project

## 4. Goal 1: the record

- [x] 4.1 `urtpe/links.py`: the listener; the refresh and first discovery write the times
- [x] 4.2 `find_new_cases.py`, the sweep, `harvest_case_names.py`, `repair_wiped_caches.py`
- [x] 4.3 `scripts/cycle_status.py`
- [x] 4.4 The lock of `refresh_rederive_pass.py`

## 5. Goal 2: held permits

- [x] 5.1 `refresh_project` and its limit
- [x] 5.2 `refresh_awaiting_caches.py`: the limit and the report
- [x] 5.3 Replay the refresh step again *(1,294 = 1,116 + 178; with the shared list of 6.1: see 6.2)*

## 6. Goal 3: the whole-corpus tool

- [x] 6.1 The 168 list once in a run, in both tools; `--reset`, `--delay`, `--national`, the guard, finished projects, exit codes, the report
- [x] 6.2 Replay the gazette night and a full pass, with and without `--national` *(988 requests to the city and 1 national page; 7,822; 8,452. The full pass wrote the times of all 681 projects)*

## 7. Proof and documents

- [x] 7.1 `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW), `AGENTS.md`, the board
- [x] 7.2 Full suite; both `sync_*.py --check`; `openspec validate --all --strict`; a rehearsal of the archive on a copy *(2,844 passed, 1 skipped, 2 xfailed; the rehearsal ran after the four open changes and lost no requirement. Again after the merge with `main` of step 8f: 2,965 passed, 1 skipped, 2 xfailed; the rehearsal ran after five open changes. Archive this change after them)*
- [x] 7.3 The page over the caches of the worktree and of a replayed night, written to a temporary folder

## 8. Observed

- [x] 8.1 The first gazette night: `last_answered.json` in the refreshed projects, the number of second readings in the output of the step, and the length of the night *(observed 2026-12-30: 681 of 683 `last_answered.json` files hold an answer of this night; the cycle took 51 minutes. The number of second readings is not known, because the Windows task keeps no output of a step)*
