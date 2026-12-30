# Optimization board — dated history

> Part of the optimization board. The state of every item is in the "Status register" of `optimization.md`.
> Moved here from `optimization.md` on 2026-12-29 without a change of the text, because that file was too large to read in one call.

Each paragraph is true on its date only.

## Notes of the header, 2026-11-15 to 2026-12-29

**The state of every item is in the "Status register" below (started 2026-12-14).** The notes in
this header and the dated paragraphs in the Parts are true on their dates only. When they do not
agree with the register, the register is correct.

Collected 2026-11-15 to 2026-11-20. Item identifiers do not change: `U1–U8`, `A1–A7`,
`U-D1–U-D5`, `M1–M12`, `D11`, `O1–O11` and `O-D1–O-D7`.
Added 2026-11-26: Part IV (`N1–N5`, `N-D1–N-D4`). The user decided N-D1 and N-D2 the same day, as one
OpenSpec change, `twur-sweep-coverage` (implemented, committed as `f13b998`, archived 2026-11-29 as
`2026-11-29-twur-sweep-coverage`; see "N1 and N2 result"). N-D3, N-D4, N3, N4 and N5 are not decided or started.
Added 2026-11-22: `U9`, `A8` and `U-D6–U-D9`. The user started A8 and decided U-D6 the same
day. A8 is committed as `2e37855`. `U-D7` and `U-D8` were decided on 2026-11-23, and A4 was implemented
the same day (see the A4 row and "Current boundary after A4"). `U-D9` is proposed and awaits the user's word.
Added 2026-11-29: `U10`, `A9` and `U-D10` (Part I) — a productive sweep night leaves the payload
uncommitted, and the next gazette stops the cycle on it. The item and its solution are in U10.
Added 2026-11-29: `U11`, `A10` and `U-D11` (Part I) — the cycle status page cannot show the
nightly sweep, so a failed sweep publication hides until the next gazette day.
Added 2026-11-29: `U12`, `A11` and `U-D12` (Part I) — a productive sweep night moves the pinned
populations of the live payload, so the next gazette's cycle stops at `tests`.
Added 2026-12-24: `O-D8` (Part III) — O9 is split. Step 14 is part 1, the daily local run. Step 14b is part 2, the publication.
Added 2026-12-24: `U-D13` (Part I) — the scheduled jobs run one after the other from 00:30, and the sweep runs weekly on Wednesday.
Added 2026-12-24: `U13`, `U14`, `A13–A17` and `U-D14` (Part I) — a job that finds a lock held loses its turn, and three kinds of data are asked for by
no job. Steps 8a to 8d hold the work, with step 8 (`A6`) between 8c and 8d. Step 8e (`A17`) brings the ETL page level with the runbook.
Added 2026-12-24: `O11` (Part III) is split. Step 20 is part 1, the sidecar with the original values. Step 20b is part 2, the marks and the hover.
Added 2026-12-24: `U15`, `A18` and `A19` (Part I) — the 168 poll can stop the cycle, and the pending lane covers what it reports. Steps 8f and 8g hold the work. (`A12` was already the name of the cache-age section.)
Added 2026-12-25: `O12`, `O13`, `O14` and `O-D9–O-D14` (Part III) — the design of O8 is done, and the user decided its form. Gen-2 is the existing viewer and no page of its own. The order is step 21 (`O12`, the change
boxes), 17, 16, 14b, 22 (`O13`, the UIDs of the units under review). Step 23 (`O14`, the key of an application) comes before 14b and before the UIDs of the projects. The design is in `docs/viewer/applications-page-design.md`.
Added 2026-12-25: steps 8i, 8j and 8k (Part I) — three defects that the full refresh of 8c found: a finished case reads 施工中, the card of a split unit shows one part, and the dashboard misses dates. Step 8m came on the same day: the permit of 福和165.
Decided 2026-12-25: `U-D14` (Part I), which also answers `U-D9`. The change of step 8 is open as `nightly-city-refresh`, the design only.
Added 2026-12-29: `O15` and `O-D16` (Part III), step 25 — 60 applications name a parcel of a project and stand outside it, because they declare another parcel count. A person joins them, each with a notice.
Added 2026-12-29: step 8q (Part I) — the reader drops the last two parcels of a 地號 cell that joins them with 及.

| Part | Subject | Items | Priority | Origin |
|---|---|---|---|---|
| I | Run the PDF and city-platform update as one deterministic cycle | U1–U15, A1–A19, U-D1–U-D14 | **P1** | exploration 2026-11-19; U9, A8 and U-D6–U-D9 added 2026-11-22; A8 started and U-D6 decided that day (state of each: see the status register); U10, A9 and U-D10 added 2026-11-29; U11, A10 and U-D11 added the same day; U12, A11 and U-D12 added the same day; U13–U15, A13–A19, U-D13 and U-D14 added 2026-12-24 |
| II | Gen-1 membership: measurements that follow decisions D11 and S3/S5 | M1–M12, D11 | **P2** | moved here from `docs/inspections/inspection-batchF.md` |
| III | Gen-2 viewer: one `project_uid` for applications and approvals | O1–O15, O-D1–O-D16 | **P3** | exploration 2026-11-19, re-measured 2026-11-20; O10 and O11 added 2026-11-21; O12–O14 and O-D9–O-D14 added 2026-12-25; O15 and O-D16 added 2026-12-29 |
| IV | Gen-1 national-portal coverage: construction-stage projects with no twur view id | N1–N5, N-D1–N-D4 | **P2** | measured 2026-11-26; see "Part IV" |

## States of the payload

**State at 2026-12-14.** Payload `data/projects.json` at commit `0642958` (the sweep rebuild of
2026-12-10, on top of the emission `8a547f9` of 2026-12-07): 1,453 records, 677 projects,
統計至 2026-11-25. Read 2026-12-14. The paragraph below is the state of 2026-11-20. The figures of
Parts I to IV that are dated before 2026-12-07 use it.
*Added 2026-12-16: the cycle ingested the 2026-12-09 gazette (`c15fab5`: 1,455 records,
680 projects). The status register was not measured again on that payload, except the row
"O10 step 3".*
*Added 2026-12-23: the cycle ingested the 2026-12-17 gazette (`46d58b4`: 1,457 records,
681 projects). The status register was not measured again on that payload, except the rows that
name 2026-12-23. The rows that have no letter-and-number identifier are steps 5e to 5i, 5k and 5m of the
Order table; step 5e was archived the same day.*

**State at 2026-11-20.** Payload `data/projects.json` at commit `6b97a83`: 1,448 records,
676 projects, 統計至 2026-11-12, 2,028 Viewer case ids that carry a name. District tables:
3,655 distinct rows, 3,651 distinct `case_id` values (read 2026-11-19).
`P_project168.aspx` snapshot 2026-11-18T12:31:41Z, 468 ids. The district-page measurements
are in `docs/portals/urotpe_district_pages.md`; its scripts reproduce them (§7 there).

## Notes on the place of single steps

Step 18 is last because it is parked, not because of its number. Step 8 is not parked any more: 8c is
done and U-D14 is decided since 2026-12-25 (reason 11 of "Why this order"). Step 15 stands before step 14
since 2026-12-24 (reason 9 of "Why this order"). Steps 23, 21, 17, 16, 14b and 22 stand in this order since 2026-12-25 (reason 13).
Step 24 stands before 14b since 2026-12-25: 14b publishes the applications, and four of them would read "for a person" without need.
Step 8h stands before 8c since 2026-12-25: it waits for nothing, and a lost correction changes the dataset without a sign.
Steps 8i, 8j and 8k stand before 8 since 2026-12-25 (reason 15).
Step 8l stands before them since 2026-12-25: it waits for nothing, and one failed request costs the day on which a new gazette can come.
Step 25 stands after 14b since 2026-12-29: the daily file of 14b shows the joins, so the notice must be in that file before the first entry is in the ledger. It does not wait for part C of 14b or for 22.

**Open items with no step.** The register also holds
the 25 projects without a twur link, the old no-match ledger
entries, the guard mitigation and the failed rebuild of 2026-12-23. No step waits for one of them. The UIDs of the approved projects left this list on 2026-12-27: the user appended them. U-D9 left this list on 2026-12-24: U-D14 answers it.

## Why this order: the reasons of finished steps (1 to 10, and 13 to 15)

1. **5f first** (archived 2026-12-23). Its change modified the search requirement that 5j must modify next.
2. **5g before the changes that need the suite** (closed 2026-12-23). 21 tests failed when the city's site did not answer, and the
   cycle runs the suite before it finishes an ingest.
3. **5h before 5j** (5h archived 2026-12-23). 5j decides by the case name. `10203261` and `10203262` had a name
   only in the store that 5h started to read, and a case without a name reads as "does not fit". The other order removes cases without
   evidence.
4. **5j apart from step 7, and before it.** Until 2026-12-23 step 7 held S3, S5 and F8-C together. F8-C does not
   need the S3/S5 choice (M12), and it corrects dates and figures that a reader sees now.
5. **5k after 5j** (both archived 2026-12-23). The cards of 大龍265-7 and 玉成253-1 read a foreign case until then. The number of
   projects that 5k must correct is right only after 5j.
6. **5m after 5j, and after 5l if it uses the refresh** (both archived 2026-12-23). A first-parcel search returns the foreign cases of
   大龍265-7 (the record of 5j keeps them out), and a whole-corpus refresh before 5l cut held cases (M6, "Exposure").
7. **Part III waits for step 7, not for step 8.** The register named both. A6 is parked, so Part III could
   never start. O-D6 (ratified 2026-11-22) gives the pending lane its own cadence, so O9 does not need A6.
8. **5o and 5p apart from each other** (added 2026-12-23, after 5n; both archived the same day). 5o was P1: a reader saw
   the five dates on the dashboard. 5p was P3, because it was to settle single projects. It found one cause for all six, so it changed
   the match rule. *Left open:* 福和165 keeps the permit of 福和10-1 on its page, because an earlier plan of it held 8 of that permit's 26 parcels.
9. **O5, O6 and O7 in one session, and O7 before O9** (added 2026-12-24). O7 needs the rule of O5 and the dataset of O6. It needs
   no schedule, so step 15 stands before step 14. O7 does not wait for the next gazette: 萬隆519 and 萬隆623 are not in its nine
   units. O9 must fit a lane whose shape O7 has proved.
10. **O9 in two parts** (O-D8, 2026-12-24). A daily local run needs no page and no publication, and it measures how often the pages
   change (O-D6). A publication without a page has no reader, so step 14b runs with O8. O8 may start after step 14.
   *Replaced on 2026-12-25: see reason 13. Step 14b comes after step 16.*

13. **21, 17, 16, 14b, 22 in this order, and 23 before 14b** (added 2026-12-25; the analysis is in §7 of `docs/viewer/applications-page-design.md`).

   ```
   21 change boxes ─► 17 shared parts ─► 16 applications in the viewer ─► 14b publication ─► 22 UIDs of the units
                                                                            └─► 19b the pending chain of O10
   23 key of an application ─► the UIDs of the 664 projects (the user's append) ◄─ the next ingest (萬隆519 and 萬隆623)
                            └─► 14b
   ```

   - **21 first:** it needs no new data, and it corrects a defect that a reader has today. The line from a change box to its node has no style, so nobody can see it, and 92 of 681 projects have a cut-off label or box.
   - **17 after 21, and not parallel to 16:** all three change `viewer/app.js`. Step 17 waited for O8 until 2026-12-25. Now it comes before it, because step 16 uses the shared parts.
   - **14b after 16:** the page must be able to show the data before a job publishes it each day. Step 16 goes to `main` alone only if the viewer hides every part for applications while no application data is there.
     If not, 16 and 14b go to `main` together, because the page would say 「更新處列表未刊載」 for about 2,000 cases, and that is false.
   - **22 after 14b:** the units of the published file must exist before they get a UID. The viewer does not wait for it.
   - **23 before the append of the UIDs, and before 14b:** the ledger is append-only, and the draft for the 664 projects holds 2,001 applications in the old form. The links and the snapshot of 14b also hold the key.
     Step 23 changes no file under `viewer/`, so it can run beside 21, 17 and 16. It stands first because the append waits for it.
     The append also waits for the next ingest of a gazette, which joins 萬隆519 and 萬隆623 (see "Ledger entry 3"). Before it, a draft gives two UIDs to one unit. Step 23 itself does not wait for the ingest.
     *2026-12-27: that ingest is done, and the draft waits for the user's append.* *The same day, 22:25: the user appended it.*
14. **7g before 7h, both after 8c and before 8** (added 2026-12-25).

   ```
   8c full refresh by hand ─► 7g the guard compares the section ─► 7h M6 fix 2 ─► `09608220`: the record can go
   ```

   - **7g before 7h:** the search guard compares the number of the parcel and not the section. M6 fix 2 gives more own parcels to it (M6: 459 for 58
     projects), so each one is one more way to let in a case of another place. *Corrected 2026-12-25:* this line named the form `exact`. That form reads the
     first parcel only; the additional parcels enter by the form "own parcel", which had no section test either. *The same day:* 7h adds one parcel and not 459 (its register row).
   - **7g after 8c, for the data only:** 8c writes every cache and compares the payload before and after. A case that leaves in between would stand in its
     result. The rule and its tests can be written before 8c ends.
   - **Both before 8:** the nightly refresh runs the search and the gate on each project again, so it must start with the final rules. This is a
     preference: step 8 does not need them.
   - **The priorities:** 7g is P1 as 5j was, because a reader sees the dates of a foreign case today. 7h is P3: it changes one project, and nothing that
     a reader sees.

15. **8i, 8j, 8k in this order, after 7g and before 8** (added 2026-12-25).

   ```
   7g, 7h (their data is live) ─► 8i finished cases ─► 8j split units ─► 8k dashboard dates ─► 8 nightly refresh
   ```

   - **They wait for no other step.** The data entries of 7g and 7h are published. The refresh of 犁和102 (7h) is done.
   - **8i first:** it reaches the most readers. The history graph of 142 projects says 施工中 for a finished case.
   - **8i before 8:** the nightly refresh derives the status of each case again, and it reads the permit data of 206 finished cases each time. *Corrected 2026-12-25:* this is no preference any more, see reason 11.
   - **8j after 8i:** it is a new rule for the choice of a case, and it had an open decision (the user decided on 2026-12-25). 8i has a clear answer from the header of the city.
   - **8k after 8j:** it changes what a reader sees in two projects. It changes one viewer file and no data, so it can also go to `main` together with 8j. Since 2026-12-25 it must: see the row of 8k.
   - **One data step at a time:** 8i writes the cache, and 8i and 8j both write the payload, so they must not run beside each other or beside a data step of another session.
   - **8m last, after the next ingest of a gazette:** today both rules that were asked for take a correct permit from 萬隆623. The ingest joins 萬隆519 and 萬隆623, and then rule A is measured again (the user's word of 2026-12-25). *Done 2026-12-27:* rule A changes 福和165 only. *Decided 2026-12-28:* rule D and not rule A, because a gazette can split a unit. 8m touches one project, and the dashboard already ignores that permit.
   - No step needs a request to a portal: the headers and the permit data are in the cache since 8c.

**Steps 5e to 5m were added on 2026-12-23.** They follow the 3b precedent, so steps 6 to 20 keep
their numbers. 5h, 5j and 5l are Part II items; they are here to keep the items of 2026-12-23 together. All are
outside the standing word of 2026-11-22 (see "Decisions to make").

**The run of 2026-12-23.** The user gave one word for steps 5f to 7e: do them in this order without a further
question, and commit, push and archive each step when its checks pass. The run stops at a check that fails and
that it cannot correct inside the step, and it starts no commit after 23:30.

**Part IV sits in the order as steps 7a to 7e**, after step 7, because its priority (P2) is the
Part II tier and it comes before Part III. The sub-steps follow the 3b precedent, so steps 8 to 20
keep their numbers. Part IV does not depend on Parts I and III, and nothing in them depends on
it. It touches the nightly sweep script only, not the A4 coordinator. The 7a to 7e rows are
outside the standing word of 2026-11-22 (see "Decisions to make").

Five dependencies cross Part boundaries:

1. **O5 depends on D11 and M4.** Matching an application to a unit is a membership
   decision. It must be one more named policy of `membership_verdict`, with its own golden
   table, and not a second predicate.
2. **O6 needs a cadence of its own.** A pending application changes more often than a
   gazette appears. A pending dataset that refreshes only with the PDF cycle is always old.
   *Corrected 2026-12-23: this item said "at the pace of A6". O-D6 answers it for the pending lane, so O6 does
   not wait for A6.*
3. **O1 reads what A1–A5 protect.** The identity layer reads the Viewer payload and the
   city cache. A4 and A5 keep those from being written by two runs at once.
4. **O9 changes Part I.** A pending lane adds an acquisition step, a join step and three
   state layers to the update cycle. Part I stays correct for the approved lane. O9 lists
   the effect on U1–U7.
   *Corrected 2026-12-25: step 14b also changes the approved lane. The ingest copies the newest good reading to a snapshot,
   and the payload gets the applications of its projects (O9, row U5).*
   *Replaced on 2026-12-25 (O-D15): no snapshot file, and the ingest does not change. The payload fields are decided after one gazette with the daily file.*
5. **5k and 5m (Part I) waited for 5j (Part II)**; 5j and 5k are archived (2026-12-23). See "Why this order" above.

## Open after 2026-11-30

*Replaced on 2026-12-14: see the status register. This list is kept as dated history.*

Written 2026-11-30 (the day A10 was archived). Each row names what it waits for and the check to run.
The 2026-11-30 00:30 sweep ended `no_candidates` with `publish: skipped` and the 04:00 cycle ended
`nothing_new`, so nothing below moved that night.

**Updated 2026-12-13.** Four rows below closed (struck through), read from `sweep_runs.jsonl`, `publish_log.txt`, `cycle_log.jsonl` and `git log`:
the sweeps of 2026-12-04 and 2026-12-10 each linked one project and published it (`f0c10b0`, `0642958`, pushed by the task at 00:30:32), and the 04:00 cycle of
2026-12-07 ingested the 2026-11-25 gazette and published the emission and the pages (`8a547f9`, `525ff84`). `check_deploy.py` reports all 12 artifacts fresh. A5 and A11 were archived the same day.
Two things the table does not hold: the cycles of 2026-12-04, 12-05 and 12-06 stopped at `poll_p168: failed` (the fix `87a306f` of 2026-12-11 records the cause;
the run of 2026-12-07 recovered with no action), and no test file changed between 2026-11-30 and the 2026-12-07 ingest, so the gazette moved no pin.

| Open item | Waits for | Check when it arrives |
|---|---|---|
| ~~A11 task 5.5 and the archive of `a11-live-payload-validation`~~ closed 2026-12-13 | — | archived as `2026-12-13-a11-live-payload-validation` (1 requirement added to `sweep-payload-publication`) |
| ~~A9: the publish path on a real night~~ closed 2026-12-13 | — | `publish: published` on 2026-12-04 and 2026-12-10; commits `f0c10b0`, `0642958` on `origin/main`; `check_deploy.py` fresh |
| ~~A5 task 4.2 and the archive of `a5-cycle-emission-publication`~~ closed 2026-12-13 | — | the 2026-12-07 cycle ended `ingested` and did not stop at `tests`; archived as `2026-12-13-a5-cycle-emission-publication` (4 requirements modified) |
| ~~The first unattended push to GitHub (second half of A4 task 7.5)~~ closed 2026-12-13 | — | the task pushed `f0c10b0` on 2026-12-04 and the cycle pushed `8a547f9` and `525ff84` on 2026-12-07; `origin/main` level |
| 25 projects still without a twur link (27 on 2026-11-30; one linked on 12-04 and one on 12-10) | the 14-day re-probes | the list and the class of each are in `docs/portals/national_links_snapshot_2026-11-29.md` |
| 25 stale ledger entries | the next sweep clears them on its own | none needed |
| Parked: a mitigation for a guard that stays closed after a refusal | a refusal that actually happens (option A of U12, accepted 2026-11-29) | reconsider with the real evidence |
| ~~Decisions still open~~ closed 2026-12-25 | — | U-D9 was the last one: U-D14 answers it (N-D3, N-D4 and S3/S5 were decided on 2026-12-23; see the table below) |

Done and recorded only in other files: the 23 twur links were published as `6a67faf` (2026-11-29;
the list is in the snapshot note above), and two ledger entries (信義區-吳興一小段-330, 大安區-復興段一小段-3)
changed from `no-cases` to `has-approved` that day, under the lock, with a backup in
`D:\project\urtpe-gazettes\ledger_backup_20261129\`.

## Register texts of open rows until 2026-12-29

The register has a shorter and newer text for each of these rows.

| Item | State | Since | Evidence | Done when | Waits for | Next action |
|---|---|---|---|---|---|---|
| **O9 part 2** (step 14b) — publication of the applications, in two ways; change `applications-publication` | in change | 2026-12-25 | the user's words of 2026-12-25: first the design, then parts A and B1. **Part A is on `main`** since 2026-12-26: `urtpe/platform_answers.py`, the questions in `pending_applications.py daily`, 121 tests. Proof on full copies with a stubbed city: 476 open cases, each asked once in seven days, 74 cases on the first day with the recorded file as the store, then 68 questions a day. **Part B1 is on `main`** since 2026-12-26: `urtpe/application_records.py`, `scripts/publish_applications.py`, `daily --publish` (default off) and the pending section of the status page. Proof in a clone with a bare remote: 3,667 applications, each once, 3.08 MB; a day without a change of the list is a commit of 69 lines, because 68 cases have a new time. **Part B2 (the switch) is on `main`** since 2026-12-27: the loader in `index.html`, the two entries in `viewer/deploy.json`, the about page with four sources, `tests/test_applications_switch.py`. Proof in Chrome with the published files: 3,667 applications with both files; without them, with the stamp only and with a damaged file the page of the approvals. **The run of 2026-12-27, 03:00**, the first one that asks the platform: 145 seconds, 74 cases, 92 questions and 92 answers, and the six cases without an answer have one now. The platform repeated the plan row of these six cases 6 to 589 times, and the store grew by 1.3 MB. **Corrected on 2026-12-28:** a line keeps each row that differs once; the old lines stay. **The first publication, by hand** (`dc8d65e`): 3,667 applications, 621 under review, 3,090,334 bytes, served 90 seconds later. Three parts: A the answers of the 審議平台 (local), B the daily file with its publisher, C the payload fields. **Different from §6 of `docs/viewer/applications-page-design.md`:** no snapshot file, because the payload carries its fields through a rebuild. Measured that day, offline: the recorded file holds 473 numbers with 1,892 answers and can be the first store (20 requests are missing); about 68 questions a day, and the limits of the run add up to 570 seconds; the guard of the sweep needs no change; 1,062 tests pass on a payload with the new fields | the change is archived; the ETL document rule is met | the next gazette night, and the user's decision after one gazette with part B (part C); step 24 is on `main` | the order of 2026-12-26, each act with the user's word on its day. Done on 2026-12-26: the first store (1,892 answers) and the merge of A with B1. Done on 2026-12-27: one good run at 03:00, the first publication by hand, `check_deploy.py`, the merge of B2 (the page loads the files), `--publish` in the Windows task. **The first scheduled publication (2026-12-28) is good:** 130 seconds, 68 questions, 68 answers, 68 changed lines, all 16 files fresh. Next: observe the second one (2026-12-29) and one gazette night beside the lane (task 5.7). The seven questions of the design are decided (O-D15) |
| **Old no-match ledger entries** | waits for an event | 2026-12-25 | the ledger holds 26 entries last probed on 2026-08-25 (15) and 2026-10-06 (11) after the processing sweep of 2026-12-14. "Open after 2026-11-30" counted 25 and said that the next sweep clears them; that is wrong. **Cause, read 2026-12-24** (the live file, unchanged since 00:30 that day): 25 of the 26 have a project id that the payload does not hold. All 25 were in the payload of 2026-08-26 (`1806531`). The sweep takes its candidates from the payload, and it removes an entry only when the cache has a national link (`sweep_matched_entries`), so nothing asks for these 25 and nothing removes them. Three of the units are in the payload under another id: 橋北463-7 (now 大同區), 萬大519-2 and 南港566; the last two are alias keys. They can stay: they cost nothing, but 14 of them are `never-approved`, so a project that came back under exactly that id would not be asked. **The last entry, 松山民生段140-9, is asked by no sweep, and its class was wrong from the start.** The classification of 2026-08-29 saw a rejected and a withdrawn case only (`11207021`, `11302031`), because the case list was not complete. The payload of 2026-08-20 already held the gazette approval of 2025-12-09. Its case `11302032` (業經本府核准) came into the payload on 2026-11-04 (`b2000d3`), and nothing computes a class again. The spec allows the class only when every case is rejected, withdrawn or lapsed. Of the 14 projects with 事業概要 rows only, the 13 others are `mixed/other` or `miss` and are asked every second Wednesday. None of the 14 has a national page, so today nothing is lost; a later 事業計畫 of this unit would never be looked for | the cause is known, and the entries are cleared or explained | a 事業計畫 approval of 民生140-9 in a gazette (nothing watches for it) | no entry must go. **Decided by the user, 2026-12-25: the class of 民生140-9 stays as it is**, because a unit with 事業概要 cases only has no national page. After a 事業計畫 approval, correct the class to `mixed/other`, as two others were corrected on 2026-11-29 (`docs/portals/national_links_snapshot_2026-11-29.md`): `annotate_class` of the sweep, under the lock of `data/`, with a copy of the file first. Tried on a copy: one line changes, and the next sweep asks for the project |
| **New applications in a project with no case under review** (step 5m) — the daily refresh does not see them | implemented | 2026-12-23 | the daily refresh selects only projects with a case that awaits an approval (`select_candidates`, `scripts/refresh_awaiting_caches.py`). The round of step 5f asked 600 projects and found a new application in 11 that it had not selected (`docs/portals/urotpe_api.md` §10.14); the first parcel returns all 11. The second round found one more. The earliest dates of the 12 go from 2026-08-12 to 2026-12-18. This is the first evidence for the need that U-D4 asks to measure (A6). **A second source, measured 2026-12-23:** the city's case table lists 3,666 cases with their names in 12 requests (14 s). It holds all but 5 of the 2,062 cases of the payload, and 10 of the 12 new applications. It also lists 61 cases that fit exactly one project by the gate rule and that no project holds, 22 of them with a live status. Its status 無 does not mean a dead case: `11505036` and `11505038` read 無 there and are 已核定 in the cache. **Implemented 2026-12-23** as `find-new-cases` (`scripts/find_new_cases.py`, `urtpe/new_cases.py`, one step of the cycle between the refresh and the rebuild). The first run by hand asked all 681 projects in 18 minutes with no failed request: 12 cases joined in 12 projects (2 new applications, 9 approved 概要 cases, 1 approved part of 成功段三小段3), 21 are on the review list because the city states no status, 19 are closed and not joined, and 6 page rows are out of date. Every find came from the city page; the parcel search added none that day. 編號 635 of 陽明291 has its own case now (`10903311`). The figure of 61 above was 59 on the same day after 5j, and it held 6 out-of-date numbers. *Corrected 2026-12-23:* the run joined 13. The thirteenth, `11510012` (雅祥段一小段228-5, 1,054 m²), belongs to another unit: the unit rule read the count 等21筆 as parcel 21, which 雅祥6 owns. The rule no longer reads a count as a parcel (`tests/test_a_count_is_no_parcel.py`), the case is out of the cache, and no other of the 3,156 name verdicts rested on a count. | a new application of any payload project is seen within a stated time | a gazette after 2026-12-23 | watch the first cycle that ingests a gazette: the result of the step, its time, and the total against the two hours of the task; then archive the change (its task 5.4). A person decides on the cases of the review list (`cycle_status.html`) |
| **U15**, **A18** (step 8f) — a failed 168 poll stops the whole cycle; change `poll-168-not-fatal` | implemented | 2026-12-24 | U15: the cycles of 2026-12-04, 12-05 and 12-06 stopped at `poll_p168`; the gazette of 2026-11-25, archived on 2026-12-04, was ingested on 2026-12-07. The code and the tests of the change: such a night now ends with an ingest, `poll_causes` in the record and a mark on the status page. A failed poll of the gazette page still stops the cycle. Amended on the same day (the user's word): before an ingest the cycle asks `gis.uro.taipei` about a known case, and without an answer the gazette waits for the next run (`city_unavailable`, exit 7) instead of a stopped hash after the ingest. **Not closed by it:** a host that fails after that question, and a list that hangs: the ingest and the refresh both read it live and can pass their limits | A18's OpenSpec change is archived; the ETL document rule is met | a scheduled cycle that reaches the 168 poll. The one of 2026-12-25 at 00:30 wrote `poll_causes`, but it ended at the gazette poll; the run by hand at 01:20 reached both polls and was good | read the record of 2026-12-26. 8b reads the list once in a run of the refresh, which is one part of what is left |
| **O8** (step 16) — applications in the existing viewer; change `applications-in-the-viewer` | implemented | 2026-12-25 | O-D9, O-D12 to O-D14, and the user's word of 2026-12-25; the design in `docs/viewer/applications-page-design.md` (§10: what differs from the mock). `viewer/applications.js`, one gate, `tests/test_viewer_applications.py`. **Without application data the page is equal to the commit before**: header, filters, 36 states of the list, 681 details with their layouts, and 34 states in Chrome (at 390 pixels one row varies by 2 of 255 between runs, also when the old page is compared with itself). With the data blocks of the mock: 1,762 rows, each of the 3,667 applications once, one table row for each circle, no overlap, no label or mark cut off. No UID and no loader for the data file is in it | the change is archived | the data of step 14b | step 14b; archive when the public page shows applications. The code is on `origin/main` since 2026-12-25 (`ee13529`) and shows nothing yet |
| **O10** (step 19, the page) — the count chain from the PDF to the viewer; change `gazette-count-chain` | implemented | 2026-12-25 | the user's word of 2026-12-24 and 2026-12-25: the gazette chain only (PDF rows, recovered rows, payload), as **a section of `docs/release-diff.html`** and not a page of its own, so the generator builds it and `publish_release_diff.py` commits it as now. A chain that does not add up is not drawn: the section gives both counts and the reason, and the pages are still published. Tried on scratch copies: 2026-11-12 with the payload of `a17a880` gives 1,448 printed, 4 excluded, 674 / 1,444 read, +2 / +4 recovered, 676 / 1,448; 2026-12-17 with a payload of today's ledger gives 680 / 1,457 without a recovered row; with the payload in the repository it names the 萬隆 confirmation of 2026-12-23 as the reason for 680 against 681. `tests/test_count_chain.py` | the change is archived; the pending chain is step 19b | the next published report | after it: the last line of the section is the count of the viewer, then archive (no order: it only adds a requirement) |
| **O11 part 1** (step 20) — the original value of each patched field | implemented | 2026-12-24 | the user's word of 2026-12-24 (O-D7). `urtpe/patched_values.py`; `tests/test_patched_values.py`. The gazettes of 2026-11-25 and 2026-12-17 were ingested in a scratch tree with the old and the new code: the payload, the TSVs and the report are the same. Each gives 19 entries of the cleanser and the ledger (13 fixes, 6 corrections) and no recovery. The one of 2026-11-25 gives 18 completions more, each equal to the cell that the PDF prints. Of the 19, 12 originals are the text of `raw.tsv`, and 7 are a fresh parse of it. Each entry finds one node of the tracked payload, which was built with links, and its new value is there | the change is archived | the first cycle with a new gazette, which writes `data/patched_values.json` in the live tree | after that cycle: compare its `generated_at` with the one of the payload, count the entries, then archive |
| **Unmatched ledger entries on the status page** — change `unmatched-ledger-warning` | implemented | 2026-12-24 | the user's word of 2026-12-24. Each PDF ingest writes `data/ledger_outcome.json` (git-ignored), and the page names each entry that was not applied, with the rows that each of its keys matched. Tried with a copy of the gazette of 2026-12-17 in a scratch tree: with the ledger as it was before 2026-12-23 the page names the merge of 萬隆519 and 萬隆623 (1 row and 0 rows) and the payload has 681 projects; with today's 15 entries it names none, and there are 680. The payload, the TSVs and the report are the same with the old and the new code. `tests/test_unmatched_ledger_warning.py`. A line that cannot be read is another fault: step 8h | the change is archived | the first cycle with a new gazette, which writes the file in the live tree | after that cycle: compare its `generated_at` with the one of the payload and its counts with the output of the ingest, then archive (no order: it only adds requirements) |
| **Unreadable ledger line** (step 8h) — a line of the correction ledger that could not be read was skipped without a word; change `stop-on-unreadable-ledger-line` | implemented | 2026-12-25 | the user's word of 2026-12-25: stop, and do not go on with a warning, because the cycle publishes in the same run. When the lost line superseded an older entry, the wrong value came back (tried on a copy). The ingest now ends with exit 8 before it reads the PDF and names each line; the release-diff report refuses too; the record of the cycle holds the message; the status page reads the ledger itself, so it names the line before a gazette has to wait. `append()` no longer joins two entries on one line. A copy of the live ledger: 15 lines, 15 entries. `tests/test_unreadable_ledger_line.py` *2026-12-27: the second ingest of the 2026-12-17 gazette, by hand, read all 15 lines and ended with 0.* | the change is archived | the next ingest of a gazette (it is on `main` since 2026-12-25, `64537dc`) | archive it after that ingest. It only adds requirements, so the order with the open changes is free |
| **U14**, **A14** (step 8b) — no record says when a project was last asked, and a held permit is never read again; change `last-asked-record` | implemented | 2026-12-24 | the code and the tests of the change (`tests/test_last_answered.py`, `tests/test_permit_reread.py`, `tests/test_refresh_whole_corpus_pass.py`). Offline replay of a gazette night: 1,116 requests before, 988 after (+178 permits read again, −306 for the 168 list, which was three requests for each project). The cycle reaches 51 of the 334 cases under construction with no 使照; 8c and 8 reach the others | A14's OpenSpec change is archived; the ETL document rule is met | the user's word | archive it. The run by hand of 2026-12-27 refreshed 102 projects: 178 permits read again, 0 failed, the 168 list asked once, 4 minutes, and each project has its `last_answered.json` |
| **Schedule of the jobs** (U-D13) — change `weekly-sweep-paged-status` | implemented | 2026-12-24 | the user's word of 2026-12-24. Read from the logs: 24 of 33 sweeps had no candidate and the longest took 31.9 minutes; three gazette nights of the cycle took 23.8 to 28.9 minutes, all before `find_new_cases` joined it (45 minutes at most); two pending runs took 40 s and 36 s | the change is archived | the first weekly sweep (2026-12-30). The first night is observed: on 2026-12-25 the cycle ran at 00:30 and the pending lane at 03:00, and they did not meet | read the status page after it: the three jobs did not overlap, and the sweep asked the candidates again |

*From the rules of the board, until 2026-12-29:* `openspec list` reported no active change on 2026-11-19, and two on 2026-12-23 (`refresh-searches-every-parcel`, `name-nameless-orphans`).
