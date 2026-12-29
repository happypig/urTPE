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
| III | Gen-2 viewer: one `project_uid` for applications and approvals; the appendix, the corrections and the provenance | O1–O19, O-D1–O-D19 | **P3** | `optimization-part3.md` |
| IV | Gen-1 national-portal coverage: construction-stage projects with no twur view id | N1–N5, N-D1–N-D4 | **P2** | `optimization-part4.md` |
| — | the decided questions (the "Decisions table") | U-D, O-D, N-D, D11, S3/S5, F8-C | — | `optimization-decisions.md` |
| — | the full evidence of the closed rows | — | — | `optimization-closed.md` |
| — | dated history: the notes of the header, "Open after 2026-11-30", the reasons 1 to 10 and 13 to 15, the long register texts of open rows | — | — | `optimization-history.md` |

**State of the data.** The payload holds the gazette of 2026-12-17: 680 projects and 1,457 records (`71ffe34`, 2026-12-28).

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

### Open steps, in the order of execution

| Step | Part | Item | Priority | Form | Depends on | State |
|---:|---|---|---|---|---|---|
| 5m | I | **New applications** — a project with no case under review is searched too | **P2** | OpenSpec change `find-new-cases` | — | implemented (proved by the run by hand of 2026-12-27; the user's word of 2026-12-29: archive it after a good sweep of 2026-12-30) |
| 8a | I | **A13** — a scheduled job waits for a held lock and keeps its turn; honest sweep warning; limit by duration | **P1** | OpenSpec change `sweep-waits-for-its-turn` | U-D13 (decided) | implemented (code and Windows task; the first weekly run, 2026-12-30 03:30, must be observed) |
| 8f | I | **A18** — a failed 168 poll is recorded and does not stop the cycle | **P1** | OpenSpec change `poll-168-not-fatal` | — | implemented (observed since 2026-12-26; the user's word of 2026-12-29: archive it after a good sweep of 2026-12-30) |
| 8b | I | **A14** — a record of when each project was last asked; the refresh reads a held permit again; the repair of `refresh_whole_corpus.py` | **P2** | OpenSpec change `last-asked-record` | 8a | implemented (proved by the run by hand of 2026-12-27; the user's word of 2026-12-29: archive it after a good sweep of 2026-12-30) |
| 8h | I | **Unreadable ledger line** — the ingest and the status page name a line of the correction ledger that cannot be read | **P2** | OpenSpec change `stop-on-unreadable-ledger-line` | — | implemented (the user's word of 2026-12-29: archive it after a good sweep of 2026-12-30) |
| 8n | I | **Old permit files** — the building-permit files of data.taipei never get newer, so a new use permit does not reach a project | **P3** | OpenSpec change (`official-link-discovery`, `pdf-cycle-coordinator`) | — | proposed |
| 8q | I | **Parcels joined with 及** — the reader drops the last two parcels of a 地號 cell that ends in `546 及 546-1` | **P2** | OpenSpec change, then an ingest | — | proposed |
| 8 | I | **A6** — the nightly city refresh, each project at least once in 28 days | **P2** | OpenSpec change | A4, U-D4, U-D14 (decided), 8a, 8b, 8c, 8i, 8j, step 14 | in change `nightly-city-refresh` (the user's word of 2026-12-29: the code starts on a branch now; the merge waits for the sweep of 2026-12-30) |
| 8d | I | **A16** — the Wednesday sweep also reads linked national pages again | **P3** | OpenSpec change | 8a, 8b, 8 | proposed |
| 8g | I | **A19** — the daily 168 poll ends; its readers use the district pages | **P3** | OpenSpec change | 8f, 8b, and four weeks of good runs of step 14 (O-D6) | proposed |
| 16 | III | **O8** — applications in the existing viewer: list, filters, graph and detail | **P3** | OpenSpec change `applications-in-the-viewer` | 17, O6, O7, step 14 | implemented (public since 2026-12-27; the user's word of 2026-12-29: archive it after a good sweep of 2026-12-30) |
| 14b | III | **O9 part 2** — publication of the applications, in two ways | **P3** | OpenSpec change `applications-publication` | 16, 23, step 14, A5, 8b, O-D8, O-D10 | in change (parts A, B1 and B2 are on `main`; part C does not come, O-D17; one gazette night must be observed) |
| 25 | III | **O15** — join the applications of a unit that declare another parcel count, each with a notice | **P3** | OpenSpec change (the notice), then data entry | 14b (parts A and B are on `main`), O-D1, O-D16 | decided (the user's word to start: 2026-12-29) |
| 29 | III | **O19** — one graph, one list and one detail for the three kinds of rows; with an approval, the detail shows only a newer open application | **P3** | OpenSpec change | 25 (both change `viewer/`); its archive after the one of step 16 | decided (the rule: O-D18; design and mock first, code after step 25) |
| 27 | III | **O17** — the list of links names the source of its status (審議平台) | **P3** | in the change of step 29 | 16 (on `main`), 29 | proposed |
| 28 | III | **O18** — the UID of each project in the daily file and on the page | **P3** | OpenSpec change | O1, 14b (part B is on `main`); after 25, because both change the published record | proposed |
| 26 | III | **O16** — the status of the 審議平台 for the open cases of approved projects is read each week | **P2** | OpenSpec change | the archive of 14b; O-D19 (decided) | decided (way A, the daily lane alone; the change opens after the archive of 14b) |
| 22 | III | **O13** — a UID for each of the 472 units under review | **P3** | OpenSpec change (the draft tool), then data entry | 14b, 25 (the same part of `identity.State`), O-D1, O-D11 | decided (the user's word to open the change is due; append nothing before its code) |
| 19 (page) | III | **O10** — the count chain: release-diff count to Viewer count | **P3** | OpenSpec change (a section of `docs/release-diff.html`) | — | implemented (the published report is observed; the user's word of 2026-12-29: archive it after a good sweep of 2026-12-30) |
| 19b | III | **O10, the pending chain** — from the rows of the district pages to the pending units | **P3** | OpenSpec change | 14b | proposed |
| 20 | III | **O11 part 1** — a sidecar with the original value of each patched field | **P3** | OpenSpec change `patched-value-sidecar` | O1, O-D7 | implemented (proved by the run by hand of 2026-12-27; the user's word of 2026-12-29: archive it after a good sweep of 2026-12-30) |
| 20b | III | **O11 part 2** — marks on patched values, original value on hover | **P3** | OpenSpec change (publication of the sidecar), then UI | step 20, O6, O8 | proposed |
| 18 | I | **A7** — optional read-only diagnostic agent | **P3** | OpenSpec change | A4–A6, U-D5 | parked (U-D5: only after logs prove a need) |

Step 18 is last because it is parked, not because of its number.
Step 25 stands after 14b since 2026-12-29: the daily file of 14b shows the joins, so the notice must be in that file before the first entry is in the ledger. It does not wait for 22.
Steps 29, 27, 28 and 26 stand after it since the same day (reason 16).

**What the run by hand of 2026-12-27 proved.** The ledger session ran each step of a gazette night after the two polls, with the code of `main`, on the gazette of 2026-12-17: ingest (1 minute), refresh (102 projects, 178 permits read again, the
168 list asked once, 4 minutes), search for new cases (680 projects, 0 failed requests, 19 minutes), rebuild, check (6 minutes), suite, and both publications (`4030016`, `ff8077c`). So it is the proof that 5m, 8b, 8h, 19, 20 and the ledger outcome waited for.
**It did not prove** that the scheduled cycle starts and orders these steps by itself; only tests prove that. The next gazette shows it, with or without an archive, because the code is live. *Tried on a copy on 2026-12-29:* the archives of these changes give the same
specs before and after the two changes of the sweep, so only 8a and the schedule wait for the sweep.

**Open items with no step.** The register also holds the 25 projects without a twur link, the old no-match ledger entries, the guard mitigation, the failed rebuild of 2026-12-23, the sentence in
`AGENTS.md` about the identity ledger, and the 73 applications that the UID draft left for a person. No step waits for one of them.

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
| 23 | III | **O14** — the key of an application: case number and 行政區 | **P3** | OpenSpec change `application-key` | — | **done**: archived 2026-12-26 |
| 24 | III | **福和10-1** — the pending lane and the identity draft read the same parcel list as the other rules | **P3** | OpenSpec change `pending-reads-own-parcels` | 7h | **done**: archived 2026-12-26 |
| 8l | I | **A20** — the gazette poll asks again before it fails, and the record names the tries | **P2** | OpenSpec change `gazette-poll-retry` | — | **done**: archived 2026-12-26 |
| 8m | I | **The permit of 福和165** — its page shows the use permit of the neighbour 福和10-1 | **P3** | The change `permit-of-another-project` with rule D, and a rebuild | — | **done**: archived 2026-12-28 |
| 8o | I | **Old figures after a rebuild** — a rebuild kept the figures of an approval that the payload held, also when the cache had newer ones | **P1** | OpenSpec change `rebuild-renews-cached-values` | — (step 8 needs it) | **done**: archived 2026-12-28 |
| 8p | I | **Every former name** — the alias table gave one former name for each project, and 萬隆623 has two | **P3** | OpenSpec change `every-former-name` | — | **done**: archived 2026-12-28 |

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
   the archive of 14b ─► 26 weekly question ◄─ O-D19
   ```

   - **One after the other on `main`:** 25, 28 and 26 all change `urtpe/application_records.py`, and 25, 28 and 29 all change files of `viewer/`. The design of 29 and 28 can go on beside 25; each takes `main` before its merge.
   - **29 must not hide the notice of 25:** none of the 60 cases is open. So 29 keeps them in the graph and in the table (O-D18).
   - **26 last:** it changes a requirement that stands only in the open change of 14b.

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
| **Unmatched ledger entries on the status page** — change `unmatched-ledger-warning` | implemented | 2026-12-24 | the user's word of 2026-12-24. Each PDF ingest writes `data/ledger_outcome.json` (git-ignored), and the page names each entry that was not applied. Tried in a scratch tree; the payload stays the same. `tests/test_unmatched_ledger_warning.py`. Full text: history | the change is archived | the sweep of 2026-12-30 (the user's word for the archive: 2026-12-29) | archive it. `data/ledger_outcome.json` is live since 2026-12-27: 14 applied, 1 superseded, 0 unmatched, with the `generated_at` of the payload |
| **Unreadable ledger line** (step 8h) — a line of the correction ledger that could not be read was skipped without a word; change `stop-on-unreadable-ledger-line` | implemented | 2026-12-25 | the user's word of 2026-12-25: stop, and do not go on with a warning. The ingest ends with exit 8 before it reads the PDF, and the status page names the line. `tests/test_unreadable_ledger_line.py`. *2026-12-27: the second ingest of the 2026-12-17 gazette, by hand, read all 15 lines and ended with 0.* Full text: history | the change is archived | the sweep of 2026-12-30 | the user's word of 2026-12-29: the session of O11 archives it after that sweep, with the ingest by hand of 2026-12-27 as the proof |
| **One payload rebuild ended with exit 1 on 2026-12-23** — its error text is lost | proposed | 2026-12-25 | the user's word of 2026-12-25. Searched that day and not found: `cycle_log.jsonl` (its run of 2026-12-23 04:25 finished), `sweep_runs.jsonl` (no rebuild that night) and the documents of this repository. So the command, the hour and the cause are not known | it occurs again and its cause is known, or the user closes the row | an event | watch only. When a rebuild fails, keep its whole output before the next try |
| **U13**, **A13** (step 8a) — a job that finds the lock held loses its turn; change `sweep-waits-for-its-turn` | implemented | 2026-12-24 | the code and the tests of the change (`tests/test_lock_turn.py`, `tests/test_cache_tool_locks.py`, `tests/test_sweep_turn_acceptance.py`); no scheduled run has lost its turn yet (0 `lock_held` in 33 sweep records, and no record changed its style). The Windows task has the new arguments and a limit of 4 hours since 2026-12-24, on the user's word | A13's OpenSpec change is archived; the ETL document rule is met | the first weekly run with the new arguments (2026-12-30 03:30); its archive waits for `weekly-sweep-paged-status` | read the record of that run (`waited_s`, `stop_at`, `errors`). When it is good: archive it (the user's word of 2026-12-29), the schedule first |
| **U14**, **A14** (step 8b) — no record says when a project was last asked, and a held permit is never read again; change `last-asked-record` | implemented | 2026-12-24 | the code and the tests of the change (`tests/test_last_answered.py`, `tests/test_permit_reread.py`, `tests/test_refresh_whole_corpus_pass.py`). The cycle reaches 51 of the 334 cases under construction with no 使照; 8c and 8 reach the others. Full text: history | A14's OpenSpec change is archived; the ETL document rule is met | the sweep of 2026-12-30 (the user's word for the archive: 2026-12-29) | archive it. The run by hand of 2026-12-27 refreshed 102 projects: 178 permits read again, 0 failed, the 168 list asked once, 4 minutes, and each project has its `last_answered.json` |
| **U7**, **A6** (step 8) — an independent city-only cadence; change `nightly-city-refresh` | in change | 2026-12-25 | the user's word of 2026-12-25 (U-D14): proposal, design, specs and tasks, no code. Measured that day, offline: a rebuild on an unchanged cache gives the committed bytes; a refresh without a search for new cases is 8.1 requests for one project, so 29 projects are 233 requests and 5.3 minutes; the rule of the new publication mode accepts the full refresh of 8c and refuses six other cases, and the guard of the sweep stays as it is | A6's OpenSpec change is archived; the ETL document rule is met | for the merge: the sweep of 2026-12-30, and the user's word | tests and code on a branch since 2026-12-29 (the user's word; the session of 8f, which wrote the design). Task 0.2 of the change (a gazette night) does not hold the code any more; the run by hand of 2026-12-27 showed the steps. The task 0.6 measures again before the merge. The Windows task needs a word of its own |
| **A16** (step 8d) — linked national pages are read again | proposed | 2026-12-24 | U14: 614 pages compared between August and November 2026, none with new data; 1 of 30 in the sample of 2026-12-13; 16 of 656 in 8c (2026-12-25), and 14 of the 16 belong to the 65 projects that had changed at the city too. The newest approval date of the portal was one month old that day. Design D10 of `nightly-city-refresh` proposes 60 pages each Wednesday. The user decided on 2026-12-25 that this is a change of its own | A16's OpenSpec change is archived; the ETL document rule is met, and four weeks of it are reviewed | step 8 (its code: the job, the list `--asked` and the scope `page`) | after step 8 is observed: the user's word to open the change |
| **U15**, **A18** (step 8f) — a failed 168 poll stops the whole cycle; change `poll-168-not-fatal` | implemented | 2026-12-24 | the code and the tests of the change. **Observed:** the scheduled cycles of 2026-12-26 to 2026-12-29 reached both polls and ended with 0 (`cycle_log.jsonl`). No poll of the 168 list failed since, so the path of a failed one has its proof in the tests only. **Not closed by it:** a host that fails after the question before the ingest, and a list that hangs. Full text: history | A18's OpenSpec change is archived; the ETL document rule is met | the sweep of 2026-12-30 (the user's word for the archive: 2026-12-29) | archive it. Its proposal says that the order is free, and a trial on a copy agrees. This row said until 2026-12-29 that it waits for two other changes; that was wrong |
| **A19** (step 8g) — the daily 168 poll ends | proposed | 2026-12-24 | U15: 475 of the 476 cases of the list are on the 12 district pages, and the last one is a renumbered case that the payload holds | A19's OpenSpec change is archived; the ETL document rule is met | 8f, 8b, and four weeks of good runs of `urtpe-pending` (about 2027-01-22) | at the O-D6 review, compare the list and the pages again, then decide |
| **U8**, **A7** — an optional read-only diagnostic agent | parked | 2026-11-22 | U-D5 (ratified: only after logs prove a need) | A7's OpenSpec change is archived | logs that prove a triage need | none |
| **Schedule of the jobs** (U-D13) — change `weekly-sweep-paged-status` | implemented | 2026-12-24 | the user's word of 2026-12-24, from the logs of 33 sweeps and three gazette nights. Full text: history | the change is archived | the first weekly sweep (2026-12-30). The first night is observed: on 2026-12-25 the cycle ran at 00:30 and the pending lane at 03:00, and they did not meet | read the status page after it: the three jobs did not overlap, and the sweep asked the candidates again. When it is good: archive it (the user's word of 2026-12-29), the schedule first |
| **Interval of the pending lane** (O-D6) — is one run a day right? | waits for an event | 2026-12-24 | first evidence: no change between 07:33 and 11:47 on 2026-12-24; the 168 list changed in 7 of 28 good polls since 2026-11-23. The limit of 5 lost applications on one page rests on one comparison over 35 days | the interval is decided, and the limit is kept or changed | four weeks of scheduled runs of `urtpe-pending` | read `pending/runs.jsonl` and `pending/changes.jsonl`: days with a change, their size, and each refusal (task 6.2) |
| **O9 part 2** (step 14b) — publication of the applications, in two ways; change `applications-publication` | in change | 2026-12-25 | O-D10, O-D15. Parts A and B1 are on `main` since 2026-12-26 and part B2 since 2026-12-27; the Windows task has `--publish` since that day. **Both scheduled publications are good:** 2026-12-28 (`9a1be41`, 68 of 68 answers) and 2026-12-29 (`a82eba5`, 71 of 71). In each, 68 records of units got a new time, and no record of a project changed: the city's list is the same since 2026-12-24. **Part C does not come** (O-D17, 2026-12-29); nothing of it was built. The proofs and measurements: `optimization-history.md` | the change is archived; the ETL document rule is met | task 8.1 (part C out of the change); then the user's word: the archive now, or after one gazette night beside the lane (task 5.7) | the session of O8 does task 8.1. On 2026-12-29 at 03:00 the lane built the file from a new payload and published it. Not seen yet: a gazette and the lane in the same night |
| **Interval of the national sweep** (U-D13) — is one run a week right, and is Wednesday the right day? | waits for an event | 2026-12-24 | first evidence: 24 of the 33 runs from 2026-11-22 to 2026-12-24 had no candidate, and 25 projects had a new link in 4 runs (13, 10, 1, 1); 6 of the 8 upload times of the gazettes in the poll log are Tuesdays, 13:44 to 14:14 | the interval and the day are kept or changed | four weekly runs: 2026-12-30 to 2027-01-20 | read `data/.link_cache/sweep_runs.jsonl`: candidates, new links, duration and each `lock_held`; and the weekday of each `new_gazette` in `poll_log.jsonl` (task 4.2) |
| **O11 part 1** (step 20) — the original value of each patched field | implemented | 2026-12-24 | O-D7. `urtpe/patched_values.py`, `tests/test_patched_values.py`. Tried with two gazettes in a scratch tree: the payload stays the same, and each entry finds one node of it. Full text: history | the change is archived | the sweep of 2026-12-30 (the user's word for the archive: 2026-12-29) | archive it. `data/patched_values.json` is live since 2026-12-27: 19 of 19 entries fit the published payload, 13 from `auto_fixes` and 6 from the ledger |
| **O11 part 2** (step 20b) — marks and hover | proposed | 2026-12-24 | Part III, O11 | an OpenSpec change is archived | step 20, O6, O8 | the design is ready (session of O11, 2026-12-29): `viewer/patched_values.data.js`, written by the PDF ingest and committed with the payload. The user decides; code after step 29 |
| **O10** (step 19, the page) — the count chain from the PDF to the viewer; change `gazette-count-chain` | implemented | 2026-12-25 | a section of `docs/release-diff.html` for the gazette chain (PDF rows, recovered rows, payload). A chain that does not add up is not drawn, and the section gives the reason. `tests/test_count_chain.py`. Full text: history | the change is archived; the pending chain is step 19b | the sweep of 2026-12-30 (the user's word for the archive: 2026-12-29) | archive it. The served page holds the section since 2026-12-27, and its last line is 680 projects and 1,457 approvals, the counts of the payload |
| **O10, the pending chain** (step 19b) — from the rows of the district pages to the pending units | proposed | 2026-12-25 | the chain and its numbers stand in `docs/viewer/applications-page-design.md` ("The pending chain") and in Part III, O10. It was a part of row 19 until 2026-12-25 | the change is archived | steps 25, 28 and 29 (its code) | the design is ready (session of O11, 2026-12-29): a closed block on the viewer page, because the report changes only with a gazette. The user decides |
| **O8** (step 16) — applications in the existing viewer; change `applications-in-the-viewer` | implemented | 2026-12-25 | O-D9, O-D12 to O-D14; the design in `docs/viewer/applications-page-design.md`. `viewer/applications.js`, one gate, `tests/test_viewer_applications.py`. On `main` since 2026-12-25 (`ee13529`), and the public page shows the applications since 2026-12-27 (step 14b). Full text: history | the change is archived | the sweep of 2026-12-30 (the user's word for the archive: 2026-12-29) | archive it, before `applications-publication`. Its own condition is met: the public page shows the applications. The gazette night is a condition of 14b |
| **O13** (step 22) — a UID for each of the 472 units under review | decided | 2026-12-25 | O-D11; Part III, O13. The ledger format allows a UID for a unit that has applications only (checked in memory). 473 units since 2026-12-25: 振興段四小段176 is one of its own (step 7g). **Tried in memory on 2026-12-28: an entry alone makes the page worse.** The unit leaves the pending units, the page shows each of its applications as a row of its own, a later approval gets another uid, and no check reports it (Part III, O13) | an OpenSpec change is archived, and the user appended the entries | steps 14b and 25 | the user's word to open the change. **Append nothing before its code is on `main`** |
| **O15** (step 25) — join the applications of a unit that declare another parcel count, each with a notice | decided | 2026-12-29 | O-D16; Part III, O15, with the 60 cases by name. Rehearsed on a copy of the ledger with 38 of them: 38 go to the intended project, and no other application changes. **An entry alone gives no notice.** The live ledger is unchanged and no code is written | the change is archived, the user appended the entries, and the public page shows each joined case with its notice | the change on `main`; then the user's append | the user's word to start came on 2026-12-29. The change, and the parcel search for 21 of the 22 cases with the same applicant (169 read-only questions). **Append nothing before the notice is on `main`**, also not `docs/temp.join-38-draft-not-yet.jsonl` |
| **O19** (step 29) — the graph, the list and the detail follow one form for a project with approvals only, a project with other applications, and a unit without an approval | decided | 2026-12-29 | the user's word of 2026-12-29; Part III, O19. Measured that day: 278 projects, 402 projects and 1,079 units. The block of the newest open application shows in 101 projects; with the new rule in 98 | the change is archived, and the public page shows it | step 25 on `main` (its code) | design and mock (the session of O8), with step 27 in it; then the user's word to open the change |
| **O18** (step 28) — the UID of each project in the daily file and on the page | proposed | 2026-12-29 | Part III, O18. All 680 projects have a UID since 2026-12-27, and no published file holds one. Part C does not come, so the daily file carries it: 43,408 bytes for 680 projects, 0.04 s to make. Nothing is built | the change is archived, and the page shows the UID | step 25 on `main` (its code) | the draft of the change `project-uid-on-the-page` is ready outside the repository (session "UID in gen-2 viewer", 2026-12-29); the user's word to open it |
| **O17** (step 27) — the list of links (相關連結) shows a status without its source | proposed | 2026-12-29 | Part III, O17. The status there is the word of the 審議平台 at the last refresh, and the circle shows the word of the city's list. Example: `11112064` reads 自行撤回 in the list of links and 業已辦理公開展覽 on its circle | the change is archived | step 29 | in the change of step 29, because both change the detail |
| **O16** (step 26) — the status of the 審議平台 for the open cases of approved projects gets old | decided | 2026-12-29 | Part III, O16. The lane does not ask about a case that the link cache holds. 101 projects have such an open case, and their status was read on 2026-12-25 to 2026-12-27. 96 more cases make 82 questions a day in place of 68. **Step 8 covers a part of it:** each project at least once in 28 days, the changed ones first | the change is archived | the archive of 14b, whose requirement it changes | open the change after that archive: way A, the daily lane alone (O-D19) |
| **twur links** — 25 payload projects without a `twur` link | waits for an event | 2026-12-14 | `sweep_runs.jsonl`: on 2026-12-14 at 00:30 the sweep processed 24 of 25 candidates and linked 0 (1 skipped); the no-match ledger holds 24 entries probed that night | each project is linked, or a person records it as not on twur | the first weekly sweep, Wednesday 2026-12-30 at 03:30 (U-D13) | read `sweep_runs.jsonl` after that run; the list and the class of each are in `docs/portals/national_links_snapshot_2026-11-29.md` |
| **`AGENTS.md`, the size of the identity ledger** — it says 23 entries, and the live file holds 1,368 since 2026-12-27 | proposed | 2026-12-29 | asked by the ledger session on 2026-12-28; read again on 2026-12-29 (`AGENTS.md`, the entry of `urtpe/identity.py`) | the sentence is corrected on `main` | — | in a commit of its own on the branch of step 25 |
| **Applications that the UID draft of 2026-12-27 left for a person** — 73 | proposed | 2026-12-29 | `docs/inspections/identity-draft-2026-12-27/README.md`, "Left out". 65 stand in their project by the rule, without an entry; 8 show as 待人工確認. None is one of the 60 of step 25 (checked 2026-12-29) | each one has an entry, or the user says that it stays without one | — | the user decides if a session drafts them |
| **Old no-match ledger entries** | waits for an event | 2026-12-25 | 26 entries that no sweep asks again; they cost nothing and can stay. The cause and the 26th entry (松山民生段140-9): `optimization-history.md` | the cause is known, and the entries are cleared or explained | a 事業計畫 approval of 民生140-9 in a gazette (nothing watches for it) | no entry must go (the user, 2026-12-25). After such an approval, correct its class to `mixed/other` as the history describes |
| **Guard mitigation** — the explained-diff guard stays closed after a refusal | parked | 2026-11-29 | U12 (option A, accepted by the user) | the user decides with the evidence of a real refusal | a refusal that happens | reconsider with that evidence |
| **New applications in a project with no case under review** (step 5m) — the daily refresh does not see them | implemented | 2026-12-23 | `urtpe/new_cases.py`, one step of the cycle between the refresh and the rebuild. The first run by hand (2026-12-23) asked all 681 projects in 18 minutes and joined 13 cases; one of them (`11510012`) was wrong and is out again. 21 cases are on the review list. Full text: history | a new application of any payload project is seen within a stated time | the sweep of 2026-12-30 (the user's word for the archive: 2026-12-29) | archive it. The run by hand of 2026-12-27: 680 projects asked in 19 minutes, 0 failed requests, 0 joined, 21 to review. All steps of that night together stay below one hour of the two. A person decides on the cases of the review list (`cycle_status.html`) |
| **Old permit files** (step 8n) — the two files with the use permits of the building authority are of 2026-11-04, and no job replaces them | proposed | 2026-12-26 | **The cause:** `load_permit_index` (`urtpe/permit_sources.py`) downloads a file only when it is absent. Its docstring and the spec `official-link-discovery` say that SHA-256 decides, but no code compares a hash. Tried with a stubbed site: with a held file it asks nothing. A damaged answer is written and kept, and then each later run has no permit at all, with one `[WARN]` line, until a person deletes the file. **Measured offline on 2026-12-26** (payload of 2026-12-23; the measurement gives today's permit in 681 of 681 projects): the historic file (`0f3f9675`, 68 MB, 8,762 permits) ends on 2025-12-31, and the current file (`74a8b311`, 2 MB, 184 permits) holds 2026 only and ends on 2026-09-30. No permit is in both. 334 projects show a permit. **What the age costs:** with files that end three months earlier (2026-06-30), 7 projects lose their permit; nine months earlier (2025-12-31), 23 do. No other project changes. So about 2.5 projects a month got one in that time. **Why a reader sees it:** for 6 projects the permit file is the only source of the use-permit day, and both portals state none (長春764, 臨沂507, 大業314, 南港19-1, 大龍265, 木柵623). The dashboard reads 已完工 from that day, so with an old file such a project reads 施工中. **Measured with the files that data.taipei served on 2026-12-26** (the user's word; one request for each file, into a scratch folder; the live files are unchanged): the historic file is byte for byte the held one. The current file holds 220 permits and not 184, and ends on 2026-11-25. No held number is gone, and 36 are new (18 of October, 18 of November). 11 held permits have another text, and only the order of their parcels differs. The real rebuild on two copies, with no connection: with the held files both payloads are equal byte for byte, and with the new files **one project changes**: 玉泉40 gets 115使字第0206號 of 2026-11-12. Both portals state no use-permit day for it, so the dashboard shows 施工中 today and 已完工 with the new file. Of the 36 new permits 27 are 建字, and 2 of these lie on the land of a project. The second, 115使字第0213號, lies on the land of 大龍265, which keeps 115使字第0063號 because that one covers more of its parcels. So the priority is P3 and not P2: today it is one project. **Not measured:** how often the publisher changes the file, and what happens to the two files at the change of the year | the change is archived; a new gazette brings newer permits by itself; no held permit is lost; the ETL document rule is met | the user's word to open the change | **Proposal.** (1) The measurement is done. (2) One change: the cycle looks for newer files **only just before the ingest of a new gazette**. That rebuild is published in the same run and has no guard on single projects. A rebuild of the sweep, of step 8 or by hand only reads the held files. With a new file at another time the guard of the sweep refuses the night, and step 8 ends as `foreign_change`. (3) A new file is written beside the old one, and replaces it only when it can be read and when the two files together still hold every permit number that is held now. If not, the old files stay, and the status page says why. This rule is for the change of the year: if the current file starts again with 2027 before the historic one holds 2026, 23 projects would lose their permit. (4) A failed download never stops a gazette. (5) A new hash alone does not prove a new permit, because the publisher also changes the order of the parcels. The record names the new permit numbers. Not proposed: a fixed age limit, because each rebuild could then change the payload. Step 8m reads the same files: if 8n is live first, measure 8m with the new ones |
| **Parcels joined with 及** (step 8q) — `_parse_land` drops the last two parcels of a cell that joins them with 及 | proposed | 2026-12-29 | `_parse_land` (`urtpe/cleanse.py`) reads `516、543、546 及 546-1地號等4筆` as 516 and 543. Measured offline on 2026-12-29: 84 of 1,457 approvals in 34 projects; 49 parcels in 26 projects are in no approval of their project. The effect on links, searches and permits is not measured. Full text: `optimization-part1.md`, "Step 8q" | the change is archived, and an ingest gives the parcels | — | the change with red tests, and the measurement on a copy. It does not wait for step 25. After step 8n is on `main`, measure the permits again. The ingest needs the user's word |

### Closed items

Short form. `…` means that the full evidence is in `optimization-closed.md`.

| Item | State | Since | Evidence |
|---|---|---|---|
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
