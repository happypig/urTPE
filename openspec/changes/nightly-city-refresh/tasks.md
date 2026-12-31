## 0. Before the code starts (all must hold; the user's word)

*The user's word of 2026-12-29: start the tests and the code now. So 0.1 and 0.6 hold the **merge** and no longer the code. No live run, no merge and no push without another word. Since the design was written: part C of `applications-publication` does not come (O-D17), so the payload gets no fields of applications; step 26 runs in the pending lane alone (O-D19), so this job has no group for open cases; `permit-files-renewed` (step 8n) changes `scripts/cycle_status.py` too and goes to `main` first.*

- [x] 0.1 The first weekly sweep (2026-12-30 03:30) is observed: `waited_s`, `stop_at`, `errors` *(good: 03:30:01 to 03:43:47, `waited_s` 60 (only the settle time, nobody was in the way), `stop_at` 05:31:01, 23 of 27 projects asked, 0 failed, 0 errors, 1 link, rebuild ok, published as `3d00f60`)*
- [x] 0.2 The next gazette night with the code of 8a, 8b and 8f is observed *(the run by hand of 2026-12-27 showed each step: the board, "What the run by hand of 2026-12-27 proved")*
- [x] 0.3 8i is merged, and its offline pass, rebuild and publication are done *(2026-12-25, payload `649b3a4`)*
- [x] 0.4 8j is merged, rebuilt and published. Then a rebuild on an unchanged cache gives the committed bytes again (design D6) *(2026-12-25, payload `00a239b`: both files equal, 10.2 s, no connection, no cache file changed)*
- [x] 0.5 The three open questions of the design are answered *(2026-12-25: 8d is a change of its own, the faster start, stop at unpushed work; the specs say the same already)*
- [x] 0.6 Measure again on the live tree of that day, offline: requests for one project, the simulation of D2 with the real start date, and the lines of `pending/changes.jsonl` for one day (the limit of 30) *(2026-12-31, on copies, `main` 1aa985f, no connection. **Requests:** 5,298 for the 681 projects with the real `refresh_project`, 7.8 for one project, 37 at most; no parcel search, no case list changed. 29 projects are about 226 requests and 5.2 minutes. **Last asked:** 577 projects on 2026-12-25, 102 on 2026-12-30, 2 not at all since the gazette of 2026-12-23. **D2 with these times:** a start on 2027-01-01 gives 31 for 9 nights, 30 for 10, then 29; on 2027-01-04 37; on 2027-01-07 42 for 5 nights and 41 for 9; on 2027-01-11 58. The oldest answer is then 28 days. From a start on 2027-01-18 on, the limit of 110 makes it 29 days and more. **The change log:** one line for 2026-12-24 to 2026-12-30 with 20 changes (5 of them new cases), and none on 2026-12-31. It puts 6 projects first, far below 30)*
- [x] 0.7 *(done 2026-12-31, test first)* Before the merge: if `one-form-for-every-row` (step 29) is on `main`, `rewards_by_case` belongs into `ASKED_NODE` of `urtpe/nightly.py`; without it each project whose rewards change is held back (tried 2026-12-31). Step 32 needs nothing now: a case whose figures disappear at a switch of 0 breaks no rule of today (tried), but each new field of it must be sorted there too
- [x] 0.8 *(done here 2026-12-31, test first; 8v reached `main` before this change)* The step that reaches `main` second does this: if `building-licence-numbers` (step 8v) is on `main` before this change, add its field `links.licences` to `CITY_LINKS` of `urtpe/nightly.py`, with a test that the rule accepts it for an asked project and refuses it for another one. Without it `test_each_field_of_the_payload_is_in_a_scope_or_refused_by_a_person` is red (tried by the session of 8v, 2026-12-31). If this change is first, 8v does it

*A risk that this change shared with the sweep, **repaired on `main` since 2026-12-30** (`lock-release-tries-again`, `cc1bd23`: a release tries for two seconds). What it was: Windows keeps the lock file when a reader has it open at the moment of the release. This job frees the lock of `data/` and lives on while its child rebuilds, so the lock then names a live process and the child is refused with exit 5. Measured 2026-12-30 in a temporary folder: without a reader the child ends with 0, with a reader with 5. The night ends as `rebuild_failed` with the earlier data back, and the next night asks the same projects. The repair belongs to `SingleWriterLock.release()`.*

## 1. Tests first (red before any implementation)

Domain, no I/O:

- [x] 1.1 Last asked: the oldest of `dates`, `headers`, `permits` that apply; `search` does not count; a finished project without `permits`; no record at all; a time without a zone
- [x] 1.2 The number of a night: 29 on a normal night; after one and after five lost nights; all projects asked on one day; Wednesday is no night; 0 and 1 projects; a project that is late already
- [x] 1.3 Changed projects: after and before the last answer; number and 行政區; two holders; `gone`; a case that nobody holds; 45 projects; no file, a cut line, a line of another form; the file is never written
- [x] 1.4 Three nights without an answer: behind the others, named, and back in its place after an answer
- [x] 1.5 The rule of the publication, on built payloads: each scenario of `asked-payload-publication`; every key that the payload holds is either in a scope or refused (the test lists the keys of a payload fixture, so a new key must be sorted by a person)

Adapters:

- [x] 1.6 `publish_emission.py --asked`: both files; an empty, missing and damaged list; an unpushed commit of others; an unpushed commit of the pending lane (`viewer/applications.data.js`, `viewer/applications.stamp.js`), refused before any commit, and accepted after the lane has pushed it; an own commit ahead; the message; dry run; both options at once. The tests of `--sweep-triggered` stay unchanged and green, and one new test gives it a list on disk that it must not read
- [x] 1.7 Real pairs: a frozen, reduced fixture of `290d2aa` and `bb1a789` (the 115 projects and ten others, both files) passes; with one project left out, with the scope `city` only, and with an empty list it is refused. A reduced `76c8509` and `6a67faf` are refused. No test pins a count of live data (U-D12)
- [x] 1.8 The questions: `refresh_project` without a search key sends no parcel search and no request for the 168 list; it writes the times of dates, headers and permits, and none for `search`
- [x] 1.9 The night, with doubles for the city, the rebuild and the publisher: quiet; published; one held back; six held back; refused: the tree equals `HEAD`, the times are the old ones, and the next run chooses the same projects; a failed push and the next run; `foreign_change` with an unchanged tree; `unpushed_work` before any request; `dirty_tree` (a file of the code, a payload change in a project that is not noted, a payload file cut in the middle); `city_unavailable`; 25 minutes; three failures; a stop after 12 projects and the next run; a stop between rebuild and commit and the next run, also with only one of the two payload files written; each write to the cache happens under the lock of `data/`; the lock is not free for a restore
- [x] 1.10 Turns: the job waits for the cycle; the job and the sweep exclude each other for the whole run, in both orders; a dead holder; `lock_held` writes the record only
- [x] 1.11 The status page: each scenario of the delta; the order of the sections; the 60 hours are computed at opening; no record; a damaged line
- [x] 1.12 Acceptance: in a temporary tree with a copy of a small cache and a bare remote, three processes start together (cycle, sweep, job, with stub commands). The remote then holds one payload commit of the job, the tree is clean, and no guard refused
- [x] 1.13 Confirm that 1.1 to 1.12 are red for the right reason *(2026-12-29: the modules did not exist, and in `test_cycle_status.py` 32 new cases failed beside 132 green ones. After the code, ten guards were broken on purpose, each in its own copy: a test saw each of them)*

## 2. Domain: the rules without I/O

- [x] 2.1 `urtpe/nightly.py`: last asked, the number of a night, the changed projects, the order, the results and their exit codes
- [x] 2.2 The rule of the publication as a function of two payloads and a list. The job and the publisher both call this one function

## 3. Adapters

- [x] 3.1 `scripts/publish_emission.py --asked FILE`
- [x] 3.2 The question to the city host in a module that `run_cycle.py` and the job share; the tests of the cycle stay unchanged
- [x] 3.3 `scripts/refresh_nightly.py`: options `--wait-minutes`, `--max-minutes`, `--deadline`, `--max-projects`, `--publish` (default off), `--dry-run`; the list, the backup in `data/.nightly_backup/`, the copy in `data/.nightly_copy/`, the record
- [x] 3.4 The shared lock in `scripts/fetch_remaining_national_portal.py`, taken before the lock of `data/`
- [x] 3.5 `scripts/cycle_status.py`: the section and the two warnings

## 4. Documents (in the same commit as the code)

- [x] 4.1 `docs/pipeline/etl_process.md`: the table of tasks, a section for the job, the results and exit codes, what a person does for `foreign_change`, `unpushed_work`, `refused` and a held-back project, and the rule for a change of the code that changes a rebuild (one sitting, not between 03:00 and 06:00: the job can wait for 90 minutes)
- [x] 4.2 `docs/etl_process.html`, English and zh_TW, the same content
- [x] 4.3 `AGENTS.md`: the job, the mode, the lock, the exit codes, the test counts
- [ ] 4.4 The board: rows 8, A6 and U7; then `python scripts/check_board.py --check` *(the coordinator session writes the rows; this session sends it their state)*
- [x] 4.5 A night on which nobody answers *(found 2026-12-31 in an offline night: 3 asked, 0 answered, and the result was `unchanged`, exit 0, which counts as good. Test first, then the code: three or more failures and no answer end as `city_unavailable`, exit 7. The runbook says so in both languages)*

## 5. Proof

- [x] 5.1 The rule over the real pairs of design D4 again, with the finished code, both files *(2026-12-29: nine pairs, both files, the same answers as the table of D4)*
- [x] 5.2 A night offline on copies of the live tree of that day, with a double for the city: quiet, one change, one held back, a kill in the middle. Compare the bytes with `HEAD` after each *(2026-12-29, on `02fc5ee`, every connection refused and none tried. The rebuild, the check of the viewer, the publisher, Git and the locks were the real ones. Quiet: 31 asked, no commit, 45 s. One change: one commit with the two payload files, on the remote of the copy, 121 s. One lost case: held back with its reason, no commit. A stop while asking, a stop between the rebuild and the commit, and a stop after the push: the next night published or closed the rest. The tree was clean after each complete night)*
- [x] 5.3 Full suite in two processes (ask the other sessions first); both `sync_*.py --check`; `node scripts/viewer_smoke.js`; `openspec validate --all --strict`; a rehearsal of the archive on a copy *(2026-12-29: 3,997 passed, 1 skipped, 2 xfailed; three of them ran apart, because `data/p168_in_processing.json` was not in the worktree. In one process with the PATH of the Windows task, as the gazette night runs it: 864 s of the 1,800. The new test files of this change are about 260 s of that. Both checks, the viewer check and 47 of 47 validations are good; the rehearsal added 16 requirements and changed none. **After step 8n is on `main`: take `main`, resolve `AGENTS.md`, `docs/etl_process.html`, `scripts/cycle_status.py`, `tests/test_cycle_status.py`, and run all of this again**)*
- [x] 5.3b All of 5.3 again with `main` 1aa985f in *(2026-12-31, `bfc8ca0`, payload and link cache of that day: 4,501 passed, 1 skipped, 2 xfailed, 4,504 of 4,504, in eight parts, two at a time; their times add up to 1,008 s. Not measured again: one process, as the gazette night runs it. Both `sync_*.py --check`, the board check, the viewer check and 49 of 49 validations are good. The rehearsal of the archive added 16 requirements, changed none and lost no line)*
- [x] 5.3a The offline nights again with `main` 1aa985f in *(2026-12-31, an own clone with a bare remote, copies of the cache and the permit files, no connection. Quiet: 35 asked, 34 without a change; the other one is the project that the gazette of 2026-12-23 brought, and its first refresh fills `view_verified_case_ids`. By hand with three projects: `not_published`, then `published`. One case newly empty: held back alone, tree clean. **`not_published` over a Wednesday:** when the sweep links a project, its guard refuses with exit 2 and the payload stays uncommitted; the next night ends as `dirty_tree`, a gazette would stop with exit 6, and `publish_emission.py` without an option repairs it)*
- [x] 5.3c Task 0.6, the full suite and the offline nights again with steps 29 (part 1) and 8v in *(2026-12-31, payload `3c63cce`. **0.6:** the same numbers as in the morning. **Suite** on `f6b7235`: 4,747 passed, 1 skipped, 2 xfailed, 4,750 of 4,750, eight parts, two at a time. After it only `3176d8b` came in (documents, one sentence of `sync_domain_model.py`, three tests): the tests of the changed files ran again. **Nights** with the new `permits/` and `licences/`: 35 asked, one changed, published in 48 s; `not_published`, then `published`; the Wednesday case as in 5.3a)*

*A limit that these nights showed: a question can change a project that nobody asked. The double linked a project to the national page of its neighbour (by mistake of the test, not of the city). The project then took the case of the neighbour, and the neighbour got the mark 片段家族合併候選 (23 projects have it today). The rule refused the whole night with exit 1 and put everything back, so nothing false was published. But each later night asks the same projects and is refused again until a person acts. The runbook says what to do. To hold back the asked project alone would be a change of the rule, so it is a point for the review of 6.3.*
- [ ] 5.4 On the user's word, in the main checkout: `--dry-run`, then a run of three projects without `--publish`, then one with it. **All three on one day, never on a Wednesday, and the last one must end as `published` or `unchanged`** (5.3a says why)
- [ ] 5.5 On the user's word: register `urtpe-refresh` (03:30, every day but Wednesday; `--wait-minutes 90 --max-minutes 25 --deadline 00:15 --publish`; then `cycle_status.py`; limit 2 h 30; the settings of `urtpe-pending`). Save the XML of all tasks before

## 6. Observed

- [ ] 6.1 One scheduled night that published and one that was quiet: the record, the commit, `check_deploy.py`, and a clean tree after both
- [ ] 6.2 The first gazette after them: the cycle ingests it with no `dirty_tree`
- [ ] 6.3 A row on the board for the review after four weeks: the oldest answer, the numbers 30, 25, 3, 5 and 60, and the number of held-back projects. It does not hold the archive
