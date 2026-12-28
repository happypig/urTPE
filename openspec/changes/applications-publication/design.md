## Context

**The flows.** PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` and the viewer (the gazette cycle, daily 00:30). District pages → reading → placement → `pending/projects.pending.json` (the pending lane, daily 03:00).
This change adds: the case platform → answers → records → two published files.

**The actors.** The city (the 更新處 with its 12 district pages, and the 審議平台), three Windows tasks (cycle, pending lane, weekly sweep), the operator, a reader of the public page, and other sessions that merge into `main`.

**The events.** The city prints a new application or moves a status. A gazette arrives. The city answers slowly or not at all. Another job holds a lock. A person changes the payload by hand.

**The rules that hold already.** A lane that fails stops only itself (O-D4). The lane writes nothing under `data/` (O-D5). The key of an application is its number and its 行政區 (O-D14). The viewer shows applications only when data is there (step 16).

### Measured on 2026-12-25 (offline, on copies; the dataset of 14:30 with the new key)

| What | Result |
|---|---|
| Applications in the dataset | 3,667; 621 under review |
| Newest case under review of each row | 473 of units, 101 of projects. The 18 cases for a person are all closed |
| The build of the dataset | 4.7 s |
| One request to the 審議平台 | 0.12 s, and 1 s of pause (1,880 requests in 35 minutes, no failure) |
| The whole daily run of 2026-12-25, 12 pages | 37 s |
| From the commit to the end of the push, unattended publishers | 3 to 9 s, once 16 s |
| `git ls-remote` | 1.1 to 1.5 s |
| The status page (second action of the task) | 4 s, 17 s with a cold disk, 52 s beside two test runs |
| The daily file with all 3,667 applications | 2.98 MB, 372 KB compressed. With part C: 1.53 MB, 223 KB |
| Git, 30 days with 80 changed lines each | 15 KB a day when packed |
| The payload with the new fields | 9.98 → 11.40 MB; 913 → 1,091 KB compressed |

## Goals / Non-Goals

**Goals:** the public page shows each application once and says how old it is; the task ends in its ten minutes also when the city is slow; no failure here can stop a gazette or a sweep; each part can go to `main` alone.

**Non-Goals:** a UID for a unit without an approval; a new scheduled task; a change of the PDF ingest; a second rule for the place of an application.

## The six points of the order

### 1. Parts that can go to `main` one by one

The order is A, B, C. The payload fields come last, because the page does not need them: step 16 proved that the daily file alone gives the same page as both files.

| Part | Content | What a reader sees after the merge | Needs |
|---|---|---|---|
| **A** | the store of the answers, the choice of the cases, the time limit | nothing | the operator copies the first store **before** the merge (point 3) |
| **B1** | the records, the daily file, the publisher, the option `--publish`, the status page | nothing: the option is off and the page has no loader | A |
| **B2** | the switch: loader in `index.html`, `deploy.json`, the about page, the tests that pin the old state | **the applications** | B1, and the first two files on `main` |
| **C** | the option of the cycle's rebuild, and the fields that every other rebuild carries | nothing until the next gazette | B2, the gazette night of point 5 |

**The order on `main`, changed by the operator on 2026-12-26: A and B1 go in as one merge, with one full suite.** Each act needs the operator's word on its day:

1. Copy the first store (point 3).
2. Merge A with B1.
3. Look at one good run of 03:00.
4. Run the publisher once by hand in `D:\project\urTPE`, with `--dry-run` first. The two files are now on `main`, and no page loads them.
5. Run `python scripts/check_deploy.py`, and compare the two served files.
6. Take `main` into the branch of B2, run the full suite, look at the page in a browser, and merge B2. The page loads two files that exist.
7. Add `--publish` to the task `urtpe-pending`.

Another order has a defect. A loader without the files is a 404 on the public page. An entry in `deploy.json` for a file that Git does not know fails `tests/test_deploy_target.py`, and `post_ingest_check` runs that test in the gazette night.

### 2. Time

One clock counts from the start of the run. The limits of today do not hold ten minutes: the read stops at 7 minutes, but a page that starts at 6:59 can take 3 × 40 + 3 seconds more. So:

| Limit (seconds from the start) | Rule |
|---:|---|
| 300 | no new question to the 審議平台. A question waits 20 s at most and is not repeated |
| 420 | the city part ends. Each try for a page gets only the time that is left (new, in the lane's own code: the cycle uses `fetch_page` too, and it stays as it is) |
| 420 | the publisher does not start later. The day is recorded as `skipped`, and the old files stay |
| 510 | the publisher ends. Its Git steps have 80 seconds: `ls-remote` 10, commit 15, push 45, `ls-remote` 10. Its checks have the time before them: 10 seconds after the latest start, and some minutes on a normal day. *Changed while B1 was built (2026-12-25):* a fixed limit of 10 seconds failed in the first run at real size, because the checks read about 700 cache files from a cold disk |
| +60 | record and status page |

| The city needs for one answer | The 12 pages | Questions asked (68 wanted) | Usual end | Worst end |
|---:|---:|---:|---:|---:|
| 0.12 s (measured) | 34 s | 68 | 135 s | 291 s |
| 1 s | 45 s | 68 | 205 s | 361 s |
| 2 s | 57 s | 68 | 285 s | 441 s |
| 2.5 s | 63 s | 67 | 322 s | 478 s |
| 5 s | 93 s | 34 | 321 s | 477 s |
| 10 s | 153 s | 13 | 320 s | 476 s |
| 30 s | 393 s | 0 | 417 s | 570 s |
| 32 s | 417 s | 0 | 429 s, not published | 570 s |
| 33 s or more | not finished | 0 | the run fails at 420 s, as today | 481 s |

- The 68 questions fit while the city answers in 2.5 seconds, which is 20 times the measured time. When it is slower, fewer cases are asked, and the list is still published.
- The limits add up to 420 + 90 + 60 = **570 seconds**, so the limit of the Windows task can stay at ten minutes. The margin is 30 seconds.
- "Worst" means that the build takes 30 s, the publisher 90 s and the status page 60 s, all on one night.
- *Not covered:* a server that sends one byte at a time. A socket limit counts from byte to byte. Windows then ends the run, and the next day repeats it.

The simulation is a table of these constants. Part A gets a test with a false clock and a slow city, so that the code holds the same limits.

### 3. The first store

**Yes. The file can be the first store without a change, and nobody must start a long first read.** The store uses its form: one JSON line for each answer, `{id, what, at, row}`, and the newest line of a question counts.

| Checked on `docs/temp.o8-platform-answers.jsonl` | Result |
|---|---|
| Lines and case numbers | 1,892 and 473 (the order said 470; three were read later that night). Each number has all four answers |
| Answers that name another number than the one asked | 0 |
| Numbers that the platform does not know | 2 (`11409034`, `11303011`). This is an answer too, and it is kept |
| Times | 2026-12-25 01:16 to 01:54, with `+08:00` |
| Newest cases of the units: in the file | 468 of 473 |
| Missing | 5: `11407004`, `11407034`, `11408003`, `11412045`, `11501007`. **20 requests**, in the first daily run |

The newest cases of the 101 projects do not come from this file. The link cache holds header and dates for 99 of them and plan data for 84, and `last_answered.json` gives their time since the full refresh of 2026-12-25. The gazette night reads them again.
The platform is asked for such a case only when the cache does not hold it (2 cases today).
When the cache holds header and dates but no plan data, a record takes the missing part from an older answer of the lane, if there is one (2 of 17 cases on 2026-12-25). The other 15 cases show 「未讀取」, because the lane does not ask about them.

The copy into `D:\project\urTPE\pending\platform_answers.jsonl` is a data step. The operator does it, or gives the word for it. It comes before the merge of part A: no code of today reads that file, and a run between the merge and the copy would start an empty store.

### 4. A sweep changes no new field, and its guard stays closed

Tested on 2026-12-25 with the 2,066 applications in a copy of the payload and the real `explain_change()`:

| Change between the committed payload and the rebuilt one | What the guard says |
|---|---|
| the fields are lost, as in the loader of today | refused, 1,372 violations |
| the fields are the same, and one project has a new national link | **accepted** |
| the same, and one status of one application differs | refused, and the project is named |
| the same, and the time of the applications differs | refused, and the field is named |

So the guard needs no change, if a rebuild keeps the fields exactly. D8 makes this true by construction: a rebuild without the option copies the fields from the payload that it reads. It looks at no file of `pending/`, no ledger and no cache for them.

### 5. The gazette night

These seven changes wait for the next gazette: `find-new-cases`, `poll-168-not-fatal`, `last-asked-record`, `stop-on-unreadable-ledger-line`, `gazette-count-chain`, `patched-value-sidecar` and `unmatched-ledger-warning`. The night also joins 萬隆519 and 萬隆623.

1. **Part A does not touch that night.** It changes only code that the lane alone runs. `find_new_cases.py` belongs to the seven items, so the lane gets its own time-limited page reader and that script stays as it is.
   Part B1 changes one file that the night also uses, `cycle_status.py`, and only its pending section. A test compares the other sections with the page of before. The publisher only looks at the locks, and gives way.
2. **Part C goes to `main` after the night, when the seven are observed.** If the night fails, no one must ask if part C was the cause.
3. The city uploads most gazettes on Tuesday afternoon, and the last two were ingested on Wednesday 2026-12-16 and 2026-12-23. The next possible night is Wednesday 2026-12-30 at 00:30. The first weekly sweep runs at 03:30 of the same night.
4. So the earliest day for part C is Wednesday 2026-12-30, by day. It does not go on a Tuesday evening.
5. **Part C is neutral on the day of its merge.** Without the option, a rebuild of a payload without the fields gives the same file. So the rule "merge, data step, rebuild and publication in one sitting" does not apply, and the sweep of the next week makes no strange diff.
6. Part C proves itself at the gazette after that. The cycle runs the whole suite on the new payload, so this was tried now: with the 2,066 applications in the payload of `main`, 1,062 tests of 47 files passed, and so did the smoke check and the two standing checks.
   Two tests failed, and neither because of the fields. One hit its limit of 60 seconds under load and passed alone. The other fails with the payload of `main` too, because the cache copy of this worktree is from 2026-12-24 (犁和102, step 7h).
   *Not tried:* the tests that use Git, `post_ingest_check` as a whole, and the two reports. They are task 6.4.

### 6. Archive order

| Order | Change | Why | Waits for |
|---:|---|---|---|
| done | `pending-daily-run` | archived 2026-12-25; its requirements are the text that this change modifies | — |
| 1 | `application-key` | its text of `pending-dataset` must be live first | one good daily run (2026-12-26 03:00) |
| 2 | `applications-in-the-viewer` | it creates the spec `viewer-applications`, and its last task is "the public page shows the applications" | part B2 |
| 3 | `applications-publication` (this one) | it is complete only after part C, or after the operator drops part C | part C at its gazette |

- This change writes nothing into `viewer-applications`. So it does not depend on a spec that exists only in an open change.
- It modifies three requirements, and no other open change modifies one of them: "Write only in a tree of its own" and "State an application date only when the payload holds it" of `pending-dataset`, and "The site carries an about page" of `viewer-related-links`.
- `weekly-sweep-paged-status` adds "Stop a read that takes too long" (7 minutes) and stays open for four weeks. This change does not modify it. Its own limits are earlier or equal, and they stand in the new capability.

## Decisions

**D1. The store is an append-only file of answers, and the question is the key.** `pending/platform_answers.jsonl` holds the raw row of the city with its time. The platform knows one case for each number, so the number is the right key here, and only here.
Whether the answer belongs to an application is decided when the record is made. A growing file also shows how often the platform changes, which nobody has measured. The daily questions alone are about 22 MB a year. *Alternative:* one file with the newest answers. It loses that measurement.
*Corrected on 2026-12-28:* the platform can repeat one row many times inside one answer to `second`. On 2026-12-27 it did so for 6 cases, 6 to 589 times, and one night added 1.3 MB. A line keeps each row that differs once. The 6 old lines stay as they are, because the file is append-only and no reader uses `more`.

**D2. The case name decides if an answer belongs to an application.** The section and the first parcel of the list's name must stand in the platform's name, also as a 原 parcel. On the 474 pairs of the file: 463 equal names, 8 accepted, 3 refused, and the 3 are the foreign cases
(`11510016` of 信義區, `11509014` and `11509011` of 松山區). *Alternative:* `applications.same_land()`. It also refuses two right answers (`11412046`, 57 for 原60; `11212211`, 413 for 原404). A refused answer shows as 「另一件案件」, and none of its data shows.

**D3. A quota for each day, the oldest answer first. No answer "expires".** The first store has one date. A rule "read again after seven days" would ask 473 cases on one day and almost none on the next six. The order of a day is: cases without an answer, cases whose row in the list changed, then
one seventh of all cases, the oldest answers first. One question gives the date and the 目前辦理情形; the other three follow only when that answer changed. After five failures in a row the run stops asking.
"Changed" is read from stored times, and never from a comparison inside one run, because a run can stop between two questions. A case is due when its newest line in `changes.jsonl` is newer than its newest answer. A following question is due when its own answer is older than the last change of the first one. So a stopped run loses nothing.

**D4. An answer that did not come is no answer.** A failed request, a page that is not JSON and a stop at the limit write nothing. The old answer stays with its time. None of them makes the reading of the list bad.

**D5. One pure function makes every record.** `urtpe/application_records.py` takes the dataset, the projects, the headers and dates of the link cache, and the answers. Both files come from it, so they cannot disagree about a group, a stage or a mark. It writes no `on`, because the viewer finds the
circle itself (step 16). Times are local with `+08:00`. The date is the one of the kind in the case name (O-D12), and never `applied_on()`: that gives the earliest of three dates, another one in 530 of 1,560 held cases.

**D6. The daily file holds every application that the committed payload does not hold.** Before part C that is all 3,667. The page puts each into its project by `project_id`. The two files are compared as the page compares them: by the number that is shown and the 行政區.

- *A corrected name:* the key stays (step 23), so it is the same application.
- *A corrected number:* the record keeps the number that the project holds, and names the new one in `printed_as`. The page then shows one circle, as for `11509015` in the mock. The check for "once" must therefore use the shown number and not the `application_id`, which changes with the number.
- *After part C,* the payload already holds such a case, so its new number and its new status show only at the next gazette. This is the cost of "the payload wins", and the reason for decision 1: before part C is built, this rule changes so that the newer reading wins.

**D7. The publisher is a command of its own, `scripts/publish_applications.py`.** `daily --publish` starts it as a child after a good day, with its own limits (`publish_emission` waits up to 120 s for each Git command, which is too long here). A person can start it by hand, also with `--dry-run`. It copies the files
into `viewer/` only after all checks, makes one path-limited commit, and pushes. It refuses, and copies nothing, when one of these is true:

1. The last run of the lane was not good, or its dataset is not the newest.
2. The payload of the dataset is not the committed payload.
3. The gazette cycle holds its lock, or a writer holds the lock of `data/`. It only looks, and never takes them.
4. The checkout is not on `main`, a merge is in progress, or a tracked file under `urtpe/` or `scripts/` has an uncommitted change.
5. Local `main` is not the `main` of the remote. One exception: commits of these two files only, from a push that failed.
6. An application is missing, or stands in both files or twice.

- Refusal 5 protects other sessions: a push sends **every** commit that is ahead, also one that waits for the operator's word.
- After a late start, Windows starts the cycle and the lane together. A quiet cycle takes 20 seconds, and the lane needs more than a minute before it publishes. In a gazette night the lane gives way, and the page is one day older.

**D8. No snapshot file. The payload carries its fields.** The design of 2026-12-24 wanted `data/applications_snapshot.json`, because the loader loses new fields. A simpler way: the rebuild copies `links.applications`, `project_uid` and `applications_observed_at` from the payload that it reads, by `project_id`.
Only the rebuild **inside the gazette cycle** gets the option `--take-applications`, and it makes the fields again from `pending/`, the identity ledger and the cache. This has four advantages:

- There is no second state that can be lost, become old or need a lock.
- The PDF ingest does not change at all.
- The step runs after the refresh, so the header of a case that was approved this week is the new one. The ingest runs before the refresh.
- A read time in a record cannot trouble the sweep. If each rebuild read the cache again, a hand refresh without a change would move the times, and the sweep's publisher would refuse the whole night.

`pending/readings/` keeps its newest reading also when the lane fails for weeks, so "no good reading" means that the folder is lost. Then the payload has no applications, the run prints a warning, the cycle goes on (O-D4), and the daily file holds them all the next morning.

**D9. The page loads the stamp first.** Two short inline scripts in `index.html`: `applications.stamp.js?t=<hour>`, then `applications.data.js?v=<digest from the stamp>`. A new time then never stands over old data. Both come before `applications.js`, because the page asks once if data is there. The stamp changes after
each good run, because only the clock of the reader can say that a job has stopped (36 hours).

**D10. No test reads the two published files of the live tree.** The cycle runs the suite in the gazette night. Directly after an ingest, the daily file still belongs to the payload of the day before. A test that compares them would stop the gazette. The publisher makes that comparison, and the tests use fixtures.

**D11. The two files are not in `cycle.OWNED_PATHS`.** A failed publication would otherwise stop the next gazette with exit 6.

**D12. A publication that fails is not a bad reading.** The run keeps its result. The record gets `publish` (`published`, `skipped`, `refused`, `failed`) and the reason, the command ends with exit 1, and the status page marks the row. The sweep does the same since A9.

## Decided by the operator (2026-12-25)

| # | Question | Decision | Not chosen, and why |
|---:|---|---|---|
| 1 | When does part C come? | **A and B now. The operator decides about C after one gazette with B.** If C comes, the newer reading wins | C at once with "the payload wins": the 105 open applications of 99 projects would show a status that is 7 to 12 days old |
| 2 | How often is the 審議平台 asked? | **About 68 questions a day, each case once in seven days**, and up to three more for a case that changed. The rhythm is looked at again after four weeks, together with O-D6 | 34 a day, or only new and changed cases: the platform and the list differed for 81 of 494 open cases of units, and a step that only the platform shows would come late or never |
| 3 | One unattended commit on `main` each day? | **Yes, after each good day**, also without a change | only on a change: the page could not tell a quiet week from a job that stopped |
| 4 | What waits for step 24? | **Only the switch B2** | all of 14b: A and B1 show nothing to a reader |
| 5 | The sentence of the about page | 「專案與統計只收已核定的案件。申請中的案件取自更新處的各區案件頁，每日更新，另以虛線標示，不計入核定。」 | a longer and a shorter form |
| 6 | A snapshot file for part C? | **No (D8)** | a second copy that can be lost or become old |
| 7 | The test-first gate | **For each part.** In each part all tests are red before its first line of code | the gate for the whole change: red tests of part C would stand on `main` and stop a gazette. Three changes: three archives without a gain |

**Still open, each a word of its own on its day:** the copy of the first store, each merge, the first publication by hand, and `--publish` in the Windows task.

## Risks / Trade-offs

- [After a gazette and before 03:00, an application can be in neither file] → only with part C, for about two hours, when a project of the old payload is gone. The lane corrects it at 03:00.
- [`main` moves at 03:01 while another session merges] → the publisher refuses during a merge, and a session merges with `--ff-only`, which stops without damage.
- [The nightly refresh of step 8 (`nightly-city-refresh`, 03:30, designed 2026-12-25) pushes the same `main`] → each of the two jobs refuses when the other has an unpushed commit, and each looks before its own commit. So only one of them can be ahead, and it sends that commit on its next night. A failed push of one costs the other at most one publication.
  That job also finds "a foreign change" when a rebuild gives other projects than the committed payload. D8 prevents this for part C, because every rebuild outside the gazette cycle carries the fields.
- [The status page of the operator and the public page can both warn on one day] → true, and both name the lane.
- [The file grows with the list] → 15 new rows in 35 days.
- [The platform prints data of applications that are not approved] → each card says 「申請中」 and names the source and its time (step 16).

## Migration Plan

Part A, B1 and B2 as in point 1; part C as in point 5. **Rollback:** take `--publish` out of the task; revert the commit of B2, and the page is as before, because of the gate of step 16. For part C, take the option out of the step `rebuild`; the next gazette then has no fields.

## Open Questions

None that a measurement can answer now. Unknown: how often the platform changes an answer, and how often the city corrects a number. The store and `changes.jsonl` will show both.
