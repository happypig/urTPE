# Optimization board — update automation, gen-1 membership, gen-2 viewer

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
  `openspec list` reported no active change on 2026-11-19, and two on 2026-12-23
  (`refresh-searches-every-parcel`, `name-nameless-orphans`).
- This board changes no code, no payload and no spec. Part II keeps decisions that the user
  already made on 2026-11-15; Part I and Part III hold the decisions ratified on 2026-11-22 (see "Decisions to make").
- **The ETL document rule (added 2026-12-24, the user's word).** A step that adds or changes a scheduled job, or a script that the cycle runs, is done only when
  `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW) both describe the change, in the same commit as the code. It holds for steps 8a to 8d and step 8, and for every
  later step of that kind. `sync_etl_process.py` does not do this: it keeps the marked numbers only, and the text about the jobs is written by hand. Do not make it a pytest case, because the
  cycle runs the suite before it publishes. `docs/etl_process.html` is a path that the cycle owns, so an uncommitted edit of it stops the next cycle (`dirty_tree`).
- The state of an item lives in the status register only (added 2026-12-14). The Order table's
  State column mirrors it, and a change to one changes the other in the same commit.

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
| 5m | I | **New applications** — a project with no case under review is searched too | **P2** | OpenSpec change `find-new-cases` | — | implemented (one cycle with a new gazette must be observed) |
| 8a | I | **A13** — a scheduled job waits for a held lock and keeps its turn; honest sweep warning; limit by duration | **P1** | OpenSpec change `sweep-waits-for-its-turn` | U-D13 (decided) | implemented (code and Windows task; the first weekly run, 2026-12-30 03:30, must be observed) |
| 8f | I | **A18** — a failed 168 poll is recorded and does not stop the cycle | **P1** | OpenSpec change `poll-168-not-fatal` | — | implemented (the first scheduled cycle with the new code must be observed) |
| 8b | I | **A14** — a record of when each project was last asked; the refresh reads a held permit again; the repair of `refresh_whole_corpus.py` | **P2** | OpenSpec change `last-asked-record` | 8a | implemented (the first gazette night must be observed) |
| 8h | I | **Unreadable ledger line** — the ingest and the status page name a line of the correction ledger that cannot be read | **P2** | OpenSpec change `stop-on-unreadable-ledger-line` | — | implemented (the next gazette must be ingested with the whole ledger) |
| 8n | I | **Old permit files** — the building-permit files of data.taipei never get newer, so a new use permit does not reach a project | **P3** | OpenSpec change (`official-link-discovery`, `pdf-cycle-coordinator`) | — | proposed |
| 8q | I | **Parcels joined with 及** — the reader drops the last two parcels of a 地號 cell that ends in `546 及 546-1` | **P2** | OpenSpec change, then an ingest | — | proposed |
| 8 | I | **A6** — the nightly city refresh, each project at least once in 28 days | **P2** | OpenSpec change | A4, U-D4, U-D14 (decided), 8a, 8b, 8c, 8i, 8j, step 14 | in change `nightly-city-refresh` (the design is written; the code waits for the sweep of 2026-12-30 and the next gazette night; 8i and 8j are live since 2026-12-25) |
| 8d | I | **A16** — the Wednesday sweep also reads linked national pages again | **P3** | OpenSpec change | 8a, 8b, 8 | proposed |
| 8g | I | **A19** — the daily 168 poll ends; its readers use the district pages | **P3** | OpenSpec change | 8f, 8b, and four weeks of good runs of step 14 (O-D6) | proposed |
| 16 | III | **O8** — applications in the existing viewer: list, filters, graph and detail | **P3** | OpenSpec change `applications-in-the-viewer` | 17, O6, O7, step 14 | implemented (on `main`; the archive waits for step 14b) |
| 14b | III | **O9 part 2** — publication of the applications, in two ways | **P3** | OpenSpec change `applications-publication` | 16, 23, step 14, A5, 8b, O-D8, O-D10 | in change (parts A, B1 and B2 are on `main`, and the Windows task has `--publish` since 2026-12-27; two scheduled publications and one gazette night must be observed) |
| 25 | III | **O15** — join the applications of a unit that declare another parcel count, each with a notice | **P3** | OpenSpec change (the notice), then data entry | 14b (parts A and B are on `main`), O-D1, O-D16 | decided (the change is not open: the user coordinates it with the session of O9 first) |
| 22 | III | **O13** — a UID for each of the 472 units under review | **P3** | OpenSpec change (the draft tool), then data entry | 14b, O-D1, O-D11 | decided (the user's word to open the change is due) |
| 19 (page) | III | **O10** — the count chain: release-diff count to Viewer count | **P3** | OpenSpec change (a section of `docs/release-diff.html`) | — | implemented (the next published report must be observed) |
| 19b | III | **O10, the pending chain** — from the rows of the district pages to the pending units | **P3** | OpenSpec change | 14b | proposed |
| 20 | III | **O11 part 1** — a sidecar with the original value of each patched field | **P3** | OpenSpec change `patched-value-sidecar` | O1, O-D7 | implemented (the first cycle with a new gazette must be observed) |
| 20b | III | **O11 part 2** — marks on patched values, original value on hover | **P3** | OpenSpec change (publication of the sidecar), then UI | step 20, O6, O8 | proposed |
| 18 | I | **A7** — optional read-only diagnostic agent | **P3** | OpenSpec change | A4–A6, U-D5 | parked (U-D5: only after logs prove a need) |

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

---

## Status register

Started 2026-12-14. **This register is the only place for the state of an item.** The other
places in the three board files give the question, the form, the analysis and dated history.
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

### Open items (state on 2026-12-14)

| Item | State | Since | Evidence | Done when | Waits for | Next action |
|---|---|---|---|---|---|---|
| **Unmatched ledger entries on the status page** — change `unmatched-ledger-warning` | implemented | 2026-12-24 | the user's word of 2026-12-24. Each PDF ingest writes `data/ledger_outcome.json` (git-ignored), and the page names each entry that was not applied, with the rows that each of its keys matched. Tried with a copy of the gazette of 2026-12-17 in a scratch tree: with the ledger as it was before 2026-12-23 the page names the merge of 萬隆519 and 萬隆623 (1 row and 0 rows) and the payload has 681 projects; with today's 15 entries it names none, and there are 680. The payload, the TSVs and the report are the same with the old and the new code. `tests/test_unmatched_ledger_warning.py`. A line that cannot be read is another fault: step 8h | the change is archived | the first cycle with a new gazette, which writes the file in the live tree | after that cycle: compare its `generated_at` with the one of the payload and its counts with the output of the ingest, then archive (no order: it only adds requirements) |
| **Unreadable ledger line** (step 8h) — a line of the correction ledger that could not be read was skipped without a word; change `stop-on-unreadable-ledger-line` | implemented | 2026-12-25 | the user's word of 2026-12-25: stop, and do not go on with a warning, because the cycle publishes in the same run. When the lost line superseded an older entry, the wrong value came back (tried on a copy). The ingest now ends with exit 8 before it reads the PDF and names each line; the release-diff report refuses too; the record of the cycle holds the message; the status page reads the ledger itself, so it names the line before a gazette has to wait. `append()` no longer joins two entries on one line. A copy of the live ledger: 15 lines, 15 entries. `tests/test_unreadable_ledger_line.py` *2026-12-27: the second ingest of the 2026-12-17 gazette, by hand, read all 15 lines and ended with 0.* | the change is archived | the next ingest of a gazette (it is on `main` since 2026-12-25, `64537dc`) | archive it after that ingest. It only adds requirements, so the order with the open changes is free |
| **One payload rebuild ended with exit 1 on 2026-12-23** — its error text is lost | proposed | 2026-12-25 | the user's word of 2026-12-25. Searched that day and not found: `cycle_log.jsonl` (its run of 2026-12-23 04:25 finished), `sweep_runs.jsonl` (no rebuild that night) and the documents of this repository. So the command, the hour and the cause are not known | it occurs again and its cause is known, or the user closes the row | an event | watch only. When a rebuild fails, keep its whole output before the next try |
| **U-D9**, **U-D14** — is the whole corpus refreshed on a schedule, and in which rhythm? | decided | 2026-12-25 | the user's word of 2026-12-25; Decisions table; U14. 8c gave the numbers: 2.1% of the projects changed a date or a status in 28 days | the Decisions table records the user's word | — | step 8 carries it out. M6 fix 1 is in place since 2026-12-23, so a whole-corpus refresh no longer cuts the cases of M6 |
| **U13**, **A13** (step 8a) — a job that finds the lock held loses its turn; change `sweep-waits-for-its-turn` | implemented | 2026-12-24 | the code and the tests of the change (`tests/test_lock_turn.py`, `tests/test_cache_tool_locks.py`, `tests/test_sweep_turn_acceptance.py`); no scheduled run has lost its turn yet (0 `lock_held` in 33 sweep records, and no record changed its style). The Windows task has the new arguments and a limit of 4 hours since 2026-12-24, on the user's word | A13's OpenSpec change is archived; the ETL document rule is met | the first weekly run with the new arguments (2026-12-30 03:30); its archive waits for `weekly-sweep-paged-status` | read the record of that run (`waited_s`, `stop_at`, `errors`) |
| **U14**, **A14** (step 8b) — no record says when a project was last asked, and a held permit is never read again; change `last-asked-record` | implemented | 2026-12-24 | the code and the tests of the change (`tests/test_last_answered.py`, `tests/test_permit_reread.py`, `tests/test_refresh_whole_corpus_pass.py`). Offline replay of a gazette night: 1,116 requests before, 988 after (+178 permits read again, −306 for the 168 list, which was three requests for each project). The cycle reaches 51 of the 334 cases under construction with no 使照; 8c and 8 reach the others | A14's OpenSpec change is archived; the ETL document rule is met | the first gazette night with the change; its archive waits for the open changes on the status page | after the next gazette, read `last_answered.json` and the output of the step |
| **N-D3**, **N-D4** | decided | 2026-12-23 | Decisions table; "N5 first measurement" | the Decisions table records the user's word | — | N-D4 yes for the rows that pass a parcel check, N-D3 no (the user's word of 2026-12-23) |
| **U7**, **A6** (step 8) — an independent city-only cadence; change `nightly-city-refresh` | in change | 2026-12-25 | the user's word of 2026-12-25 (U-D14): proposal, design, specs and tasks, no code. Measured that day, offline: a rebuild on an unchanged cache gives the committed bytes; a refresh without a search for new cases is 8.1 requests for one project, so 29 projects are 233 requests and 5.3 minutes; the rule of the new publication mode accepts the full refresh of 8c and refuses six other cases, and the guard of the sweep stays as it is | A6's OpenSpec change is archived; the ETL document rule is met | the sweep of 2026-12-30; the next gazette night with the code of 8a, 8b and 8f. 8i and 8j are live since 2026-12-25 | the three questions of the design are answered since 2026-12-25; the code comes next. More evidence: step 5m (`data/.link_cache/new_cases.json` counts the new cases of each gazette) and `pending/changes.jsonl` (status changes for each day, from 2026-12-25) |
| **A16** (step 8d) — linked national pages are read again | proposed | 2026-12-24 | U14: 614 pages compared between August and November 2026, none with new data; 1 of 30 in the sample of 2026-12-13; 16 of 656 in 8c (2026-12-25), and 14 of the 16 belong to the 65 projects that had changed at the city too. The newest approval date of the portal was one month old that day. Design D10 of `nightly-city-refresh` proposes 60 pages each Wednesday. The user decided on 2026-12-25 that this is a change of its own | A16's OpenSpec change is archived; the ETL document rule is met, and four weeks of it are reviewed | 8a, 8b, 8 | after step 8 is observed: the user's word to open the change |
| **U15**, **A18** (step 8f) — a failed 168 poll stops the whole cycle; change `poll-168-not-fatal` | implemented | 2026-12-24 | U15: the cycles of 2026-12-04, 12-05 and 12-06 stopped at `poll_p168`; the gazette of 2026-11-25, archived on 2026-12-04, was ingested on 2026-12-07. The code and the tests of the change: such a night now ends with an ingest, `poll_causes` in the record and a mark on the status page. A failed poll of the gazette page still stops the cycle. Amended on the same day (the user's word): before an ingest the cycle asks `gis.uro.taipei` about a known case, and without an answer the gazette waits for the next run (`city_unavailable`, exit 7) instead of a stopped hash after the ingest. **Not closed by it:** a host that fails after that question, and a list that hangs: the ingest and the refresh both read it live and can pass their limits | A18's OpenSpec change is archived; the ETL document rule is met | a scheduled cycle that reaches the 168 poll. The one of 2026-12-25 at 00:30 wrote `poll_causes`, but it ended at the gazette poll; the run by hand at 01:20 reached both polls and was good | read the record of 2026-12-26. 8b reads the list once in a run of the refresh, which is one part of what is left |
| **A19** (step 8g) — the daily 168 poll ends | proposed | 2026-12-24 | U15: 475 of the 476 cases of the list are on the 12 district pages, and the last one is a renumbered case that the payload holds | A19's OpenSpec change is archived; the ETL document rule is met | 8f, 8b, and four weeks of good runs of `urtpe-pending` (about 2027-01-22) | at the O-D6 review, compare the list and the pages again, then decide |
| **U8**, **A7** — an optional read-only diagnostic agent | parked | 2026-11-22 | U-D5 (ratified: only after logs prove a need) | A7's OpenSpec change is archived | logs that prove a triage need | none |
| **Schedule of the jobs** (U-D13) — change `weekly-sweep-paged-status` | implemented | 2026-12-24 | the user's word of 2026-12-24. Read from the logs: 24 of 33 sweeps had no candidate and the longest took 31.9 minutes; three gazette nights of the cycle took 23.8 to 28.9 minutes, all before `find_new_cases` joined it (45 minutes at most); two pending runs took 40 s and 36 s | the change is archived | the first weekly sweep (2026-12-30). The first night is observed: on 2026-12-25 the cycle ran at 00:30 and the pending lane at 03:00, and they did not meet | read the status page after it: the three jobs did not overlap, and the sweep asked the candidates again |
| **Interval of the pending lane** (O-D6) — is one run a day right? | waits for an event | 2026-12-24 | first evidence: no change between 07:33 and 11:47 on 2026-12-24; the 168 list changed in 7 of 28 good polls since 2026-11-23. The limit of 5 lost applications on one page rests on one comparison over 35 days | the interval is decided, and the limit is kept or changed | four weeks of scheduled runs of `urtpe-pending` | read `pending/runs.jsonl` and `pending/changes.jsonl`: days with a change, their size, and each refusal (task 6.2) |
| **O9 part 2** (step 14b) — publication of the applications, in two ways; change `applications-publication` | in change | 2026-12-25 | the user's words of 2026-12-25: first the design, then parts A and B1. **Part A is on `main`** since 2026-12-26: `urtpe/platform_answers.py`, the questions in `pending_applications.py daily`, 121 tests. Proof on full copies with a stubbed city: 476 open cases, each asked once in seven days, 74 cases on the first day with the recorded file as the store, then 68 questions a day. **Part B1 is on `main`** since 2026-12-26: `urtpe/application_records.py`, `scripts/publish_applications.py`, `daily --publish` (default off) and the pending section of the status page. Proof in a clone with a bare remote: 3,667 applications, each once, 3.08 MB; a day without a change of the list is a commit of 69 lines, because 68 cases have a new time. **Part B2 (the switch) is on `main`** since 2026-12-27: the loader in `index.html`, the two entries in `viewer/deploy.json`, the about page with four sources, `tests/test_applications_switch.py`. Proof in Chrome with the published files: 3,667 applications with both files; without them, with the stamp only and with a damaged file the page of the approvals. **The run of 2026-12-27, 03:00**, the first one that asks the platform: 145 seconds, 74 cases, 92 questions and 92 answers, and the six cases without an answer have one now. The platform repeated the plan row of these six cases 6 to 589 times, and the store grew by 1.3 MB. **Corrected on 2026-12-28:** a line keeps each row that differs once; the old lines stay. **The first publication, by hand** (`dc8d65e`): 3,667 applications, 621 under review, 3,090,334 bytes, served 90 seconds later. Three parts: A the answers of the 審議平台 (local), B the daily file with its publisher, C the payload fields. **Different from §6 of `docs/viewer/applications-page-design.md`:** no snapshot file, because the payload carries its fields through a rebuild. Measured that day, offline: the recorded file holds 473 numbers with 1,892 answers and can be the first store (20 requests are missing); about 68 questions a day, and the limits of the run add up to 570 seconds; the guard of the sweep needs no change; 1,062 tests pass on a payload with the new fields | the change is archived; the ETL document rule is met | the next gazette night, and the user's decision after one gazette with part B (part C); step 24 is on `main` | the order of 2026-12-26, each act with the user's word on its day. Done on 2026-12-26: the first store (1,892 answers) and the merge of A with B1. Done on 2026-12-27: one good run at 03:00, the first publication by hand, `check_deploy.py`, the merge of B2 (the page loads the files), `--publish` in the Windows task. **The first scheduled publication (2026-12-28) is good:** 130 seconds, 68 questions, 68 answers, 68 changed lines, all 16 files fresh. Next: observe the second one (2026-12-29) and one gazette night beside the lane (task 5.7). The seven questions of the design are decided (O-D15) |
| **Interval of the national sweep** (U-D13) — is one run a week right, and is Wednesday the right day? | waits for an event | 2026-12-24 | first evidence: 24 of the 33 runs from 2026-11-22 to 2026-12-24 had no candidate, and 25 projects had a new link in 4 runs (13, 10, 1, 1); 6 of the 8 upload times of the gazettes in the poll log are Tuesdays, 13:44 to 14:14 | the interval and the day are kept or changed | four weekly runs: 2026-12-30 to 2027-01-20 | read `data/.link_cache/sweep_runs.jsonl`: candidates, new links, duration and each `lock_held`; and the weekday of each `new_gazette` in `poll_log.jsonl` (task 4.2) |
| **O11 part 1** (step 20) — the original value of each patched field | implemented | 2026-12-24 | the user's word of 2026-12-24 (O-D7). `urtpe/patched_values.py`; `tests/test_patched_values.py`. The gazettes of 2026-11-25 and 2026-12-17 were ingested in a scratch tree with the old and the new code: the payload, the TSVs and the report are the same. Each gives 19 entries of the cleanser and the ledger (13 fixes, 6 corrections) and no recovery. The one of 2026-11-25 gives 18 completions more, each equal to the cell that the PDF prints. Of the 19, 12 originals are the text of `raw.tsv`, and 7 are a fresh parse of it. Each entry finds one node of the tracked payload, which was built with links, and its new value is there | the change is archived | the first cycle with a new gazette, which writes `data/patched_values.json` in the live tree | after that cycle: compare its `generated_at` with the one of the payload, count the entries, then archive |
| **O11 part 2** (step 20b) — marks and hover | proposed | 2026-12-24 | Part III, O11 | an OpenSpec change is archived | step 20, O6, O8 | decide how the git-ignored file reaches the page. The design of O8 (2026-12-25) does not answer this |
| **A 地號 cell completed from another gazette** — is it the fourth source of the sidecar? | closed | 2026-12-24 | yes: the user's word of 2026-12-24, done in the same change (step 20). Measured before it: the payload of 2026-11-25 (`8a547f9`) had 18 such cells, all from the gazette of 2026-08-11; those of 2026-12-09 and 2026-12-17 have none | the user decides, and a fix or a change follows | — | none |
| **O10** (step 19, the page) — the count chain from the PDF to the viewer; change `gazette-count-chain` | implemented | 2026-12-25 | the user's word of 2026-12-24 and 2026-12-25: the gazette chain only (PDF rows, recovered rows, payload), as **a section of `docs/release-diff.html`** and not a page of its own, so the generator builds it and `publish_release_diff.py` commits it as now. A chain that does not add up is not drawn: the section gives both counts and the reason, and the pages are still published. Tried on scratch copies: 2026-11-12 with the payload of `a17a880` gives 1,448 printed, 4 excluded, 674 / 1,444 read, +2 / +4 recovered, 676 / 1,448; 2026-12-17 with a payload of today's ledger gives 680 / 1,457 without a recovered row; with the payload in the repository it names the 萬隆 confirmation of 2026-12-23 as the reason for 680 against 681. `tests/test_count_chain.py` | the change is archived; the pending chain is step 19b | the next published report | after it: the last line of the section is the count of the viewer, then archive (no order: it only adds a requirement) |
| **O10, the pending chain** (step 19b) — from the rows of the district pages to the pending units | proposed | 2026-12-25 | the chain and its numbers stand in `docs/viewer/applications-page-design.md` ("The pending chain") and in Part III, O10. It was a part of row 19 until 2026-12-25 | the change is archived | step 14b, which gives its third line | after 14b: the user's word for the change |
| **O8** (step 16) — applications in the existing viewer; change `applications-in-the-viewer` | implemented | 2026-12-25 | O-D9, O-D12 to O-D14, and the user's word of 2026-12-25; the design in `docs/viewer/applications-page-design.md` (§10: what differs from the mock). `viewer/applications.js`, one gate, `tests/test_viewer_applications.py`. **Without application data the page is equal to the commit before**: header, filters, 36 states of the list, 681 details with their layouts, and 34 states in Chrome (at 390 pixels one row varies by 2 of 255 between runs, also when the old page is compared with itself). With the data blocks of the mock: 1,762 rows, each of the 3,667 applications once, one table row for each circle, no overlap, no label or mark cut off. No UID and no loader for the data file is in it | the change is archived | the data of step 14b | step 14b; archive when the public page shows applications. The code is on `origin/main` since 2026-12-25 (`ee13529`) and shows nothing yet |
| **O13** (step 22) — a UID for each of the 472 units under review | decided | 2026-12-25 | O-D11; Part III, O13. The ledger format allows a UID for a unit that has applications only (checked in memory). 473 units since 2026-12-25: 振興段四小段176 is one of its own (step 7g) | an OpenSpec change is archived, and the user appended the entries | step 14b | the user's word to open the change |
| **O15** (step 25) — join the applications of a unit that declare another parcel count, each with a notice | decided | 2026-12-29 | O-D16; Part III, O15, with the 60 cases by name. Rehearsed on a copy of the ledger on 2026-12-29 with 38 of them: 38 go to the intended project, no other application changes, the check of the published file has no fault. **An entry alone gives no notice:** it changes only `project_id` of the published record. The live ledger is unchanged, no code is written and no change is open | the change is archived, the user appended the entries, and the public page shows each joined case with its notice | the user, who coordinates it with the session of O9; the parcel search for 21 of the 22 cases with the same applicant (169 read-only questions) | agree on the design points in Part III, O15; then the user's word to open the change. **Append nothing before the notice is on `main`** |
| **twur links** — 25 payload projects without a `twur` link | waits for an event | 2026-12-14 | `sweep_runs.jsonl`: on 2026-12-14 at 00:30 the sweep processed 24 of 25 candidates and linked 0 (1 skipped); the no-match ledger holds 24 entries probed that night | each project is linked, or a person records it as not on twur | the first weekly sweep, Wednesday 2026-12-30 at 03:30 (U-D13) | read `sweep_runs.jsonl` after that run; the list and the class of each are in `docs/portals/national_links_snapshot_2026-11-29.md` |
| **Old no-match ledger entries** | waits for an event | 2026-12-25 | the ledger holds 26 entries last probed on 2026-08-25 (15) and 2026-10-06 (11) after the processing sweep of 2026-12-14. "Open after 2026-11-30" counted 25 and said that the next sweep clears them; that is wrong. **Cause, read 2026-12-24** (the live file, unchanged since 00:30 that day): 25 of the 26 have a project id that the payload does not hold. All 25 were in the payload of 2026-08-26 (`1806531`). The sweep takes its candidates from the payload, and it removes an entry only when the cache has a national link (`sweep_matched_entries`), so nothing asks for these 25 and nothing removes them. Three of the units are in the payload under another id: 橋北463-7 (now 大同區), 萬大519-2 and 南港566; the last two are alias keys. They can stay: they cost nothing, but 14 of them are `never-approved`, so a project that came back under exactly that id would not be asked. **The last entry, 松山民生段140-9, is asked by no sweep, and its class was wrong from the start.** The classification of 2026-08-29 saw a rejected and a withdrawn case only (`11207021`, `11302031`), because the case list was not complete. The payload of 2026-08-20 already held the gazette approval of 2025-12-09. Its case `11302032` (業經本府核准) came into the payload on 2026-11-04 (`b2000d3`), and nothing computes a class again. The spec allows the class only when every case is rejected, withdrawn or lapsed. Of the 14 projects with 事業概要 rows only, the 13 others are `mixed/other` or `miss` and are asked every second Wednesday. None of the 14 has a national page, so today nothing is lost; a later 事業計畫 of this unit would never be looked for | the cause is known, and the entries are cleared or explained | a 事業計畫 approval of 民生140-9 in a gazette (nothing watches for it) | no entry must go. **Decided by the user, 2026-12-25: the class of 民生140-9 stays as it is**, because a unit with 事業概要 cases only has no national page. After a 事業計畫 approval, correct the class to `mixed/other`, as two others were corrected on 2026-11-29 (`docs/portals/national_links_snapshot_2026-11-29.md`): `annotate_class` of the sweep, under the lock of `data/`, with a copy of the file first. Tried on a copy: one line changes, and the next sweep asks for the project |
| **Guard mitigation** — the explained-diff guard stays closed after a refusal | parked | 2026-11-29 | U12 (option A, accepted by the user) | the user decides with the evidence of a real refusal | a refusal that happens | reconsider with that evidence |
| **New applications in a project with no case under review** (step 5m) — the daily refresh does not see them | implemented | 2026-12-23 | the daily refresh selects only projects with a case that awaits an approval (`select_candidates`, `scripts/refresh_awaiting_caches.py`). The round of step 5f asked 600 projects and found a new application in 11 that it had not selected (`docs/portals/urotpe_api.md` §10.14); the first parcel returns all 11. The second round found one more. The earliest dates of the 12 go from 2026-08-12 to 2026-12-18. This is the first evidence for the need that U-D4 asks to measure (A6). **A second source, measured 2026-12-23:** the city's case table lists 3,666 cases with their names in 12 requests (14 s). It holds all but 5 of the 2,062 cases of the payload, and 10 of the 12 new applications. It also lists 61 cases that fit exactly one project by the gate rule and that no project holds, 22 of them with a live status. Its status 無 does not mean a dead case: `11505036` and `11505038` read 無 there and are 已核定 in the cache. **Implemented 2026-12-23** as `find-new-cases` (`scripts/find_new_cases.py`, `urtpe/new_cases.py`, one step of the cycle between the refresh and the rebuild). The first run by hand asked all 681 projects in 18 minutes with no failed request: 12 cases joined in 12 projects (2 new applications, 9 approved 概要 cases, 1 approved part of 成功段三小段3), 21 are on the review list because the city states no status, 19 are closed and not joined, and 6 page rows are out of date. Every find came from the city page; the parcel search added none that day. 編號 635 of 陽明291 has its own case now (`10903311`). The figure of 61 above was 59 on the same day after 5j, and it held 6 out-of-date numbers. *Corrected 2026-12-23:* the run joined 13. The thirteenth, `11510012` (雅祥段一小段228-5, 1,054 m²), belongs to another unit: the unit rule read the count 等21筆 as parcel 21, which 雅祥6 owns. The rule no longer reads a count as a parcel (`tests/test_a_count_is_no_parcel.py`), the case is out of the cache, and no other of the 3,156 name verdicts rested on a count. | a new application of any payload project is seen within a stated time | a gazette after 2026-12-23 | watch the first cycle that ingests a gazette: the result of the step, its time, and the total against the two hours of the task; then archive the change (its task 5.4). A person decides on the cases of the review list (`cycle_status.html`) |
| **Old permit files** (step 8n) — the two files with the use permits of the building authority are of 2026-11-04, and no job replaces them | proposed | 2026-12-26 | **The cause:** `load_permit_index` (`urtpe/permit_sources.py`) downloads a file only when it is absent. Its docstring and the spec `official-link-discovery` say that SHA-256 decides, but no code compares a hash. Tried with a stubbed site: with a held file it asks nothing. A damaged answer is written and kept, and then each later run has no permit at all, with one `[WARN]` line, until a person deletes the file. **Measured offline on 2026-12-26** (payload of 2026-12-23; the measurement gives today's permit in 681 of 681 projects): the historic file (`0f3f9675`, 68 MB, 8,762 permits) ends on 2025-12-31, and the current file (`74a8b311`, 2 MB, 184 permits) holds 2026 only and ends on 2026-09-30. No permit is in both. 334 projects show a permit. **What the age costs:** with files that end three months earlier (2026-06-30), 7 projects lose their permit; nine months earlier (2025-12-31), 23 do. No other project changes. So about 2.5 projects a month got one in that time. **Why a reader sees it:** for 6 projects the permit file is the only source of the use-permit day, and both portals state none (長春764, 臨沂507, 大業314, 南港19-1, 大龍265, 木柵623). The dashboard reads 已完工 from that day, so with an old file such a project reads 施工中. **Measured with the files that data.taipei served on 2026-12-26** (the user's word; one request for each file, into a scratch folder; the live files are unchanged): the historic file is byte for byte the held one. The current file holds 220 permits and not 184, and ends on 2026-11-25. No held number is gone, and 36 are new (18 of October, 18 of November). 11 held permits have another text, and only the order of their parcels differs. The real rebuild on two copies, with no connection: with the held files both payloads are equal byte for byte, and with the new files **one project changes**: 玉泉40 gets 115使字第0206號 of 2026-11-12. Both portals state no use-permit day for it, so the dashboard shows 施工中 today and 已完工 with the new file. Of the 36 new permits 27 are 建字, and 2 of these lie on the land of a project. The second, 115使字第0213號, lies on the land of 大龍265, which keeps 115使字第0063號 because that one covers more of its parcels. So the priority is P3 and not P2: today it is one project. **Not measured:** how often the publisher changes the file, and what happens to the two files at the change of the year | the change is archived; a new gazette brings newer permits by itself; no held permit is lost; the ETL document rule is met | the user's word to open the change | **Proposal.** (1) The measurement is done. (2) One change: the cycle looks for newer files **only just before the ingest of a new gazette**. That rebuild is published in the same run and has no guard on single projects. A rebuild of the sweep, of step 8 or by hand only reads the held files. With a new file at another time the guard of the sweep refuses the night, and step 8 ends as `foreign_change`. (3) A new file is written beside the old one, and replaces it only when it can be read and when the two files together still hold every permit number that is held now. If not, the old files stay, and the status page says why. This rule is for the change of the year: if the current file starts again with 2027 before the historic one holds 2026, 23 projects would lose their permit. (4) A failed download never stops a gazette. (5) A new hash alone does not prove a new permit, because the publisher also changes the order of the parcels. The record names the new permit numbers. Not proposed: a fixed age limit, because each rebuild could then change the payload. Step 8m reads the same files: if 8n is live first, measure 8m with the new ones |
| **Parcels joined with 及** (step 8q) — `_parse_land` drops the last two parcels of a cell that joins them with 及 | proposed | 2026-12-29 | **The cause:** `_parse_land` (`urtpe/cleanse.py`) reads `516、543、546 及 546-1地號等4筆` as 516 and 543. With 、 in place of 及 it reads all four. **Measured offline on 2026-12-29** (payload of the 2026-12-17 gazette): 84 of 1,457 approvals in 34 projects; in 80 of the 84 the declared count fits when the two parcels are added; 49 parcels in 26 projects are in no approval of their project. The PDF holds the parcels, so this is a fault of the reader and not a cut cell. **What it costs:** two applications (`09710091`, `09712101`) name 546, which 學府516 does not own without this repair (their count keeps them outside in any case, see O15). No published application names one of the 49 parcels as its first one. The effect on the links and the permits is not measured | the change is archived, and an ingest gives the parcels | — | the user's word to open the change. The repair: (1) `_parse_land` reads 及 between two parcels as it reads 、; (2) tests with real cells, the one of 學府516 among them, and one where 及 stands before a second section (`及康寧段四小段11`), which must not change; (3) measure on a copy which links, searches and use permits change, because the parcel list decides them; (4) ingest the newest gazette again, because a rebuild with `--from-js` keeps the old parcel lists. It does not wait for step 25, and step 25 does not wait for it |

### Closed items (state on 2026-12-14)

| Item | State | Since | Evidence |
|---|---|---|---|
| **Old figures after a rebuild** (step 8o) — a rebuild kept the figures of an approval that the payload held | archived | 2026-12-28 | code `768d1b7` and `85632db`, merged on 2026-12-27 (`36454e2`), archived as `2026-12-28-rebuild-renews-cached-values` (4 requirements modified in `case-merging`, `case-record-join` and `taipei-implementation-data`). The user's word of 2026-12-27. Found by the second ingest of the gazette of 2026-12-17: it changed the figures of 62 approvals and the merge-candidate flag of three, and no value in the cache was new. The link step set the figures of an approval only when it had none, and the loader of `--from-js` restores them. **Measured offline on a copy of the live cache:** with the change, a rebuild of the payload `4030016` is byte for byte the same and changes no cache file; a rebuild of the payload before it equals the ingest in 679 of 679 projects, and only 萬隆623 differs, which needs the PDF for its join. **With the merged code:** a rebuild on a fresh copy of the live state gave both payload files byte for byte, so no data step was needed. Step 8 publishes the result of a rebuild each night, so 8o went first |
| **Every former name** (step 8p) — the alias table gave one former name for each project | archived | 2026-12-28 | code `768d1b7`, merged on 2026-12-27 (`36454e2`), archived as `2026-12-28-every-former-name` (4 requirements modified in `cache-freshness` and `renewal-unit-identity`). The user's word of 2026-12-27. 18 lines, 17 projects; 萬隆623 has two former names since the join (519地號等56筆 and 519地號等23筆), and only the last line was read. No case was lost. The change also corrected two scenarios of `renewal-unit-identity` that called the pair two projects "in the payload of 2026-12-17"; they name the payload `46d58b4` now. No data step was needed |
| **The permit of 福和165** (step 8m) — its page shows the use permit of the neighbour 福和10-1 | archived | 2026-12-28 | code `101348c`, data `71ffe34`, archived as `2026-12-28-permit-of-another-project` (1 requirement added in `official-link-discovery`). **The defect:** 福和165 shows 110使字第0068號 of 2021-05-20. Both portals say that its building got its use permit on 2016-01-26. The permit lies on 26 parcels: 福和10-1 holds all 26, and 福和165 holds 8 of them, from its approvals of 2007 to 2015. Its approval of 2016 holds none. **Rules measured on all projects, offline** (2026-12-25 on the payload `649b3a4`, where 萬隆519 and 萬隆623 are two projects, and 2026-12-27 on `4030016`, where they are one): (A) refuse a permit that another project holds on more parcels: 福和165 is corrected, but on the first payload 萬隆623 loses its correct 112使字第0056號 (20 parcels against 22 of 萬隆519, one building). (B) compare with the parcels of the latest approval only: 5 projects change, and 4 of them lose a correct permit (河堤399, 南港531-4, 辛亥518, 萬隆623) on both payloads. (D) as A, and the building licence of the permit is also of a later year than the project's own construction (福和165: licence and start of 2012, the permit closes 106建字第0107號 of 2017): 福和165 only, on both payloads. **The user's word of 2026-12-28: rule D and not rule A**, because rule A can remove a correct permit when a gazette splits a unit. **Two details of the built form:** the limit is the later of the city's two construction dates, because the city changes a licence date afterwards (木柵623). What another project holds is counted from the gazette alone, so a refresh of one project cannot change the permit of another. **Proof on scratch clones, 2026-12-28, network off:** the code of `main` gives the live payload byte for byte. With rule D only `links.permit` of 福和165 goes, and a second rebuild changes nothing. On the split payload 萬隆519 and 萬隆623 both keep their permit. 1 of 680 pages changes by one line (`執照110使字第0068號（2021/05/20）` goes, `使照核發日期：2016/01/26` stays), and no dashboard row. **Live since 2026-12-28, 10:36** (`71ffe34`): both payload files equal the proof byte for byte, the link cache did not move, and `check_deploy.py` finds all files fresh |
| **UIDs of the approved projects** — a draft by the existing rule | closed | 2026-12-27 | the user appended the two files of `docs/inspections/identity-draft-2026-12-27/` on 2026-12-27 at 22:25, signed `happypig`. The live ledger holds 1,368 entries: the 23 of 2026-12-24, 1,328 of the rule and 17 with a reason of a person. Each of the 1,345 new entries stands there once. `identity_ledger.py status`: 680 projects with one uid, and 0 on every other line. The pending dataset of 2026-12-28 03:00 was built with this ledger and holds 3,667 applications and 1,072 pending units, as before. The files must not be appended again. *Before:* O-D11; 9 of 681 projects had a UID |
| **Ledger entry 3** — the merge of 萬隆519地號等56筆 with 萬隆623 did not apply any more | closed | 2026-12-27 | commit `4030016`. The gazette of 2026-12-09 printed the 地號 cell of 編號 1221 in full, so the entry of 2026-11-10 matched no row, and the unit was two projects from the ingest of 2026-12-16 (`c15fab5`). The user appended entry 15 on 2026-12-23 and gave the word on 2026-12-27 to ingest the 2026-12-17 gazette again by hand. Result: 14 entries applied, 1 superseded, none unmatched; 680 projects; 編號 1221, 983, 423 and 352 are one project with the national page 153 and its four cases. Each of the 15 entries was checked in `data/projects.json` and in `viewer/projects.data.js`. The alias table names 519地號等56筆 (`ca173f8`); the national link needed nothing. Full suite: 3,719 passed. **Side effect:** 58 other projects changed. In 56 of them node figures (`nodes[].implementation`) are new, because a `--from-js` rebuild keeps the figures of the old payload and only a PDF ingest reads them from the cache again; in three an old review flag left or changed (one project has both). All 1,446 node figures equal the cache now, and 17 did not before. `09206051` (519地號等22筆, a withdrawn 概要 of another applicant) fits no project since the join |
| **A20** (step 8l) — the gazette poll had no retry, and one failed request ended the cycle of that day | archived | 2026-12-26 | code `f3aadc6`, archived as `2026-12-26-gazette-poll-retry` (1 requirement added to `gazette-cadence` and 1 to `pdf-cycle-coordinator`). **Observed on 2026-12-26 at 00:30:** the row of `poll_log.jsonl` has `tries` 1 and an empty `failed_tries`, and the cycle reached the 168 poll and ended with `nothing_new`. No try failed that night, so the retry itself has not worked in a real night yet: a good row with `tries` 2 or 3 is the first proof that it helps. The user's word of 2026-12-25; `tests/test_gazette_poll_retry.py`. `poll_log.jsonl` (read 2026-12-25): 2 of 34 polls since 2026-11-23 failed, and `cycle_log.jsonl` shows both runs as stopped at `poll_gazette`. 2026-12-17 09:38: the name of the host was not found (`getaddrinfo failed`). 2026-12-25 00:30: the host closed the connection (`WinError 10054`); a run at 01:20 the same day was good. No gazette was lost, because the next run polls again: the cost is one day. The check now makes three tries at most, with pauses of 15 and 45 seconds, and all of them end within 240 seconds; the cycle gives the poll 300. A check that fails every try still stops the cycle, and both records name the number of tries. **Not proven:** how long such a fault lasts. The next good run came 50 minutes later, so nobody knows if the third try would have saved that night |
| **福和10-1** (step 24) — four of its cases waited for a person in the pending lane: `09908111`, `09908113`, `10212171`, `10212172` | archived | 2026-12-26 | code `5b4eb21`, archived as `2026-12-26-pending-reads-own-parcels` (2 requirements modified in `renewal-unit-identity`). **Observed:** a person ran `build` on 2026-12-25 at 22:05; the live dataset has 14 for a person and 2,105 in a project, and the four stand in 福和10-1. The daily run of 2026-12-26 at 03:00 was good. The user's word of 2026-12-25; `tests/test_pending_own_parcels.py`. `identity.unit_of` gave a unit the parcels of **all** its approvals. 福和165 had 10-1 and the count 26 in 2007, so the four fitted 福和10-1 and 福和165. It reads `links.own_parcels_of_node` now, as every other rule since 7h. Proof on copies, with the real `build` and the identity ledger, on the reading of 2026-12-24: for a person **18 to 14**, the four go to 福和10-1, and no other application, pending unit or report changes. In `identity.draft` three approvals of 福和10-1 lose their doubt (28 to 25), and no other approval changes. *Corrected:* this row said "22 to 18". That was the rule alone, without the identity ledger, which decides four more, the numbers printed for two cases (`11509011`, `11509014`, `11509015`, `11510016`). All four of 福和10-1 are approved cases, so no application under review waited because of this. **It changed a decided rule:** the scenarios "Two units own the parcel" and "Named units only" of `renewal-unit-identity` (O5, 2026-12-24) name 萬隆519 with 萬隆623 now, which both own 519 until the next ingest joins them ("Ledger entry 3"); the cases for a person are 12 then |
| **Key of an application** (step 23) — O14: `case_id` with the 行政區 in place of `case_id` with the case name | archived | 2026-12-26 | code `173be62` and `2782eb0`, on `main` with `64537dc`, archived as `2026-12-26-application-key` (3 requirements added and 5 modified in `renewal-unit-identity`, one of them with a new name; 2 modified in `pending-dataset`). **Observed on 2026-12-26 at 03:00:** the daily run ended with exit 0 in 37 seconds, read 3,670 rows, and found no application new, gone or changed, so the new ids made no false change. The live dataset holds 3,667 applications with 3,667 ids, and none in the old form. A renamed case or a used-again number has not come yet; only the tests show these. O-D14; the user's word of 2026-12-25; Part III, O14. Tried on copies of the reading of 2026-12-24, the payload and the live ledger: 3,667 applications and 3,667 keys; the 38 old members give the same unit; the dataset differs from the one of the old code in the ids only; `identity_ledger.py status` reads clean, also after a draft of 2,001 applications was appended to the copy. Two names under one key, and a number of the ledger that names other land, go to a person. Not measured: how often the city corrects a name. `tests/test_application_key.py` |
| **Split units** (step 8j) — the card of a unit with two or three areas takes the statistics of one area | archived | 2026-12-25 | code `48fbaab`, data `00a239b`, archived as `2026-12-25-split-unit-figures` (3 requirements added, 4 modified, in `taipei-implementation-data`, `official-link-discovery`, `viewer-filtering` and `policy-dashboard`). Found by 8c; measured offline on the live cache behind `bb1a789`. `links.select_best_payload` takes the permit record with the most fields, and a field with the value 0 counts. In 8c `09610232` of 雙園505 (39 fields, 24 of them not 0) won over `09610231` (37 fields, 35 not 0), and the base area went from 3,758.12 to 1,446.12. The areas prove the split: 1,446.12 + 2,312.00 = 3,758.12. **Population:** in 89 projects the cases state different base areas. In 9 of them the largest area is the sum of two or three others. **7 of the 9 show one part (now → whole, case of the whole unit):** 榮星53 1,166 → 4,593 (`09001125`); 逸仙151 1,177 → 6,103 (`09912100`); 玉成166 15,980 → 21,982 (`11412012`); 懷生16 3,914 → 5,041 (`09503200`); 木柵623 2,425 → 7,174.86 (`10804122`); 萬隆463 9,813 → 21,301 (`09205143`); 雙園505 1,446.12 → 3,758.12 (`09610231`). **What a reader sees:** the project list and the card show the base area. The dashboard computes the public land from the same case: with the whole unit, 萬隆463 goes from 9,813 to 21,301, 玉成166 from 0 to 6,002, 木柵623 from 1,570 to 6,019, and 雙園505 from 349 to 1,277. **Rules that were tried and are not proposed:** count only the fields that are not 0 (corrects 雙園505, and gives a smaller area to five others, for example 懷生16 and 大龍265); the newest approval (changes 50 projects, and gives 雙園505 1,097.12); always the largest area (changes 32 projects, and 25 of them have no proof of a split). **The user's decision, 2026-12-25:** the card has one column for each area and none for the whole unit, for all 19 projects with two or more areas; the project list names what its figure belongs to, `5041.0 (A區+B區)`; the list and the dashboard take the record of the whole unit, and no field is filled from a part. **Two corrections to this row:** the newest whole record of 木柵623 is `11502011` with 63 old doors (54 + 9), not `10804122` with 9; and its 7,174.86 is A1基地 + B基地, without the 1,000 of A2基地 (public land 5,019, not 6,019). **Built on 2026-12-25** (branch `split-units`; `tests/test_split_unit_figures.py`). **Rehearsed offline on a copy behind `f15f6ba`:** `implementation` differs in the 7 projects only, the two new fields stand in the 19 only, and no date, reward or node moves. Of 681 pages, 19 differ, in the 執行階段 card only; so do their 19 rows of the list. 11 of the 19 show a sum, each confirmed by a record of the city. **Live since 2026-12-25, 21:41:** the rebuilt payload equals the rehearsal in all 681 projects, the link cache did not move, and `check_deploy.py` found all 14 files fresh |
| **Dashboard dates** (step 8k) — the dashboard does not read 開工 and 使照 dates that the viewer shows | archived | 2026-12-25 | code `48fbaab`, data `00a239b`, archived with 8j as `2026-12-25-split-unit-figures`. Found by 8c; measured on the payload of `bb1a789`, with the `flatten` of the page itself. `viewer/dashboard.js` takes both dates from `case_milestones` and from `implementation`, which is the record of one case. The viewer reads `links.milestones_taipei`, which holds the dates of all plan cases. **The page does not have the 開工 date of 13 projects** (德惠573, 榮星53, 吳興790-6, 永吉44, 永春15, 南港520-2, 玉成158, 光華4, 龍泉771, 興隆377, 萬隆463, 敦化404, 雙園505) **and the city's 使照 date of 11** (the same without 榮星53, 龍泉771 and 萬隆463, and with 潭美579-2). **A reader sees it in two projects only,** because the page prints no 開工 date, and the national date or the permit witness gives 已完工: 龍泉771 (大安區) reads 已領建照未開工 and is 施工中, and its idle time reads 4.1 years and is 3.4; the last activity of 光華4 is one day early. **Built on 2026-12-25** in the change of 8j. It must go live with 8j: the whole record of 玉成166 has no 開工 date, and without 8k that project would fall from 施工中 to 已領建照未開工. Rehearsed on the new payload: 9 of 681 rows of the dashboard change, the 7 of 8j, 龍泉771 (施工中, idle 3.4 years) and 光華4. **Live since 2026-12-25, 21:41:** the rebuilt payload equals the rehearsal in all 681 projects, the link cache did not move, and `check_deploy.py` found all 14 files fresh |
| **Finished cases** (step 8i) — a case that the city calls 已完工 or 完成成果備查 reads 施工中, or has no status | archived | 2026-12-25 | code `3994bdc`, data `649b3a4`, archived as `2026-12-25-finished-case-status` (3 requirements added: 2 in `cache-freshness`, 1 in `viewer-related-links`). Found by 8c; measured offline on the live cache behind `bb1a789`. `links.schedule_from_top` reads the word 備查 of a header as 施工中, and it has no rule for 已完工, so that header gives "" and an older 施工中 stays. **Of 563 finished cases, 557 have the wrong status or none.** Header 更新案完成成果備查, 265 cases: all read 施工中 (`09009032` of 實踐641 read 完成成果備查 until 8c). Header 更新案已完工, 298 cases: 280 have no status, 12 read 施工中, 6 read 已完工. **What a reader sees:** the history graph writes `[施工中]` at 262 nodes in 142 projects, and at 3 virtual cases. The link list hides that word, and the dashboard does not read it. **Cost:** `answers.FINISHED_SCHEDULES` skips the permit data of a finished case by its status, so a refresh still reads it for 206 of them (129 備查, 77 已完工). **Built on 2026-12-25** (branch `finished-cases`; `tests/test_finished_case_status.py`), with the user's two answers: the graph writes `[已完工]` for both headers and the link list hides both words; the permit data of a finished case is not read again. **Rehearsed offline on copies of the caches behind `e3ed2ca`:** the command corrects 557 cases in 342 projects, and all 563 finished cases have the word of their header. The payload differs in these statuses only. No date, no card, no order and none of the 681 rows of the dashboard moves. A full refresh reads the permit data of 1,117 held cases and not of 1,323. The new code with the old cache gives the same payload, so the merge alone does not disturb the sweep. **Live since 2026-12-25, 16:15** (`649b3a4`): the look on the live caches found the same 557 cases in 342 projects, the new payload equals the rehearsal, 09611281 is still in 萬隆623, and `check_deploy.py` finds all 14 files fresh. Backup: `data/.link_cache_backup_20261225_160211_finishedstatus` |
| **M6 fix 2** (step 7h) — the rules also know the **first** parcel of the unit's earlier approvals | archived | 2026-12-25 | code `5a8f071`, data `a7fa683`, archived as `2026-12-25-former-approval-parcels` (2 requirements modified, in `taipei-case-discovery` and `cache-freshness`); `tests/test_former_first_parcels.py`. **Narrower than M6 proposed.** Measured that day, offline, on 681 projects and 4,581 pairs of case number and name (district pages and caches): *all* parcels of the earlier approvals (60 projects, 420 parcels) let `09608220` in, and also four cases of a neighbour. 福和165 had the parcel 10-1 in 2007 and the count 26, and 福和10-1地號等26筆 is another unit. The gate accepts them too, so "for the gate only" does not help. The first parcel of an approval, when its own 地號 cell holds it, gives one parcel to one project (165 to 犁和102), lets in `09608220` and no other. The cell test leaves out 385 of 木柵389, a misprint. *Corrected:* the 0 false accepts of 2026-12-24 and of M7 came from the names that a project's own cache holds |
| **`09608220`** — the stale claim that the case is foreign | closed | 2026-12-25 | M7 ("the holding is right"); M10. The comment, the test, its docstring and the spec scenario use a really foreign case, `09611231`, since `offer-pool-payload-only` (archived 2026-12-25). The wrong `view_rejected` record of 犁和102 is gone: one refresh by hand from both portals on 2026-12-25 (13:46) lifted it, the national page confirms the case, and the search under parcel 165 found no other. After the rebuild (`a7fa683`) 犁和102 is the only project that changed, and its approval of 2009 has its national badge |
| **文林176** (step 7g) — the project held two cases of another place: `11106281` and `11501007` are 振興段四小段176 | archived | 2026-12-25 | code `88ff390`, data `76c8509`, archived as `2026-12-25-guard-compares-section` (2 requirements modified in `taipei-case-discovery`); `tests/test_guard_section.py`. The city answers a parcel search with cases of a wide area, and the guard compared the number and not the section; the removal needed a second holder, and 振興段176 has no approval. Now the guard refuses a name of another section, and such a case leaves without a second holder. Over 681 projects the rule selected these two and no other; of 3,606 names it refuses none that fits a unit. 8 of the 13 merged dates of the project were of the two cases (召開幹事複審日期 2027/01/07): 6 are its own now and 2 went away. No other project changed. In the pending lane the two form a unit of their own |
| **S3 offer pool** — the offer step gave a rejected case to folders that are no payload project | archived | 2026-12-25 | code `c6da027`, `a1109f8` and `40284ae`, archived as `2026-12-25-offer-pool-payload-only` (2 requirements modified in `cache-freshness`); `tests/test_offer_pool.py`. Only a payload project receives a case. Measured on 2026-12-24: 52 of 733 folders are outside the payload. **M10's table is no longer complete:** 萬隆519地號等56筆 is a project of its own since the gazette of 2026-12-09, until an ingest applies ledger entry 15. So two projects fit `10303242`: this one, and 萬隆623 by its former text. A folder that is the former identity of a payload project therefore still counts for "two owners", and never receives a case. This is a precaution: the two are one unit, and no measured case separates two different units. **Two decisions of 2026-12-25:** when two projects fit, nothing is written and the report names them (the spec promised a reason that the code never wrote); and the script skips the folders outside the payload as a source (24 folders, 192 requests, 4 of 5 offers, no case gained or lost). No scheduled job runs the offer step |
| **F2 tier 2** — the live pinned-list test (`inspection-batchF.md`, F2 and D7) | closed | 2026-12-25 | the user's word of 2026-12-25: no test is written. U-D12 forbids a pinned list of the live payload. The golden table already fails on each code change that moves a verdict of S1, S2 or S3 (3,094 frozen pairs, 37 of them with a disagreement: 22 that only S3 refuses, decision S3-1; 15 that only S1 accepts). A frozen list of the 37 finds nothing more. Compared with the data of 2026-12-24: 8 new disagreements, all the unit's own case under a former parcel, and 7 gone with the foreign cases of 大龍265-7 and 玉成253-1. No test sees a new disagreement that comes from new data; the flag 孤兒案件未達相似度門檻 shows the doubtful ones (6 on that day), and two of them gave the item 文林176 |
| **Register checker** — `scripts/check_board.py --check` | closed | 2026-12-25 | `69b3eb5` on `origin/main`; `tests/test_check_board.py` uses a small board of its own. Run on `main` after the merge: 52 steps, no disagreement |
| **A1**, **A2** | closed | 2026-11-22 | `efc5c32` on `origin/main`; `tests/test_refresh_awaiting_lock.py` |
| **A3** | closed | 2026-11-22 | `28e146a` on `origin/main`; `tests/test_poll_adapter.py` |
| **A8** | closed | 2026-11-22 | `2e37855` on `origin/main`; `tests/test_sweep_lock.py` |
| **A4** | archived | 2026-11-25 | `2026-11-25-a4-pdf-cycle-coordinator` (`dc98636`); the second half of task 7.5 (the first unattended push) observed on 2026-12-04 (`f0c10b0`) and 2026-12-07 (`8a547f9`, `525ff84`) and closed 2026-12-13 |
| **A5** | archived | 2026-12-13 | `2026-12-13-a5-cycle-emission-publication` (`9297784`); task 4.2 observed on 2026-12-07 (`8a547f9`, `525ff84`) |
| **A9** | archived | 2026-11-29 | `2026-11-29-a9-sweep-payload-publication` (`f4afe9e`, `125f312`); published nights 2026-12-04 and 2026-12-10 (`f0c10b0`, `0642958`) |
| **A10** | archived | 2026-11-30 | `2026-11-30-a10-cycle-status-sweep-record` (`d3b1f2d`); task 5.3 observed 2026-11-30 |
| **A11** | archived | 2026-12-13 | `2026-12-13-a11-live-payload-validation` (`9297784`); task 5.5: the guard ran on live diffs on 2026-12-04 and 2026-12-10 and named no violation |
| **A12** — the cycle status page shows the age of the link caches | archived | 2026-12-13 | `2026-12-13-a12-cache-age-on-status-page` (`1eeb7d0`, `263f925`). Not a board row before 2026-12-14: the change did not come from this board, and no U item or decision here names it. |
| **`scripts/run_sweep_until.py`** — it set two names that nothing read | closed | 2026-12-24 | it passes its time as `--deadline` since `sweep-waits-for-its-turn` (`test_the_launcher_passes_its_stop_time_to_the_sweep`) |
| **A17** (step 8e) — `docs/etl_process.html` describes every job that runs today | closed | 2026-12-24 | `c0e2779` on `origin/main`; `check_deploy.py` read all 12 artifacts fresh that day. The page names `find_new_cases.py` and `urtpe-pending`, says that the cycle runs `refresh_awaiting_caches.py`, and has the `--publish` step of the sweep and the two tools of runbook note 9. The lock of `run_cycle.py` was wrong in the page and in the runbook. A13 to A16 and A6 bring their own text (the ETL document rule) |
| **D11** | archived | 2026-11-24 | decided 2026-11-15 (Decisions table); `2026-11-24-d11-search-guard-count-rule` (`12f622c`) |
| **N1**, **N2** | archived | 2026-11-29 | `2026-11-29-twur-sweep-coverage` (`f13b998`); the six projects hold view ids 81, 82, 93, 69, 38 and 239 (read 2026-12-13) |
| **Step 5e** — date order of merged cases: an older case replaced a newer date on the project card | archived | 2026-12-23 | `2026-12-23-keep-latest-case-date` (`7a48815`). First recorded as item 2 of `docs/portals/facts_2_portals.md` §12. For each label, the latest date that one of the project's own cases holds wins; the emission computes it, so no cache was rewritten. The user took both defaults of `design.md`: a closed case counts, and 建照 does not follow the case of 開工. Measured 2026-12-23 against the payload of `9500507`: 610 dates in 119 of 681 projects changed, 50 of them new; 0 lost, 0 moved back. The card shows the gazette's latest approval date in 649 projects (616 before), and no date is earlier than one that an own case holds (560 in 111 projects before). Ten changed dates were read on the city platform, and all ten agree. Side effects: the list chip of 木柵623 goes from 開工 to 建照; 玉成253-1 loses its review time on the dashboard, which came from the cases of 玉成166. |
| **U1**, **U3**, **U4**, **U6** | closed | 2026-11-25 | fixed by A1 to A4 (A4 names U1, U3, U4 and U6) |
| **U2** | closed | 2026-12-25 | fix only: one paragraph in `docs/pipeline/etl_process.md` §11 ("What a finished step does not prove") states the two boundaries that were missing, and names the refresh, the search for new cases and the rebuild for a run by hand. The other boundaries were in §11 already (compared on 2026-12-24) |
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
| **Three cases that the first-parcel search missed** — `09503209` and `11301131` (懷生16), `09210152` (萬隆463) | closed | 2026-12-23 | `9500507` on `origin/main` (data entry: two caches refreshed, payload rebuilt; no project date changed); `post_ingest_check.py --check-only` passed 2026-12-23. The parcel searches that found them, and the cause: `docs/portals/urotpe_api.md` §10.10 to §10.13 (`d173129`, `7b3584a`, `b5d6d94`). The cause itself is open: see the row `refresh-searches-every-parcel`. |
| **N3** — a shared city case id as identity evidence | closed | 2026-12-23 | not built: N-D3, the user's word of 2026-12-23. It would fix only the three rows that N4 can settle. |
| **`refresh-searches-every-parcel`** (step 5f) — the daily refresh and first discovery ask the city for the first parcel of a unit only, so they miss a case that is listed under another parcel | archived | 2026-12-23 | proposal `b5d6d94`, code `6a9854d`, the two live rounds `0c4a606` and `88c32ea`. Archived as `2026-12-23-refresh-searches-every-parcel`. First discovery and the whole-corpus refresh ask for 2 additional parcels, the daily refresh for 0 (the user's final word of 2026-12-23): 631 searches of second and third additional parcels found no missed case. The rounds joined 23 cases (11 that the first parcel does not return, 12 new applications); see `docs/portals/urotpe_api.md` §10.14. |
| **Tests that use the live network** (step 5g) — `AGENTS.md` calls the suite fully offline | closed | 2026-12-23 | `d3fc6d1` on `origin/main`: `tests/offline/offline_guard.py` replays recorded answers, and it refuses and names every other request, also in a child process. The full suite passed with the network refused (2,168 passed, 1 skipped, 4 xfailed). Before it: 33 tests in 10 files asked a live site, and 21 failed without one. |
| **Nameless orphan cases** (step 5h) — four orphan records have no name, so the viewer draws no node | archived | 2026-12-23 | code and payload `f071b99`, archived as `2026-12-23-name-nameless-orphans` (1 requirement added, 1 modified). The payload changed in the 5 predicted projects only: `11412011` is on 編號 90 and `09210151` on 編號 1435, 萬隆463 shows 開工日期 2007/01/31, and `10203261` and `10203262` have a review flag on 編號 522. One date left a timeline: 編號 90 no longer shows 核定日期 2026/02/03 of its own (its 權變核定日期, the same date, stays), because a node with several cases shows the dates of the first one. |
| **F8-C** (step 5j) — remove a cross-listed case from the wrong holder | archived | 2026-12-23 | code and payload `03f75ef`, archived as `2026-12-23-remove-foreign-cases` (2 requirements added, 1 modified). Nine foreign cases left two projects, and the three of 萬隆623 stay. A live first-parcel search for 大龍265-7, on a copy of the caches, returned the six again and added none. The payload changed in the two projects only: 大龍265-7 shows 核定日期 2012/04/26 (was 2026/11/10) and the figures of its own cases; 玉成253-1 shows 2022/01/04 from its own `10405042`, and 編號 522 has its case. The nodes without a city case are 3 now (編號 2, 10, 635). The daily refresh applies the rule at its end, to at most ten cases. Evidence before the change: M9, M12 |
| **An application under review replaces the approved figures on the rewards card** (step 5k) | archived | 2026-12-23 | code and payload `d638231`, archived as `2026-12-23-approved-case-supplies-card` (1 requirement added to `taipei-implementation-data`). 21 rewards cards and 19 implementation cards changed, as measured before; no date and no node changed. 文德232 shows F 4,965.93 of the approved `10311011`. 5 rewards cards and 2 implementation cards still read an application, because no other case has figures. In 5 projects the approved case has one field only (基地面積), so the 執行情形 card is short: 信義38, 福和472-1, 市府426, 復興65, 懷生475 |
| **M6 fix 1** (step 5l) — add the 原 parcels of the anchor 案名 to `own_parcels` | archived | 2026-12-23 | code `6a15738`, archived as `2026-12-23-former-parcels-are-own` (1 requirement added, 1 modified). The effect differs from M6 (2026-11-30), and the difference is explained: 4 projects get one parcel each and not 8, because two hold theirs in the 地號 cell already and two name a parcel of another section; and 5 held cases pass now, not 6. The sixth, `09611281` of 萬隆623, fails the count rule since 519地號等56筆 is a project of its own again (see "Ledger entry 3"). No refused case starts to pass, no payload value changed, and the live search of the four parcels found nothing new. Not covered: a former count. 龍泉217-7 is named 原217-6地號等20筆, and its 概要 `10112091` (20筆) is still refused, because 20 is not in the counts of the unit |
| **S5** — does the orphan name branch adopt the gate rule? | archived | 2026-12-23 | S5-2 (the user's word of 2026-12-23): code and payload `71a4bdf`, archived as `2026-12-23-orphan-branch-gate-rule` (2 requirements modified). The gate rule draws 15 more cases in 12 projects, no drawn case goes, and 5 names stay refused. Measurements: M4, M10, M12 |
| **S3** — does the offer step adopt the gate rule? | closed | 2026-12-23 | S3-1, keep (the user's word of 2026-12-23): no code changes. The two expected test failures of the offer step (華中247, 吳興163-2) name the decision and its date in `tests/test_membership_verdict.py` (`71a4bdf`). Measurements: M7, M9, M10, M12 |
| **N4** — overrides for the hand-checked links | closed | 2026-12-23 | three entries in `data/twur_overrides.json` (`fb4e201`): 南港520-2 (view/62), 敦化449-12 (view/809), 大龍15 (view/23). Each passed the parcel check: 18 of 18, 24 of 25 (one digit differs, 449-4 against 449-14) and 7 of 7 parcels, every gazette row of the three projects has its date on the page (view/23 also states a first change of 94.06.27, which no gazette row carries), and the page names a case of the project. Claude did this check on 2026-12-23; no person has looked at the three pages yet. The 7筆 cache of 大龍15, its former identity, was linked to the same page. `unattached_overrides` reports none |
| **N5** — re-measure after each step | closed | 2026-12-23 | second run after N4 (`scripts/temp_unjoined_projects.py`, output outside the repository): 3 construction-stage projects with no view id, the three Class C rows with no known page (12 on 2026-11-26, 6 on 2026-12-13). 31 unjoined projects with a live city case (7 stranded); 656 of 681 projects have a national link. 9 overrides, 3 of them from N4. See "N5 second measurement" |
| **Part labels and second land cores in a case name** (step 7f) — `(成功段區域住宅棟)`, `(甲區段)(A1基地)` | archived | 2026-12-23 | code and payload `e4e9a36`, archived as `2026-12-23-match-part-labelled-cases` (3 requirements added). 編號 2 and 編號 10 hold their three cases each, their flags and six loose nodes are gone, and no gazette row is without a case now. Measured on all 1,457 rows: no other row changed. The badges and the callout boxes name the part (`[成功段住宅棟]`, `[A1基地]`). A second land core is not solved here: every case that the 5 projects (中正446-1, 中正44, 成功三3, 玉成545, 公訓360) HOLD starts with the project's own core, but three cases that start with a second core are held by no project (see step 5i) |
| **Callout boxes of later records** — a changed value showed no box | closed | 2026-12-23 | found in step 7f, repaired in `5edd613`. From `59b9087` (2026-11-13) the viewer forgot the last values at every node. 679 boxes became 962; 283 records in 212 projects show their change again |
| **Permit decisions with no city evidence** (step 5p) — six projects that the local data could not confirm | archived | 2026-12-23 | code and payload `290d2aa`, archived as `2026-12-23-permit-full-parcel-numbers` (1 requirement modified). All six permits are of another building: none names a parcel of its project. The city calls the ten cases approved and states no 開工 or 使照 date (`urotpe_api.md` §10.16). The match compared the 母號 only, so 233-2 and 233 counted as one parcel. It compares the full number now. Permits 334 → 331, undecided 6 → 3, confirmed by a portal date 305 → 310 with none lost. Four projects left 已完工: 南港379-1, 雙連208, 金華455-3, 天山121 (completed 356 → 352). 南港384, 大龍265-7 and 公訓360 got their own permit; 石潭479 has none now |
| **Permits later than both portals** (step 5o) — a use permit of another day moved the completion date | archived | 2026-12-23 | code `769b0cb`, archived as `2026-12-23-completion-date-both-portals` (1 requirement modified). When the city and the national portal state the same 使照 day, the dashboard uses that day. A permit of another day is then not a completion date. Only the 5 named projects changed. 福和165 14.78 → 9.46 years, 石潭479 12.20 → 6.07, 南港384 5.69 → 4.36, 大龍265-7 18.91 → 5.31, 公訓360 12.49 → 5.40. The median total time went from 7.23 to 7.18 years; 356 projects stay completed. The later permits are of other buildings: four share no full parcel number with the unit, and the permit of 福和165 lists the 26 parcels of 福和10-1. Projects whose portals disagree do not change |
| **Permits older than the approval** (step 5n) — a 使用執照 of an earlier building was shown as the project's own | archived | 2026-12-23 | code and payload `28e223c`, archived as `2026-12-23-permit-after-approval` (1 requirement added). A permit is a candidate only when it is not older than the first approval and its building licence is not of an earlier year than that approval or the city's own 建照 or 開工 date. Permits 382 → 334, ties 15 → 6, permits that a portal 使照 date confirms 298 → 305 with none lost. On the dashboard: completed 403 → 356 (59.2% → 52.3%), original households in unfinished projects 10,218 → 11,655, their public land 145,872 → 219,200 ㎡. Left as they are: 7 permits that differ from both portals, and 3 on one parcel that no city date can check (南港379-1, 雙連208, 金華455-3) |
| **Units with parcels in two sections** (step 5i) — a 地號 cell with land in two sections | archived | 2026-12-23 | code and payload `959d0fe`, archived as `2026-12-23-parcels-of-own-section` (1 requirement added, 1 modified). Each second-section parcel of the 8 projects was asked live under its right section: 126 searches, 126 answers, no missed case that was not known (`11310203` is on the review list), so the second section is not searched. The parcel list holds the first section only. Six rows changed (編號 284; 872, 615, 295; 824; 745), 550-2, 262 and 564 came back, and 中正446-1 (approved in 2024) lost a permit of 2007 of another building. The three cases that start with a second core join nothing: `11412065` is a unit of its own under review (input of O5 and O6), `10002011` (概要 of 2011) lapsed, `09703171` (概要 of 2008) was rejected. That decision is Claude's, from the evidence (`design.md` D3); `docs/portals/urotpe_api.md` §10.15 |
| **O10 step 3** (step 19, the fix) — the gap note of `docs/release-diff.html` | archived | 2026-12-23 | code `b8168e3`, archived as `2026-12-23-gap-note-one-key` (1 requirement added). Both sides use the report's own record identity. Checked with the real gazette of 2026-11-12 and the payload of `a17a880`, with the archive as it was that day: 2 projects made by recovery and 2 rows joined, equal to the difference (+2 projects, +4 records); the old rule named 652. With today's archive the report reads two of the four rows itself, and the note states the one project that recovery does not explain. The published page shows no note now, because its payload has no recovered row |
| **O1** (step 9) — identity ledger and `project_uid` | archived | 2026-12-23 | code `8dbb412`, archived as `2026-12-23-identity-ledger` (new spec `renewal-unit-identity`, 6 requirements). The user's word of 2026-12-23 for O1, O2 and O3, on branch `identity-ledger`. `urtpe/identity.py`, `urtpe/identity_store.py`, `scripts/identity_ledger.py`. The key is the land core of the 案名 plus the approval date: over four gazettes it lost no record, and the 地號 cell lost 10 records and three whole families. The O-D2 rule decides 1,422 of the 1,457 records; 35 go to a person. Tried on the payload of `959d0fe` with a temporary ledger: 661 projects get one uid, 10 get one with records left over, 10 wait for a person. No payload field, no live entry |
| **O2** (step 10) — keep `case_id` per application; flag the four conflicts | archived | 2026-12-23 | code `9d93749`, archived as `2026-12-23-application-identity` (4 requirements added to `renewal-unit-identity`). Measured on the 3,670 rows of the district pages of that day: `case_id` with the case name is one value for each row, the same four ids conflict, and 316 names stand under two or more ids. The payload holds two of the eight conflicting cases under another id with the exact name (`11510011`, `11510015`); the A基地 pairing (`11510014`) needs a person. No id is corrected (O-D3). `urtpe/applications.py`; nothing calls it before O6. **Known limit, settled on 2026-12-24 by `pending-dataset` (O6):** when the city corrects a conflicting id, the ledger member of the old id is reported as lost with the names now under the OLD id, which is the other case; the report does not say that the exact name now stands under a new id |
| **O3** (step 11) — keep meeting-label rows out of project counts | archived | 2026-12-23 | code `7c2408f`, archived as `2026-12-23-meeting-label-rows` (2 requirements added to `renewal-unit-identity`). Measured on the 3,670 rows of the district pages of that day: the three labels are the only ones, and nine real cases have no land core either, so the rule reads the whole name. The parting gives 3,667 applications, nine of them for a person, and three labels left out. The identity ledger refuses a label |
| **O5** (step 12) — match an application to a unit | archived | 2026-12-24 | code `e2c4ac1`, archived as `2026-12-24-application-to-unit` (4 requirements added to `renewal-unit-identity`, 1 modified). The user's word of 2026-12-24 for O5, O6 and O7, on branch `pending-applications`. Policy `application` of `membership_verdict` and `urtpe/pending.py`. On the 3,670 rows of that day: 2,097 applications in one project, 24 for a person, 1,546 pending in 1,071 units (472 with a case under review), 24 pairs that are possibly the same unit. The draft of all projects leaves 28 approvals to a person and not 35. The golden table is `tests/test_application_units.py` |
| **O6** (step 13) — separate pending dataset | archived | 2026-12-24 | code `5181b0e`, archived as `2026-12-24-pending-dataset` (new spec `pending-dataset` with 6 requirements, 1 of `renewal-unit-identity` modified). `scripts/pending_applications.py read` and `build`, run by a person, write only under `pending/` (git-ignored, own lock). The first build, from the reading of 2026-12-24: 3,667 applications, 621 under review, 1,070 pending units (one fewer than O5 measured: 仁愛段四小段114 is printed with 台北市 three times). The known limit of O2 is settled: a corrected number is reported with the number that the exact name has now |
| **O7** (step 15) — prove on the nine matched units | archived | 2026-12-24 | code `d6bd789`, archived as `2026-12-24-draft-named-units` (1 requirement added to `renewal-unit-identity`, 1 modified). The live identity ledger has its first 23 entries, signed `happypig`: 18 approvals and 38 applications of nine units. The user decided the five cases that the rule left open (`11509011`, `11509014`, `11509015`, `11510016`, `11505026`). `identity_ledger.py status`: 9 projects with one uid and no conflict. Evidence: `docs/inspections/identity-draft-2026-12-24/`. A draft of all projects waits for the next ingest, which joins 萬隆519 and 萬隆623 |
| **O9 part 1** (step 14) — a daily local run of the pending lane | archived | 2026-12-25 | the user's word of 2026-12-24 (O-D8); code `8161191`, archived as `2026-12-25-pending-daily-run` (4 requirements added to `pending-dataset` and 3 modified, 2 added to `cycle-status-page`). `scripts/pending_applications.py daily` and `urtpe/pending_daily.py`; the task `urtpe-pending`, daily at 03:00. **The first scheduled run, 2026-12-25 at 03:00:** exit 0 in 37 seconds, 3,670 rows, no change since the reading of 2026-12-24 07:33; it built the dataset, because the identity ledger had changed, and the status page shows it. The review after four weeks is a row of its own ("Interval of the pending lane") |
| **A15** (step 8c) — one full city refresh by hand | closed | 2026-12-25 | `docs/inspections/full-refresh-2026-12-25/` (README and the list of the 115 changed projects). **10,463 requests in 4.0 hours**, 1.37 s each, no failed project; 204 projects were asked twice after three stops, so one pass without a stop needs about 8,050 requests and 3.1 hours. **Payload before and after:** 67 of 681 projects changed at a portal (city 65, national 16), 16 filled a gap of ours, 31 changed only by our derivation, one was a correction (吳興163-2). **Change rate:** dates and status text of 19 of the 527 projects last asked on 2026-11-06 (3.6% in 49 days, about 2.1% in 28 days); permit data of 50 projects, a backlog of unknown age. No project and no case is gone. Published as `bb1a789`; `check_deploy.py` read all 12 artifacts fresh on 2026-12-25. No job and no script changed, so the ETL document rule is met |
| **O4** (step 17) — the shared parts of the viewer | closed | 2026-12-25 | Part III, O4; the design, §7. `viewer/ui.js` holds `escapeHtml`, `districtColor`, `renderWindowedList` and `filterDropdowns`; `index.html` loads it before `app.js` with the same `?v=`, `deploy.json` names it, and both Node harnesses run the scripts that the page names. `tests/test_viewer_ui.py`. Compared with the commit before: header, filters, 36 states of the list and the detail of all 681 projects are equal. `dashboard.js` keeps its own copies. Merged and pushed as `ee13529`; `check_deploy.py` read all 14 artifacts fresh on 2026-12-25 |
| **Version of the viewer scripts** — `?v=` in `viewer/index.html` does not follow the script | closed | 2026-12-25 | Before: `_asset_version` (`urtpe/viewer.py`) hashed the date and the two counts only, so `app.js` and the payload changed several times on 2026-12-23 under one `?v=`. Now the scripts and styles of both pages share a version that follows their content, and the payload keeps its own. `python -m urtpe.viewer` writes it without a pipeline run. `tests/test_viewer_consistency.py` compares the committed pages with the committed scripts, so a sweep rebuild leaves both pages as they are (A11). Merged and pushed as `ee13529`. Known limit: the site also keeps `index.html` itself for 10 minutes (`Cache-Control: max-age=600`), so a reader can see the old page, with the old scripts, for that time |
| **O12** (step 21) — the change boxes of the history graph; change `connect-change-boxes` | archived | 2026-12-25 | code `c674dc2`, archived as `2026-12-25-connect-change-boxes` (1 requirement added to `viewer-graph-layout`, 1 modified there and 1 in `history-graph`). the user's points of 2026-12-24 and the word of 2026-12-25; Part III, O12. Measured in Chrome on the 681 projects, before and after: lines that can be seen 0 and 964 of 964; lines that end at their node 540 and 964; projects with a cut-off label 92 and 0 (75 and 0 with the web font); boxes with sections side by side 0 and 38 of 38. Of the 44 nodes with sections, 6 draw no box, because they repeat the values of the node before. The text is larger in 653 projects and smaller in 4, by 10% at most. The list, the filters, the table and every label and value are equal to `main`. On the public page since 2026-12-25 (`ee13529`); with the payload of that day 967 of 967 lines, no cut-off label, and 40 of 40 boxes |

---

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

## Decisions to make

| # | Question | Recommendation | Status |
|---|---|---|---|
| U-D1 | May a scheduled coordinator initiate ingestion after hash acquisition? | yes, through an OpenSpec change and all existing gates | **ratified 2026-11-22** |
| U-D2 | Does the first coordinator stop before git publication? | **A: generate and stop first** | **ratified 2026-11-22** |
| U-D3 | If automatic publication is later approved, who owns `release-diff.html`? | one cycle owner; serialize or supersede the report-only publisher | **ratified 2026-11-22** |
| U-D4 | Should city-only refresh have its own cadence? | measure the need separately; do not couple it to PDF ingestion | **ratified 2026-11-22** |
| U-D5 | Should a diagnostic agent receive a failure bundle? | only after deterministic logs prove a triage need | **ratified 2026-11-22** |
| U-D6 | What happens to the `urtpe-nightly-sweep` task until A8 lands (U9)? | keep it running. Nights with no candidate exit at once and write nothing. Land A8 before about 2026-11-28, when the 2026-11-14 probes leave the 14-day window. Other options: pause it, or keep it and add a check step after its rebuild. | **decided 2026-11-22: keep it running.** The user said "start A8, keep the sweep running". |
| U-D7 | Do the two pollers run daily instead of weekly? | yes, after A3. They write nothing under `data/`. `publish_release_diff.py` strips its stamp and exits 0 when the report is unchanged. Not read: `check_tree()`. | **decided 2026-11-23: daily.** The pollers run daily inside the cycle. The cycle (`urtpe-cycle`) runs at 04:00, after a sweep window of 00:30 to 03:30. The user first chose 06:00 and then moved the cycle to 04:00. `urtpe-poll` is disabled, not deleted. |
| U-D8 | Does the national sweep stay its own task, or join the A4 coordinator? | stay its own task until A8 is done and A4 is proven. Both would write the same cache. | **decided 2026-11-23: its own task.** The cycle checks the lock first and stops with exit 5 recorded if a writer holds it. |
| U-D9 | Is `refresh_whole_corpus.py` scheduled? | no. Run it on demand. A schedule needs its own OpenSpec change, a window outside 02:00–05:00, a start after ingest, and an explicit checkpoint reset. | **decided 2026-12-25: no.** No scheduled refresh of the whole corpus; U-D14 is the answer. The tool stays for a run by hand |
| U-D10 | After a productive sweep night, who publishes the two rebuilt payload files (`data/projects.json`, `viewer/projects.data.js`)? | the sweep hands them to `publish_emission.py`, triggered by its own `rebuild: ok`; the sweep gains no publisher of its own (see U10) | **decided 2026-11-29** (the user's word to proceed; two sub-choices reviewed the same day: a failed publication shows as a failed run, exit 1; the mode refuses when it cannot count the links added); A9 archived 2026-11-29; `--publish` added to the Windows task the same day |
| U-D11 | Where does the person see the night's sweep result? | the existing cycle status page reads the newest `sweep_runs.jsonl` records, read-only (see U11) | **decided 2026-11-29** (the user's word to log it and open the change) |
| U-D12 | Must a sweep-made or gazette-made move of a pinned count of the live payload stop the next ingest? | no: validate by a differential check, invariants, frozen-fixture counts and, for a sweep, an explained-diff guard in the publisher; no person re-pins (see U12) | **decided 2026-11-29** (the user accepted the recommendation: no stop for sweep- or gazette-made drift; four layers, no re-pin by a person; and, the same day, option A: the explained-diff guard may stay closed after a refusal until a person commits or reverts the extra change) |
| U-D13 | When do the scheduled jobs run? | one after the other, each 30 minutes after the limit of the one before it: cycle daily 00:30 (2 h), pending lane daily 03:00 (10 min), national sweep weekly on Wednesday 03:30 (to 05:30), because the city uploads most gazettes on a Tuesday afternoon and the cycle ingests them that night. A start 30 minutes after a start would let a gazette night meet the next job. It replaces the times in U-D7; U-D8 stays. | **decided 2026-12-24** |
| U-D14 | In which rhythm is every project asked again? | each project at least once in 28 days: about 29 projects a night on the six nights without a sweep, at 03:30, one hour at most; first the projects whose status changed in `pending/changes.jsonl`, then those asked longest ago. No scheduled whole-corpus run, which also answers U-D9. Fix the numbers after 8c. | **decided 2026-12-25: yes**, with 30 minutes at most and not one hour. Each project at least once in 28 days, about 29 projects a night, at 03:30 on the six nights without a sweep. The same day, on the design: the first nights ask more (about 70) so that the first round keeps the 28 days; the job stops when `main` holds unpushed work of somebody else; 8d is a change of its own |
| D11 | Does S1's own-parcel form adopt the count rule? | **A** | **decided 2026-11-15: A.** Implemented 2026-11-24 (`d11-search-guard-count-rule`; see Part II). |
| S3/S5 | Does S5 adopt the gate rule? | measure first (M4), then decide | **decided 2026-12-23** by the user's word: S5-2 (the gate rule) and S3-1 (keep). Before that, on 2026-11-15: measure first; M4, M10 and M12 are the measurements. |
| F8-C | Remove a cross-listed case from the wrong holder? | wait for D11 and the S3/S5 choice | **decided 2026-12-23** by the user's word: end the wait of 2026-11-15, remove the nine foreign holdings and add the two own cases of 玉成253-1. The rule is in the status register (step 5j). |
| O-D1 | Where does the identity ledger live, and who may append? | a separate append-only file with the correction ledger's rules (keyed on land core and date, never on 編號 or `case_id` alone) | **ratified 2026-11-22** |
| O-D2 | What evidence assigns a record to a `project_uid`? | the `membership_verdict` land-core rule, the same district, and manual review for every ambiguous match (O5 measured one) | **ratified 2026-11-22** |
| O-D3 | Does any of the four conflicting IDs get a ledger correction? | no. Record the evidence; let the city correct its own ID | **ratified 2026-11-22** |
| O-D4 | Do the approved lane and the pending lane fail independently (O9)? | yes. A pending-lane failure stops that lane only. The old pending file stays and is marked stale with its observation time. | **ratified 2026-11-22** |
| O-D5 | Where does the pending lane write? | its own output tree with its own lock. It reads `data/projects.json` at one named revision and never writes `data/`. | **ratified 2026-11-22** |
| O-D6 | Does the district crawl have its own cadence? | yes. This answers U-D4 for the pending lane. Decide the interval after the change rate is measured. | **ratified 2026-11-22** |
| O-D7 | Where does the original value of a patched field live (O11)? | a sidecar keyed by land core and approval date, written at apply time. It does not rewrite `projects.json`. | **ratified 2026-11-22** |
| O-D8 | Is O9 one change? | no. Part 1 (step 14) is a daily local run: read, compare, build, record. Part 2 (step 14b) is the publication, and it runs with O8. O8 may start after part 1. | **decided 2026-12-24** |
| O-D9 | Is gen-2 a page of its own (O8)? | the design of 2026-12-24 first proposed a page of its own. The user did not accept it: applications and approvals share the existing viewer, with one list, one graph, one detail and one filter bar. An application looks different (dashed, violet), and a pending application never reads as an approval. | **decided 2026-12-24** |
| O-D10 | Which file holds an application, and who publishes it (O9 part 2)? | an application without an approval: a file of its own, published each day by the pending lane. An application of a project with approvals: in the project, published with the gazette. | **decided 2026-12-24** |
| O-D11 | Which units get a UID now (O1)? | the approved projects: all that the existing rule can draft (664 on that day), appended by the user. The 472 units under review: in a step of their own after 14b (step 22). The doubtful ones wait for a person. | **decided 2026-12-24** |
| O-D12 | What does a reader see first (O8)? | the projects and the units under review, the newest date first; the 608 other units are one click away. A project stands at its latest approval. A unit stands at the application date that the kind in the case name selects: 申請計畫日期 for 事業計畫 and 併送, 申請權變日期 for 權利變換, 申請概要日期 for 事業概要. The names of applicants are printed as the city prints them. | **decided 2026-12-24**, the date rule 2026-12-25 |
| O-D13 | Where do the 7 cases stand that the 審議平台 shows as withdrawn or rejected, while the list of the city says 審議中 (O8)? | they stay under 審議中, with a warning in the row and in the detail. The list is the source of this group. | **decided 2026-12-25** |
| O-D14 | What is the key of an application (O2, O14)? | the case number and the 行政區, in place of the case number and the case name. | **decided 2026-12-25** |
| O-D15 | How is the publication of O-D10 built (step 14b)? | the daily file first, with all applications (parts A and B). The payload fields (part C) are decided after one gazette with it; if they come, the newer reading wins, and there is no snapshot file. The 審議平台 is asked about 68 times a day, each case once in seven days. One unattended commit each good day, also without a change. Only the public switch waits for step 24. The tests come first in each part. The sentence of the about page is in the design of the change. | **decided 2026-12-25** |
| O-D16 | Does an application join a project when it names a parcel of the project and declares another count (O15)? | yes, by a person's entry in the identity ledger, and each one shows a notice that says how strong the evidence is. The history of a unit must show all its cases, also the ones before a change of its boundary. It holds for the 38 cases of another applicant and for the 22 of the same applicant. The placement rule does not change. | **decided 2026-12-29** |
| N-D1 | Does the sweep read every result page, and raise the probe limit of 8? | yes: read pages until one is empty, keep the limit per run, and probe the results whose list title names the parcel first (without the screen, paging fixes none of the five). The spec fixes only the default of 8. | **decided 2026-11-26** by the user's word: one OpenSpec change for N-D1 and N-D2, proceed. The change is `twur-sweep-coverage`. |
| N-D2 | May a title with no 等N筆 match by section and parcel alone? | yes, but only when the page text outside the title also names the parcel, and only for the whole parcel (a sibling such as 51-3 never matches 51-13). The count check already skips when a side has no count. | **decided 2026-11-26**, with N-D1. |
| N-D3 | Does a shared city case id count as identity evidence for a title that fails only on the count? | measure first (N5, after N1, N2 and N4). A shared id can come from a sibling project (§39), so never alone. | **decided 2026-12-23** by the user's word: no: N3 is not built. The state is in the status register. |
| N-D4 | Do the nine Class A and Class B links (5 + 4) go in `twur_overrides.json` now, before any code change? | only after a parcel-level check of each. Four need it (see N4). The three Class C rows have no link to record. | **decided 2026-12-23** by the user's word: yes, for the rows that pass the parcel check. The state is in the status register. |

*Replaced on 2026-12-14: see the status register. The paragraph below is dated; U-D7 and U-D8
were decided on 2026-11-23.*

**Ratified 2026-11-22.** The user chose "Ratify recommendations" for the 12 rows above that read
"ratified": the recommendation column of U-D1 to U-D5 and O-D1 to O-D7 is now the decision.
The user also gave a standing word to run Parts I to III in the order of the Order table,
one OpenSpec change in flight at a time, with the test-first gate. Limits that stay:

- Nothing is committed, pushed or published without a separate word (U-D2 = A).
- Rows added 2026-11-22 (U9, A8, U-D6 to U-D9) are outside this word. A8 does not widen A1.
  The user gave a separate word for A8 ("start A8") and for U-D6 ("keep the sweep running").
  U-D7, U-D8 and U-D9 are still proposed. Each one waits for the user.
- Part IV rows (steps 7a to 7e, N1 to N5, N-D1 to N-D4, added 2026-11-26) are outside this word.
  Each decision and each OpenSpec change waits for a separate word. N4 also writes tracked
  configuration (`data/twur_overrides.json`).
- U-D3 leaves "serialize or supersede" to the change that implements it.
- U-D4 and U-D5 ratify "measure first" and "only after logs prove a need". They defer A6 and A7.
- **S3/S5 is not ratified.** It stays open and moved to an architecture exploration of the
  seven checkers (S1 to S7). F8-C still waits for it.

---

## Where each Part lives

This board was split on 2026-11-29 because one file was too large to read in one call.
Text is unchanged; only the file changed. References such as "see Part II" or
"Current boundary after A4" resolve through this table.

| Part | Items | File |
|---|---|---|
| header, order, status register, decisions | all | this file |
| I — deterministic update cycle | U1–U12, A1–A11, U-D1–U-D12 | `optimization-part1.md` |
| II — gen-1 membership | M1–M12, D11 | this file |
| III — gen-2 viewer | O1–O15, O-D1–O-D16 | `optimization-part3.md` |
| IV — national-portal coverage | N1–N5, N-D1–N-D4 | this file |
| appendix, corrections, provenance | — | `optimization-part3.md` |

---

## Part II — Gen-1 membership: measurements after decisions D11 and S3/S5 (M1–M12)

These measurements concern the gen-1 membership rules, not the district-page source.
They moved here from `docs/inspections/inspection-batchF.md` without content changes. Their D11,
S3/S5 and F8 decisions belong to the Batch F membership work. They are not gen-2
implementation decisions.

*Replaced on 2026-12-14: see the status register. D11 is archived; the next paragraph has the
implementation.*

**Decided 2026-11-15: D11 = A** (S1's own-parcel form adopts the count rule). The change
opens on the user's word (not yet opened). Also decided the same day: **S3/S5 —
measure first** (below); **F8 option C waits** for D11 and S3/S5; the three read-only
measurements below were ordered.

**D11 implemented 2026-11-24** (openspec `d11-search-guard-count-rule`, opened at the
user's word that day). The guard's own-parcel form now reads the gate's count rule;
a failing count reads `count_refused`. Measured before the code, offline:
of the 62 frozen pairs, 54 are the own-parcel form and 8 are the stem form (all 8
held-here cross-listings, which stay — F8-C still waits). The golden table's S1
column moved by exactly 65 pairs, all accept→refuse; S2/S3/S4/S5 untouched; the three
tier-1 hand-checked units keep all their cases accepted. `search_taipei_cases_api`
gained `own_counts` and `land_core`; both production callers pass them. No cache and
no payload moved: no fresh discovery has run since F3, and a refresh appends and never
removes (the held-here pair 臨沂412 `10205151` stays in its cache). The 62-pair fixture
stays frozen at 62; its test now also pins the post-D11 verdicts (54 refused, 8 stem
admitted).

### Measurements M1–M4 ordered with those decisions (2026-11-15, all read-only)

**M1. The other 46 held-by-no-project pairs (33 projects).** Every one of the 46 names
starts at a different parcel than its unit's and carries a different count; none is the
unit's own parcel with the unit's count. Pattern: a same-section neighbour (`正義段三小段-418等10`
vs `419等9`, 3 cases; `大安段一小段-421等16` vs `427等17`; `臨沂363等28` vs `403等25`), or a
far larger or smaller unit (`永昌段四小段-46-4等117` vs `48等133` and `48等160`, 3 cases;
`虎林38等138` vs `376等48`). A name's parcel can sit inside a unit that later grew, so a
predecessor is possible (the 華興8 shape), but nothing in a name tells which. The hand
sample **does not support admitting them as a group**; D2's "leave them out" stands.
Each one would need its view page (or a user's look) to judge.

**M2. Ids beyond a stem's held min and max (F4's lower bound).** The population is **not
small**: 8,975 ids over all 10 digits of each held stem (7,932 distinct, 674 projects), or
**1,937** (1,903 distinct, 665 projects) for only the id just below the lowest and just
above the highest digit. The "about 60 requests" in the question was wrong. A pilot of
**40 adjacent ids** (the first 40 by project name, **not a random sample**) found: 37 name
no case, 3 name a case in another district, **0 accepted**. The full adjacent probe is
about 32 minutes at one request a second; it was **not run**.

**M3. The 4 nameless orphans have one cause.** The orphan branch reads the case name from
`search_rejected`, then `candidate_names`, never `case_case_names` or the header. All 4
have a name in `case_case_names`: `11412011` (南港玉成段二小段-166, its own unit's B區),
`09210151` (文山萬隆段二小段-463, its own unit's A區, view-verified), and `10203261` /
`10203262` under **玉成段二小段-253-1**, which are the `166地號等12筆` cases (held and badged
by project 166; listed under 253-1 too, F8's "not established" pair, now established as the
stem-rule cross-listing). A name fallback would draw nodes for `11412011` and `09210151`
(2 new nodes) and give `10203261/2` under 253-1 the "未達相似度門檻" flag instead of a silent
empty orphan (2 new flags). Not applied.
*Corrected 2026-12-23 (step 5h): applied. The two own cases join the gazette row of their approval, not two new
nodes, because every reader of a name now sees the header's name, not only the orphan branch.*

**M4. S5 adopting the gate rule (the dry run you chose).** Over the 529 named,
not-view-verified orphans on the payload: S5 accepts 505, both refuse 12, and **S5 refuses
but the gate accepts 12**. Those 12 are exactly: the 7 F7-admitted cases, 華中247's
`09305080`, 吳興163-2's 3 cases (`09102222`, `10103231`, `11510019`) and 臨沂412's `10010221`.
So the effect would be 12 orphan flags cleared and **12 orphan nodes drawn** (24 flags
become 12); nothing else moves. Caveats: the dry run uses the cache's land core, not the
anchor record's built core; it covers S5 only, not S3 (the offer step); a node's
"ghost" status is a viewer judgement, since each name carries a stage and a track.

**M5. Does the city's 完整街廓 block data help the S3/S5 choice? (2026-11-30, read-only,
`docs/portals/urotpe_api.md` §10.)** The city publishes 534 完整街廓 units with their
parcels (`api/Case` `CaseMode`, `api/Ward`). Tested on the drifted M4 cases:

| Project (title parcel) | Case-name parcel | Block of title parcel | Block of case-name parcel | In the project's own parcels? |
|---|---|---|---|---|
| 華中段一小段 247 (`09305080`) | 201-2, 352 | 089113 | 201-2 none; 352 089113 | yes, both |
| 吳興段二小段 163-2 (3 cases) | 247 | 091601 | 091601 | yes |
| 臨沂段三小段 412 (`10010221`) | 414 | none | 091211, 100202 | yes |

- **The block never contradicts these cases, and cannot confirm them.** 089113, 091601 and
  091211 are 089/091 市府劃定 renewal areas over many street blocks, and a shared area does not
  show a shared unit (§10.3: 98 of 173 projects in such areas share theirs). For 臨沂 the title
  parcel has no block.
- **What resolves them is already in the payload.** Each case-name parcel is in the project's
  own gazette parcel list. S1, S2 and S4 accept on that test; S3 and S5 refuse only because
  they get no parcel list. So the S5 choice stays the gate rule (own parcel plus count), as M4
  measured. External block data does not decide it.
- **Where block data could help later.** (1) A missing parcel list: a 自行劃定 完整街廓 unit's
  list matches its project exactly for 23 of 47 projects, and fills a declared-count gap for 1
  (§10.6). (2) A refusal guard after S5 adopts the gate rule: a case parcel in a *different*
  block refutes a similar name. None of the 12 M4 cases is such a case. (3) The S3 offer step,
  where a unit-sized 自行劃定 unit names the owner of a drifted id (the 雅祥段一小段 599/614 pair
  share unit 102610 and are told apart by parcel). Its hit rate in S3 is not measured.

Effect on the board: none. M5 adds no decision and opens no change; S3/S5 stays open.

**M6. A renamed unit loses its former-parcel cases at the next §8 gate (2026-11-30, offline,
read-only).** Found on 萬隆段二小段-623. The city merged the unit's parcels and retitled it
"623地號1筆(原519地號等23筆)", so the project id moved from `519地號等23筆` to `623地號等1筆`
(`data/project_aliases.json`). Its three 519 cases (09611281, 10303241, 10303242) came in
through the national view page's 相關連結 while the land core was still 519. The cache now holds
`land_core` 623地號等1筆 and `own_parcels` `['623']`: the anchor's 地號 cell lists 623 only, and
the "原519" of the 案名 is not read. Run on the cache as it is now, `verify_view_verified_ids`
rejects all three (shape A, similarity 0.35). The next refresh (`urtpe/links.py:3014`) would move
them to `view_rejected` and drop them from `city_case_ids`. The offer step would find no owner,
because no cache holds the 519 core any more.

Which checkers read the unit's parcel list: S1 (the search guard, and the refresh's search list
`parcels_to_try`) and S2 (`_names_an_own_parcel_in_the_own_section`). S3 and S5 compare land cores
only, S4 reads the node's own parcels, S6 and S7 read dates and area words. So a fix to
`own_parcels` is an S1 + S2 change. It does not touch S3/S5.

| Measure, over 677 projects | Count |
|---|---:|
| Anchor text holds 原 at all (mostly a count, "(原N筆)") | 98 |
| Anchor names a 原 parcel | 11 (8 in the 案名, 3 in the 地號 cell only) |
| … a 原 parcel not already in `own_parcels` | 8 |
| Caches with view-verified ids, gate run again offline | 562 |
| **Caches the next refresh would cut** | **3 (5 ids)** |

| Project | Ids the next refresh would reject | Case name starts |
|---|---|---|
| 萬隆段二小段-623 | 09611281, 10303241, 10303242 | 519地號等56筆 / 等23筆 |
| 萬隆段二小段-461 | 09506160 | 468地號等58筆 |
| 華江段三小段-274 | 10104272 | 215-2地號等22筆 |

All three are units renamed after a parcel merger; the alias file marks their old ids orphaned.

| Candidate fix | Projects whose list grows | Parcels added | Latent rejections kept |
|---|---:|---:|---:|
| 1. Add the 原 parcels of the anchor 案名 | 8 | 9 | 5 of 5 |
| 2. Use the parcels of every member record | 58 | 459 | 5 of 5 |

Each added parcel is also one more city search in S1, so fix 1 does the same work with about 2%
of fix 2's extra parcels. A fix must keep the section with the parcel: 中正44's 原 parcel 224-1 is
in 臨沂段二小段, not in the unit's 中正段一小段.

Not measured: which new cases the wider S1 search would find with each fix, and whether any is a
neighbour's. `view_rejected` is empty on all three caches today, so no refresh has cut them yet.
Scripts: `measure_yuan_anchor.py`, `measure_latent_gate.py` (session scratchpad).

**Exposure: which runs would cut them (checked 2026-11-30).** Only `refresh_project`
(`urtpe/links.py:2511`) runs the gate. No scheduled task reaches these 3 caches today:

| Task | Reaches the gate for these 3? | Why |
|---|---|---|
| `urtpe-nightly-sweep` (00:30) | No | It never calls `refresh_project`. It selects only projects without a `twur` link (`fetch_remaining_national_portal.py:322`); all 3 have one (view/51, /153, /216). Its `--from-js --links` rebuild returns the cache as it is. |
| `urtpe-cycle` (04:00) | Not now | Its `refresh` step (`refresh_awaiting_caches.py`) runs only after a new gazette, and only on caches with a case awaiting approval. The dry run chose 90 candidates; none of the 3. |
| `urtpe-poll` | No | Disabled. |

The risk becomes real in two ways:

1. A hand run of a script that calls `refresh_project` on these caches:
   `refresh_whole_corpus.py`, `verify_view_verified_ids.py`, `refresh_rederive_pass.py`,
   `refresh_second_id_source.py`, `refresh_unplaced_by_cell_section.py`. Do not run one of
   these over the whole corpus before the fix, or check the 3 caches after it.
2. A new pending case on one of the 3 units (a new 變更 with an application date and no approval
   date). The cache then becomes a `refresh_awaiting_caches.py` candidate, and the next cycle
   after a new gazette cuts the ids.

**Is a different land core alone a risk? (checked 2026-11-30, offline).** All 722 view-verified
ids held in the caches, against their project's land core:

| Case land core against the project's | 原 in the names? | Ids | Passes the gate today because |
|---|---|---:|---|
| Same | — | 611 | same land core |
| Count differs only (185等21筆 against 185等23筆), ≥ 0.7 | no 原 | 55 | land core ≥ 0.7 |
| Section spelling only (河堤段五小段 against 河堤五小段), 0.95 | no 原 | 2 | land core ≥ 0.7 |
| First parcel differs, 0.45 | no 原 | 2 | own-parcel rule |
| First parcel differs, 0.45 | 原 names an area, not a parcel | 1 | own-parcel rule |
| Count differs only, ≥ 0.7 | 原 is a count, "(原N筆)" | 38 | land core ≥ 0.7 |
| Count differs only, ≥ 0.7 | 原 parcel | 3 | land core ≥ 0.7 |
| **Parcel and count differ, 0.35** | **原 parcel** | **5** | **nothing: the cases above** |
| No parcel in the name (4), or no city name held (1) | — | 5 | no evidence, so no rejection |

The three first-parcel cases are 華中247's `09305081` (A區) and `09407302` (B區), titled
"201-2、352地號等26筆", and 吳興163-2's `09102220`, titled "247地號等2筆(原吳興街二期整宅地區)".
Their title parcels are in the anchor's own 地號 cell, so the own-parcel rule
(`section8-gate-anchor-parcel-drift`) keeps them. A different land core is therefore not the risk.
The risk is a title parcel missing from `own_parcels`, and in our data that occurs only after a
renumbering or merger with "原…地號". The 5 ids above are the complete list of latent
rejections, and fix 1 covers all of them. Script: `measure_vv_landcore.py` (session scratchpad).

*Corrected 2026-12-23 (step 5l): fix 1 is applied (`former-parcels-are-own`). See the register for the difference
from this measurement.*

Effect on the board: none. M6 adds no decision and opens no change. A fix needs an openspec
change on the user's word, with a test first that shows the 5 rejections.

**M7. Agreement of S1, S2 and S3/S5 with each M6 fix (2026-11-30, offline, read-only).** Every
named case in the 677 caches, run through `membership_verdict` with the cache's land core and
counts. *Held* = in the project's `city_case_ids`; *rejected* = in its `search_rejected` and not
held. Fix 1 adds the 原 parcels of the anchor 案名 in the unit's own section (中正44's 原224-1 of
臨沂段二小段 is left out); fix 2 adds every member record's parcels. S3 and S5 share one policy.

| Group | Today | Fix 1 | Fix 2 |
|---|---:|---:|---:|
| Held (2,035): all three accept | 1,992 | 1,992 | 1,992 |
| Held: S1 + S2 accept, S3/S5 refuses | 22 | **28** | 29 |
| Held: S1 accepts only | 10 | 10 | 10 |
| Held: all three refuse | 11 | **5** | 4 |
| Rejected (1,059): all three refuse | 1,059 | 1,059 | 1,059 |

- Fix 1 moves 6 held cases to accept in S1 and S2: the 5 M6 ids and `09506161` (萬隆461's 468
  計畫 case). No rejected case starts to pass, so fix 1 adds no false accept.
  *Added 2026-12-25 (step 7h): this table reads only the names in a project's own cache. On all names of the city, fix 2 lets in
  four cases of a neighbour (福和10-1 for 福和165).*
- Fix 2 also moves `09608220` (犁和段一小段165, held by 犁和102). `urtpe/links.py:1502` names
  this case as a parcel that is *not* the unit's, but `data/project_aliases.json` maps
  `犁和165等20筆 → 犁和102等3筆`. Either the comment or the holding is wrong. Look at it before
  fix 2; fix 1 does not touch it. *Answered below: the holding is right.*
- S4 reads the node's own parcels, and S6 and S7 read no names, so neither fix changes them.
  S4 was not run here.

Disagreements left after fix 1:

| Group | Ids | Cases | Question it belongs to |
|---|---:|---|---|
| S1 + S2 accept, S3/S5 refuses | 28 | 華中247 ×7, 吳興163-2 ×6, renamed units ×6 (萬隆623 ×3, 萬隆461 ×2, 華江274), others ×9 (臨沂412 `10010221`, 潭美579-2, 光華508-6, 雙連197 ×2, 雙連407, 大安590, 金華455-3, 華興8) | S3/S5 |
| S1 accepts only (`stem` / `exact`) | 10 | 大龍265-7 ×6 (the over-attached link of `urotpe_api.md` §10.9), 玉成253-1, 興安628-1, 文林176 ×2 (`exact`, but the name is 振興段四小段176, another section) | F8-C (waits) |
| All refuse, still held | 5 | 臨沂412 `10205151` (D11 `count_refused`, held-here pair), 犁和102 ×2 (165), 玉成253-1 ×2 (166's A/B, M3) | cross-listings and history |

What this means for S3/S5:

- Fix 1 does not change S3/S5: both compare land cores only and never read `own_parcels`. It
  makes the gap more visible (22 → 28).
- If S5 adopts the gate rule (M4), S5 reads `own_parcels` and receives fix 1 with it. The 28
  become all-accept for S5, and the 1,059 rejected cases stay refused, because S2 refuses all of
  them.
- S3, the offer step, gives a rejected id to the one other cache whose land core matches. To use
  the gate rule it must run S2 against each candidate cache's `own_parcels`, and still refuse when
  two caches accept. How many offers that changes is not measured.
- Order: fix 1 first (small, no false accept, needed by both), then S5 on M4's evidence, then S3
  separately. Each step needs the user's word and its own openspec change.

**`09608220`: the holding is right, the comment is stale (checked 2026-11-30).** The case is
犁和102's own 擬訂 (recno 1351, "165地號等20筆", 2009). The city renamed the unit: its later case
names read "102地號(原165地號)等3筆(原20筆)" (`09608221`, `09608224`, `09608225`, `11507028`), and
the national page title reads "102地號等3筆(原165地號等20筆)". The ledger's `confirm_merge` entry
of 2026-11-13 (user-confirmed; commit `600442a`, with the three M6 units) says that 09608220 and
09608221 are consecutive filings of one unit.

| Date | Event | "09608220 is foreign" |
|---|---|---|
| 2026-11-03 | `reject-foreign-view-cases` rejects it from 犁和102 and offers it to 犁和165, then a separate project | true that day |
| 2026-11-13 | the ledger merges 犁和165 into 犁和102 | no longer true |
| 2026-11-15 | `section8-gate-anchor-parcel-drift` keeps it as the "same section, not an own parcel" example | stale |
| later | a11 sees it "rejected and held on purpose" and drops the invariant | seen, not resolved |

The stale claim is in four places: `urtpe/links.py:1502` (comment),
`openspec/specs/cache-freshness/spec.md:410` (scenario: "`165` is not one of the unit's own
parcels"), `tests/test_section8_anchor_parcel_drift.py:77` (docstring: "a neighbour's case"), and
the cache's `view_rejected["09608220"]` (shape A). The rule is not wrong: with `own_parcels`
`['102','159','161']`, a same-section name with another parcel is refused, and the frozen-input
test still checks that. Only the claim that the case is foreign is false.

So fix 2's one extra accept is correct, and the warning above is resolved. Fix 1 does not
accept it: the anchor (recno 528) is titled "102地號等3筆" with no 原. The sibling `09608222`
(165地號等17筆, 概要) is also the unit's; even fix 2 refuses it, because 17 is not in `own_counts`
`[3, 20]`. A correction needs a really foreign example in the four places and the `view_rejected`
record cleared; the spec text changes only through an openspec change.

Scripts: `measure_consistency.py`, `consistency_detail.py` (session scratchpad).

Effect on the board: none. M7 adds no decision and opens no change; S3/S5 stays open.

**M8. Do the city's 新舊地號 and 街廓/劃定 unit data help the S1–S7 decisions? (2026-11-30,
assessment from M5–M7 and `docs/portals/urotpe_api.md` §10.)** Mostly no. They are better used as
an independent audit than as a checker input.

*新舊地號 (old → new parcel numbers).* Every renumbering case found so far names its old parcel
in our own data: the 5 M6 ids in the anchor 案名 ("原…地號", fix 1), and `09608220` in a member
record (165, fix 2). An old→new table helps only where the city renumbered and printed no 原
anywhere; the M6 land-core check found no such case among the 722 view-verified ids. The
新舊地建號 page (`w2.land.gov.taipei`) is not reachable from this machine (TCP-blocked). No help
for S1–S7 now. Look again only if a future refusal shows a renumbering without 原.

*街廓 and 劃定 unit data.*

| Checker | Helps? | Why |
|---|---|---|
| S1 / S2 | No | Their open problem was missing own parcels; fix 1 solves it from our own data with no false accept (M7). |
| S3 / S5 | Not for the choice | All 28 disagreements go away if S5 adopts the gate rule with our own parcel lists (M4, M7). The unit listing (§10.9) only confirms 華中247 and 吳興163-2 afterwards. |
| S3 offer step | Possibly | When a rejected id matches two caches, a different unit or 完整街廓 block could rule one out (the 雅祥599/614 shape, M5). Not measured. |
| F8-C (S1 `stem` / `exact`) | Possibly | A different unit or block refutes a neighbour the stem rule admits. Of M7's 10 S1-only cases, the two 文林176 need no external data: their name is in another section (振興段). |
| S4 | No | It compares a node with its own record. |
| S6 / S7 | No | They read no names or parcels. A unit id would be a new kind of id evidence, close to N3, not a change to S6/S7. |

Limits that keep it a filter, not a rule: a shared unit or block proves nothing (71 of 207 units,
98 of 173 市府劃定 projects share theirs); only 250 of 677 projects reach a unit through the
suffix data, and the base ids were not swept; a rule would depend on a city service, live or as
a snapshot.

Recommendation: decide S1–S7 on our own data, in M7's order (fix 1, then S5 with the gate rule,
then S3). Use the city's unit and block data only (1) as an audit before each change lands —
every newly accepted case must lie in the same unit or block as its project, and a different one
flags a false accept — and (2) as a refute-only guard for S3 offers and F8-C, if those
measurements show a need.

**The audit, measured (2026-11-30).** Population: the 29 cases that fix 1 and S5-with-the-gate-
rule newly accept (the 28 of M7) plus fix 2's `09608220`. Control: the 1,059 rejected cases
(`search_rejected`, not held). Three tests, all read-only:

- **A. Parcel → 劃定 unit** (offline, `api/Ward`): the case's title parcels against every member
  record's parcels.
- **B. The city's case list per unit** (live, `Get_updcase_id.ashx` on 14 base ids, no errors,
  merged with the §10.8 suffix lists — the base call alone missed 15 cases that the city lists
  only under a suffix such as `R089113-01`).
- **C. Footprint overlap** (layer 12, the light-blue `R<unit>-NN` project footprints, 999 features
  from one WFS request in EPSG:3826): the share of the case's footprint inside the union of its
  project's other footprints, by point-in-polygon on a sample grid.

The UDDPlanMap colours (`Layer_Redevelop.json`): light blue `#6495ED` = layer 12, one project
inside a 市府劃定 area; blue `#0000FF` = layer 20 公告自劃單元 and orange `#FF7F00` = layer 30
核准自劃單元, each about one project (test A covers them through `api/Ward`); cyan = layer 57
併送案 (`#00ADCD`) and 50 已失效/廢止 (`#00FFFF`).

| Test | Audit (29) | Control (rejected) |
|---|---|---|
| A: same unit | 29 (26 only a 市府劃定 area; 3 a 自行劃定 unit: 犁和102 096601, 華興8 096809, 臨沂412 100202) | 575 of 1,059 (54%) |
| A: different unit | **0** | 171 |
| B: listed with the project's other cases | 26 | not run |
| B: different unit | **0** | — |
| B: not listed (臨沂412 `10010221`; 犁和102 `09608220`, 華興8 `09708111`) | 3, the 3 with a shared 自行劃定 unit in A | — |
| C: footprint share ≥ 0.9 | **14** (all 1.0) | 20 of 253 with both footprints (8%) |
| C: 0.01–0.9 | 0 | 16 |
| C: outside (0) | **0** | **217 (86%)** |
| C: no footprint (case or project) | 15 | 806 |

- No audit case is in a different unit or outside its project's footprint. The drift cases with
  a footprint (華中247, 吳興163-2, 萬隆623/461, 華江274, 金華455-3) all lie fully inside.
- The footprint is the sharp test: a shared 市府 area passes 54% of foreign cases, a shared
  footprint 8%. Its limit is coverage: 15 audit cases have no footprint, mostly 概要 filings
  (華中 `09305080`, 吳興 `09102222`) or cases outside a layer-12 area (臨沂412, 雙連197, 犁和102,
  華興8). The city draws footprints mainly for 計畫 and 權變 cases.
- The 20 foreign cases at ≥ 0.9 share one shape: one footprint holds several separate filings
  (正義段四小段115 with 131/132/133; 永昌142-1 with 河堤段四小段664, `R109208-04`), as
  `R089305-10` in `urotpe_api.md` §10.9. A full overlap is support, not proof.

So the audit has three tiers: **footprint outside the project's → stop**; same footprint →
support; same 市府 area only → no evidence. The footprints could also serve as a refute-only
guard for the S3 offer step and F8-C (a case outside a candidate's footprint rules it out); that
use is not measured. *Measured in M9: no use for S3; review evidence only for F8-C. "Stop" above
means stop and review: M9 found a true owner drawn outside its own footprint.* Scripts:
`audit_units.py`, `audit_footprints.py`; data `audit_unit_listing.json`, `footprints.json`
(session scratchpad).

Effect on the board: none. M8 adds no decision and opens no change; S3/S5 stays open.

**M9. The footprint guard on the S3 offer step and F8-C (2026-11-30, offline, read-only).** Guard
rule tested: rule out a candidate project when the case's layer-12 footprint lies fully outside
the union of that project's footprints; no footprint on either side = no evidence.

*S3 offer step.* Simulated with `membership_verdict(…, "offer")` against every other cache's land
core, with and without the guard. "Known owner" = another project holds the id.

*Corrected on 2026-12-13 (see M10). The figures below stay as measured. Two limits apply to them.
(1) "0 to two or more" holds when the candidate pool is the caches of payload projects. The real
offer step reads every cache directory (730 on 2026-12-13, 53 of them not payload projects), and
with that pool today's rule sends 3 ids to a dead cache and makes 7 ids ambiguous (over the
stress population and the real input together). (2)
`view_rejected` held 7 ids on 2026-11-30 and holds 11 on 2026-12-13.*

| Population | Ids | Offer today | With the guard | Known owner |
|---|---:|---|---|---|
| `view_rejected` (the real S3 input) | 7 | 6 to one project, 1 to none | no change | all 6 offers go to the owner |
| `search_rejected` (wider stress test) | 1,059 | 452 to one, 606 to none, **0 to two or more** | 1 offer lost | 446 go to the owner, **0 to a non-owner** |

- Nothing to fix: no id matches two candidates and no offer goes to a wrong project.
- One false refute, `10211142` of 市府段二小段-613. Its 擬訂 `10211141` is drawn in `R089318-03`;
  its 變更 `10211142`, same title 613地號等33筆, is drawn in `R109309-01`, about 100 m away. The
  city can draw a later filing of one project in another unit, so "outside" is not safe as an
  automatic refusal.
  *Corrected on 2026-12-16 (see M11): the 地籍圖 shows that `R109309-01` covers parcels 309–314,
  the land of `11410053`, and none of the 613 parcels. The city's case list links `10211142` to
  the wrong polygon; the project did not move. The conclusion stays: "outside" is not safe as an
  automatic refusal.*

*F8-C.* Ids held by two projects, or held where only S1 (`stem` / `exact`) accepts. The holder's
footprint comes from the cases on its own gazette nodes only (a first run that used all its
`city_case_ids` was circular: 265-7's footprint then contained the very ids under test).

| Holder | Ids | Outside | Inside | No footprint |
|---|---:|---:|---:|---:|
| Holds the id only at project level, not on its own nodes (suspect) | 13 | **4** (大龍265-7's 1090827x) | 1 (興安628-1 `09810242`, 0.95) | 8 (265-7's 1141101x, 玉成253-1 ×3, 253地號等9筆, 文林176 ×2) |
| Holds the id on its own node (true holder) | 8 | **0** | 4 (大龍265, 0.94–1.00) | 4 |

- The guard never rules out a true holder here, and flags 4 of the 13 suspect holdings, all the
  265-7 over-attachment. For 興安628-1 it supports keeping the case (a 628 → 628-1 predecessor
  the stem rule admits).
- A free payload signal does better: "held at project level only, not on any own node" marks the
  suspect side of every cross-listing above, with no city data. The footprint can confirm some of
  them but cannot reach 玉成 and 文林 (no footprint).

Conclusion: do not add the footprint guard to S3. For F8-C, base the rule on "project level only,
not on an own node", and use the footprint as review evidence, never as automatic removal (the
`10211142` shape). Script: `guard_offer_f8.py` (session scratchpad).

Effect on the board: none. M9 adds no decision and opens no change; F8-C still waits, S3/S5 stays
open.

*Added 2026-12-17: the F8-C signal counted over today's payload (offline, read-only).* Source:
`data/projects.json` at the working tree of 2026-12-17 (680 projects, 1,455 records; M10 used 677
and 1,453). "Held" follows `urotpe_api.md` §10.9: `links.taipei`, a node's `links.taipei`, or
`links.orphan_nodes[].case_id`. Script: `f8c_count.py` (session scratchpad, not kept).

| Population | Holdings | Single holder | Held by 2+ projects |
|---|---:|---:|---:|
| Held with no gazette-node link (project level and orphan nodes) | 549 | 536 | 13 |
| Held at project level only (orphan nodes excluded) | 29 | 22 | 7 |

- 12 ids are held by 2+ projects. In 11 of them one holder links the id on a node and the other
  does not (the suspect shape above). In 1 no holder links it on a node.
- The five drifted M4 orphans (華中247 `09305080`; 吳興163-2 `09102222`, `10103231`, `11510019`;
  臨沂412 `10010221`) each have one holder, at project level only, with no orphan node. None is in
  a cross-listed population.
- So the signal "project level only, not on an own node" is safe for F8-C only with a second-holder
  test. Without it the rule reaches 22 single-holder true owners, the five drifted orphans among
  them, and 536 if an orphan-node holding counts as "no own node" (S5 adopts those on purpose).
- Rule wording for the Decisions table: *remove an id from a holder only when another project also
  holds it and the holder has no own node for it.* The board text says "cross-listed case" already;
  the rule text should say this explicitly.
- Not checked: whether M9's own count treated an orphan-node holding as an own node (it decides
  22 against 536 for the broad reading). This counts who a rule would reach, not what it would
  remove.

**M10. The S3 and S5 options, measured on today's payload (2026-12-13, offline, read-only).**
Source: the payload of the 2026-11-25 gazette (`data/projects.json` at `0642958`: 1,453 records,
677 projects) and the 730 directories of `data/.link_cache/`. 53 of these are not payload
projects. Scripts: `measure_s3s5.py`, `s5_rules.py`, `measure_s3_strict.py`, `measure_s2_strict.py`
and `measure_followup.py` (session scratchpad, not kept). No request, no cache write. M10 answers
M7's open question for S3 ("how many offers that changes is not measured") and corrects M9 (see
the note in M9).

Terms. *Today's rule*: the `offer` and `orphan_name` policies, the land core against one core at
0.7. *Gate rule*: `membership_verdict(…, "gate")` with a full `Unit` (land core, own parcels, own
counts), as S2 uses it. *Exact parcel only*: the gate rule without the stem branch of
`_parcel_rule`; the case name must name an own parcel by its exact token.

*What each site decides.*

| | S5, the orphan name branch | S3, the offer step (`offer_rejected_ids`) |
|---|---|---|
| Input | a held case with a name that no gazette node anchors and that is not view-verified | a view-rejected id that looks for its owner |
| Accept | draws an orphan node in the Viewer | appends the id to another cache's `city_case_ids` and fetches its milestones |
| Refuse | puts the flag 孤兒案件未達相似度門檻 on the anchor record | no move |
| Writes the cache? | no | yes, append-only |
| Cost of a wrong accept | a foreign node on the graph until the next emission | a foreign case in a cache until a person removes it |
| Call site today | `membership_verdict(name, Unit(core), "orphan_name")`: no parcels, no counts | `membership_verdict(name, Unit(core), "offer")` over every cache directory with a land core |

So S3 and S5 are two decisions, and their answers can differ.

*S5.*

| Orphan ids | Count |
|---|---:|
| all | 541 |
| view-verified (S5 is not asked) | 9 |
| no name (S5 is not asked) | 3 |
| **named: S5 decides** | **529** |
| accepted by every rule | 505 |
| refused today, accepted by the gate rule | **12** |
| refused by every rule | 12 |
| accepted today, refused by the gate rule | 0 |
| more accepts with M6 fix 1 | 0 |

- These are M4's 12 cases again, on today's payload. The refusal flags go from 24 to 12.
- All 12 name an own parcel by the exact token. None needs the stem branch, so the gate rule
  and the exact-parcel rule give the same result here.
- M8's audit lists 10 of the 12 with their project's other cases. Two (`10010221` 臨沂412,
  `09708111` 華興8) share only a 自行劃定 unit. They are the weakest two.
- M7's group of 28 is a count over the policy. The S5 site sees 12 of them, because it decides
  only named ids that no node anchors and that are not view-verified. So M6 fix 1 does not have
  to come first.

What the Viewer would draw (the ghost-node question that F1 left open):

| Case | Project | Filing | Schedule |
|---|---|---|---|
| `09305080` | 華中247 | 擬訂 事業概要 | 已失效 |
| `09102222` | 吳興163-2 | 擬訂 事業概要 | 已核准 |
| `10103231` | 吳興163-2 | 變更(第二次) 事業計畫、權利變換 | 自行撤回 |
| `11510019` | 吳興163-2 | 變更(第三次) 事業計畫、權利變換 | 審查中 |
| `10010221` | 臨沂412 | 擬訂 事業概要 | 已核准 |
| `09506191` | 潭美579-2 | 擬訂 事業概要 | — |
| `09808102` | 光華508-6 | 擬訂 事業計畫 | 自行撤回 |
| `09410261`, `09611191` | 雙連197 | 擬訂 事業概要 (two filings) | — |
| `09803212` | 雙連407 | 擬訂 事業概要 | — |
| `09705021` | 大安590 | 擬訂 事業概要 | — |
| `09708111` | 華興8 | 擬訂 事業計畫 | 自行撤回 |

8 are 事業概要 filings, 3 are withdrawn, 1 is under review and 1 has expired. None is a new
approval. The Viewer already draws 505 orphan nodes through this branch.

*S3, the real input.* `view_rejected` holds 11 ids. Under all three rules each goes to a cache
that already holds it, so no S3 rule changes a cache today. One of the 11, `09608220`, goes to
`信義區-犁和段一小段-165地號等20筆`, the old cache of a unit that the ledger merged into 犁和102 on
2026-11-13. It is not a payload project (see "The candidate pool" below).

*S3, a stress population.* The `search_rejected` ids that the source cache does not hold (M9's
method, with payload caches as sources and as candidates). Distinct ids, with (source, id) rows
in brackets:

| Result | Today's rule | Gate rule | Exact parcel only |
|---|---:|---:|---:|
| no owner found | 298 (606) | 292 (595) | 292 (595) |
| one owner, which holds the id | 231 (447) | 231 (432) | 235 (456) |
| one owner, no cache holds the id | 4 (6) | 6 (8) | 6 (8) |
| two or more owners (no offer) | 0 | **4 (24)** | 0 |
| one owner, a wrong one | 0 | 0 | 0 |
| total | 533 (1,059) | 533 (1,059) | 533 (1,059) |

- **The gate rule makes 4 ids ambiguous.** They are the four 南港段一小段 531地號等2筆 cases
  (`09606050`, `10301282`, `10907301`, `10907302`). Unit 531-4 also accepts them, because the
  stem branch of `_parcel_rule` lets own parcel 531-4 admit the name "531地". The count is 2 on
  both sides. Today's rule sends these ids to the right owner (531).
- Without the stem branch the ambiguity goes. On S2 that variant changes 0 of the 2,035 held
  named cases (1,332 held, 703 view-verified).
- Both new rules give 6 more ids an offer: `09410261`, `09611191`, `09705021` and `09803212` go
  to the unit that holds them. `10211301` (168-3地號等35筆) goes to 166-2, whose held case reads
  "166-2(原168-3)地號等34筆(原35筆)" and has the next id. `09112270` (508地號等11筆, 概要) goes to
  金華455-3, whose held cases read "(原508地號等11筆)". From our own data both read as the unit's
  own filings; they were not read live.

*The candidate pool, a separate S3 defect.* `offer_rejected_ids` reads every cache directory
with a land core, and 53 of the 730 are not payload projects. Measured over the stress population
and the real input together:

| Result with the real pool (730) | Ids | With a pool of payload projects only |
|---|---:|---|
| one offer, to a dead cache that holds the id | 3: `11301311` (正義段四小段-243地號等24筆), `11008201` (仁愛段一小段-85地號等5筆), `09608220` (犁和段一小段-165地號等20筆) | no offer |
| two or more, only because a dead cache also matches | 5: `10703311`, `10703312`, `10703313` (玉成段三小段-545), `09303020` (大龍段二小段-15), `11306071` (橋北段一小段-463-7) | one offer, to a payload cache that already holds the id |
| two or more, only because a dead cache also matches | 2: `09206051`, `10303242` | no offer |

- The harm: the source records an adoption (`adopted_by`) by a project that the payload does not
  have, and a future append goes to a cache that no project reads.
- With a payload-only pool, no id gets a new append: the 5 single offers go to a cache that
  already holds the id.
- This is not a fix only. The requirement "A rejected view-verified id is offered to its own
  project" (`openspec/specs/cache-freshness/spec.md:461`) defines ambiguity over "other caches".
  A pool change is a MODIFIED requirement that carries its 4 scenarios and its body.

*Options for S5.*

| | S5-1 Keep | S5-2 Gate rule | S5-3 Exact parcel only |
|---|---|---|---|
| Effect today | none | +12 orphan nodes; flags 24 → 12 | the same as S5-2 |
| One rule with S2? | no | **yes** | no, unless S2 also changes |
| Risk | none | a future name that matches only through the stem branch can be drawn (display only) | none known |
| Cons | 12 filings of the right unit stay flags; 2 xfails stay; F1 stays open for S5 | inherits the stem branch | a new predicate; a third rule, or a change to S2 |

*Options for S3.*

| | S3-1 Keep | S3-2 Gate rule | S3-3 Exact parcel only |
|---|---|---|---|
| Effect on the real input | none | none | none |
| Stress population | — | +6 ids offered; **4 ids lose a correct offer** | +6 ids offered; 0 lost |
| Wrong owner | 0 | 0 | 0 |
| Pros | no risk; cache writes stay narrow | one rule with S2 | finds the owner of a drifted id |
| Cons | a drifted id (the 華中247 shape) finds no owner; 2 xfails stay | loses correct offers | a new predicate; it needs the parcels and counts of each candidate cache |

The pool change is independent of all three options.

*Rules for any option that moves a site.*

1. Wire the call site. Both sites pass `Unit(core)` only, so a changed policy with an unchanged
   site changes nothing in production. The tier-1 test passes a full `Unit`, so it turns green
   anyway: a false green. Add a site-level test, for example that the emission draws 華中247's
   `09305080` node.
2. Get the parcels and the counts at the site. S5: `own_parcels_of(anchor_record)` and
   `own_counts_of(project)`. S3: each candidate cache's `own_parcels` and `own_counts`.
3. Do not remove the stem branch inside `_parcel_rule` or `_case_name_carries_parcel`. S1 shares
   them, and F8-C still waits. An exact-parcel rule needs its own predicate.
4. Remove the strict xfail marks first (2 for S5, 2 for S3), before the code change. Otherwise
   they turn to XPASS and fail the suite. Change the xfail count in `AGENTS.md`.
5. Take the change to the golden table from the frozen fixture, not from today's payload, as
   D11 did ("the S1 column moved by exactly 65 pairs").
6. Commit the code, rebuild the payload and publish it in one sitting, before 00:30. Otherwise the
   next productive sweep rebuilds the orphan nodes, the A11 explained-diff guard refuses and stays
   closed, and the next gazette stops at `dirty_tree`.

*Recommendation (not a decision).*

1. **S5: S5-2.** It shares one rule with S2 and draws 12 filings of the right unit. The audit
   found none in another unit, and none needs the stem branch. Choose S5-1 if you want no
   non-gazette nodes beyond the 505 that the Viewer draws now.
2. **S3: S3-1.** Record its two xfails as a decided exception. Today S3 gains nothing, and the
   gate rule loses 4 correct offers. Reopen S3 when a real view-rejected id finds no owner. Then
   move S2, S3 and S5 together to the exact-parcel rule (it moves 0 S2 cases today).
3. **The candidate pool: an OpenSpec change, low priority.** It creates no new membership today
   and closes the dead-cache path.
4. **F8-C:** after these, base it on M9's signal (a case held at project level only, not on an
   own node).

Effect on the board: M10 adds no decision and opens no change. It adds one open item, the S3
offer pool, to the status register.

**M11. Does the city link each case to the right footprint? A small check on the cases of M8 and
M9 (2026-12-16, read-only).** M8 Test C and M9 put a case on the map in two steps: the city's case
list (`Get_updcase_id.ashx`) names the layer-12 polygon of the case, and the check treats that
polygon as the case's land. `10211142` showed that the first step can be wrong. M11 measures how
often, on the cases that M8 and M9 used.

Method. Inputs fetched again, all read-only: the 1,011 layer-12 polygons of
`Taipei:uro-redevelop-ALL-5` (946 ids), the case list of every one of the 946 ids (one call per
second, 0 errors), and the 地籍圖 `Taipei:LAND-ALL-TWD97` of the 7 sections involved. Population:
the M8 Test C rule and the M9 F8-C rule, run again on today's caches, plus M9's S3 refute: 54
(project, case) pairs (M8 28, M9 F8-C 25, M9 S3 1). M8 had 29 pairs on 2026-11-30; the caches
changed after that. For each pair: take the parcels that the case title names, and test whether
they lie inside each polygon that the city lists for the case (the mean of the parcel's outer-ring
vertices inside the polygon). Scripts: `m10_fetch.py`, `m10_check.py`, `m10_diag.py` (session
scratchpad, not kept).

| Result (per case–polygon pair) | Pairs |
|---|---:|
| The city lists the case under no polygon (cannot test; no footprint in M8 and M9 either) | 25 |
| The polygon covers the title parcels | 16 |
| Split zones: the title names two parcels, each zone polygon covers one (華中247, `R089113-02..06`; `-01` covers both) | 4 |
| Renumbered: the title parcel no longer exists or moved, but its sub-parcels or its new number lie in the polygon | 8 |
| **Wrong polygon** | **1** |

The 8 renumbered pairs, read by hand:
- 萬隆 (6 pairs, `R089801-01/-02/-10`): parcels 468 and 519 are gone from the 地籍圖. Their
  sub-parcels (468-1, 468-2, 519-2, 519-3) lie inside, and so do 461 and 623, the new land cores.
- 華江274 (`10104272`, `R089104-06`): the polygon covers only parcel 274, the new number of the
  old 215-2 (M6).
- 興安628-1 (`09810242`, `R089810-01`): the polygon covers 628-2, 637, 637-1~3 and three more,
  not parcel 628. The case is the only one on that polygon's list. The likely reason: 628 was split
  after the filing, and the city drew the polygon on the new parcels.

The 1 wrong pair is `10211142` under `R109309-01`. The case title is 市府段二小段613地號等33筆.
Parcel 613 lies only in `R089318-03`, the polygon of the 擬訂 `10211141`. `R109309-01` covers
parcels 309–314, the land of the other case on its list (`11410053`, 310地號等36筆). So the city's
list links the 613 變更 to the wrong polygon; the project did not move. This is an inference from
the 地籍圖 and the titles; the city does not state it.

Conclusions.
1. Of the 29 testable pairs, the city links 28 correctly. The one wrong link is the known
   `10211142`. The footprints that M8 Test C and the M9 F8-C rows used are correct, so their
   figures stand.
2. M9's reading of `10211142` is corrected (see the note in M9).
3. Rule for a reviewer who uses a footprint: test the case-title parcels against the 地籍圖 first.
   When the title parcel is gone, test its sub-parcels or its new number. A plain
   "parcel inside polygon" test flags 8 correct pairs here.
4. Limits: this is the sample of M8 and M9, not the city's error rate over all case lists (the full
   sweep). The 地籍圖 is today's; the renumbering is read from sub-parcels and new numbers, not from
   an official old-to-new record (`w2.land.gov.taipei` is still blocked from this machine).

Effect on the board: none. M11 adds no decision and opens no change.

**M12. S3, S5 and F8-C after the parcel searches (2026-12-23, offline, read-only).** Source: the
payload of 2026-12-23 after the live round of step 5f (681 projects, 1,457 records) and the caches
behind it. Scripts: `s5.py`, `s5b.py` (session scratchpad, not kept).

*S5.* The refusal flags are 27 (24 before the round). The three new ones are cases that the round
joined under an old first parcel: `10211301` (振興166-2), `09908061` (雙連689) and `09112270`
(金華455-3). The gate rule accepts all three by an own parcel, so S5-2 now draws **15** cases (M10: 12)
and still refuses 12. No id of the 15 is held by a second project.

*S3.* M10 found one gain of the new rules that is more than a repeat: an offer for two ids that no
cache held, `10211301` and `09112270`. The parcel search has now joined both to their projects. The
cost that M10 measured (the gate rule makes 4 correct offers ambiguous) was not measured again. The
argument for S3-1 is stronger.

*F8-C.* 12 ids are held by two projects. The rule on this board ("another project also holds the id,
and the holder has no own node for it") reaches 13 holdings. In 4 of them the case belongs there:

| Holding | Name fits the holder (gate rule) | On the holder's national page | The board's rule | With the two tests |
|---|---|---|---|---|
| 大龍265-7: `10908271`–`10908274`, `11411016`, `11411017` | no | no | remove | remove |
| 玉成253-1: `10203261`, `10203262`, `10405043` | no | no | remove | remove |
| 玉成253地號等9筆: `10405043` | yes | no | **remove (wrong)** | keep |
| 萬隆519: `10303241`, `10303242` | yes | yes | **remove (wrong)** | keep |
| 萬隆623: `09611281` | no | yes | **remove (wrong)** | keep |

- `10405043` is on no node of either holder, so the board's rule removes it from both projects.
- The two tests are: the case name does not fit the holder under the gate rule, and the holder's
  national page does not name the case. With them the rule removes 9 holdings and keeps the 4.
- The wrong holdings do visible harm: they set 25 of the 31 project dates of 大龍265-7, and
  `10203261` and `10203262` set 10 of the 21 dates of 玉成253-1. `10405043` sets the other 11, so no date of that card is its own. `keep-latest-case-date` does not
  correct this, because the later date of a foreign case still wins.
- F8-C does not need the S3/S5 choice: no S5 case is held twice, and S3-1 changes nothing.
- A parcel search is not evidence of membership here. The parcels of 265-7 return the neighbour's six
  cases (`urotpe_api.md` §10.11), and those of 玉成166 do not return two of its own (§10.13). A search of
  parcel 265 does not help either (read live 2026-12-23): it returns the six and also `09603210`, the 概要
  of 265-7 itself. The name does separate them: under the gate rule each of the 11 cases on 265-7's list
  fits one of the two projects and not the other (5 fit 265-7, 6 fit 265).
- **A removal alone does not last.** The guard of the first-parcel search accepts the six by its stem form
  (searched parcel 265-7, name 265) and does not compare the count there. The same guarded search, run live on
  2026-12-23, keeps all six, and the refresh adds every kept case that the list does not hold. So F8-C must
  also stop such a case at the search, or record it as refused.
- The harm on 265-7's card in full: 核定日期 reads 2026/11/10 (own cases: 2012/04/26), 建照核發日期 reads
  2022/01/04 (own: 2008/10/22), and the implementation and rewards cards both read the neighbour's
  `10908271`.

*Recommendation (not a decision).* S5: S5-2. S3: S3-1. F8-C: end the wait, and open its own change with
the two tests above and a rule that keeps a removed case out at the next search. Do F8-C before S5: it corrects
dates and figures that a reader sees now.

Effect on the board: M12 adds no decision and opens no change. It updates the rows S3, S5 and F8-C of
the status register, and F8-C is a step of its own since the review of 2026-12-23 (step 5j).
*Corrected 2026-12-23 (step 5j): applied. The removal is recorded on the project, so the search guard keeps its
stem form and a later search does not add the nine again.*

---

## Part IV — Gen-1 national-portal coverage: construction-stage projects with no twur view id (N1–N5)

**Why this part exists.** A project whose city case reads 施工中 or 已完工 has an approved
plan, so the national portal (twur) should list it. 13 such projects had no twur view id in
the table of 2026-11-26. This part records why, and what would fix it. The measurement changed no code,
no cache and no payload. The ledger, `twur_overrides.json` and `.link_cache/` were not
written.

**Source.** `docs/inspections/unjoined-projects-2026-11-26.md`, a frozen copy of the table that
`scripts/temp_unjoined_projects.py` writes to the paste pad `docs/temp_unjoined_projects.md`
(regenerated 2026-11-26): 56 projects with a live city case and no view id, 7
stranded. 13 of the 56 hold a 施工中 or 已完工 case. One of the 13 (萬華段一小段-519-2) is a
stale cache directory: the project is now `萬大段一小段-519-2`, joined, view/294. That leaves
12.

### Measurement (2026-11-26, live reads of twur; the scratch script is not kept)

For each of the 12 I read every page of the twur section search (`city_id=2`), fetched every
result page, and compared the city case ids on the page with the ids in our cache. I then ran
the sweep's own matcher, `view_page_matches`, on each page that shared an id.

| Class | Projects | Result |
|---|---|---|
| **A. twur has it; the sweep missed it** | 南港段一小段 366, 384, 412-2, 527, 560 | The page is on **search page 2** (view/81, 82, 93, 69, 38). `search_portal` sends `page=1`. The strict matcher accepts all five. Each page shares one case id with our cache. |
| **B. twur has a page; the matcher rejects it** | 寶清段一小段 51-13 | view/239. The title has **no 等N筆** (`…51-13地號土地…`). `parse_name_id` returns empty, so the matcher rejects it whatever count it is given. Both city cases match ours. |
| | 南港段一小段 520-2 | view/62. Title 等16筆, our count 18. Shares `09407071`. |
| | 敦化段二小段 449-12 | view/809. Title 等25筆, our count 28. Shares `10209291`. |
| | 大龍段二小段 15 | view/23. Title 等7筆, our count 2. Shares `09303021`. |
| **C. Not found by title search** | 榮星段六小段 657, 犁和段二小段 261-4, 大安段三小段 243 | No search page shares a case id with our cache. Tried: the 小段, the 段, the parcel alone, a combined form, and 犁/型 for the one with the rare character. twur holds 犁和段 一小段 and 三小段, but no 二小段. |

**What the three mechanisms are.**

1. **Pagination (Class A).** The sweep reads `page=1` and probes at most 8 results
   (`DEFAULT_MAX_PROBE = 8`, `scripts/fetch_remaining_national_portal.py:85`). 南港段一小段
   has 18 results over two pages. The no-match ledger probed 8 ids on 2026-11-14 and recorded
   a miss.
2. **A title with no count (Class B, one project).** The matcher already says an absent count
   skips the count check (spec `fetch-remaining-portal`, "Absent count skips the count
   check"). The parser fails earlier, before the count is read.
3. **Count drift (Class B, three projects).** The existing open lever, "§12 count
   normalization" (`docs/portals/facts_2_portals.md`).

**What is not proven.**

- **Class B are candidates, not confirmed matches.** A shared case id can come from a sibling
  project: view pages carry cases of their neighbours, and §39 (`reject-foreign-view-cases`)
  exists for that. The 大龍段二小段 gap (7 against 2) is large and may be a merged or earlier
  unit. Each of the three count-drift rows needs a parcel-level comparison.
- **Class C is "not found by title search", not "twur does not have it".** The portal list
  is WAF-capped, so a zero is weak evidence. The ledger's `twur_class` for the three is
  `mixed/other` (榮星), `has-approved` (犁和) and `mixed/other` (大安段). `has-approved` means
  a city case reads 業經核定, which the spec calls recoverable: the portal page should exist.
  The ledger holds no "recoverable" word of its own for these rows. No other source was tried.
- **Class A is solid.** The strict matcher passes and a case id is shared. I did not compare
  parcel lists.
- **Not measured:** the other 43 unjoined projects without a construction-stage case. Class A
  and B may explain some of them too. A 南港段一小段 search returns 18 results, and the
  table lists 9 projects of that section.

*Replaced on 2026-12-14: see the status register. The sweep did not fail the same way: after N1
and N2 it linked all five Class A rows and 寶清51-13 (see "N5 first measurement").*

**The sweep will fail the same way again.** The ledger entries of 2026-11-14 expire after 14
days (spec `fetch-remaining-portal`, "Re-probe TTL"), about 2026-11-28. A real crawl then
runs, reads page 1, and records the same misses. `sweep_runs.jsonl` shows 49 candidates
skipped on every night since 2026-11-22 and 1 processed on 2026-11-26 (updated 0). Those 49
are the ones that wait for the TTL.

**This is a delay, not a loss, and no step here beats the date.** A recorded miss costs one
re-probe 14 days later. It does not remove a link or change the payload. N1 and N2 need an
OpenSpec change with test-first, so they cannot land by 2026-11-28. N4 does not stop the sweep:
the sweep script has no reference to overrides (search, 2026-11-26), so it still probes and
records misses for an overridden project. The only lever before the date is U-D6 (pause the
sweep), and this part does not recommend it. The priority stays P2 for that reason.

### N1 — the sweep reads every result page

**The gap.** `search_portal` (`scripts/fetch_remaining_national_portal.py:350`) requests
`page=1` and stops. Class A is five projects. The spec requires the probe limit to default to
8 and says nothing about the page count.

**Proposed form.** Read pages 1, 2, … until one holds no new view id, and probe the results
whose list title names the section and whole parcel first. **The screen is required, not an
optional saving.** A list page holds 10 results; 南港 has 18, so the five Class A pages are
results 11 to 18, and the probe limit of 8 fetches only the first 8. Measured 2026-11-26:
reading both pages without a screen reaches 0 of the 5; reading both and screening the list
titles reaches 5 of 5, one hit each. The list anchor carries the title in `title='…'`, in
single quotes. Some titles are cut short (view/58, view/38), so a list title only orders the
probes and never decides a match. The probes themselves have no delay in the sweep (it waits
60 to 180 s between projects); an earlier version of this text said "the same 1.5 s delay as
the probes use", which was wrong. The change waits 1.5 s between list pages only.

**Form: OpenSpec change.** It modifies the requirement "Configurable view-probe breadth":
the delta must carry all three of its scenarios and the requirement body, because the
archive guard does not protect the prose (see the openspec notes in `AGENTS.md`). Test-first:
a fake search with two pages, a match on page 2, and a ledger check that an exhausted search
records the right `view_ids_checked`.

**Time bound.** More pages mean more requests per candidate. The sweep already stops at its
`--deadline` (`is_past_deadline`, `fetch_remaining_national_portal.py:690` and `:743`), and it
writes each negative at once (design D3). So extra page reads cannot run into the 04:00 cycle.
They can only cut the number of candidates processed per night. Add one test: a deadline that
passes between two pages stops the crawl and records only the finished candidates.

**Check before and after.** Re-run the Class A rows with `--dry-run`. All five should reach
their view id. The no-match ledger must drop those five entries. Run this check **before** the
N4 entries for those five rows exist. After an override, the check no longer shows what N1 did.

### N2 — a title with no 等N筆 can still match

**The gap.** `view_page_matches` parses the title with `parse_name_id`, which needs the
`地號等N筆` form. A single-parcel title (`…51-13地號土地…`) parses to empty and the page is
rejected.

**Proposed form.** When the parse is empty, fall back to a whole-parcel title test: the section
directly followed by the parcel and then `地號`, and no count after it. Accept it only then, and
only when the page text outside the title also names the parcel. This is narrower than dropping
the parse. It touches one function. The same title test orders the probes in N1, so the two
items share one helper.

**Found while building it.** The existing body check runs on the whole page, so the page's own
`<title>` satisfies it. For a countless title the condition "the body also names the parcel"
(N-D2) was empty. The change adds a real one: the parcel must appear outside `<title>` and the
meta tags. view/239 names `51-13地號` 7 times there. The evidence is weak, because the page
heading repeats the case name.

**Risk.** A looser parse can admit a sibling. 寶清段一小段 has 51-3, 51-13 and 51-17 as
separate units (view/170, 239, 204). The fallback must compare the full normalized parcel,
not a prefix. Add those three as a golden table.

**Form: OpenSpec change** (modifies "Strict view-page identity match"; carry its scenarios).
Test-first.

### N1 and N2 result (2026-11-26)

**State.** OpenSpec change `twur-sweep-coverage` (proposal, spec delta over three requirements of
`fetch-remaining-portal`, design, tasks), implemented in `scripts/fetch_remaining_national_portal.py`.
Committed as `f13b998` and archived on 2026-11-29 (`2026-11-29-twur-sweep-coverage`; its three
MODIFIED requirements are synced into `openspec/specs/fetch-remaining-portal/spec.md`: 13 scenarios
added, none removed). The nightly task runs the script from the working tree.

**Tests.** 57 new cases in `tests/test_sweep_coverage.py`, written first. On the old code 42 failed,
each for the stated reason (a missing helper, no paging, no ordering, no countless rule). 15 passed:
guards that already held, such as the sibling rejections. The four older sweep test files are
unchanged and pass. The full suite: 1,871 collected, no failure, 1 skip and 4 xfails (the named ones in
`AGENTS.md`).

**Live check** (read-only, the default probe limit of 8, candidate tuples taken from the payload;
nothing was written):

| Candidate | Result | Probed | Requests |
|---|---|---:|---:|
| 南港段一小段 366, 384, 412-2, 527, 560 | view/81, 82, 93, 69, 38 (all five) | 1 each | 3 each |
| 寶清段一小段 51-13 (no count in the title) | view/239 | 1 | 2 |
| 寶清段一小段 51-3 and 51-17 (siblings) | view/170 and view/204, each only its own | 1 each | 2 each |
| 南港段一小段 520-2 (control: title 等16筆, our count 18) | miss, as before | 8 | 10 |

This is the check that N1 asked for before any N4 entry exists. It ran on 2026-11-26, so the five
Class A rows may now get overrides (N4) without confusing the measurement.

*Replaced on 2026-12-14: see the status register. The sweep linked the six projects, and N5's
first measurement ran on 2026-12-13.*

**What the check did not show.** These projects are still unlinked in the cache. Each is in the
no-match ledger from 2026-11-14, and the sweep skips a ledger entry until its 14-day TTL ends
(about 2026-11-28). The sweep will link them at the first run after that, if the new code is in
the working tree. Clearing the ledger entries earlier is a separate decision and was not done.
N5's first measurement (7d) must wait for that run. The control row shows that the count-drift
rows are not fixed: that is N3 and N4.

### N3 — a shared city case id as identity evidence

**The gap.** Three Class B rows fail only on the count. Each page shares a city case id with
our cache. The matcher ignores case ids.

**Proposed form.** Treat a shared case id as corroboration for a count mismatch, never as the
only evidence: the section and the first parcel must still agree. A page then becomes a
candidate with a flag, and a person confirms it through N4.

**Why wait.** A shared case id is weak evidence. Three things bound it:

1. **§39 (`reject-foreign-view-cases`).** View pages carry cases of their neighbours, so a
   shared id can come from a sibling. N3 must not weaken that rule.
2. **§12 count normalization** (`docs/portals/facts_2_portals.md`). It is the open lever for
   count drift, and N3 would be a second answer to the same problem. Decide which one stays.
3. **The N5 numbers.** After N1, N2 and N4 the three count-drift rows may be settled by hand.
   Then N3 has nothing to fix today.

**Not shown:** that N3 is a *membership* rule in the Part II sense. D11 is implemented
(2026-11-24) and M4 is measured, so neither blocks N3 now. The open Part II gate is the S3/S5
choice. `view_page_matches` matches a twur page to a project by title and body. Nothing in
this board puts it among the seven checkers S1 to S7. If the S3/S5 exploration says it is one,
N3 also waits for that choice. Until then, the dependency in the order table is conditional.

N3 needs a golden table over the three rows. 大龍段二小段 `等7筆` against `等2筆` is the case
that decides whether the rule is safe.

**Form: OpenSpec change**, after N5. Recommendation: **do not start it first.** N1 and N2 are
narrower and fix six of the 12.

### N4 — record the hand-checked links as overrides

**The mechanism.** `data/twur_overrides.json` is tracked configuration. Discovery reads it
last in the chain (`urtpe/links.py:2185`), and it survives a `--fresh` run. An entry needs a
view id and its evidence fields; a record without evidence is dropped and reported.

**Proposed form.** After a parcel-level check of each link, add an entry for it. The five
Class A rows need the least: the strict matcher already accepted them. The four count-drift
and no-count rows need a person to compare parcels first. This is data entry. It changes no
code, and it fixes **nine** of the 12 now, before N1 to N3 land: 5 Class A rows and 4 Class B
rows. The three Class C rows have no known view page, so there is no link to record.

**Limit.** An override is correct for today's dataset and does not fix the search. The next
unseen project with the same shape misses again. N1 and N2 fix the cause; N4 fixes the
instances. Do both.

**Three traps.**

1. **The key is `project_id`, and it churns.** An entry is keyed on `project_id`
   (`urtpe/links.py:773` and `:2272`). About 11% of multi-record families have moved their id
   (`AGENTS.md`). The 萬華段 to 萬大段 rename in this part's own data is the shape. An entry
   whose id no longer exists is an orphan. `unattached_overrides` reports orphans
   (`urtpe/links.py:2220`, called at `:4904`). Write the entries right after an ingest, not
   before one, and check the report after every ingest.
2. **The sweep ignores overrides.** It keeps probing and recording misses for an overridden
   project (see "This is a delay, not a loss"). An override changes the Viewer link at the
   next rebuild. It does not clear the ledger entry.
3. **The unjoined table may still list the project.** `scripts/temp_unjoined_projects.py`
   reads the raw `twur_view_id` of each `result.json` (line 71). The override fills the
   discovery result and the cache read, not necessarily that file. **Not tested:** what the
   table shows after an override. N5 must count overridden projects in their own column and
   must not read "still listed" as "still broken".

**Order.** Run the N1 dry-run check on the five Class A rows first (see N1), then enter those
five. The four Class B rows can be entered at any time after their parcel check.

**Form: data entry in a tracked file**, one commit, no OpenSpec change. State: see the status
register. It needs the user's word, because it writes configuration that decides which view page the Viewer
links.

### N5 — re-measure after each step

N5 is a read-only measurement, not an item that changes anything. It runs twice:

1. **First (step 7d), after N1, N2 and N4.** Its result feeds N-D3. N5 does not wait for N3,
   because N-D3 asks whether N3 is needed. An earlier version of this board made N3, N-D3 and
   N5 wait for each other in a circle. This is the fix.
2. **Second, after N3 if it is built**, and again after the TTL window (about 2026-11-28).

Name the date and the source each time. The numbers to watch:

| Number | 2026-11-26 | After N1 + N2 | After N3 or N4 |
|---|---:|---|---|
| Construction-stage projects with no view id | 12 | at most **6** (3 count-drift Class B, 3 Class C) | at most 3 (Class C) |
| Of those, overridden by N4 | 0 | counted in their own column | counted in their own column |
| Unjoined projects with a live city case | 56 | lower; the other 43 are unmeasured | lower |
| Ledger entries with `twur_class: has-approved` that a page match would clear | not counted | counted | counted |

N1 plus N2 fix 5 + 1 = 6 of the 12. N3 or N4 can settle the three count-drift rows. Nothing in
this part settles the three Class C rows.

The comparison script was a scratch file. Keep it as `scripts/probe_unjoined_overlap.py`
when N5 starts, so the numbers can be reproduced. That script is a probe, so it follows the
`probe_*.py` convention in `scripts/` and stays read-only.

### N5 first measurement (2026-12-13, the whole population)

Source: `scripts/temp_unjoined_projects.py`, run on 2026-12-13 against the payload at `0642958`
and the caches. Its output went to the session scratchpad, not to the paste pad
`docs/temp_unjoined_projects.md`. No request, no write to the repository. The sweep of 2026-12-14
processed 24 candidates and linked none, so these numbers still hold on 2026-12-14.

| Number | 2026-11-26 | 2026-12-13 |
|---|---:|---:|
| Unjoined projects with a live city case | 56 (7 stranded) | 31 (7 stranded) |
| Of those, construction-stage | 13 (1 stranded) | 7 (1 stranded) |
| Construction-stage, not stranded | 12 | **6** |
| Of those, overridden by N4 | 0 | 0 |

- The 6 are the three count-drift Class B rows (南港段一小段 520-2, view/62; 敦化段二小段 449-12,
  view/809; 大龍段二小段 15, view/23) and the three Class C rows. No new project entered the group.
- The six Class A and no-count rows hold view ids 81, 82, 93, 69, 38 and 239. N1 and N2 did what
  the table above predicted ("at most 6").
- The four records in `data/twur_overrides.json` date from October and are not Part IV rows, so
  N4 is not started.
- **N3 and N4 now cover the same three rows.** So N-D3 and N-D4 are now one choice. Two clues for
  the hand check:
  - 敦化449-12: the district row prints "449-12地號28筆(原25筆)" (Part III, O2). view/809 reads
    等25筆, so the page title carries the unit's earlier count.
  - 大龍15: a cache `大同區-大龍段二小段-15地號等7筆` exists and is not a payload project. It and the
    payload cache both hold `09303020` (M10, "The candidate pool"). Read the 7筆 cache before you
    link view/23.
- Recommendation (not a decision): hand-check the three rows, and enter N4 overrides only for
  those that pass. Do not build N3 now; it would fix only these three rows.
- This is the first of N5's runs. It ran after N1 and N2 only, because N4 is not done. Its second
  run comes after N4.

### N5 second measurement (2026-12-23, after N4)

Source: `scripts/temp_unjoined_projects.py` with its output in the session scratchpad, on the payload with the three
N4 entries. No request, no write to the repository.

| Number | 2026-11-26 | 2026-12-13 | 2026-12-23 |
|---|---:|---:|---:|
| Unjoined projects with a live city case | 56 (7 stranded) | 31 (7 stranded) | 31 (7 stranded) |
| Of those, construction-stage | 13 (1 stranded) | 7 (1 stranded) | 4 (1 stranded) |
| Construction-stage, not stranded | 12 | 6 | **3** |
| Settled by N4 (counted in their own column) | 0 | 0 | 3 |
| No-match ledger entries `has-approved` | not counted | not counted | 7 |

- The 3 are the Class C rows: 榮星657, 犁和261-4, 大安243. No page is known for them, so there is nothing to record.
- 34 projects were unjoined just before N4. Three of them are new projects that entered the payload after 2026-12-13 (成功三3, 河堤六278, 玉成一374); N4 took three out.
- N4 also cleared the three no-match entries, so the sweep does not ask for these pages again.

### Decisions N-D1 to N-D4

They sit in the "Decisions to make" table at the top. Their state is in the status register.
