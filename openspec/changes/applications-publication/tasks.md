A goes to `main` with B1 as one merge (the operator's word of 2026-12-26), then B2, then C (`design.md`, point 1). So the test-first gate holds for each part: every test task of a part is checked before the first implementation task of that part. No red test of a later part goes to `main`.
"The operator" marks a task that needs the operator's word on that day. No test counts live data (U-D12), and no test reads the two published files of the live tree (D10).

## 1. Measurement (read-only, done before the design)

- [x] 1.1 The first store, the time of a request, the sizes, the guard of the sweep, and the tests of the live payload with the new fields (`design.md`, "Measured on 2026-12-25" and points 2 to 5)

## 2. Part A, tests first (offline; red before 3)

- [x] 2.1 Domain: which cases are due (new, changed, the quota with the oldest first, all answers of one date), which question follows, a run that stops between two questions, a changed case that was not reached, the newest answer of a question, "unknown" as an answer, a damaged line
- [x] 2.2 Domain: the name rule: equal, renumbered (原60, 原404), one number for two cases, a name without a parcel, and a check of foreign names from fixtures, because the recorded file holds only three
- [x] 2.3 Domain: the clock: each row of the table in `design.md` with a false clock and a slow city; a page that starts at 419 seconds
- [x] 2.4 Adapter: a stubbed platform: not JSON, another number in the answer, a broken connection, five failures in a row; the reading stays good in each case
- [x] 2.5 Acceptance: one daily run with a stubbed city and a copy of the recorded store writes only under `pending/`
- [x] 2.6 Confirm that 2.1 to 2.5 are red for the right reason
- [x] 2.7 Correction of 2026-12-28: a repeated row, other rows between the repeats, another order of the fields, 0.0 beside 0, an old line with repeats, one daily run that leaves the old bytes; red for the right reason

## 3. Part A, implementation

- [x] 3.1 Domain: `urtpe/platform_answers.py`
- [x] 3.2 Adapters: `scripts/pending_applications.py` (the questions after the build, one clock), with a page reader of its own that takes the time that is left, and one request function without a repeat for the platform. `scripts/find_new_cases.py` stays as it is
- [x] 3.3 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html` (both languages), `docs/portals/facts_2_portals.md`, the board, in the same commit
- [x] 3.4 Full suite, `openspec validate --strict`; the operator: copy the recorded file to `D:\project\urTPE\pending\platform_answers.jsonl`, under the lock of the pending tree and before the merge (2026-12-26: 1,892 answers, the same bytes)
- [x] 3.5 The operator: merge part A, together with B1 (5.4) (2026-12-26)
- [x] 3.6 Observe one scheduled run, before the first publication by hand: its length, the number of questions, the cases that were missing (2026-12-27: 145 seconds, 92 questions about 74 cases, 92 answers; no open case is without an answer)
- [x] 3.7 Correction of 2026-12-28: `platform_answers.record()` keeps each row that differs once; documents and board as in 3.3; the live file is not written again
- [ ] 3.8 The operator: merge the correction

## 4. Part B, tests first (offline; red before 5)

- [x] 4.1 Domain: the record: the date of the plan kind, each time with its offset, the group, "another case", a corrected name, a corrected number, a unit without an identifier, no field `on`; fixtures for a payload with and without applications
- [x] 4.2 Domain: each application once: none missing, none twice; all of them in the daily file while the payload has none; a fixed order and one application on each line
- [x] 4.3 Adapter: the publisher in a temporary repository with a remote: each refusal of D7, a staged file of another session, a failed push and the next day, an unpushed commit of the nightly refresh, a push that does not land, no time left, `--dry-run`
- [x] 4.4 Adapter: the daily command without `--publish` writes nothing outside `pending/`; the record says published, skipped, refused or failed
- [x] 4.5 B1: the two files are not in `cycle.OWNED_PATHS`; the status page shows the publication and its warning, is the same when publication is off, and its other sections never change
- [x] 4.6 B2: the two files are in `viewer/deploy.json`. Acceptance: the smoke check loads the page with both files, without them, with the stamp only, and with a damaged data file; the about page names four sources and both populations
- [x] 4.7 B1: confirm that 4.1 to 4.5 are red for the right reason (B2 does the same with 4.6)

## 5. Part B, implementation

- [x] 5.1 Domain: `urtpe/application_records.py`
- [x] 5.2 Adapters: `scripts/publish_applications.py`, `daily --publish`, the status page
- [x] 5.3 Documents and board as in 3.3, for the publisher; full suite. **B1 ends here:** 4.6 needs the switch and belongs to the branch of B2
- [x] 5.4 The operator: merge B1 with A; after one good run of 03:00, one publication by hand (`--dry-run` first), then `scripts/check_deploy.py` (2026-12-27: `dc8d65e`, 3,667 applications, every artifact fresh)
- [x] 5.5 The switch: the loader in `viewer/index.html`, `viewer/deploy.json`, `viewer/about.html`, `python -m urtpe.viewer`, documents and board. Written on 2026-12-26 before the first publication, so two tests are red on this branch until the two files are on `main` (`tests/test_deploy_target.py` and `tests/test_viewer_dashboard.py` ask if Git knows every file of `deploy.json`)
- [x] 5.6 Take `main` with the two files into the branch; full suite; look at the page in a browser with these files, wide and narrow; the operator: merge B2 (after step 24), then add `--publish` to the task `urtpe-pending` (2026-12-27: `09bed0f`, 3,719 passed; only the arguments of the task changed)
- [ ] 5.7 Observe two scheduled publications and one gazette night beside the lane; then `applications-in-the-viewer` can be archived

## 6. Part C, tests first (offline; only after the operator's word, which comes after one gazette with part B; red before 7)

- [ ] 6.0 The operator decides about part C. After a yes, first change D6 and the requirement "Publish each application once": the newer reading wins (decision 1)
- [ ] 6.1 The real `--from-js` path keeps the fields while the pending tree, the identity ledger and a cached header are newer; a payload without the fields stays the same
- [ ] 6.2 The guard of the sweep: one new national link passes; one changed application, another time and a lost field are refused
- [ ] 6.3 The rebuild of the cycle with `--take-applications`: a good reading, no reading, a damaged reading, a missing ledger; the cycle goes on in each case, and only this step has the option
- [ ] 6.4 Acceptance: a whole cycle in a clone with a copy of a gazette: the suite, the smoke check, `post_ingest_check`, both publishers with `--dry-run`, both reports
- [ ] 6.5 Confirm that 6.1 to 6.4 are red for the right reason

## 7. Part C, implementation

- [ ] 7.1 Domain and adapter: `urtpe/cli.py` carries the fields; `--take-applications` makes them again with the function of 5.1
- [ ] 7.2 `urtpe/cycle.py`: the option in the step `rebuild`; documents and board as in 3.3
- [ ] 7.3 Full suite; the operator: merge part C after the gazette night in which the seven waiting items are observed, by day and not on a Tuesday evening
- [ ] 7.4 Observe the next gazette night: the payload has the fields, the daily file of 03:00 is smaller, and the next sweep that links a project publishes

## 8. Close

- [ ] 8.1 If the operator drops part C: remove its two requirements and the groups 6 and 7 from this change, and write the decision on the board
- [ ] 8.2 Rehearse the archive on a copy after `application-key` and `applications-in-the-viewer`, then archive on the operator's word
