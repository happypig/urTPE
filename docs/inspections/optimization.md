# Optimization board — update automation, gen-1 membership, gen-2 viewer

**The state of every item is in the "Status register" below (started 2026-12-14).** The dated paragraphs in the Parts
are true on their dates only. When they do not agree with the register, the register is correct.

Item identifiers do not change. This board was split on 2026-11-29 and again on 2026-12-29, because one file was too
large to read in one call. The text did not change; only the file changed. References such as "see Part II" or
"Decisions table" resolve through the table below.

**Where each Part lives**

| Part | Subject | Items | Priority | File |
|---|---|---|---|---|
| — | order, status register, open questions | all | — | this file |
| I | Run the PDF and city-platform update as one deterministic cycle | U1–U15, A1–A20, U-D1–U-D14 | **P1** | `optimization-part1.md` |
| II | Gen-1 membership: measurements that follow decisions D11 and S3/S5 | M1–M12, D11 | **P2** | `optimization-part2.md` |
| III | Gen-2 viewer: one `project_uid` for applications and approvals; the appendix, the corrections and the provenance | O1–O28, O-D1–O-D36 | **P3** | `optimization-part3.md` |
| IV | Gen-1 national-portal coverage: construction-stage projects with no twur view id | N1–N5, N-D1–N-D4 | **P2** | `optimization-part4.md` |
| — | the decided questions (the "Decisions table") | U-D, O-D, N-D, D11, S3/S5, F8-C | — | `optimization-decisions.md` |
| — | the full evidence of the closed rows | — | — | `optimization-closed.md` |
| — | dated history: the notes of the header, "Open after 2026-11-30", the reasons 1 to 10 and 13 to 15, the long register texts of open rows | — | — | `optimization-history.md` |

**State of the data.** The payload holds the gazette of 2026-12-23: 681 projects and 1,459 records (`cd60c7c`, with the sweep of `3d00f60`, 2026-12-30). The rows below were not measured again on it, except where they name 2026-12-30.

**Why this order.** Part I depends on nothing in Parts II and III. It protects the data
that both of them read. Part II decides how a city case joins a unit. Part III adds a new
source and a new identity layer, and it must reuse the Part II decision. A second
membership rule in Part III would repeat the seven-rule problem that Batch F measured (F1).
Part IV (added 2026-11-26) is a coverage fix for the national portal. It has the Part II
priority, so it runs after step 7 as steps 7a to 7e. N1, N2, N4 and N5 wait for no other
part. N3 waits for N5 and for the sources named in its row. The order of the open steps, and the reason for each
dependency, is in "Order and dependencies" (reviewed 2026-12-23).

**Rules for this board.**

- Every figure names its date and its source. A figure that was not re-measured says so.
- A recommendation is not a decision. An OpenSpec change opens on the user's word. The user
  gave that word once on 2026-11-22 for the 12 ratified rows (see "Decisions to make"). Every
  other item, S3/S5 and F8-C included, still opens one at a time, on a separate word.
- This board changes no code, no payload and no spec. Part II keeps decisions that the user
  already made on 2026-11-15; Part I and Part III hold the decisions ratified on 2026-11-22 (see "Decisions to make").
- **The ETL document rule (added 2026-12-24, the user's word).** A step that adds or changes a scheduled job, or a script that the cycle runs, is done only when
  `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW) both describe the change, in the same commit as the code. It holds for steps 8a to 8d and step 8, and for every
  later step of that kind. `sync_etl_process.py` does not do this: it keeps the marked numbers only, and the text about the jobs is written by hand. Do not make it a pytest case, because the
  cycle runs the suite before it publishes. `docs/etl_process.html` is a path that the cycle owns, so an uncommitted edit of it stops the next cycle (`dirty_tree`).
- The state of an item lives in the status register only (added 2026-12-14). The Order table's
  State column mirrors it, and a change to one changes the other in the same commit.

---

## Order and dependencies

*Reviewed 2026-12-23.* The open steps are now in the first table, in the order of execution, and the done
steps are in the second. **A step number is only a name.** It does not change when the order changes, so the
numbers of the first table do not go up from row to row.

Execute the first table top to bottom. A row waits for every item in its "Depends on" column. A row that waits
for the user does not stop a later row that does not depend on it.

**Priority words (added 2026-12-23).** The board had no definition. These are the words of
`inspection-batchD.md`, with one addition for the scheduled runs:

| Priority | Meaning |
|---|---|
| **P1** | a reader sees wrong data today; or a scheduled run can stop or lose data |
| **P2** | something is missing, with a known cause |
| **P3** | one project, or no effect on what a reader sees today |

A row that keeps the priority of its Part from before that date was not measured against these words.

**State column (added 2026-12-14).** It mirrors the status register and uses its state words. A step
is **done** when it reads archived or closed. When this column and the register do not agree, the
register is correct. The commits, archive names and observed runs behind each state are in the
register's evidence column; the dated history stays in each item's own section.

**Form column (rule of 2026-12-29).** It names the OpenSpec change as soon as the change is open. The State column holds the state word and what is missing, and never the name of the change.

### Open steps, in the order of execution

| Step | Part | Item | Priority | Form | Depends on | State |
|---:|---|---|---|---|---|---|
| 8n | I | **Old permit files** — the building-permit files of data.taipei never get newer, so a new use permit does not reach a project | **P3** | OpenSpec change `permit-files-renewed` | — | implemented (on `main` since 2026-12-31; the files were renewed by hand the same day; the first gazette night shows the step, then the archive) |
| 8 | I | **A6** — the nightly city refresh, each project at least once in 28 days | **P2** | OpenSpec change `nightly-city-refresh` | A4, U-D4, U-D14 (decided), 8a, 8b, 8c, 8i, 8j, step 14 | implemented (on `main` and scheduled since 2026-12-31, `e1b3a67`: `urtpe-refresh`, 03:30 on every day but Wednesday, first night 2027-01-01. A night that published, a quiet night and the first gazette after them are observed, then four weeks are reviewed, then the archive) |
| 8v | I | **Building licence numbers** — the number and the issue date of the 建照, from the 建造執照摘要 files of data.taipei | **P2** | OpenSpec change `building-licence-numbers` (`official-link-discovery`, `pdf-cycle-coordinator`), then a rebuild | 8n (how a file is renewed), 8u (the section names) | implemented (on `main` since 2026-12-31, with 29 and one rebuild; the first gazette night with the step `renew_licences` is observed, then the archive, after the one of 8n) |
| 8w | I | **The large files of past years are not loaded again when they did not change** — 68 MB of use permits and 91 MB of building licences | **P3** | OpenSpec change `past-years-file-unchanged` | 8n, 8v (on `main`) | implemented (on `main` since 2026-12-31; the first gazette night of 2027 is observed, then the archive, after 8n and 8v) |
| 8d | I | **A16** — the Wednesday sweep also reads linked national pages again | **P3** | OpenSpec change | 8a, 8b, 8 | proposed |
| 8g | I | **A19** — the daily 168 poll ends; its readers use the district pages | **P3** | OpenSpec change | 8f, 8b, and four weeks of good runs of step 14 (O-D6) | proposed |
| 8s | I | **A stable key for the correction ledger** — a line finds its approval by the land core of the 案名 and the printed date, not by the text of the 地號 cell | **P2** | OpenSpec change `stable-ledger-key` | — (independent of 22, 8q and 8r) | implemented (on `main` since 2026-12-30; the first new gazette shows if every line in force is applied, then the archive) |
| 8t | I | **A known unit stays together by its UID** — first the status page names a unit that an ingest split; later the ingest keeps it together | **P3** | part 1: OpenSpec change `split-unit-on-the-status-page`. Part 2: a change of its own, after a second case | 8s first (it removes the known cause of a split); part 2: 22 and a decision of the user | implemented (part 1 archived 2027-01-01; part 2 waits for a second case) |
| 26 | III | **O16** — the status of the 審議平台 for the open cases of approved projects is read each week | **P2** | OpenSpec change `platform-answers-of-projects` | 14b (archived), O-D19 (decided); 28 and 30 (on `main`); before 29, which shows its data | implemented (on `main` since 2026-12-31; the five nights of the first round are observed, then the archive) |
| 22 | III | **O13** — a UID for each of the 472 units under review | **P3** | OpenSpec change `uid-for-pending-units`, then data entry | 14b, 25 (the same part of `identity.State`), O-D1, O-D11 | implemented (on `main` since 2026-12-30; the 473 UIDs of the units are in the ledger since 2027-01-01; the run of 2027-01-02 publishes them, then the archive) |
| 29 | III | **O19** — one graph, one list and one detail for the three kinds of rows; one row for the zones of a plan; up to six cards; each difference between the pages of the city is marked | **P1** (below an approval, 101 projects show dates of a case under review without saying so) | part 1: OpenSpec change `one-form-for-every-row`. Part 2: a change of its own | part 1: 25 and 28 (on `main`), 26 on `main`. Part 2: 32 and 8v on `main` (its data) | in change (two parts, O-D24. Part 1 is on `main` since 2026-12-31, with a rebuild: `one-form-for-every-row`, `6c65a5d`; it is archived after a good sweep and a good gazette night. Part 2 waits for 32) |
| 27 | III | **O17** — the list of links names the source of its status (審議平台) | **P3** | in the change `one-form-for-every-row` (step 29) | 16 (on `main`), 29 | implemented (on `main` since 2026-12-31 with 29; archived with it) |
| 32 | III | **O22** — the tabs of the case page that no job reads, and every zone of a plan under review | **P2** | OpenSpec change `read-every-tab-of-a-case` in two parts: A the open cases (daily file), B the approvals (payload); then a first reading by hand | A: 26 on `main` (the questions of the lane). B: 8 on `main` (the job that reads an approval again) | in change (part A is built on `case-page-tabs`, `eaaeb25`, 2026-12-31; it takes 8, 20b and 31 in before its full suite, and goes to `main` after 31 and after the first round of 26. Part B waits for step 8 to be observed) |
| 31 | III | **O21** — a case that the city moved to a new number: the lane asks about the newer number too, and the page shows the live one | **P2** | OpenSpec change `case-moved-to-a-new-number` | 26 and 29 (part 1) on `main` (it changes `leads()` of 26 and the page of 29) | in change (built on `case-moved-to-a-new-number`, `4c7b059`, 2026-12-31; it goes to `main` after the five nights of step 26, about 2027-01-05, with a full suite of that day: the user, 2026-12-31) |
| 33 | III | **O23** — the filters of the page say what they select, and a hidden 「檢查模式」 (`?check=1`) shows the cases that must be watched | **P3** | OpenSpec change `filters-and-check-mode` (the plan is on its branch, `c8bc833`, no code) | its code: 31 and 32 part A on `main`; O-D35 (decided). Not 35: the filter takes the stage from there later | in change (decided 2026-12-31; the user gave the word to build it after 31 and 32 part A; the merge needs a word of its own) |
| 38 | III | **O28** — the graph shows the numbers of the building licence and of the use permit below their dates | **P3** | OpenSpec change `licence-numbers-in-the-graph` | 8v (on `main`); O-D23, O-D36 (decided). Independent of 31 to 33: 31 and 32 part A do not change `app.js`, and 33 changes other lines of it | in change (on `main` and public since 2026-12-31; open: the archive, after `one-form-for-every-row`) |
| 8y | II | **Data of a rejected case stays** — six projects kept data of a case that belongs to another project, and three showed wrong values | **P1** | OpenSpec change, then a repair of the six caches and a rebuild | — ; before 35 and 37, which use the stages and the areas | in change (on `main` and the six projects repaired, 2026-12-31; open: the first nights with the code, then the archive) |
| 8z | I | **Use permits through the building licence** — 16 projects have a 使照核發日期 and no number, although the held files name their permit and their licence | **P2** | OpenSpec change, then a rebuild | 8v (on `main`); before 35, which reads the use permits of each area | in change (`use-permit-through-the-licence`, the small version: one permit only; on `main` and public since 2027-01-01, `6a3ccfd` and `afe46fa`, 17 units gained a number; open: the archive, after `permit-files-renewed` and `building-licence-numbers`) |
| 39 | III | **O29** — 玉成166: the graph box gives the sum of two zones as the 基地面積 of each zone | **P3** | folded into step 40 | 29 part 1 (on `main`) | in change (folded into `building-dates-on-the-graph` on the user's word, 2027-01-01: the same box; 11 boxes in 6 projects, the row shows both figures) |
| 40 | III | **O30** — the graph shows the dates of each building and zone, and one 建照, 開工 and 使照 date for the unit | **P2** | OpenSpec change, then a rebuild | 8z part 2 (on `main`) | implemented (on `main` and public since 2027-01-01, `1cade7a` and `1fea8cb`; 545 projects hold buildings, 31 records a zone; the full suite 4,984 green; open: the archive, after `several-use-permits`) |
| 42 | III | **O32** — step 40 cut the connection between the 擬訂 node and the execution dates: the edge, the 案 line, the tooltip part and the case link are gone on 537 of the 545 projects with buildings | **P2** | Part 1: a viewer fix on a branch. Part 2: an OpenSpec change of its own (`links.buildings` carries the paired cases), then a rebuild | 40 (on `main`) | in change (the user's word of 2027-01-02: part 1 starts now on a branch; part 2 opens when the O9 session signals, then all acts) |
| 41 | III | **O31** — the graph, the table and the detail show the newest status of a case | **P2** | OpenSpec change | 29 part 1 (on `main`); with or before 32 part A, which reads the tabs of the same cases | proposed (seen 2026-12-31; the user asked for the row only) |
| 35 | III | **O25** — one stage for each unit, calculated in the pipeline and shown by the graph and by the dashboard | **P1** (about 10 of 681 projects show a wrong or old stage today) | OpenSpec change, then a rebuild | 8y, on `main`; step 40 merged | in change (the code built and green on `one-stage-for-each-unit` since 2027-01-02; the merge, the rebuild and the archive wait for the user's word) |
| 36 | III | **O26** — the dashboard says what its figures count: 停滯, the review time, 原戶數, ended cases, and the words of the glossary | **P2** | OpenSpec change | 35 (停滯 needs the stage); O-D27, O-D29 to O-D32 (decided) | proposed (decided 2026-12-31; the change waits for the user's word) |
| 37 | III | **O27** — the dashboard shows the full spectrum with the units under review, and a ranking of the 實施者 by district, stage, units and 基地面積 | **P2** | OpenSpec change | 8y, 35, 36; O-D33 and O-D34 (decided) | proposed (decided 2026-12-31; the change waits for the user's word) |
| 20b | III | **O11 part 2** — marks on patched values, original value on hover | **P3** | OpenSpec change `patched-values-on-the-page` (the file, then the page) | step 20, O6, O8; its page part after 29 | implemented (part 1 since 2026-12-30 and part 2, the page, since 2026-12-31 on `main`; the first cycle with a new gazette is observed (task 3.8), then the archive) |
| 18 | I | **A7** — optional read-only diagnostic agent | **P3** | OpenSpec change | A4–A6, U-D5 | parked (U-D5: only after logs prove a need) |

Step 18 is last because it is parked, not because of its number.
Step 25 stands after 14b since 2026-12-29: the daily file of 14b shows the joins, so the notice must be in that file before the first entry is in the ledger. It does not wait for 22.
Steps 29, 27, 28 and 26 stand after it since the same day (reason 16).

**The night of 2026-12-30** was the first one with a gazette, the lane and the weekly sweep on the new schedule. The cycle and the sweep did what the ten changes say, and all ten were archived that day. The lane refused the pages for one bad row (step 30).

**Open items with no step.** The register also holds the 21 projects without a twur link, the old no-match ledger entries, the guard mitigation, the failed rebuild of 2026-12-23,
and the 73 applications that the UID draft left for a person. No step waits for one of them.

### Done steps

| Step | Part | Item | Priority | Form | Depends on | State |
|---:|---|---|---|---|---|---|
| 1 | I | **A1** — the refresh takes the single-writer lock | **P1** | fix only | — | **done**: closed 2026-11-22 |
| 2 | I | **A2** — offline candidate-only fast path | **P1** | fix only | A1 | **done**: closed 2026-11-22 |
| 3 | I | **A3** — structured poll adapter and failure logs | **P1** | fix only | — | **done**: closed 2026-11-22 |
| 3b | I | **A8** — the nightly sweep takes the lock and reports a failed rebuild (outside the standing word; started at the user's word 2026-11-22) | **P1** | fix only | — | **done**: closed 2026-11-22 |
| 4 | I | **A4** — deterministic PDF-cycle coordinator | **P1** | OpenSpec change `a4-pdf-cycle-coordinator` | A1–A3, U-D1 | **done**: archived 2026-11-25 |
| 5 | I | **A5** — report ownership and publication mode | **P1** | OpenSpec change `a5-cycle-emission-publication` | A4, U-D2, U-D3 | **done**: archived 2026-12-13 |
| 5b | I | **A9** — a productive sweep publishes its payload through the emission publisher | **P1** | OpenSpec change `a9-sweep-payload-publication` | A4, A5, A8, U-D10 | **done**: archived 2026-11-29 |
| 5c | I | **A10** — the cycle status page shows the newest sweep records | **P2** | OpenSpec change `a10-cycle-status-sweep-record` | A9, U-D11 | **done**: archived 2026-11-30 |
| 5d | I | **A11** — differential check, invariants and a frozen fixture instead of exact live counts; an explained-diff guard in the sweep publisher | **P1** | OpenSpec change `a11-live-payload-validation` | A9, U-D12 | **done**: archived 2026-12-13 |
| 5e | I | **Date order of merged cases** — an older case cannot replace a newer date on the project card | **P2** | OpenSpec change `keep-latest-case-date` | — | **done**: archived 2026-12-23 |
| 5f | I | **`refresh-searches-every-parcel`** — the refresh and first discovery ask for more parcels of a unit than the first | **P2** | OpenSpec change `refresh-searches-every-parcel` | — | **done**: archived 2026-12-23 |
| 5g | I | **Tests that use the live network** — give them recorded answers | **P1** | fix only | — | **done**: closed 2026-12-23 |
| 5h | II | **Nameless orphan cases** — the name fallback of M3 | **P2** | OpenSpec change `name-nameless-orphans` | — | **done**: archived 2026-12-23 |
| 5j | II | **F8-C** — remove a cross-listed case from the wrong holder, and keep it out at the next search | **P1** | OpenSpec change `remove-foreign-cases` | — | **done**: archived 2026-12-23 |
| 5k | I | **Rewards and implementation cards** — an approved case comes before an application that is not approved | **P1** | OpenSpec change `approved-case-supplies-card` | — | **done**: archived 2026-12-23 |
| 5l | II | **M6 fix 1** — the 原 parcels of the anchor 案名 count as own parcels | **P2** | OpenSpec change `former-parcels-are-own` | — | **done**: archived 2026-12-23 |
| 6 | II | **D11 = A** — S1's own-parcel form adopts the count rule | **P2** | OpenSpec change `d11-search-guard-count-rule` | — | **done**: archived 2026-11-24 |
| 7 | II | **S5**, then **S3** — the choice of rule for the orphan name branch and for the offer step | **P2** | S5: OpenSpec change `orphan-branch-gate-rule`; S3: a decision only | S5: 5h (the same code branch and the same spec); S3: — | **done**: archived 2026-12-23 |
| 7a | IV | **N1** — the sweep reads every result page and probes list-title hits first | **P2** | OpenSpec change `twur-sweep-coverage` (one change with 7b) | N-D1 | **done**: archived 2026-11-29 |
| 7b | IV | **N2** — a title with no 等N筆 can still match | **P2** | the same change `twur-sweep-coverage` | N-D2 | **done**: archived 2026-11-29 |
| 7c | IV | **N4** — record the hand-checked links as overrides (nine on 2026-11-26; three left after N1 and N2, see "N5 first measurement") | **P2** | data entry, no code | N-D4 | **done**: 2026-12-23 |
| 7d | IV | **N5** — first re-measure | **P2** | read-only measurement | N1, N2, N4 | **done**: 2026-12-23, after N4 |
| 7e | IV | **N3** — a shared city case id counts as identity evidence | **P2** | none opened (it needed an OpenSpec change) | N-D3, N5 (7d), §39, §12; the S3/S5 choice only if N3 is shown to be a membership rule | **done**: closed 2026-12-23, not built (N-D3) |
| 7g | II | **文林176** — the search guard compares the section, and two cases of another section leave the project | **P1** | OpenSpec change `guard-compares-section`, then data entry | 8c (the data entry only) | **done**: archived 2026-12-25 |
| 7h | II | **M6 fix 2** — the rules also know the first parcel of the unit's earlier approvals | **P3** | OpenSpec change `former-approval-parcels` | 7g | **done**: archived 2026-12-25 |
| 7f | II | **Part labels and second land cores in a case name** — a case of one building or one 區段 finds its gazette row | **P2** | OpenSpec change `match-part-labelled-cases` | — (7 and 7d are done) | **done**: archived 2026-12-23 |
| 5i | I | **Units with parcels in two sections** — the parcel list holds the parcels of the record's own section | **P3** | measurement, then OpenSpec change `parcels-of-own-section` | — | **done**: archived 2026-12-23 |
| 5n | I | **Permits older than the approval** — a use permit must be of a building licensed after the first approval | **P2** | OpenSpec change `permit-after-approval` | — | **done**: archived 2026-12-23 |
| 5o | I | **Permits later than both portals** — the day that both portals state is the completion date | **P1** | OpenSpec change `completion-date-both-portals` | 5n | **done**: archived 2026-12-23 |
| 5p | I | **Permit decisions with no city evidence** — the permit match compares full parcel numbers | **P3** | OpenSpec change `permit-full-parcel-numbers` | 5n | **done**: archived 2026-12-23 |
| 8e | I | **A17** — `docs/etl_process.html` describes every scheduled job, as the runbook does | **P3** | fix only | 5m, 14 (both on `main`) | **done**: closed 2026-12-24 |
| 19 (fix) | III | **O10 step 3** — the gap note of `docs/release-diff.html` | **P3** | OpenSpec change `gap-note-one-key` | — | **done**: archived 2026-12-23 |
| 9 | III | **O1** — identity ledger and `project_uid` | **P3** | OpenSpec change `identity-ledger` | D11, O-D1, O-D2 | **done**: archived 2026-12-23 |
| 10 | III | **O2** — keep `case_id` per application; flag the four conflicts | **P3** | OpenSpec change `application-identity` | O1 | **done**: archived 2026-12-23 |
| 11 | III | **O3** — keep meeting-label rows out of project counts | **P3** | OpenSpec change `meeting-label-rows` | O1 | **done**: archived 2026-12-23 |
| 12 | III | **O5** — match amendments through `membership_verdict` | **P3** | OpenSpec change `application-to-unit` | O1, D11, M4 | **done**: archived 2026-12-24 |
| 13 | III | **O6** — separate pending dataset | **P3** | OpenSpec change `pending-dataset` | O1–O3, O5 | **done**: archived 2026-12-24 |
| 15 | III | **O7** — prove on the nine matched units | **P3** | OpenSpec change `draft-named-units` | O1–O3, O5, O6 | **done**: archived 2026-12-24 |
| 14 | III | **O9 part 1** — a daily local run of the pending lane | **P3** | OpenSpec change `pending-daily-run` | O6, O7, O-D4–O-D6, O-D8 | **done**: archived 2026-12-25 |
| 8c | I | **A15** — one full city refresh, started by a person: it closes the gap and measures the change rate | **P2** | measurement, then data entry | 8b | **done**: closed 2026-12-25 |
| 21 | III | **O12** — the change boxes of the history graph: a visible line to the node, the sections side by side, no cut-off label | **P2** | OpenSpec change `connect-change-boxes` | — | **done**: archived 2026-12-25 |
| 8i | I | **Finished cases** — a case that the city calls 已完工 or 完成成果備查 reads 施工中, or has no status | **P1** | OpenSpec change `finished-case-status`, then data entry (offline) | 7g | **done**: archived 2026-12-25 |
| 17 | III | **O4** — the shared parts of the viewer move into `viewer/ui.js` | **P3** | direct fix | 21 | **done**: closed 2026-12-25 |
| 8j | I | **Split units** — the card of a unit with two or three areas takes the statistics of one area | **P1** | OpenSpec change `split-unit-figures` (with 8k), then a rebuild | 7g | **done**: archived 2026-12-25 |
| 8k | I | **Dashboard dates** — the dashboard does not read 開工 and 使照 dates that the viewer shows | **P3** | OpenSpec change `split-unit-figures` (with 8j) | — | **done**: archived 2026-12-25 |
| 8x | I | **A21** — `docs/etl_process.html` agrees with the code again | **P3** | fix only | 8 (on `main`) | **done**: closed 2026-12-31 |
| 23 | III | **O14** — the key of an application: case number and 行政區 | **P3** | OpenSpec change `application-key` | — | **done**: archived 2026-12-26 |
| 24 | III | **福和10-1** — the pending lane and the identity draft read the same parcel list as the other rules | **P3** | OpenSpec change `pending-reads-own-parcels` | 7h | **done**: archived 2026-12-26 |
| 8l | I | **A20** — the gazette poll asks again before it fails, and the record names the tries | **P2** | OpenSpec change `gazette-poll-retry` | — | **done**: archived 2026-12-26 |
| 8m | I | **The permit of 福和165** — its page shows the use permit of the neighbour 福和10-1 | **P3** | The change `permit-of-another-project` with rule D, and a rebuild | — | **done**: archived 2026-12-28 |
| 8o | I | **Old figures after a rebuild** — a rebuild kept the figures of an approval that the payload held, also when the cache had newer ones | **P1** | OpenSpec change `rebuild-renews-cached-values` | — (step 8 needs it) | **done**: archived 2026-12-28 |
| 8p | I | **Every former name** — the alias table gave one former name for each project, and 萬隆623 has two | **P3** | OpenSpec change `every-former-name` | — | **done**: archived 2026-12-28 |
| 8a | I | **A13** — a scheduled job waits for a held lock and keeps its turn; honest sweep warning; limit by duration | **P1** | OpenSpec change `sweep-waits-for-its-turn` | U-D13 (decided) | **done**: archived 2026-12-30 |
| 5m | I | **New applications** — a project with no case under review is searched too | **P2** | OpenSpec change `find-new-cases` | — | **done**: archived 2026-12-30 |
| 8f | I | **A18** — a failed 168 poll is recorded and does not stop the cycle | **P1** | OpenSpec change `poll-168-not-fatal` | — | **done**: archived 2026-12-30 |
| 8b | I | **A14** — a record of when each project was last asked; the refresh reads a held permit again; the repair of `refresh_whole_corpus.py` | **P2** | OpenSpec change `last-asked-record` | 8a | **done**: archived 2026-12-30 |
| 19 (page) | III | **O10** — the count chain: release-diff count to Viewer count | **P3** | OpenSpec change (a section of `docs/release-diff.html`) | — | **done**: archived 2026-12-30 |
| 20 | III | **O11 part 1** — a sidecar with the original value of each patched field | **P3** | OpenSpec change `patched-value-sidecar` | O1, O-D7 | **done**: archived 2026-12-30 |
| 16 | III | **O8** — applications in the existing viewer: list, filters, graph and detail | **P3** | OpenSpec change `applications-in-the-viewer` | 17, O6, O7, step 14 | **done**: archived 2026-12-30 |
| 14b | III | **O9 part 2** — publication of the applications, in two ways | **P3** | OpenSpec change `applications-publication` | 16, 23, step 14, A5, 8b, O-D8, O-D10 | **done**: archived 2026-12-30 |
| 8h | I | **Unreadable ledger line** — the ingest and the status page name a line of the correction ledger that cannot be read | **P2** | OpenSpec change `stop-on-unreadable-ledger-line` | — | **done**: archived 2026-12-30 |
| 34 | III | **O24** — a review of the policy dashboard: are its figures right, and what does it not use? | **P3** | measurement (a report) | — | **done**: closed 2026-12-31 |
| 30 | III | **O20** — one row with a wrong case number (`517-1`) does not stop the daily reading of the applications: the row is set aside and named | **P1** | OpenSpec change `wrong-case-number-row` | none; before 25, because the append of the 60 needs one good 03:00 night | **done**: archived 2026-12-30 |
| 8q | I | **Parcels joined with 及** — the reader drops the last two parcels of a 地號 cell that ends in `546 及 546-1` | **P2** | OpenSpec change `parcels-joined-with-ji`, then an ingest | 8n and 25 on `main` | **done**: archived 2026-12-31 |
| 8r | I | **Two more faults of the parcel reader** — `298 298-1` becomes 298298-1, and an unusual closing phrase takes the last parcel | **P2** | OpenSpec change `parcel-cell-print-faults`, then an ingest | 8q | **done**: archived 2026-12-31 |
| 8u | I | **Section names in the permit files** — the files write 犂和段 for 犁和段 and leave out 崇仁新村, so two finished projects show no permit number | **P3** | OpenSpec change `permit-section-names`, then a rebuild | 8n on `main` (the same file, `urtpe/permit_sources.py`) | **done**: archived 2026-12-31 |
| 28 | III | **O18** — the UID of each project in the daily file and on the page | **P3** | OpenSpec change `project-uid-on-the-page` | O1, 14b (part B is on `main`); after 25, because both change the published record | **done**: archived 2026-12-31 |
| 25 | III | **O15** — join the applications of a unit that declare another parcel count, each with a notice | **P3** | OpenSpec change `joined-application-notice`, then data entry | 14b (parts A and B are on `main`), O-D1, O-D16 | **done**: archived 2027-01-01 |
| 19b | III | **O10, the pending chain** — from the rows of the district pages to the pending units | **P3** | OpenSpec change `pending-count-chain` | 14b (archived), 29 part 1 and 20b (on `main`) | **done**: archived 2027-01-01 |

### Why this order (2026-12-23)

The reasons 1 to 10 and 13 to 15 are about finished steps, or steps that are on `main`. They are in `optimization-history.md`.

11. **8a, 8b, 8c, 8, 8d in this order** (added 2026-12-24; the analysis is in U13 and U14 of Part I).

   ```
   U-D13 (decided) ─► 8a locks ─► 8b last-asked record ─► 8c full refresh by hand ─► 8 nightly city refresh ─► 8d national pages
                                                            step 14 (first run) ─┘
                                                            U-D14 (decided)     ─┘

   8e ETL page (the jobs of 5m and 14) ─► each step above then adds only its own change (the ETL document rule)
   ```

   - **8a first:** each later step adds a writer of the cache. It is worth most before the first weekly sweep (2026-12-30 03:30), because a sweep that
     finds the lock held now loses a week. It waits for nothing.
   - **8b after 8a:** both change the sweep and the status page. The refresh tool cannot do a full pass before 8b: its checkpoint of 2026-11-04 leaves 7 projects,
     and no refresh reads a held permit again (333 cases under construction hold no 使照).
   - **8c after 8b:** a full pass without the record would leave no proof of what it asked. It is the measurement that U-D4 asks for.
   - **8 after 8c and step 14:** its size comes from 8c, and it takes the changed projects first from `pending/changes.jsonl`. It needs a publication mode of its own.
     *Added 2026-12-25:* it also waits for 8i and 8j. 8i derives the status when a project is asked, so an early start would publish its new words for four weeks, 29 projects a night. 8j changes the rebuild, so an early
     start would meet projects that nobody asked (design D11 of `nightly-city-refresh`).
   - **8d after 8:** the guard of the publisher refuses a project that changed without a new link. The mode of step 8 solves that for both.
   - **8e first of all, but it holds nothing up (closed 2026-12-24):** it describes jobs that already run, so it waits for nothing. When it is done before 8a, each later step adds only its own change to the page.
     If it comes later, 8a may start without it. It does not close the subject: the rule keeps the two documents level after it.

   Steps 16, 14b, 17, 19 (page), 20 and 20b do not wait for them, and they do not wait for those.
12. **8f soon, 8g late** (added 2026-12-24; the analysis is in U15 of Part I).

   ```
   8f a failed 168 poll does not stop the cycle ───────────────────────────┐
   8a locks ─► 8b (the refresh reads the 168 list once in a run) ──────────┼─► 8g end the daily 168 poll
   14 pending runs ─► four good weeks (the O-D6 review, about 2027-01-22) ─┘
   ```

   - **8f waits for nothing**, and no step but 8g waits for it. It is P1, because the fault has already held a gazette for three days. It may be done before or after 8a.
   - **8g after step 14:** the pending lane must first prove that it reports what the poll reports. On 2026-12-24 it had no scheduled run yet.
   - **8g after 8b:** both change what the refresh reads from the 168 list. 8b makes it one download in a run, and 8g changes the source to the district pages.
   - **8g after 8f:** a change of source needs a cycle that goes on without the poll.

The next reason is of 2026-12-29:

16. **25 first (the user, 2026-12-29); then 29 with 27, and 28; then 26; and 22 after 25** (Part III, O9, O15 to O19).

   ```
   14b part B (on main) ─► 25 the notice ─► the user's append of the 60 cases
                               ├─► 29 one page for the three kinds of rows, with 27 source of a status
                               ├─► 28 UIDs on the page
                               └─► 22 UIDs of the units (code first, then the append)
   14b (archived 2026-12-30) ─► 26 weekly question ─► 29 (its data)
   30 a row with a wrong case number ─► 25 (one good 03:00 night) and 26
   ```

   - **One after the other on `main`:** 25, 28 and 26 all change `urtpe/application_records.py`, and 25, 28 and 29 all change files of `viewer/`. The design of 29 and 28 can go on beside 25; each takes `main` before its merge.
   - **29 must not hide the notice of 25:** none of the 60 cases is open. So 29 keeps them in the graph and in the table (O-D18).
   - **26 after the archive of 14b (done 2026-12-30) and before 29:** it changes a requirement that came with 14b, and 29 shows the figures that it brings.
17. **29 in two parts, and the new data between them: 26, 29 part 1, then 8u, 8v and 32, then 29 part 2** (added 2026-12-30, the user's word of that day; O-D20 to O-D24, O22, and "Step 8u" and "Step 8v" of Part I).

   ```
   26 weekly question ─┬─► 29 part 1 with 27 (zones, marks, the cards that exist) ─► 31, 19b, 20b part 2
                       └─► 32 part A (tabs and zones of the open cases) ─────────────┐
   8n permit files ─┬─► 8 nightly city refresh ─► 32 part B (tabs of the approvals) ─┼─► 29 part 2 (two new cards,
                    └─► 8u section names ─► 8v licence numbers ──────────────────────┘    licence numbers)
   ```

   - **Why two parts (O-D24):** part 1 repairs what 101 projects show wrongly today, and it needs no new request to the city. Part 2 needs the data of 32 and 8v.
   - **Limits of part 1:** it needs 實施者 and 位置 of the 審議平台 in the daily file (the answer `top` holds them), so it comes after 26. 17 open zones have no figures before 32 part A, and their columns say so.
   - **The price:** two rebuilds with a publication, one for each part.
   - **8q, 8r and 8 stay before 8u and 8v:** they are built and wait only for 8n. 8u is archived and 8v is on `main` since 2026-12-31.
   - **8u before 8v:** the licence files write the same section names, and 8v needs them for three projects. 8u is small and can go to `main` alone.
   - **8v and 32 do not wait for each other.** 8v reads files of data.taipei in the gazette night, and 32 asks the case server for each case.
   - **26, 31 and 32 part A all change `leads()`**, so they come one after the other. The one of 31 and 32 part A that comes second checks its design against the first.
   - **32 part B after 8:** a first reading by hand is possible before it, but without 8 no job reads the approvals again.
   - **One rebuild for 8v, 32 part B and 29 part 2 is possible.** Each of them adds fields to the payload, so merge, rebuild and publication stand in one sitting, and the fields must be in `ASKED_NODE` of `urtpe/nightly.py` (a field of a node) or in `CITY_LINKS` (a field of the project, as `licences`).

---

## Status register

Started 2026-12-14. **This register is the only place for the state of an item.** The other
places in the board files give the question, the form, the analysis and dated history.
Before 2026-12-14 the state of one item was written in up to six places (the header, the Order
table, "Open after 2026-11-30", the Decisions table, the item's own section and the Part I
A-table). Each session changed only the place where it worked, so the places stopped agreeing
(board review of 2026-12-13).

**State words.** Use only these words.

| State | Meaning |
|---|---|
| proposed | the user has not decided it, and no change or fix has started (measurements may exist) |
| decided | the user gave a word (for a decision item, this is done) |
| in change | an OpenSpec change is open, or a fix is in progress |
| implemented | the code is committed; an observed task or the archive is still due |
| observed | a run or a measurement is recorded, and a further run or step is still due |
| archived | the OpenSpec change is archived and its spec delta is synced (done) |
| closed | done, and no further step is expected |
| parked | the user decided to wait until a named need or event appears |
| waits for an event | the next step needs a date or a run, not a person |

**What "done" means, by type of item.**

| Type | Done when | State when done |
|---|---|---|
| decision | the Decisions table records the user's word and its date | decided |
| OpenSpec change | the change is archived, its delta is synced, and its observed tasks are ticked | archived |
| fix only | the commit is on `origin/main` and a test covers the fix | closed |
| measurement | an M or N entry names its date, its source and its script | closed |
| data entry | the commit is on `origin/main` and the check report after it is clean | closed |
| problem (a U item) | the item that fixes it is done | closed |

**How to change a state.**

1. Change the row in this register first.
2. Put that change in the same commit as the work.
3. If the item is a step of the Order table, change its State cell in the same commit. The two
   must agree.
4. Do not change a dated paragraph. If it is no longer true, add the line "Replaced on <date>:
   see the status register." above it.
5. Give evidence that a reader can check: a commit on `origin/main`, an archive directory, a log
   record, or an M or N entry.

`python scripts/check_board.py --check` compares the two tables (read-only, since 2026-12-24). Run it before you commit
a change of a state. It finds the row of a step by `(step 8a)` in the Item cell of the register, or else by the bold name of
the item, and it names a step that has no row, or two. Do not make it a pytest case. The cycle's `tests` stage runs every
pytest case, so a disagreement in these documents would then stop a gazette ingest.

### Open items

| Item | State | Since | Evidence | Done when | Waits for | Next action |
|---|---|---|---|---|---|---|
| **One payload rebuild ended with exit 1 on 2026-12-23** — its error text is lost | proposed | 2026-12-25 | the user's word of 2026-12-25. Searched that day and not found: `cycle_log.jsonl` (its run of 2026-12-23 04:25 finished), `sweep_runs.jsonl` (no rebuild that night) and the documents of this repository. So the command, the hour and the cause are not known | it occurs again and its cause is known, or the user closes the row | an event | watch only. When a rebuild fails, keep its whole output before the next try |
| **U7**, **A6** (step 8) — an independent city-only cadence; change `nightly-city-refresh` | implemented | 2026-12-31 | **On `main` since 2026-12-31** (`e1b3a67`; 4,747 passed, 1 skipped, 2 xfailed of 4,750 on `f6b7235`, then documents and three tests). Three runs by hand that day: a dry run, and two runs with 3 projects each, both `unchanged` with exit 0. The nights on a copy published, refused and repaired as designed; a commit and a push of this job are not proved live yet. The Windows task `urtpe-refresh` is registered (03:30, not on Wednesday, limit 2 h 30). A night asks about 31 projects, about 5 minutes. The backup of the cache is `data/.link_cache_backup_20261231_step8`. **A limit:** when an answer about an asked project changes a project that nobody asked, for example the mark 片段家族合併候選, the whole night is refused and put back, and each later night repeats it until a person acts; the runbook names the way out | A6's OpenSpec change is archived; the ETL document rule is met | the nights from 2027-01-01 on | read `data/.link_cache/nightly_runs.jsonl` each morning in the first week. Tasks: 6.1 (a night that published and a quiet one), 6.2 (the first gazette after them), 6.3 (the review after four weeks), then the archive on the user's word |
| **A16** (step 8d) — linked national pages are read again | proposed | 2026-12-24 | U14: 614 pages compared between August and November 2026, none with new data; 1 of 30 in the sample of 2026-12-13; 16 of 656 in 8c (2026-12-25), and 14 of the 16 belong to the 65 projects that had changed at the city too. The newest approval date of the portal was one month old that day. Design D10 of `nightly-city-refresh` proposes 60 pages each Wednesday. The user decided on 2026-12-25 that this is a change of its own | A16's OpenSpec change is archived; the ETL document rule is met, and four weeks of it are reviewed | step 8 (its code: the job, the list `--asked` and the scope `page`) | after step 8 is observed: the user's word to open the change |
| **A19** (step 8g) — the daily 168 poll ends | proposed | 2026-12-24 | U15: 475 of the 476 cases of the list are on the 12 district pages, and the last one is a case that the payload holds. On 2026-12-30 all 476 are there; that case was in the list 6 to 7 days before the pages | A19's OpenSpec change is archived; the ETL document rule is met | 8f, 8b, and four weeks of good runs of `urtpe-pending` (about 2027-01-22) | at the O-D6 review, compare the list and the pages again, then decide |
| **U8**, **A7** — an optional read-only diagnostic agent | parked | 2026-11-22 | U-D5 (ratified: only after logs prove a need) | A7's OpenSpec change is archived | logs that prove a triage need | none |
| **Interval of the pending lane** (O-D6) — is one run a day right? | waits for an event | 2026-12-24 | first evidence: no change between 07:33 and 11:47 on 2026-12-24; the 168 list changed in 7 of 28 good polls since 2026-11-23. The limit of 5 lost applications on one page rests on one comparison over 35 days | the interval is decided, and the limit is kept or changed | four weeks of scheduled runs of `urtpe-pending` | read `pending/runs.jsonl` and `pending/changes.jsonl`: days with a change, their size, and each refusal (task 6.2) |
| **Interval of the national sweep** (U-D13) — is one run a week right, and is Wednesday the right day? | waits for an event | 2026-12-24 | first evidence: 24 of the 33 runs from 2026-11-22 to 2026-12-24 had no candidate, and 25 projects had a new link in 4 runs (13, 10, 1, 1); 6 of the 8 upload times of the gazettes in the poll log are Tuesdays, 13:44 to 14:14 | the interval and the day are kept or changed | four weekly runs: 2026-12-30 to 2027-01-20 | read `data/.link_cache/sweep_runs.jsonl`: candidates, new links, duration and each `lock_held`; and the weekday of each `new_gazette` in `poll_log.jsonl` (task 4.2). Also the rest of 14 days of a no-match entry: an entry is written some minutes after the start of a sweep, so 14 days later it is some minutes too young, and most projects are asked every three weeks (2 on 2027-01-06, 1 on 2027-01-13, 22 on 2027-01-20; computed from the code on 2026-12-31). A rest of 13 days gives two weeks |
| **O11 part 2** (step 20b) — marks and hover | implemented | 2026-12-31 | Part III, O11. **Part 2 is on `main` since 2026-12-31**: 17 marks for the 17 entries, in the table and in the detail, seen in a browser; 4,834 passed, 1 skipped, 2 xfailed of 4,837 on the joined tree `ae93d25` | an OpenSpec change is archived | the next new gazette | look that `viewer/patched_values.data.js` is in the commit of the emission, with the generation time of the payload (task 3.8). Then the archive on the user's word |
| **O13** (step 22) — a UID for each of the 472 units under review | implemented | 2026-12-30 | O-D11; Part III, O13. On `main` since 2026-12-30, after step 8s; its code is the tree `c73b5c8`, full suite 4,031 passed of 4,034. Without a UID of a unit in the ledger, the dataset and the daily file stay the same byte by byte. With 469 of the 473 units on a copy, only UID fields are added; four units go to a person | an OpenSpec change is archived, and the user appended the entries | the publication of 2027-01-02 03:00 (task 6.3) | appended 2027-01-01 on the user's word: 473 entries (469 by the rule, 4 by a person's decision), ledger 1,981 entries (sha f13a6b47), 681 projects with one uid, 473 uids on no project. Check the uids in the daily file and one link of each form, then the archive on the user's word. Do not revert the merge of step 22 |
| **O21** (step 31) — the city moves an open case to a new number, and the list and the 審議平台 disagree which number is live | in change | 2026-12-31 | Part III, O21. Measured that day on both numbers of 75 pairs: 7 cases have moved, and the page shows an old step for 4 of them (`11407037`, `11307001`, `10405281`, `11303011`); 67 have not moved. The lane asks only the number that the list calls open | an OpenSpec change is archived, and the page shows the step of the live number for each moved case | the five nights of step 26 (about 2027-01-05); then a full suite and the merge | built on `case-moved-to-a-new-number` (`4c7b059`). On copies it finds the seven moved cases; 4 of 3,672 records and 2 of 1,760 rows of the page change, and nothing else. A normal night has 94 questions (83 before) |
| **O22** (step 32) — the case page has ten tabs, and the site reads three of them; the lane asks one zone of a plan and not the others | in change | 2026-12-31 | Part III, O22; O-D21. Read on the user's word: all tabs of five cases, and the switch of the city for 536 cases (all on; 531 of them open). 17 open zones in 13 plans have no figures, and 13 of the 17 have no application date, because nobody asked | the change is archived; each open zone and each 現況 case has the fields of O-D21 in the published data, and a job reads them again | A: 31 on `main`, and the first round of step 26 (about 2027-01-05). B: step 8 observed | part A is built on `case-page-tabs` (`eaaeb25`). A normal night then has about 197 questions with step 31, and the limit of 300 seconds holds about 247. The first reading of part A is about 2,500 requests (45 minutes), and the one of part B about 3,845 (68 minutes), each on the user's word of the day; without it the open tabs of part A fill the free questions of about 40 nights. When a case newly reads 0 at the switch, step 8 must not hold its project back (part B) |
| **O23** (step 33) — the filters of the page say what they select, and a hidden mode shows the cases that must be watched | in change | 2026-12-31 | Part III, O23, with the counts of that day; O-D35 | the change is archived | 31 and 32 part A on `main` | the user answered all questions of the plan on 2026-12-31. Build it on `filters-and-check-mode`, and measure its tables again first |
| **O28** (step 38) — the numbers of the building licence and of the use permit in the graph | in change | 2026-12-31 | Part III, O28; O-D23, O-D36. Drawn with the public data of 2026-12-31: all 537 projects with 建照核發日期 show a number. The user looked at the page and asked for the 使照 in the same style and for 「執照尚未上傳」 | the change is archived | the archive, after `one-form-for-every-row` (29 part 1) | on `main` since 2026-12-31. No data step and no rebuild: `links.licences` is in the payload |
| **O29** (step 39) — on 玉成166 the graph box of 2026-02-03 shows 基地面積 21982 for A區 and for B區, and the card says that the current case has no figures for each zone | in change | 2027-01-01 | Part III, O29; measured: 11 boxes in 6 projects (base_area against the area's own record) | the box shows both figures, marked, with the cases in the tooltip | — | folded into step 40; `building-dates-on-the-graph` holds it |
| **O30** (step 40) — the graph shows one date for each construction step, and no 使照 line for 圓環103-2, 大龍265 and 木柵623, although they hold use permits | implemented | 2027-01-01 | Part III, O30; `several-use-permits`, design D11 | each building and zone shows its own 建照, 開工 and 使照, the unit dates follow the accepted rule, and a test holds both | — | on `main` and public (`1cade7a`, `1fea8cb`); the three projects now show their permits; open: the archive, after `several-use-permits` |
| **O31** (step 41) — beside a dashed circle the graph shows the status of the gazette payload, and the table and the detail show the status of the daily file; 11508013 reads 「無」 in the graph and 「業已提出申請審查」 in the daily file | proposed | 2027-01-01 | Part III, O31; measured 2026-12-31 and seen again 2027-01-01 | graph, table and detail show the same, newest status, and a test holds it | the user's word | find why the payload still reads 「無」 for 11508013 |
| **O32** (step 42) — step 40 cut the connection between the 擬訂 node and the execution dates: on 537 of the 545 projects with buildings, the rule-date events carry no case, so the edge from the node, the 案 line, the 日期取自 tooltip part and the case-page link are gone | in change | 2027-01-02 | Measured on the live payload: 545 projects hold 569 buildings; 537 had the provenance before step 40. The pairing reaches further than the zone word: 494 buildings pair with a 擬訂 case by area figure (463 of them base cases with no area name), 75 pair with none. Mock in the artifact 「The 擬訂 edge」 | Part 1: the edge, the 案 line, the tooltip part and the case link return wherever a source backs them — the city's `milestones_source` when the rule date equals the city value. Part 2: `links.buildings` carries the paired cases, and a row names the supplying building's round when the rule date moved | Part 1: branch, tests, fix and suite now; merge and push on the user's word. Part 2: the change opens when the O9 session signals that main is free; then all acts without a new word (the user, 2027-01-02) | The edge itself is unconditional — the user's sketch of 2027-01-02 (node to event, bullet to bullet, like before); only the case name needs a source. Part 2 is a payload field, so it stays a change of its own |
| **O19** (step 29) — the graph, the list and the detail follow one form for a project with approvals only, a project with other applications, and a unit without an approval | in change | 2026-12-31 | the user's word of 2026-12-29; Part III, O19. Measured that day: 278 projects, 402 projects and 1,079 units. The block of the newest open application shows in 101 projects; with the new rule in 98. **The user on the mock (2026-12-29):** the section of an approval shows only the data of the 現況 case, and the page takes the names of the city's own pages (branch `step-29-one-form`, `72fa976`, §11: seven points) **The user on the finished page (2026-12-30):** four points, O-D20 to O-D23, in two parts (O-D24); Part III, O19, "The points of 2026-12-30" **Part 1 on `main` since 2026-12-31** (`6c65a5d`, 4,392 passed of 4,395 alone; the user asked that day for the word 單元 and for the stage of both plans). Its rebuild adds `rewards_by_case` on 658 nodes with 688 cases, and nothing else | both parts: the change is archived, and the public page shows it | part 1: the first weekly sweep (2027-01-06) and the first gazette night after the merge. Part 2: step 32 on `main` (8v is there) | the daily file of 2027-01-01 brings the columns of the zones and the marks of the 審議平台 to the page; look at it. Then the archive of part 1 on the user's word. Part 2 is a change of its own after 32 |
| **O17** (step 27) — the list of links (相關連結) shows a status without its source | implemented | 2026-12-31 | Part III, O17. The status there is the word of the 審議平台 at the last refresh, and the circle shows the word of the city's list. Example: `11112064` reads 自行撤回 in the list of links and 業已辦理公開展覽 on its circle | the change is archived | the archive of step 29 | on `main` since 2026-12-31 with step 29; archived with it |
| **O16** (step 26) — the status of the 審議平台 for the open cases of approved projects gets old | implemented | 2026-12-31 | Part III, O16; the change `platform-answers-of-projects`. On `main` the lane does not ask about a case that the link cache holds. 101 projects have such an open case, and their status was read on 2026-12-25 to 2026-12-27. 96 more cases make 82 questions a day in place of 68. **Step 8 covers a part of it:** each project at least once in 28 days, the changed ones first | the change is archived, and the 18 cases have their figures in the daily file, or the platform has none | five good nights of 03:00 | merged on 2026-12-31 on the user's word; observe the five nights of the first round (20 cases and about 163 questions each, the 18 cases first); then step 29 |
| **twur links** — 21 payload projects without a `twur` link (681 projects, 660 with one) | waits for an event | 2026-12-31 | **Five got their page on 2026-12-31** (`bc2d088`) by an entry in `data/twur_overrides.json` (the user's word): 復興3 (view/241), 南港601 (983), 寶清155 (836), 金華455-3 (41), 吳興一小段330 (820). The parcels and the approval dates of each page were compared with the gazette; no person has looked at the pages. Of the 21: (B) 14 have only an approved 事業概要: 福和472-1, 信義38, 犁和302, 雅祥227-4, 大同848, 市府331, 市府426, 橋北463-7, 雙連416-6, 復興65, 懷生475, 龍泉534, 延吉727, 民生140-9. (C) 4 are first approved in December 2026: 玉成374, 河堤278, 成功三3, 三玉478. (D) 3 are searched and not found, which is no proof of absence: 榮星657, 犁和261-4, 大安三243 | each project is linked, or a person records why it has no page | the weekly sweeps: 2027-01-06 for 玉成374 and 河堤278, 2027-01-13 for 成功三3, 2027-01-20 for 三玉478 and the others (computed from the code) | **B is recorded (the user, 2026-12-31): no national page is expected for the 14 until a plan is approved.** The weekly search goes on, so do not give them the class `never-approved`; 民生140-9 has it and is never searched. C: the portal needed three weeks to three months before, so decide at the end of March 2027. D: search again with the sweep |
| **Applications that the UID draft of 2026-12-27 left for a person** — 73 | decided | 2026-12-29 | `docs/inspections/identity-draft-2026-12-27/README.md`, "Left out". 65 stand in their project by the rule, without an entry; 8 show as 待人工確認. None is one of the 60 of step 25 (checked 2026-12-29) | each one has an entry, or the user says that it stays without one | the 60 entries of step 25 and one good night after them; then the user's append | the user appends `docs/temp.join-72-draft-not-yet.jsonl` (72 of the 73, accepted by the user on 2026-12-29; rehearsed after the 60 on a copy: 680 projects with one UID). `09810242` was left out, because its parcel 628 is not in the approved land. On 2026-12-31 the user put it into 興安段二小段628-1 with an entry and without a notice: the same applicant, withdrawn and filed again, and its outline on the map of the city lies inside the approved one |
| **Old no-match ledger entries** | waits for an event | 2026-12-25 | 26 entries that no sweep asks again; they cost nothing and can stay. The cause and the 26th entry (松山民生段140-9): `optimization-history.md` | the cause is known, and the entries are cleared or explained | a 事業計畫 approval of 民生140-9 in a gazette (nothing watches for it) | no entry must go (the user, 2026-12-25). After such an approval, correct its class to `mixed/other` as the history describes |
| **Guard mitigation** — the explained-diff guard stays closed after a refusal | parked | 2026-11-29 | U12 (option A, accepted by the user) | the user decides with the evidence of a real refusal | a refusal that happens | reconsider with that evidence |
| **Old permit files** (step 8n) — the two files with the use permits of the building authority are of 2026-11-04, and no job replaces them | implemented | 2026-12-31 | **The cause:** `load_permit_index` (`urtpe/permit_sources.py`) downloads a file only when it is absent. Its docstring and the spec `official-link-discovery` say that SHA-256 decides, but no code compares a hash. Tried with a stubbed site: with a held file it asks nothing. A damaged answer is written and kept, and then each later run has no permit at all, with one `[WARN]` line, until a person deletes the file. **Measured offline on 2026-12-26** (payload of 2026-12-23; the measurement gives today's permit in 681 of 681 projects): the historic file (`0f3f9675`, 68 MB, 8,762 permits) ends on 2025-12-31, and the current file (`74a8b311`, 2 MB, 184 permits) holds 2026 only and ends on 2026-09-30. No permit is in both. 334 projects show a permit. **What the age costs:** with files that end three months earlier (2026-06-30), 7 projects lose their permit; nine months earlier (2025-12-31), 23 do. No other project changes. So about 2.5 projects a month got one in that time. **Why a reader sees it:** for 6 projects the permit file is the only source of the use-permit day, and both portals state none (長春764, 臨沂507, 大業314, 南港19-1, 大龍265, 木柵623). The dashboard reads 已完工 from that day, so with an old file such a project reads 施工中. **Measured with the files that data.taipei served on 2026-12-26** (the user's word; one request for each file, into a scratch folder; the live files are unchanged): the historic file is byte for byte the held one. The current file holds 220 permits and not 184, and ends on 2026-11-25. No held number is gone, and 36 are new (18 of October, 18 of November). 11 held permits have another text, and only the order of their parcels differs. The real rebuild on two copies, with no connection: with the held files both payloads are equal byte for byte, and with the new files **one project changes**: 玉泉40 gets 115使字第0206號 of 2026-11-12. Both portals state no use-permit day for it, so the dashboard shows 施工中 today and 已完工 with the new file. Of the 36 new permits 27 are 建字, and 2 of these lie on the land of a project. The second, 115使字第0213號, lies on the land of 大龍265, which keeps 115使字第0063號 because that one covers more of its parcels. So the priority is P3 and not P2: today it is one project. **Not measured:** how often the publisher changes the file, and what happens to the two files at the change of the year | the change is archived; a new gazette brings newer permits by itself; no held permit is lost; the ETL document rule is met | one gazette night (task 6.3), then the archive | **The change.** Each gazette night the cycle asks for the file of the current year, and for the one of the past years only when the pair would lose a permit without it. **Corrected against the proposal of 2026-12-26:** the renewal stands directly before the *rebuild* and not before the ingest. An ingest that refuses would leave new files beside an old payload, and the guard of the next productive sweep would refuse its night. A new pair must hold every held permit **and each of its filled fields**: when the publisher changes the form of the parcels, all numbers stay and 332 projects would lose their permit. No result stops a gazette; the record and the row on the status page name it. A damaged first download is not kept any more. **Proved offline on 2026-12-28 with the rule of 8m:** with the held files the rebuild gives the published payload byte for byte, so the merge needs no data step. The real command, fed with the files of 2026-12-26, says `renewed` with 36 new permits, and only `links.permit` of 玉泉40 changes. On the dashboard 350 finished projects become 351. No project page changes, because a page names a permit only beside a use-permit day of a portal; six projects have a permit and no such day today. A current file that starts again is refused, and the payload stays. **Repeated on 2026-12-30** on the payload of the gazette of 2026-12-23 (681 projects): the same results, again only 玉泉40. **The change of the year:** if the current file starts again with 2027 before the other one holds 2026, the first live nights say `refused`, and the permits of October to December 2026 do not arrive. **Renewed by hand on 2026-12-31** on the user's word, in the sitting of 8q, 8r and 8u: 36 new permits, the newest of 2026-11-25, and only 玉泉40 changed (`115使字第0206號`). The permits of December 2026 come with the next files |
| **Building licence numbers** (step 8v) — the graph names a case and a row of the gazette below 建照核發日期, and not the licence | implemented | 2026-12-31 | Part I, "Step 8v"; O-D23. **On `main` since 2026-12-31** (`building-licence-numbers`, `4ef439a`; 4,368 passed of 4,371 alone). On the payload of `276bbf5` 545 of 681 projects get `links.licences`: all 537 with 建照核發日期, and 8 more. 337 numbers come through the use permit and 232 through the parcels. No date of a portal takes part. Without the files the published payload comes out byte for byte | the change is archived; the ETL document rule is met | the first gazette night with the step `renew_licences`; the archive of 8n | observe that night: the word in the record and the row on the status page. The step has 600 s at most and never stops the cycle: 2.6 MB in a normal night, and 91 MB more on each gazette night from New Year until the past-years file holds 2026. Step 8w removes these 91 MB and the 68 MB of the use permits. The page shows the numbers in part 2 of step 29 |
| **Large files of past years** (step 8w) — from New Year until the files hold 2026, each gazette night loads 68 MB of use permits and 91 MB of building licences again | implemented | 2026-12-31 | measured on 2026-12-31 with four requests: data.taipei gives no date of change and no digest, and ignores the request for a part. It gives the length, and a file name that says the years (`90年至114年`). All four lengths are the ones of the held files | the repair is on `main`, and a gazette night after New Year loads no unchanged file of past years | the first gazette night of 2027 | on `main` since 2026-12-31 (`past-years-file-unchanged`, `72ecea8`; 4,834 passed, 1 skipped, 2 xfailed of 4,837 on the joined tree `ae93d25`). One request; the body is not read when the length and the last year in the name are the ones of the held file, and every doubt loads as before. Observe that night: `refused`, the cause names the unchanged file, and the step is short (task 4.2). Then the archive, after 8n and 8v |
| **A stable key for the correction ledger** (step 8s) — the spec says "land core and approval date", and `default_key()` uses the whole text of the 地號 cell | implemented | 2026-12-30 | Part I, "Step 8s". On `main` since 2026-12-30. When the city prints the cell in another way, a line finds no row, and the ingest still ends with 0 (萬隆519 with 萬隆623, gazette of 2026-12-09). In nine payloads the cell text of 17 approvals changed, and the land core of none. Proved on copies: all 15 lines match by the new key, and the nightly ingest gives the same bytes | an OpenSpec change is archived, and the first new gazette after the merge applies every line in force | the first new gazette | read `data/ledger_outcome.json` after that ingest, then the archive on the user's word. 8q and 8r went to `main` before it (2026-12-31, the user's word): on a copy, an ingest with the key and without them gave the published projects again, so a change has one cause only. The table for the old lines is decided (user, 2026-12-30) |
| **Data of a rejected case stays** (step 8y) — the ownership check takes a rejected case from the case list and leaves its figures, its status and sometimes its dates | in change | 2026-12-31 | Part II, "Step 8y". Six of 681 caches, confirmed by a second session. Wrong on the pages: 大安557 (stage, start, figures), 龍泉169 (stage, dashboard only), 犁和89 (figures) | no project of the payload holds data of a case that it rejected, a test proves it for the next rejection, and the three projects show their own values | the first nights of `urtpe-refresh` and the first gazette with the code | code `2b9de4f` (full suite 4,935 of 4,938), data `af8aefb`, both on the user's word of that evening. Exactly the six projects differ, as rehearsed; `post_ingest_check.py --check-only` is good and names no value of a foreign case. Way back: `data/.link_cache_backup_20261231_213848_foreigncases`, then `git revert af8aefb`. Next: a rehearsal of the archive |
| **Use permits through the building licence** (step 8z) — the parcel match misses a permit that names the licence of the project | in change | 2027-01-01 | Part I, "Step 8z". The small version: a unit without a permit takes the one permit that names its licence; on `main` and public: 17 units gained a number, 16 of them on the day of the city. Part 2 (`several-use-permits`) is on `main` and public since 2027-01-01: each permit shows, and a unit with a building without one is not 已完工. The dates of each building on the graph are a change of their own, not opened | each project shows the use permits of its own licences, and a test holds the rule | the archive of the two changes | the archives of `permit-files-renewed`, `building-licence-numbers` and `licence-numbers-in-the-graph` |
| **O25** (step 35) — one stage for each unit, for both pages | in change | 2027-01-01 | Part III, O25; O-D28. The graph and the dashboard differ for ten projects, the dashboard does not read 8 building licences of 2026, and two units count as 已完工 while an area is a building site. In five projects 開工日期 stands before 建照核發日期: three mix two areas, two are the city's own dates | both pages show the same stage for each project, and a test compares them | 8y, on `main`; step 40 first (the unit dates) | a plan with the list of the projects whose stage changes |
| **O26** (step 36) — the dashboard says what its figures count | proposed | 2026-12-31 | Part III, O26; O-D27, O-D29 to O-D32. 32 of the 48 projects on the list 停滯 are building sites | each decided text and figure is on the page | 35; the user's word to open the change | a plan; it also names which of the findings 7 and 9 to 15 it takes |
| **O27** (step 37) — the full spectrum and the ranking of the 實施者 | proposed | 2026-12-31 | Part III, O27; O-D33, O-D34. 681 核定單元, 473 審議中單元 and 606 已結案未核定單元 | the dashboard shows the three groups and the ranking, and its parts add up | 8y, 35, 36; the user's word to open the change | a plan with a picture of the page |
| **A known unit stays together by its UID** (step 8t) — an ingest can split a unit that the identity ledger knows | implemented | 2026-12-31 | Part I, "Step 8t", with the measurements and the six answers. 1 split by an ingest in the 21 groupings since 2026-10-05: 萬隆519 / 萬隆623, 2026-12-16 to 2026-12-27; 8s removed its known cause | part 1: the status page names a split unit after an ingest. Part 2: a change of its own, when a second case appears | part 2: a second case (the user, 2026-12-31) | part 1 is archived as `2027-01-01-split-unit-on-the-status-page` (1 requirement added in `cycle-status-page`), on the user's word of 2027-01-01: the status page showed its line for 681 projects and no split unit. Look at part 2 again when part 1 names a split although every `confirm_merge` line was applied, or when `data/ledger_outcome.json` names a lost `confirm_merge` line |
| **A gazette and a good run of the applications lane in one night** — task 5.7 of `applications-publication` | waits for an event | 2026-12-30 | on 2026-12-30 the cycle ingested a gazette at 00:33, and the lane refused the pages of 03:00, because one row had the case number `517-1` (step 30). So the page went on with the applications of the day before | one night has both, and both files are published | the next gazette, after step 30 | read `runs.jsonl` and `check_deploy.py` after that night |

### Closed items

Short form. `…` means that the full evidence is in `optimization-closed.md`.

| Item | State | Since | Evidence |
|---|---|---|---|
| **O15** (step 25; change `joined-application-notice`) — join the applications of a unit that declare another parcel count, each with a notice | archived | 2027-01-01 | `2027-01-01-joined-application-notice` … |
| **O10, the pending chain** (step 19b) — from the rows of the district pages to the pending units | archived | 2027-01-01 | `2027-01-01-pending-count-chain` … |
| **A released lock can stay** — `SingleWriterLock.release()` ignores an error of the deletion, and Windows refuses to delete a file that a reader has open | closed | 2026-12-30 | fixed in `urtpe/lock.py`, four tests in `tests/test_lock.py` … |
| **O24** (step 34) — a review of the policy dashboard | closed | 2026-12-31 | 15 findings; the user answered all questions, and the work is 8y, 35, 36 and 37 … |
| **O20** (step 30) — the reader of the 12 district pages sets a row with a wrong case number aside and uses the rest | archived | 2026-12-30 | `2026-12-30-wrong-case-number-row` … |
| **Parcels joined with 及** (step 8q) — `_parse_land` drops the last two parcels of a cell that joins them with 及 | archived | 2026-12-31 | `2026-12-31-parcels-joined-with-ji` … |
| **Two more faults of the parcel reader** (step 8r) — a number printed twice or without a separator, and an unusual closing phrase that takes the last parcel | archived | 2026-12-31 | `2026-12-31-parcel-cell-print-faults` … |
| **Section names in the permit files** (step 8u) — the reader compares the section text letter by letter | archived | 2026-12-31 | `2026-12-31-permit-section-names` … |
| **O18** (step 28) — the UID of each project in the daily file and on the page | archived | 2026-12-31 | `2026-12-31-project-uid-on-the-page` … |
| **Unreadable ledger line** (step 8h) — a line of the correction ledger that could not be read was skipped without a word; change `stop-on-unreadable-ledger-line` | archived | 2026-12-30 | `2026-12-30-stop-on-unreadable-ledger-line` … |
| **`AGENTS.md`, the size of the identity ledger** — it says 23 entries, and the live file holds 1,368 since 2026-12-27 | closed | 2026-12-30 | `7709cf1`, on `main` with step 25 … |
| **Schedule of the jobs** (U-D13) — change `weekly-sweep-paged-status` | archived | 2026-12-30 | `2026-12-30-weekly-sweep-paged-status` … |
| **U13**, **A13** (step 8a) — a job that finds the lock held loses its turn; change `sweep-waits-for-its-turn` | archived | 2026-12-30 | `2026-12-30-sweep-waits-for-its-turn` … |
| **New applications in a project with no case under review** (step 5m) — the daily refresh does not see them | archived | 2026-12-30 | `2026-12-30-find-new-cases` … |
| **U15**, **A18** (step 8f) — a failed 168 poll stops the whole cycle; change `poll-168-not-fatal` | archived | 2026-12-30 | `2026-12-30-poll-168-not-fatal` … |
| **U14**, **A14** (step 8b) — no record says when a project was last asked, and a held permit is never read again; change `last-asked-record` | archived | 2026-12-30 | `2026-12-30-last-asked-record` … |
| **O10** (step 19, the page) — the count chain from the PDF to the viewer; change `gazette-count-chain` | archived | 2026-12-30 | `2026-12-30-gazette-count-chain` … |
| **Unmatched ledger entries on the status page** — change `unmatched-ledger-warning` | archived | 2026-12-30 | `2026-12-30-unmatched-ledger-warning` … |
| **O11 part 1** (step 20) — the original value of each patched field | archived | 2026-12-30 | `2026-12-30-patched-value-sidecar` … |
| **O8** (step 16) — applications in the existing viewer; change `applications-in-the-viewer` | archived | 2026-12-30 | `2026-12-30-applications-in-the-viewer` … |
| **O9 part 2** (step 14b) — publication of the applications, in two ways; change `applications-publication` | archived | 2026-12-30 | `2026-12-30-applications-publication` … |
| **Old figures after a rebuild** (step 8o) — a rebuild kept the figures of an approval that the payload held | archived | 2026-12-28 | `2026-12-28-rebuild-renews-cached-values` … |
| **Every former name** (step 8p) — the alias table gave one former name for each project | archived | 2026-12-28 | `2026-12-28-every-former-name` … |
| **The permit of 福和165** (step 8m) — its page shows the use permit of the neighbour 福和10-1 | archived | 2026-12-28 | `2026-12-28-permit-of-another-project` … |
| **UIDs of the approved projects** — a draft by the existing rule | closed | 2026-12-27 | the user appended the two files of `docs/inspections/identity-draft-2026-12-27/` on 2026-12-27 at 22:25, signe … |
| **Ledger entry 3** — the merge of 萬隆519地號等56筆 with 萬隆623 did not apply any more | closed | 2026-12-27 | `4030016`, `c15fab5` … |
| **A20** (step 8l) — the gazette poll had no retry, and one failed request ended the cycle of that day | archived | 2026-12-26 | `2026-12-26-gazette-poll-retry` … |
| **福和10-1** (step 24) — four of its cases waited for a person in the pending lane: `09908111`, `09908113`, `10212171`, `10212172` | archived | 2026-12-26 | `2026-12-26-pending-reads-own-parcels` … |
| **Key of an application** (step 23) — O14: `case_id` with the 行政區 in place of `case_id` with the case name | archived | 2026-12-26 | `2026-12-26-application-key` … |
| **Split units** (step 8j) — the card of a unit with two or three areas takes the statistics of one area | archived | 2026-12-25 | `2026-12-25-split-unit-figures` … |
| **Dashboard dates** (step 8k) — the dashboard does not read 開工 and 使照 dates that the viewer shows | archived | 2026-12-25 | `2026-12-25-split-unit-figures` … |
| **Finished cases** (step 8i) — a case that the city calls 已完工 or 完成成果備查 reads 施工中, or has no status | archived | 2026-12-25 | `2026-12-25-finished-case-status` … |
| **M6 fix 2** (step 7h) — the rules also know the **first** parcel of the unit's earlier approvals | archived | 2026-12-25 | `2026-12-25-former-approval-parcels` … |
| **`09608220`** — the stale claim that the case is foreign | closed | 2026-12-25 | `a7fa683` … |
| **文林176** (step 7g) — the project held two cases of another place: `11106281` and `11501007` are 振興段四小段176 | archived | 2026-12-25 | `2026-12-25-guard-compares-section` … |
| **S3 offer pool** — the offer step gave a rejected case to folders that are no payload project | archived | 2026-12-25 | `2026-12-25-offer-pool-payload-only` … |
| **F2 tier 2** — the live pinned-list test (`inspection-batchF.md`, F2 and D7) | closed | 2026-12-25 | the user's word of 2026-12-25: … |
| **Register checker** — `scripts/check_board.py --check` | closed | 2026-12-25 | `69b3eb5` … |
| **A1**, **A2** | closed | 2026-11-22 | `efc5c32` on `origin/main`; `tests/test_refresh_awaiting_lock.py` |
| **A3** | closed | 2026-11-22 | `28e146a` on `origin/main`; `tests/test_poll_adapter.py` |
| **A8** | closed | 2026-11-22 | `2e37855` on `origin/main`; `tests/test_sweep_lock.py` |
| **A4** | archived | 2026-11-25 | `2026-11-25-a4-pdf-cycle-coordinator` … |
| **A5** | archived | 2026-12-13 | `2026-12-13-a5-cycle-emission-publication` … |
| **A9** | archived | 2026-11-29 | `2026-11-29-a9-sweep-payload-publication` … |
| **A10** | archived | 2026-11-30 | `2026-11-30-a10-cycle-status-sweep-record` (`d3b1f2d`); task 5.3 observed 2026-11-30 |
| **A11** | archived | 2026-12-13 | `2026-12-13-a11-live-payload-validation` … |
| **A12** — the cycle status page shows the age of the link caches | archived | 2026-12-13 | `2026-12-13-a12-cache-age-on-status-page` … |
| **`scripts/run_sweep_until.py`** — it set two names that nothing read | closed | 2026-12-24 | it passes its time as `--deadline` since `sweep-waits-for-its-turn` (`test_the_launcher_passes_its_stop_time_t … |
| **A21** (step 8x) — `docs/etl_process.html` agrees with the code again | closed | 2026-12-31 | the merge of `etl-process-page-review` (`032e254`) … |
| **A17** (step 8e) — `docs/etl_process.html` describes every job that runs today | closed | 2026-12-24 | `c0e2779` … |
| **D11** | archived | 2026-11-24 | decided 2026-11-15 (Decisions table); `2026-11-24-d11-search-guard-count-rule` (`12f622c`) |
| **N1**, **N2** | archived | 2026-11-29 | `2026-11-29-twur-sweep-coverage` … |
| **Step 5e** — date order of merged cases: an older case replaced a newer date on the project card | archived | 2026-12-23 | `2026-12-23-keep-latest-case-date` … |
| **U1**, **U3**, **U4**, **U6** | closed | 2026-11-25 | fixed by A1 to A4 (A4 names U1, U3, U4 and U6) |
| **U2** | closed | 2026-12-25 | fix only: … |
| **U5** | closed | 2026-12-13 | fixed by A5 |
| **U9** | closed | 2026-11-22 | fixed by A8 |
| **U10** | closed | 2026-11-29 | fixed by A9 |
| **U11** | closed | 2026-11-30 | fixed by A10 |
| **U12** | closed | 2026-12-13 | fixed by A11 |
| **U-D1–U-D5**, **O-D1–O-D7** | decided | 2026-11-22 | Decisions table (ratified) |
| **U-D6** | decided | 2026-11-22 | Decisions table |
| **U-D7**, **U-D8** | decided | 2026-11-23 | Decisions table |
| **U-D10**, **U-D11**, **U-D12** | decided | 2026-11-29 | Decisions table |
| **O-D8** | decided | 2026-12-24 | Decisions table |
| **U-D13** | decided | 2026-12-24 | Decisions table |
| **N-D1**, **N-D2** | decided | 2026-11-26 | Decisions table |
| **M1–M4** | closed | 2026-11-15 | Part II |
| **M5–M9** | closed | 2026-11-30 | Part II; M9 is corrected by M10 (2026-12-13) |
| **M10** | closed | 2026-12-13 | Part II |
| **M11** | closed | 2026-12-16 | Part II; corrects M9's reading of `10211142` |
| **Three cases that the first-parcel search missed** — `09503209` and `11301131` (懷生16), `09210152` (萬隆463) | closed | 2026-12-23 | `9500507`, `d173129` … |
| **N3** — a shared city case id as identity evidence | closed | 2026-12-23 | not built: N-D3, the user's word of 2026-12-23. It would fix only the three rows that N4 can settle. |
| **`refresh-searches-every-parcel`** (step 5f) — the daily refresh and first discovery ask the city for the first parcel of a unit only, so they miss a case that is listed under another parcel | archived | 2026-12-23 | `2026-12-23-refresh-searches-every-parcel` … |
| **Tests that use the live network** (step 5g) — `AGENTS.md` calls the suite fully offline | closed | 2026-12-23 | `d3fc6d1` … |
| **Nameless orphan cases** (step 5h) — four orphan records have no name, so the viewer draws no node | archived | 2026-12-23 | `2026-12-23-name-nameless-orphans` … |
| **F8-C** (step 5j) — remove a cross-listed case from the wrong holder | archived | 2026-12-23 | `2026-12-23-remove-foreign-cases` … |
| **An application under review replaces the approved figures on the rewards card** (step 5k) | archived | 2026-12-23 | `2026-12-23-approved-case-supplies-card` … |
| **M6 fix 1** (step 5l) — add the 原 parcels of the anchor 案名 to `own_parcels` | archived | 2026-12-23 | `2026-12-23-former-parcels-are-own` … |
| **S5** — does the orphan name branch adopt the gate rule? | archived | 2026-12-23 | `2026-12-23-orphan-branch-gate-rule` … |
| **S3** — does the offer step adopt the gate rule? | closed | 2026-12-23 | `71a4bdf` … |
| **N4** — overrides for the hand-checked links | closed | 2026-12-23 | `fb4e201` … |
| **N5** — re-measure after each step | closed | 2026-12-23 | second run after N4 (`scripts/temp_unjoined_projects.py`, output outside the repository): … |
| **Part labels and second land cores in a case name** (step 7f) — `(成功段區域住宅棟)`, `(甲區段)(A1基地)` | archived | 2026-12-23 | `2026-12-23-match-part-labelled-cases` … |
| **Callout boxes of later records** — a changed value showed no box | closed | 2026-12-23 | `5edd613`, `59b9087` … |
| **Permit decisions with no city evidence** (step 5p) — six projects that the local data could not confirm | archived | 2026-12-23 | `2026-12-23-permit-full-parcel-numbers` … |
| **Permits later than both portals** (step 5o) — a use permit of another day moved the completion date | archived | 2026-12-23 | `2026-12-23-completion-date-both-portals` … |
| **Permits older than the approval** (step 5n) — a 使用執照 of an earlier building was shown as the project's own | archived | 2026-12-23 | `2026-12-23-permit-after-approval` … |
| **Units with parcels in two sections** (step 5i) — a 地號 cell with land in two sections | archived | 2026-12-23 | `2026-12-23-parcels-of-own-section` … |
| **O10 step 3** (step 19, the fix) — the gap note of `docs/release-diff.html` | archived | 2026-12-23 | `2026-12-23-gap-note-one-key` … |
| **O1** (step 9) — identity ledger and `project_uid` | archived | 2026-12-23 | `2026-12-23-identity-ledger` … |
| **O2** (step 10) — keep `case_id` per application; flag the four conflicts | archived | 2026-12-23 | `2026-12-23-application-identity` … |
| **O3** (step 11) — keep meeting-label rows out of project counts | archived | 2026-12-23 | `2026-12-23-meeting-label-rows` … |
| **O5** (step 12) — match an application to a unit | archived | 2026-12-24 | `2026-12-24-application-to-unit` … |
| **O6** (step 13) — separate pending dataset | archived | 2026-12-24 | `2026-12-24-pending-dataset` … |
| **O7** (step 15) — prove on the nine matched units | archived | 2026-12-24 | `2026-12-24-draft-named-units` … |
| **O9 part 1** (step 14) — a daily local run of the pending lane | archived | 2026-12-25 | `2026-12-25-pending-daily-run` … |
| **A15** (step 8c) — one full city refresh by hand | closed | 2026-12-25 | `bb1a789` … |
| **O4** (step 17) — the shared parts of the viewer | closed | 2026-12-25 | `ee13529` … |
| **Version of the viewer scripts** — `?v=` in `viewer/index.html` does not follow the script | closed | 2026-12-25 | `ee13529` … |
| **O12** (step 21) — the change boxes of the history graph; change `connect-change-boxes` | archived | 2026-12-25 | `2026-12-25-connect-change-boxes` … |
| **U-D9**, **U-D14** — is the whole corpus refreshed on a schedule, and in which rhythm? | decided | 2026-12-25 | the user's word of 2026-12-25; … |
| **N-D3**, **N-D4** | decided | 2026-12-23 | Decisions table; "N5 first measurement" |
| **A 地號 cell completed from another gazette** — is it the fourth source of the sidecar? | closed | 2026-12-24 | `8a547f9` … |

---

## Decisions to make

Open questions only. The decided ones are in `optimization-decisions.md`. Nothing is committed, pushed or published without a separate word of the user (U-D2 = A).

| # | Question | Recommendation | Status |
|---|---|---|---|
| — | No question is open on 2026-12-29 | | |

---

## Part II — Gen-1 membership

Moved on 2026-12-29 to `optimization-part2.md` (M1–M12, D11).

## Part IV — Gen-1 national-portal coverage

Moved on 2026-12-29 to `optimization-part4.md` (N1–N5, N-D1–N-D4).
