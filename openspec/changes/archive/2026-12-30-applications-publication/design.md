*Part C, the payload fields, does not come: the operator decided so on 2026-12-29 (O-D17, D8). The points that planned it are cut here. Their text stands in Git at `9e2cce9`.*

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
| The daily file with all 3,667 applications | 2.98 MB, 372 KB compressed |
| Git, 30 days with 80 changed lines each | 15 KB a day when packed |
| The payload with the new fields | 9.98 → 11.40 MB; 913 → 1,091 KB compressed |

## Goals / Non-Goals

**Goals:** the public page shows each application once and says how old it is; the task ends in its ten minutes also when the city is slow; no failure here can stop a gazette or a sweep; each part can go to `main` alone.

**Non-Goals:** a UID for a unit without an approval; a new scheduled task; a change of the PDF ingest; a second rule for the place of an application.

## The six points of the order

### 1. Parts that can go to `main` one by one

The order is A, B1, B2. The payload gets no new field, because the page does not need one: step 16 proved that the daily file alone gives the same page as both files.

| Part | Content | What a reader sees after the merge | Needs |
|---|---|---|---|
| **A** | the store of the answers, the choice of the cases, the time limit | nothing | the operator copies the first store **before** the merge (point 3) |
| **B1** | the records, the daily file, the publisher, the option `--publish`, the status page | nothing: the option is off and the page has no loader | A |
| **B2** | the switch: loader in `index.html`, `deploy.json`, the about page, the tests that pin the old state | **the applications** | B1, and the first two files on `main` |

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

### 4. The sweep

The payload gets no new field, so the guard of the sweep's publication needs no change.

### 5. The gazette night

- Part A changes only code that the lane alone runs. `find_new_cases.py` runs in the gazette night, so the lane gets its own time-limited page reader and that script stays as it is.
- Part B1 changes one file that the night also uses, `cycle_status.py`, and only its pending section. A test compares the other sections with the page of before. The publisher only looks at the locks, and gives way.
- After a gazette the daily file still belongs to the payload of the day before, until 03:00. D10 says what this means for the tests.

### 6. Archive order

| Order | Change | Why | Waits for |
|---:|---|---|---|
| done | `pending-daily-run` | archived 2026-12-25; its requirements are the text that this change modifies | — |
| 1 | `application-key` | its text of `pending-dataset` must be live first | one good daily run (2026-12-26 03:00) |
| 2 | `applications-in-the-viewer` | it creates the spec `viewer-applications`, and its last task is "the public page shows the applications" | part B2 |
| 3 | `applications-publication` (this one) | its last task is the gazette night beside the lane | that night (task 5.7), and order 2 |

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

**D5. One pure function makes every record.** `urtpe/application_records.py` takes the dataset, the projects, the headers and dates of the link cache, and the answers. So no second place decides about a group, a stage or a mark. It writes no `on`, because the viewer finds the
circle itself (step 16). Times are local with `+08:00`. The date is the one of the kind in the case name (O-D12), and never `applied_on()`: that gives the earliest of three dates, another one in 530 of 1,560 held cases.

**D6. The daily file holds every application that the committed payload does not hold.** The payload holds none, so that is all 3,667. The page puts each into its project by `project_id`. For a payload that holds some nevertheless, the two files are compared as the page compares them: by the number that is shown and the 行政區.

- *A corrected name:* the key stays (step 23), so it is the same application.
- *A corrected number:* the record keeps the number that the project holds, and names the new one in `printed_as`. The page then shows one circle, as for `11509015` in the mock. The check for "once" must therefore use the shown number and not the `application_id`, which changes with the number.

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

**D8. The payload holds no applications (O-D17, decided by the operator on 2026-12-29).** The design of 2026-12-24 wanted them in the payload for the projects with approvals, and a snapshot file for the rebuilds. A part C was designed for it and is not built:

- The page joins the two files each time it loads, by case number and 行政區. A reader would see nothing new.
- The payload keeps its short record of each held case, so the case would still stand twice.
- The rebuild of the gazette night would get one more step. Today a fault of the applications cannot stop a gazette.
- The download would not get smaller (1,285 KB today, 1,314 KB with part C, compressed), and the word of the list would become as old as the gazette.

*The cost:* without the daily file the page shows no applications, and `projects.json` alone does not hold them.

**D9. The page loads the stamp first.** Two short inline scripts in `index.html`: `applications.stamp.js?t=<hour>`, then `applications.data.js?v=<digest from the stamp>`. A new time then never stands over old data. Both come before `applications.js`, because the page asks once if data is there. The stamp changes after
each good run, because only the clock of the reader can say that a job has stopped (36 hours).

**D10. No test reads the two published files of the live tree.** The cycle runs the suite in the gazette night. Directly after an ingest, the daily file still belongs to the payload of the day before. A test that compares them would stop the gazette. The publisher makes that comparison, and the tests use fixtures.

**D11. The two files are not in `cycle.OWNED_PATHS`.** A failed publication would otherwise stop the next gazette with exit 6.

**D12. A publication that fails is not a bad reading.** The run keeps its result. The record gets `publish` (`published`, `skipped`, `refused`, `failed`) and the reason, the command ends with exit 1, and the status page marks the row. The sweep does the same since A9.

## Decided by the operator (2026-12-25)

| # | Question | Decision | Not chosen, and why |
|---:|---|---|---|
| 1 | When does part C come? | **A and B now.** *Decided on 2026-12-29 (O-D17): part C does not come* | C at once with "the payload wins": the 105 open applications of 99 projects would show a status that is 7 to 12 days old |
| 2 | How often is the 審議平台 asked? | **About 68 questions a day, each case once in seven days**, and up to three more for a case that changed. The rhythm is looked at again after four weeks, together with O-D6 | 34 a day, or only new and changed cases: the platform and the list differed for 81 of 494 open cases of units, and a step that only the platform shows would come late or never |
| 3 | One unattended commit on `main` each day? | **Yes, after each good day**, also without a change | only on a change: the page could not tell a quiet week from a job that stopped |
| 4 | What waits for step 24? | **Only the switch B2** | all of 14b: A and B1 show nothing to a reader |
| 5 | The sentence of the about page | 「專案與統計只收已核定的案件。申請中的案件取自更新處的各區案件頁，每日更新，另以虛線標示，不計入核定。」 | a longer and a shorter form |
| 6 | A snapshot file for part C? | **No.** *Without part C the question falls away* | a second copy that can be lost or become old |
| 7 | The test-first gate | **For each part.** In each part all tests are red before its first line of code | the gate for the whole change: red tests of a later part would stand on `main` and stop a gazette. Three changes: three archives without a gain |

**Each a word of its own on its day, and all done by 2026-12-27:** the copy of the first store, each merge, the first publication by hand, and `--publish` in the Windows task.

## Risks / Trade-offs

- [After a gazette and before 03:00, the daily file can name a project that is gone] → the application stands in a row of its own, with a note, and no application is lost. The lane corrects it at 03:00. Seen on 2026-12-27 with two applications, when 萬隆519 and 萬隆623 became one project.
- [`main` moves at 03:01 while another session merges] → the publisher refuses during a merge, and a session merges with `--ff-only`, which stops without damage.
- [The nightly refresh of step 8 (`nightly-city-refresh`, 03:30, designed 2026-12-25) pushes the same `main`] → each of the two jobs refuses when the other has an unpushed commit, and each looks before its own commit. So only one of them can be ahead, and it sends that commit on its next night. A failed push of one costs the other at most one publication.
- [The status page of the operator and the public page can both warn on one day] → true, and both name the lane.
- [The file grows with the list] → 15 new rows in 35 days.
- [The platform prints data of applications that are not approved] → each card says 「申請中」 and names the source and its time (step 16).

## Migration Plan

Part A, B1 and B2 as in point 1. **Rollback:** take `--publish` out of the task; revert the commit of B2, and the page is as before, because of the gate of step 16.

## Open Questions

None that a measurement can answer now. Unknown: how often the platform changes an answer, and how often the city corrects a number. The store and `changes.jsonl` will show both.
