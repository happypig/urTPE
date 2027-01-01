# ETL Process — PDF and Portals to Viewer

The pipeline turns the Taipei City Government's urban-renewal approved-cases
gazette (臺北市都市更新核定案件一覽表), the data of two web portals (the Taipei
platform and the national portal) and two open data sets of the building authority into a per-project history graph and a
static HTML viewer. The 12 district pages of the city become a second, daily file (§11.6). §2.1 lists every source. Portal data joins the project records at stage 6; the sweep and the refresh scripts
update that cache between ingests and run on their own (see "Scheduled and manual
runs" in §1). One command runs the PDF path, stages 2 to 8; stage 1 is a job of its own:

```powershell
python -m urtpe.cli source.pdf -o data --viewer viewer --links --recover-truncated
```

This document describes each stage: what it reads, what it writes, and the gate
that protects it. The domain rules behind the stages live in
`openspec/config.yaml`; the companion docs are `docs/pipeline/cli_flow_v2.md` (CLI flow
and link discovery) and `docs/pipeline/domain_model.md` (entity model).

Current-payload facts in `docs/etl_process.html` carry `data-doc-field` markers.
Run `python scripts/sync_etl_process.py` after an ingest or rebuild. Use `--check`
to detect stale fields without writing. The script also updates the current-dataset
sentence in `openspec/config.yaml`. Do not hand-edit marked regions.

The 2026-10-28 measurement below is historical. It is not the current payload.
It recorded **1,444 records → 675 projects** on 2026-11-13. The current source of
truth is the emitted payload and the marked HTML fields, not this historical sample.

---

## 1. Pipeline overview

```
gazette PDF (uro.gov.taipei, ~2 MB, weekly-to-monthly)        168 list (gis.uro.taipei)
  │
  ▼
[1] Acquire      scripts/poll_gazette.py (PDF), scripts/poll_p168.py (168 list) — hash-gated, archive only   [PDF, 168 list]
  │                D:\project\urtpe-gazettes\核定案件-YYYY-MM-DD.pdf
  │                scheduled: urtpe-cycle (daily 00:30), its first two steps: poll_gazette.py, poll_p168.py
  ▼
[2] Extract      urtpe/extract.py — ruled-table read, cell by cell   [PDF]
  │                → RawRecord list  → data/raw.tsv (verbatim)
  │                stages 2-5 run only inside the full ingest
  ▼
[3] Cleanse      urtpe/cleanse.py — normalize, derive, flag   [PDF]
  │                → CleanRecord list → data/clean.tsv
  ▼
[4] Ledger       urtpe/ledger.py — apply manual corrections (content-keyed)   [PDF + ledger]
  ▼
[5] Merge        urtpe/merge.py — similarity clustering into families   [PDF]
  │                → Project list → data/merged.tsv
  ▼
[6] Links        urtpe/links.py — portal discovery onto the merged families (--links)   [PDF + portals]
  │                also written outside the CLI: the sweep (urtpe-nightly-sweep, Wednesday 03:30)
  │                the nightly refresh (urtpe-refresh, 03:30 on the other days), two steps of the cycle,
  │                and refresh_*.py, harvest_case_names.py, ... (by hand)
  ▼
[7] Graph        urtpe/graph.py — per-project node/edge history   [PDF + portals]
  │                → data/projects.json (schema v2)
  ▼
[8] Viewer       urtpe/viewer.py — window.PROJECTS payload for the static page   [PDF + portals]
                   → viewer/projects.data.js  (open viewer/index.html from file://)
                   rebuild (--from-js) runs stages 6-8: in the cycle after its refresh, after a sweep or a
                   nightly refresh that changed a project, and by hand
```

Stages 2-5 read the PDF, the archived gazettes and the ledger; only `--recover-truncated` asks the city there, for a cut row (§3.3). The 168 snapshot taken at stage 1 is
not read by them: `post_ingest_check.py` copies it to `data/p168_all.json` for the
coverage report, after stage 8.

Stage [8] has an input path too: `viewer/projects.data.js` is both input and
output. `--from-js` reloads it and re-emits it, so the viewer payload is state,
not scratch.

Two regimes run the stages:

| Regime | Command | Stages run |
| --- | --- | --- |
| Full ingest | `python -m urtpe.cli <pdf> -o data --viewer viewer --links --recover-truncated` | 2–8, from the archived PDF |
| Rebuild | `python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer --links` | reload payload → links → graph → viewer |

A full ingest is the only way a reader change reaches historical records uniformly (`urtpe/cli.py`, `_ingest_pdf` docstring).
It takes less than a minute when `.corpus_cache/` holds the scan of the older gazettes. A new gazette in the archive makes that scan
run again, which takes some minutes (measured 2026-12-31 on copies, without `--links`: 26 seconds with the scan, 7 min 46 s without it).
A rebuild skips stages 2–5: the payload's nodes are loaded back as
CleanRecords verbatim (`urtpe/cli.py`, `_load_projects_from_js`).
With `--links` it then takes from the cache what an ingest takes from it: the links, the
figures of each approval, the two cards and the merge-candidate flag. A project
whose search failed keeps what the payload holds (`rebuild-renews-cached-values`).

### The lanes

Every source goes through the same phases (acquire, extract, cleanse, join) in a lane of its own, with its own job and its own time. The
diagram above is the main lane. §2.1 has one row for each source. The lanes run together at three points:

```
gazette PDF ................ stages 1-5 ──┐
case platform, projects .... link cache ──┤
national portal ............ link cache ──┼─► stages 6-8 ─► viewer/projects.data.js ─────────┐
use permits, licences ...... held files ──┘                                                  ├─► one page (§10)
district pages ............. pending/ ────┬─► publish_applications.py ─► applications.data.js ┘
case platform, open cases .. pending/ ────┘
ledgers of a person ........ corrections: stage 4; identities: the uid of each unit in applications.data.js
168 list, announcements .... the coverage report and the release-diff report
```

### What runs, and who starts it

Four Windows tasks run on a schedule: `urtpe-cycle`, `urtpe-pending`, `urtpe-refresh` and `urtpe-nightly-sweep`.
The weekly `urtpe-poll` task is disabled (not deleted), because the cycle now runs
its two pollers and its publisher every day. When a new gazette is archived, the
cycle also runs the ingest, the refresh, the rebuild and the checks, so a person
starts the routine rows below only to repair or to resume. Every other step
starts by hand. The tables have six groups: the `urtpe-cycle` task, the
`urtpe-nightly-sweep` task, the `urtpe-pending` task, the `urtpe-refresh` task, the
routine steps a person starts, and the one-off passes. Each row is one script,
with the stage it touches, the source it reads, whether it takes the
single-writer lock, and what it writes. The state is the one of 2026-12-31.
What is planned next is on the optimization board
(`docs/inspections/optimization.md`).

The task `urtpe-pending` (`pending-daily-run`, §11.6) was registered on 2026-12-24. It is a lane of its own: it does not start,
stop or change the other three.

The task `urtpe-refresh` (`nightly-city-refresh`, §11.7) was registered on 2026-12-31. Its first night is 2027-01-01.

The jobs run one after the other. Each starts after the limit of the job before it, so runs that start on time do not overlap
(`weekly-sweep-paged-status`, decided 2026-12-24). The cycle is first, because the others read the payload that it writes.

| Task | Start | Limit | Order |
| --- | --- | --- | --- |
| `urtpe-cycle` | daily 00:30 | 2 h (02:30) | 1. writes the payload |
| `urtpe-pending` | daily 03:00 | 10 min; the city part stops itself after 7 | 2. places the pending cases on the payload |
| `urtpe-refresh` | 03:30, every day but Wednesday | at most 90 min of waiting and 25 min of questions, never past 00:15; Windows ends it after 2 h 30 | 3. asks the city about 29 projects and publishes what changed |
| `urtpe-nightly-sweep` | Wednesday 03:30 | at most 90 min of waiting and 2 h of crawling, never past 00:15; Windows ends it after 4 h (07:30) | 3. looks for the national links that the payload lacks |

The name `urtpe-nightly-sweep` stayed when the task became weekly, because logs and tests name it.
A computer that was off at the start time runs the missed tasks together when it starts. The gazette cycle then goes first
(`sweep-waits-for-its-turn`, 2026-12-24):

- The sweep looks at two locks before it starts: the lock of `data/`, and the lock that the cycle holds over the archive root for its whole
  run. The second one is needed, because the cycle leaves `data/` free between two of its steps. The sweep never takes it.
- With `--wait-minutes N` the sweep waits for both. It leaves one minute for a cycle that starts at the same moment, and looks again every
  30 seconds. When the time is over it writes only its run record (`lock_held`) and exits 5. Without the option it exits 5 at once.
- With `--max-minutes N` the crawl stops N minutes after the sweep got the lock. A clock time alone is no limit after a late start, because
  a time that is already past means the next day. With both options the earlier limit stops the crawl.
- The sweep and the nightly city refresh never run at the same time. Each holds `data/.portal-job.lock` for its whole run, also while it
  rebuilds and publishes. Both change the payload, and the guard of each refuses the changes of the other. When the refresh is in the way, the
  record of the sweep reads `lock_held` with `blocked_by: job`.

The Windows task runs the sweep with `--wait-minutes 90 --max-minutes 120 --deadline 00:15 --reprobe-days 13 --publish` since 2026-12-24. The stop time of 00:15
keeps a late start away from the cycle of 00:30. The pending lane does not wait. After a late start it may read the payload of the day before, and its next run corrects that.

**Scheduled: `urtpe-cycle`, daily 00:30, two hours at most. One coordinator runs these steps in order and stops at the first refusal. Only a failed 168 poll and a failed renewal of the permit files or of the licence files do not stop it.**

| Script | Stage | Source | Purpose | Lock | Writes |
| --- | --- | --- | --- | --- | --- |
| `run_cycle.py` | 1–8, then after 8 | Archive | Poll both sources. Ingest an archived gazette that is newer than the dataset and verifies. Refresh, look for new cases, renew the permit files and the licence files, rebuild, check, test, then publish. Never passes a bypass flag. `--dry-run` reads only; `--resume <sha256>` restarts a stopped hash at its failed stage. | its own, over the archive root; each command takes the lock of `data/` itself | The archive root: `cycle_log.jsonl`, `cycle_state.json`, `cycle_status.html` (the status page, local only) |
| `poll_gazette.py` [1] | 1 | PDF | Check whether a new gazette exists, and report what was seen. | — | The archive: the PDF, `index.jsonl`, `poll_state.json`, `poll_log.jsonl` |
| `poll_p168.py` [1] | 1 | 168 list | Poll the city's 168 fast-track case list and detect a change by hash. | — | The archive: `p168_snapshots/`, `p168_state.json`, `p168_log.jsonl` |
| `publish_emission.py` | after 8 | Payload | Only after a finished ingest, and before the next row: commit the ten emission paths and push `main`. | — | One commit; it writes no file |
| `publish_release_diff.py` | after 8 | Report | Only after a finished ingest: publish the four generated pages as one set when the report or the payload counts changed. It reads the counts and never writes the payload. | — | `docs/release-diff.html`, `docs/coverage-report.html`, `docs/domain-model.html`, `docs/etl_process.html` (commit and push) |

**Scheduled: `urtpe-nightly-sweep`, Wednesday 03:30. The crawl stops two hours after it got the lock, about 05:30 when nothing is in the way. The second action writes the status page.**

| Script | Stage | Source | Purpose | Lock | Writes |
| --- | --- | --- | --- | --- | --- |
| `fetch_remaining_national_portal.py` [2] | 6, then 7–8 | National portal | Backfill national-portal links for projects still missing them, then rebuild. With `--publish`, which the task carries, call `publish_emission.py --sweep-triggered` once. | the lock of `data/` for the crawl; `data/.portal-job.lock` for the whole run | `data/.link_cache/`, `no_match_ledger.json`, `sweep_runs.jsonl`, `publish_log.txt` (the sweep commits nothing itself) |

**Scheduled: `urtpe-pending`, daily 03:00, after the limit of the cycle, ten minutes at most (§11.6).**

| Script | Stage | Source | Purpose | Lock | Writes |
| --- | --- | --- | --- | --- | --- |
| `pending_applications.py daily` | apart from 1–8 | District case pages and the case platform; the payload, the link cache and the identity ledger (read only) | Read the 12 pages, compare them with the last kept reading, build the pending dataset when an input changed, ask the case platform about the open cases that are due, record the run. | its own, `pending/.pipeline.lock` | `pending/` only: `readings/`, `changes.jsonl`, `projects.pending.json`, `platform_answers.jsonl`, `runs.jsonl` |
| `cycle_status.py` | — | The run records | Write the status page again, so that it knows the run of the day. | — | The archive root: `cycle_status.html` |

**The task `urtpe-refresh`, 03:30 on every day but Wednesday (§11.7).**

| Script | Stage | Source | Purpose | Lock | Writes |
| --- | --- | --- | --- | --- | --- |
| `refresh_nightly.py` | 6, then 7–8 | Taipei platform | Ask the city about the projects that were asked longest ago, at least each one in 28 days, and first about those that changed on a district page. When something changed, rebuild, and with `--publish`, which the task carries, call `publish_emission.py --asked` once. | the lock of `data/` for the questions; `data/.portal-job.lock` for the whole run | `data/.link_cache/`, `nightly_runs.jsonl`, `asked_projects.json`; for the time of a run `data/.nightly_copy/` and `data/.nightly_backup/` (the job commits nothing itself) |

**By hand: routine steps.**

| Script | Stage | Source | Purpose | Lock | Writes |
| --- | --- | --- | --- | --- | --- |
| `python -m urtpe.cli <pdf> … --links --recover-truncated` | 2–8 | PDF | Full ingest: run stages 2 to 8 from an archived PDF (§11). | yes | `data/*`, `viewer/projects.data.js`, the archive index |
| `refresh_awaiting_caches.py` [3] | 6 | Taipei platform | Refresh the caches whose cases were awaiting approval when last written. | yes | `data/.link_cache/` |
| `find_new_cases.py` [10] | 6 | District case pages, Taipei platform | Look for cases that no project holds. Join the clear ones, list the others. The cycle runs it after the refresh of a new gazette. | yes, with `--apply` | `data/.link_cache/` (also `new_cases.json`), a dated backup |
| `renew_permit_files.py` [13] | 6 | data.taipei (building authority) | Ask for newer files of the use permits, or of the building licences with `--files licences`. Replace the held ones only when no held permit or licence is lost. The cycle runs it twice, once for each pair, directly before its rebuild. | yes, with `--apply`, for the replacement only | The archive: `permits/` or `licences/` (two XML files each) |
| `refresh_whole_corpus.py` [3] | 6 | Taipei platform, with `--national` also the national portal | Whole-corpus refresh, in resumable slices. | per slice | `data/.link_cache/`, a checkpoint |
| `python -m urtpe.cli --from-js viewer/projects.data.js … --links` | 6–8 | Payload | Rebuild: reload the payload and re-emit links, graph and viewer. | yes | `data/projects.json`, `data/review_report.txt`, `data/crawl_log.tsv`, `viewer/projects.data.js` and the versions in the two pages; never the TSV files |
| `post_ingest_check.py` [4] | after 8 | Checks | Verify an emission, apply bounded existing repairs, then update the reports. | — | The documentation pages and reports |
| `publish_applications.py` | apart from 1–8 | The pending dataset, the committed payload, the link cache, the answers of the case platform and the identity ledger (read only) | Publish the applications: one commit of two files and one push (§11.6). `daily --publish` starts it too. `--dry-run` makes every check and writes nothing. | looks at the locks of the cycle, `data/` and `pending/`, and takes none | `viewer/applications.data.js`, `viewer/applications.stamp.js` (commit and push) |
| `check_deploy.py` | after 8 | Served site | Compare the published site against the build this repository holds. | — | nothing |

**By hand: one-off passes and repair tools. Read the script's docstring before running one.**

| Script | Stage | Source | Purpose | Lock | Writes |
| --- | --- | --- | --- | --- | --- |
| `refresh_second_id_source.py` | 6 | 168 list, Taipei platform | The second id source (the 168 list), on the projects that need it. | yes | `data/.link_cache/` |
| `refresh_rederive_pass.py` | 6 | Taipei platform | Re-derive, re-fetch and label every project cache through the standing refresh. | yes | `data/.link_cache/` |
| `refresh_unplaced_by_cell_section.py` | 6 | Taipei platform | Refresh the 7 projects that carry no city case id. | yes | `data/.link_cache/` |
| `walk_unit_siblings.py` [5] | 6 | Taipei platform | Walk each unit's held id stems and add the sibling cases found. | yes, with `--apply` | `data/.link_cache/`, a dated backup |
| `admit_unit_cases.py` [9] | 6 | Taipei platform | Add the cases of a unit that the count rule accepts, or a case that a person names (`--project`, `--case`). | yes, with `--apply` | `data/.link_cache/`, a dated backup |
| `remove_foreign_cases.py` [9] | 6 | Link caches | Take a case out of a project when its own project holds it too, or when its name stands in another section. | yes, with `--apply` | `data/.link_cache/`, a dated backup |
| `search_unit_parcels.py` [8] | 6 | Taipei platform | Search the parcels of every unit that no refresh asks for, and add the cases found. | yes, with `--apply` | `data/.link_cache/` (also `parcel_search.json`), a dated backup |
| `harvest_case_names.py` | 6 | Taipei platform | Backfill candidate case names into the per-project caches. | yes | `data/.link_cache/` |
| `curated_resolve.py`, `resolve_fallback_nodes.py` | 6 | Taipei platform, national portal | Find the cases of a project that is not resolved, and of a node that no date places. | yes (not with `--dry-run`) | `data/.link_cache/` |
| `run_links_from_js.py`, `validate_poc.py` | 6 | Both portals | Run link discovery on the payload, and on the two sample cases of August. | yes | `data/.link_cache/`, a crawl log |
| `twur_sweep.py` [6] | 6 | National portal | The older sweep. Only its header is left, and it does nothing. | — | nothing |
| `run_sweep_until.py` [6] | 6 | National portal | Run the sweep now, until a given local deadline. | crawl only | `data/.link_cache/` |
| `repair_*.py`, `restore_*.py`, `rebuild_cache_union.py` [7] | 6 | Cache backups | Repair or restore caches after a named incident. `rebuild_cache_union.py` union-restores them from backup generations. | yes: `repair_wiped_caches.py`, `rebuild_cache_union.py`; varies for the dated ones | `data/.link_cache/` |

Every *yes*, *per slice* and *crawl only* refuses with exit 5 and writes nothing
for the work in hand when another run holds the lock. — means the script writes
no cache. Since 2026-12-24 every cache writer takes the lock of the tree that it writes. The dated
scripts of past incidents and the one-shot `probe_*.py` are not part of this rule.

1. `poll_gazette.py --json` prints the status, the gazette id, the SHA-256, the
   archived path, and whether that file still matches the index. Neither poller
   ingests, and neither writes under `data/`. A failed `poll_p168.py` check
   appends a `failed` row to `p168_log.jsonl` and keeps the last good state and
   snapshot, also when a write breaks off. The cycle then goes on (section 11.5).
   `poll_gazette.py` asks again before it fails (section 2). A check that fails
   every try stops the cycle.
2. The sweep takes the lock for the crawl and releases it before the rebuild. A
   release tries for two seconds to delete the lock file, because Windows refuses
   while another program reads it; a file that stays is named with `[WARN]`. The sweep
   starts the rebuild only after a run that updated a project. It writes one
   line per run to `sweep_runs.jsonl`. Exit 1: the rebuild failed, or the
   `--publish` publication failed. Exit 5: the lock is held, or a cycle or the nightly
   city refresh is running, and the waiting time is over. The record holds the seconds that it waited (`waited_s`),
   what was in the way (`blocked_by`), when the crawl had to stop (`stop_at`) and how many
   searches ended in an error (`errors`). The cycle, this sweep and
   `refresh_nightly.py` (§11.7) are the unattended steps that can rewrite the viewer payload. It never commits or
   pushes by itself. With `--publish`, it runs the emission publisher once, after
   the rebuild and with the lock of `data/` free (section 11).
3. `--dry-run` and a run with no candidate (or no slice left) take no lock.
   `refresh_whole_corpus.py` gives the lock back between slices and writes its
   checkpoint inside each slice. On exit 5 the checkpoint keeps the finished
   slices, and a re-run resumes. To start a new pass, give `--reset` once: it keeps
   the old checkpoint under a dated name. A re-run of an interrupted pass goes
   without it. `--delay` is the pause between any two requests (1 s). `--national`
   asks for each linked national page again; a reply that is no such page changes
   nothing. A project that failed is named, is not finished, and gives exit 1. Each
   slice runs under the coverage guard: a loss stops the run with exit 1 and the
   slice gets no checkpoint. A replay without a network made 7,822 requests for a
   full pass and 8,452 with `--national` (2026-12-24). Run it by day, not between
   00:30 and 06:00. It and `refresh_awaiting_caches.py` read the 168 list once in a run.
4. `post_ingest_check.py` takes no lock of its own; its repairs call the CLI.
   `--check-only` is read-only. After a clean recheck it runs
   `sync_etl_process.py`, `sync_domain_model.py`, `release_diff_report.py` and
   `coverage_report.py`, which rewrite the documentation pages and reports.
5. `walk_unit_siblings.py` defaults to a dry run that makes no request. With
   `--apply` it takes the lock and copies each changed `result.json` to a backup
   first.
6. `twur_sweep.py` is a stub of 34 lines. `run_sweep_until.py HH MM` calls the sweep's
   `main()` with that `--deadline`, so the lock applies.
7. The cache is durable state, and dated backup directories exist from past
   incidents. Use these tools only after an incident.
8. The city lists some cases under one parcel of a unit only. First discovery and
   `refresh_whole_corpus.py` ask for the unit's first parcel and at most 2 others,
   and record what was answered in each project's `parcel_search.json`.
   `refresh_awaiting_caches.py` can do the same with `--extra-parcels N`, but its
   default is 0, so the daily cycle asks for the first parcel only, until the user
   raises it (optimization board, step 5f).
   A failed search of one of the others does not fail the project or the run.
   `search_unit_parcels.py` covers the projects that no refresh selects. It
   defaults to a dry run that makes no request. With `--apply` it takes the lock,
   works in rounds of one parcel per project (the next run finishes a round that was
   cut short), and stops at `--max-searches` (600),
   `--max-minutes` (30) or the third failure (exit 1). A round of 600 needs 30 to 45
   minutes (measured 2026-12-23). When it added a case,
   rebuild and commit in the same sitting: the nightly sweep refuses to publish a
   payload that holds another writer's cache change (section 11).
9. A unit that was split from a larger one gets the larger one's cases from the
   parcel search. `remove_foreign_cases.py` lists them (offline, no request) and
   removes them with `--apply`. The removal is recorded in `foreign_cases`, so no
   later search adds the case again. A case also leaves when its name stands in
   another section than the unit, although no other project holds it: the city gave
   two cases of 振興段四小段176 for 文林段四小段176. Since 2026-12-25 the search guard
   refuses such a case at the search. `refresh_awaiting_caches.py` and
   `find_new_cases.py --apply` apply the same rule at their end, to at most ten
   cases; above ten they remove none and print the count. The same command also removes
   the data that a rejected case left behind (`rejected-case-leaves-every-layer`): the
   check of the national page rejects a case of another project (`view_rejected`), and
   until 2026-12 its figures, status and header stayed in the cache. Nothing is decided
   there again, so the limit of ten does not count them. No refresh asks about a case
   that left, and no search brings it back. `admit_unit_cases.py --project <id> --case <case_id>` adds a case that no
   search returns; the case's own header must name the unit. Rebuild and commit in
   the same sitting after either one.
10. `find_new_cases.py` reads the 12 district case pages, then searches the first
   parcel of every project. The case's own header decides, because the pages print
   old numbers and old states. A case joins when its name fits exactly one project
   and the city shows it as approved, or as under review with an application later
   than the project's newest gazette row. An unclear case goes to the review list.
   The status page shows the list and the newest run. The command ends itself after
   45 minutes or the third failed request, keeps its results and exits 0, so a city
   that stalls never stops a gazette. The next run starts with the projects asked
   longest ago. More than 20 joins in one run: none is written. Without `--apply` it
   asks the city and writes nothing. After a run by hand, rebuild and commit in the
   same sitting.
11. Every job that asks a portal for a whole project records the answer in `last_answered.json`, beside the
   project's `result.json` (`urtpe/answers.py`): the parcel search, the review dates, the headers, the permit
   data, the national page and the national search each have their own time. A time means that the portal
   answered **every** request of that source for that project. A stored page, a block page and a failed
   request write no time. The writers are the refresh (six scripts), first discovery,
   `find_new_cases.py --apply`, the sweep, `harvest_case_names.py` and `repair_wiped_caches.py`. A script that
   reads single cases writes none. The file is no field of `result.json`, because the last-write time of that
   file means "when the cases were last read". Losing one costs an earlier question, never a case.
12. A refresh reads the 開工 and 使照 data of a case again while the case can still change: it is approved and
   not closed, it has no 使照 date, and its status is not 已完工 or 完成成果備查. A failed second reading, an
   empty reply and a block page keep what the cache holds and never fail the project; the output names them.
   After 3 failures or 5 minutes, `refresh_awaiting_caches.py` reads no more of them in that run. On a gazette
   night this is 178 more requests (counted offline on 2026-12-24). That script asks only for the projects with a
   case that waits for an approval, so it reaches 51 of the 334 cases under construction with no 使照 date.
   A case has one of the two finished words when the city's header (目前辦理情形) says so: 更新案已完工 gives 已完工, and
   更新案完成成果備查 gives 完成成果備查 (`finished-case-status`, board step 8i). Before that change both headers gave 施工中 or
   no status, and a full refresh asked for the permit data of 206 finished cases. The cost: a 使照 date that the city
   adds after that word does not arrive. The header itself is read at every refresh, so a later word of the city wins.
   `scripts/correct_finished_statuses.py` corrects held statuses from the held headers without a request. A person runs
   it, no job does: a look first, then `--apply` (it takes the lock and makes a backup), then one rebuild and one
   publication in the same sitting, because the publisher refuses such a change from the sweep.
13. The link step reads the use permits (使用執照) from two files in `permits/` of the archive root: the past years, and the current
   year. An ingest and a rebuild only read them. `renew_permit_files.py` is the one command that replaces them (`permit-files-renewed`,
   board step 8n), because a newer file changes the payload and only the cycle publishes that in the same run. It asks for the file of the current
   year, and for the 68 MB of the past years only when the pair would lose a permit without it. A new pair must hold every held permit
   with each filled field (day, licence, parcels, start). If not, it says `refused` and both held files stay. This is for the change of
   the year, when the current file starts again. The words are `renewed`, `unchanged`, `refused` and `failed`. None of them stops the
   cycle. Without `--apply` the command writes nothing. After a run by hand with `--apply`, rebuild and publish in the same sitting,
   because the guard of the sweep refuses such a change.
   The building licences (建造執照) are a second pair, in `licences/` (`building-licence-numbers`, board step 8v). They give each project the
   number and the day of the licence of each building (`links.licences`), through the use permit or through the parcels, and never through a
   date of a portal. The same command renews them with `--files licences`, by the same rule: 2.6 MB on a normal gazette night, and the 91 MB
   of the past years when that file is a new one. From New Year until the past years hold the old year (in 2026: 02-23), each gazette night
   asks for that file of both pairs. The command then reads the header first: when the length and the last year in the file name
   (`Taipei02_90年至114年.xml`) are the ones of the held file, it does not load the body (`past-years-file-unchanged`). The word stays `refused`,
   and the cause says that the file did not change. An ingest or a rebuild never asks
   for a licence file. Without a readable file, of the licences or of the use permits, a rebuild prints one `[WARN]` and keeps the numbers that
   the payload holds. An ingest holds none, and the rebuild after it gives them.
    A building is one licence. `links.buildings` holds a record per licence — number, day, zone, start, and the use permit that closed it. The zone pairs by the site area of the licence against the `Base_Area` of the
    city cases, by area: every case that states the figure must name one area, and a figure that cases of two areas state pairs with neither (board step 40). The graph reads the rule dates from the records — the
    earliest licence, the earliest start, the latest permit when each building has one — and draws each building below each row; an open building keeps the 使照 row without a date and shows 「使照尚未取得」.
    After 權利變換 the plots of a unit get one new number, and the permit states it. The permits that a licence of the unit names are its own
    (`原核發執照`), beside the ones the parcels matched. Each own permit shows in `links.permit.permits` as a record (number, day, and how it was
    found — `licence` or `parcels`), in the order of their days; one of them leads on `permit_no` (the city's 使照 day when exactly one matches,
    else its 開工 day, else the parcel witness), and with no lead the records alone show (`several-use-permits`, board step 8z part 2). The
    disagreement flag reads every own permit, one flag per confirming permit, never the lead alone.

---

## 2. Acquisition (stage 1)

`scripts/poll_gazette.py` answers one question: has the city published a
gazette we do not hold? It never ingests. Ingesting an archived gazette is a
separate explicit act (`python -m urtpe.cli <path>`).

`scripts/poll_p168.py` follows the same rule for the 168 list: a hash of the
canonical JSON, a snapshot in the archive, and a log row for every check,
failures included. It makes two requests (a probe for the row count, then the
full list), never ingests, and writes nothing under `data/`.

- Change detection is by content hash (SHA-256), never by timestamp. The
  publisher re-uploads unchanged documents under a later 資料更新 stamp;
  measured 2026-10-05, the page advertised 115-09-29 while the newest gazette
  held was 2026-09-24 and the PDF was byte-identical.
- A check costs one ~86 KB page GET, and mostly the ~2 MB PDF too. The PDF is not loaded when the page is the same as at the
  last check without its view counter, but other parts of the page change as well: from November to 2026-12-31 one check read
  `unchanged` and 37 read `reuploaded`, which means that the PDF was loaded and is the held one.
- Every check appends a dated record to `poll_log.jsonl` with status
  `new_gazette` / `reuploaded` / `unchanged` / `failed`. A check that found
  nothing must not look like a check that never ran.
- The check asks again before it fails (`gazette-poll-retry`, 2026-12-25). One
  try is the page, its link and the PDF. No answer, a page without a PDF link and
  a web page in place of the PDF are failed tries. The check makes three tries at
  most, with pauses of 15 and 45 seconds. All tries together end within 240
  seconds, also when an answer comes slowly, because the cycle ends the poll after
  300 seconds. One check stays one record: `tries` is the number of tries, and
  `failed_tries` holds the cause of each failed one, also when a later try was
  good.
- The archive lives outside the repo at `D:\project\urtpe-gazettes\`
  (override: `URTPE_ARCHIVE_ROOT`). `index.jsonl` records per publication:
  digest, reader version, record/project counts, `publisher_url`. Never
  delete a member; the corpus, the reconciler and the release-diff report all
  re-read archived PDFs.

The publisher serves one PDF link at a time and repoints it on every
publication. The live link names "whatever is newest". A version-specific URL
(`…/relfile/18558/10496/<uuid>.pdf`) names one document and stays durable;
the archive index records it per entry.

### 2.1 Every source: acquire, extract, cleanse, join

The page `docs/etl_process.html` says the same at greater length (§2 to §4 for the gazette, §5 for every other source). A change of a source changes both.

| Source | Acquire | Extract | Cleanse and check | Join |
| --- | --- | --- | --- | --- |
| Gazette PDF (`uro.gov.taipei`) | `poll_gazette.py`, daily in the cycle; each PDF is archived by its hash | `urtpe/extract.py`: the ruled table, cell by cell (§3) | `urtpe/cleanse.py`, then the correction ledger (§4, §5) | `urtpe/merge.py` makes the units (§6) |
| Older archived gazettes | the archive; the scan is kept in `.corpus_cache/` | `urtpe/corpus.py`: the 地號 cell of each row | same section, literal prefix, and the count that the 案名 declares | complete a cut cell (§3.3) |
| 168 list (`Get_project168.ashx`) | `poll_p168.py`, daily in the cycle; a snapshot for each new hash | the rows as they are, sorted by case number | an empty or broken list is refused, and the last good snapshot stays | none in stages 2–5: a second source of case numbers for a refresh, and the coverage report |
| Case platform (`gis.uro.taipei/ashx`) | an ingest for a project without a cache; the cycle for cases that await approval; `refresh_nightly.py`; by hand | search by section and parcel; then header, 34 dates, 執行階段 and 獎勵資料 by case number | an empty body of the search means no case; a block page is a failed read; the header sentence becomes a status word (`schedule_from_top`) | the name of a case must state the land of the unit (`membership_verdict`); a case joins an approval by its day, then ±1 day, then by name |
| District pages (`uro.gov.taipei`, 12 pages) | `pending_applications.py daily`, 03:00; also `find_new_cases.py` in the cycle | each row of six cells with a case number of 7 or 8 digits; the district is the one of the page | a reading is used whole or not at all; more than 5 applications gone from a page is a refusal; at most 3 rows of a page with a wrong number are set aside | key: case number and 行政區; the identity ledger first, then the land, more strictly than at the platform (232-4 is not 232); no project fits: a unit under review (`urtpe/pending.py`, §11.6) |
| National portal (`twur.nlma.gov.tw`) | the weekly sweep, for projects without a link, 60–180 s apart | title, 推動歷程 and the related case numbers of `view/N` | a page without a title and a page date is refused (`is_view_page`) | section, first parcel and count must all be equal; `data/twur_overrides.json` for a page that a person checked |
| Use permits (`data.taipei`, two XML files) | `renew_permit_files.py --apply`, in the cycle before its rebuild | `urtpe/permit_sources.py` | a new pair must hold every held permit; days become ISO, lots become `233-2`, 犂 reads as 犁 | the permit with the most shared parcels, later than the approval; it is a witness and changes no date |
| Building licences (`data.taipei`, two XML files) | the same command with `--files licences` | `urtpe/building_licences.py` | the same rule; `？和段` in 信義區 is 犁和段 | the licence that a use permit names, or 新建 with at least half of its parcels in the project |
| Boundary map (`zonegeo.udd.gov.taipei`) | only `--recover-truncated`, only for a cut row | the parcels of the section inside the boundary | the number of parcels must be the one of the 案名 | the row goes on with its `recovery` note, or it stays excluded and named |
| Announcements (`uro.gov.taipei`) | `build_departure_causes.py`, by hand | the status table and the 核定案 list | entries are only added | the release-diff report |
| Ledgers of a person | `corrections.jsonl`, `identities.jsonl` in the archive root | one JSON line for each entry | a line that cannot be read stops the reader | land core of the 案名 and the approval date |

When two sources disagree, the site keeps both and names them:

- The day of the use permit: the dates of the city and of the national portal both stay, and the permit of the building authority stands beside
  them. The flag 使照兩源不一致 names the date that it confirms.
- One date of the process on two cases of one unit: the latest one for the project (`merge_stage_milestones`), and `milestones_source` names its case.
- A value on a district page and at the case platform: both, marked 「(審議)」 and 「(進度)」.
- One case read by two jobs: the newer reading, part by part (`urtpe/application_records.py`).

---

## 3. Extraction (stage 2) — `urtpe/extract.py`

pymupdf reads each page with `find_tables(strategy="lines")`. Cell boundaries
come from the document's own ruling lines, never from stored coordinates —
the city has moved columns and changed calendars between publications, and a
reader anchored on geometry survives both. There is no positional or
text-alignment fallback: `strategy="text"` measured as collapsing a 4-column
grid to 2 and merging two cells into one field.

Seven columns per row, verbatim: 編號, 核定日期, 行政區, 案名, 地號, 實施者,
更新規劃單位. Plus `gazette_id` (the 統計至 publication date).

### 3.1 Refusal, not approximation

A structure the reader cannot read exactly raises `TableStructureError`
(exit 3) and nothing is written. Located faults, one per problem:

- merged cell — a grid edge with no ruling line across it
- ragged grid / ragged row — wrong cell count
- no table on page — ruling lines absent or undetectable
- cell content owned by a spanning cell

### 3.2 Page furniture and wrapping

- A cell wrapped across lines inside its boundary is re-joined by removing
  only the newlines (`urtpe/extract.py`).
- The city prints the page number inside the last row's 地號 cell on some
  pages. `strip_page_footer` removes it only when the trailing digits equal
  that page (`urtpe/extract.py`).
- The header band is not located by position. From 1151006 the city stopped
  drawing it after page 1, so grid row 0 became a real record; the test is
  content-based — a row whose 編號 fails `RECNO_RE` is a band, otherwise data
  (`urtpe/extract.py`).
- A defective export repeats one data row in the page header of every later
  page; `_dedupe_by_recno` keeps the first occurrence.

### 3.3 Publisher truncation — the two-fault distinction

A 地號 cell fails in two unrelated ways, and the distinction decides the
response (`AGENTS.md`, check-declared-parcel-counts):

1. **Reader fault** — page furniture inside the cell. Stripped, per §3.2.
2. **Publisher fault** — the city cut the cell at the printed row height and
   never drew the remainder. The text is absent from the PDF. Never repaired
   by inference; the record is excluded and named.

A cell is publisher-truncated when its text ends in a tail pattern
(`、，,` / digit / sub-parcel hyphen — the measured `…578、579-` of 編號 1005),
or when it lost its closing phrase while showing fewer parcels than its own
案名 declares. A cell whose closing phrase (`地號等N筆土地`) is present is
never count-checked: 48 rows per Gregorian gazette disagree with their 案名
and are complete as published.

Two bounded repairs exist, both with audit entries:

- **Corpus completion.** Another approval of the same unit elsewhere in the
  archive completes the cell, only when three checks all hold: same 段/小段,
  the truncated text is a literal prefix of the candidate's, and the
  candidate's parcel count equals the count the 案名 declares
  (`complete_truncated_cell`, `urtpe/extract.py`). The candidate corpus
  is built once per archive state and cached
  (`urtpe/corpus.py`, `.corpus_cache/` outside the output tree).
- **API recovery (opt-in).** `--recover-truncated` keeps the truncated row,
  and `urtpe/recovery_pass.py` re-identifies it through the city's own APIs
  (gis.uro ashx + UDD GeoServer) with four independent checks: same unit,
  surviving 案名 contained, declared count present, date closes. Recovered
  rows carry provenance and enter the flow; unresolvable rows are residuals,
  back on the plain exclusion path. Without the flag, output is
  byte-identical and no request is sent.

An empty 核定日期 cell is the mirror defect (publisher printed no date). The
recovery pass recovers it from the 案名 when exactly one approval date closes
(D9f-1, `urtpe/recovery_pass.py`).

The exclusion count is reported in the run output, the tripwire report and
`review_report.txt`. A short gazette never reads as a faithful copy.

### 3.4 Calendars

ROC (`115/8/27`) through the 2026-08-27 gazette; Gregorian from the
2026-09-24 gazette onward. Both accepted per cell — one publication may mix —
and normalized to ISO-8601 (`to_iso`, `urtpe/extract.py`). A year under
1911 is unambiguously ROC. `published_date` comes from the document's own
統計至 line.

---

## 4. Cleansing (stage 3) — `urtpe/cleanse.py`

Pure logic, no I/O. `RawRecord → CleanRecord` with three kinds of annotation:
`auto_fixes` (applied), `review_flags` (needs a person), and `parse_error`
(raw layer, kept in raw.tsv).

### 4.1 Known-error normalization (auto_fixes)

| Input | Output | Fix note |
| --- | --- | --- |
| 松化區 | 松山區 | 行政區錯字→松山區 |
| 計劃 | 計畫 | (name normalization) |
| ㄧ | 一 | (compatibility ideograph) |
| 事業換計畫 | 事業計畫 | 案名錯字→事業計畫 |
| 土地都市更新計畫案 | 土地都市更新事業計畫案 | 案名補事業(都市更新計畫案簡寫) |
| 地號 cell glued into 案名 | recovered from the 案名 tail | 地號自案名尾端復原(地號欄黏入案名) |
| single-parcel cell contradicting a count-1 案名 | trust the 案名 | 地號欄單筆地號與案名矛盾→依案名 |

A single record may carry several fixes. Every application is named, and
`data/patched_values.json` keeps the printed value of each one (§9).

### 4.2 Derived fields

From the 案名 and 地號 cells: `section`, `first_parcel`, `parcels`,
`aliases` (原地號 renumbering: `689地號(原726地號)`), `land_count`,
`orig_count` (`13筆(原11筆)`), `named_anchor` (`原東星大樓基地`),
`area_section` (甲/A/B 區段), `stage` (擬訂 = 0 / 變更 = 1 / 變更(第N次) = N)
and `track` (事業概要 / 事業計畫 / 權利變換). Combined-track 案名 carry two
stage ordinals, emitted additively as `stage_事業計畫` / `stage_權利變換`
(`urtpe/cleanse.py`).

The district read uses the corpus's own 行政區 column as its enum
(D14(b), `collect_districts`) — the city prints 臺北大安區 / 臺北士林區
(no 市) and 臺北市投區 (no 北), so a strict 臺北市-anchored regex misreads
them. A cell naming no district in the enum reads `''` and keeps the
mismatch flag; the system never infers the missing character.

### 4.3 Review flags (review_flags)

Ambiguity is surfaced, never resolved silently. Current measured set
(2026-10-28 gazette, 321 flagged nodes):

- 日期無法解析 — the date cell parsed to neither calendar
- 地號無法解析(缺少段小段) / (缺少地號清單)
- 行政區與地號行政區不一致(地號為X) — the two columns disagree
- 案名與地號段小段不一致(地號為X)
- family carries no land count; project_id keeps the ? placeholder

Link discovery adds flags after merge (§7): 孤兒案件未達相似度門檻,
階段與平台案件狀態不一致, 節點未能對應平台案件, 片段家族合併候選.

---

## 5. Correction ledger (stage 4) — `urtpe/ledger.py`

Manual corrections live in an append-only JSONL ledger, by default
`urtpe-gazettes/corrections.jsonl` (override: `URTPE_LEDGER` / `--ledger`;
an explicit empty string opts out for forensic runs). It applies on every
PDF ingest — an operator cannot drop corrections by omitting an option.

Keyed on **the land core of the 案名 + the printed approval date**, never on 編號.
編號 is a coordinate in a newest-first mutable list; the city prepends new approvals
and re-dates historical rows, so a 編號-keyed patch lands on a different
row after the next publication. Both parts of the key are read before the first
correction is set. A row whose 案名 states no land core (10 of 1,459) keeps the text of
its 地號 cell as its name. An entry is applied only when its key fits **exactly one** row.

**How to write a new entry** (`stable-ledger-key`, since 2026-12-30):

1. Take the land core of the 案名 as the reader gives it, for example `文山區萬隆段二小段519地號等56筆`:
   `python -c "from urtpe.links import extract_landcore_from_case_name as f; print(f('<案名>'))"`.
2. Write it in `match_land_core`. Write the day that the gazette prints in `match_iso_date`, in ISO form: `2017-05-10` for a
   printed `2017/5/10`. Nothing checks this form, and another one matches no row.
3. For an `accept_removal` entry, write the text of the 地號 cell as `ledger.normalize_land()` gives it, without spaces
   and `、`. `reconcile` compares two gazettes cell by cell, and a cell that is copied as it is matches nothing.
4. When the 案名 states no land core, write the text of the 地號 cell.

The 15 entries before that day hold the text of a cell. `urtpe/ledger_land_cores.json` gives
the land core of the 案名 for each of them. It is a list of names and holds no correction. Nothing
adds to it. An entry with another cell text is matched by that text, as before, and is lost when the
text changes. No land core is ever computed from a cell: the cell of 犁和段一小段165 (2009-01-15) begins
with parcel 102.

Entry kinds:

| Kind | Effect |
| --- | --- |
| field correction | sets one of the correctable fields (track, stage, land_count, …) |
| `confirm_merge` | unions a record pair before similarity scoring — a §6.8 borderline pair a person confirmed (D5) |
| `accept_removal` | lets reconciliation accept a genuine city-side deletion |

Entries are only ever appended. Fixing a wrong correction means appending
one that supersedes it (`supersedes`), which keeps the history. Applied,
unmatched and superseded entries are all named in the run report. Measured
2026-11-13: 14 effective entries — eight confirmed merges (吉林676, 萬隆519,
河堤399 and the five families of 2026-11-13) and six field corrections
(`land_count`, `stage` twice, `stage_index` twice, `iso_date`).

The ledger has no field for the old value and needs none. It is applied on
every PDF ingest to a record that was just read, so the replaced value is in
hand each time. `data/patched_values.json` keeps it (§9).

**An entry can stop to match**, when the city corrects a 案名 or a date, or when two rows fit. The
ingest then goes on, and the correction is not in the payload. The key was the text of the 地號 cell until
2026-12-30, and that text changes when an ingest completes a cut cell from another source:
the confirmed merge of 萬隆519 and 萬隆623 was lost from 2026-12-16 on, and nobody saw it for
a week. So each PDF ingest writes what the ledger did to `data/ledger_outcome.json` (§9), and
the status page names each entry that was not applied (§11.5).

**A line that cannot be read stops the ingest** (`stop-on-unreadable-ledger-line`, 2026-12-25). Before that the
reader went on to the next line. The correction was lost without a word, and when the lost line superseded an older
entry, the older and wrong value came back. The ingest now checks the ledger before it reads the PDF, names each such
line by its number, writes nothing and exits 8. The release-diff report refuses too and keeps the old report. A
rebuild with `--from-js` reads no ledger and goes on.

The ledger runs **before** the tripwire report and the census gate, because
both must speak about the partition that is actually emitted (`urtpe/cli.py`).

---

## 6. Merge (stage 5) — `urtpe/merge.py`

About half of the records are repeat stage approvals of the same 更新單元 (the page `docs/etl_process.html` holds the measured share). Identity is
found by weighted similarity, never equality — parcel coverage changes and
renumbering break exact keys.

- Candidates: records sharing (district, section), plus shared named anchors.
- Score `score(r1, r2)`, a weighted sum whose weights add up to 0.95: section .35, first parcel .2, parcel-set
  Jaccard .3, count bridge .1 (`urtpe/merge.py`). Named anchors score 1.0.
  Alias bridges (renumbering) score 0.95; a count bridge (`原N筆`) scores 0.8.
- Site-shrink rule (S13): when district+section+first-parcel match exactly and
  one record's `orig_count` equals the other's `land_count` — the gazette's
  own (原N筆) — the Jaccard term is dropped and the rest renormalized. A plan
  change that replaces the parcel set must not split its family.
- Threshold: link at **≥ 0.7** (`LINK_THRESHOLD`), flag the band 0.5–0.7 as
  borderline pairs for review (`FLAG_THRESHOLD`).
- Clustering: union-find over linked pairs; ledger-confirmed pairs union
  before scoring.

Each family gets:

- **Anchor** — newest 核定日期; tie-break to lowest recno (`pick_anchor`).
  The anchor is the family's 現況 record.
- **project_id** — the anchor's normalized land-core slug:
  `{district}-{section}-{first_parcel}地號等{count}筆` (`slug_for`). The count
  falls back to the family when the anchor carries none; `?` stands honestly
  when no member answers, with a flag. Families with identical slugs get
  `-2`, `-3` suffixes.

project_id is **not a stable identity** — it is the slug of the latest
approval's land core and churns (~11% of multi-record families have moved).
Within one gazette use recno; across sources use the land core
`{district}{section}{first_parcel}地號等{count}筆`.

The census gate (`Tripwire.check_partition`, `urtpe/tripwire.py`) then
verifies the partition is total and disjoint: every cleansed record belongs
to exactly one family, members sum to the record count, and the counts agree.
A violation exits 4 and nothing is written.

---

## 7. Link discovery (stage 6, `--links`) — `urtpe/links.py`

The largest module (both portal adapters). `--links` is
recommended and advisory by design (D5); the default path runs without it and
the emission-fault check then names the absence. Discovery runs against the
merged families, before the graph document is built.

Per project, keyed on the anchor's land core:

1. **Cache check** — `data/.link_cache/<project_id>/result.json` hit means
   zero HTTP calls for that project. The cache is the durable middle layer,
   not scratch: ~727 project dirs, plus `view.html` and `last_answered.json` per project,
   `portal_index.json` (bulk index of ~110 newest national entries — the
   crawl is WAF-capped), and `no_match_ledger.json` (sweep negatives, 14-day
   TTL). Cache dirs migrate across project_id churn through
   `data/project_aliases.json` (tracked configuration); a project can have more
   than one former name there, and each is read.
2. **Taipei platform JSON API** — `Get_updcase_list.ashx` by section +
   first parcel (both the 案名's section and the 地號 cell's own form), then
   `Get_project168_second.ashx` per case_id for the 34-field milestone map
   (`STAGE_FIELD_MAP`, `urtpe/links.py`), plus third.ashx (implementation)
   and fourth.ashx (rewards).
3. **National portal supplement** — the bulk index resolves the project's
   `view/N` page; the page supplies 推動歷程 milestones and the `twur_url`.
   A strict matcher accepts a page only on section + parcel + count equality
   (notation-normalized). The curated fallback `data/taipei_case_ids.json`
   and `data/twur_overrides.json` (one human-verified entry) resolve the
   rare misses.
4. **Status** — `resolved` (city case ids + milestones) / `resolved_no_city`
   / `unresolved` / `error`. Results land in `crawl_log.tsv`.

Attachment (`attach_links_to_projects`, `urtpe/links.py`) writes
project-level `links` onto each Project: `twur`, `taipei` (sorted case ids),
`milestones_national`, `milestones_taipei`, plus per-case dicts
(`case_milestones`, `milestones_source`, `case_schedules`, `superseded_by`,
`view_verified_case_ids`). Date-aligned anchoring binds each case to the
recno nodes it belongs to.

All fetches use browser-like headers, exponential-backoff retries, and
gzip/deflate decoding. The single-writer lock covers the cache; the coverage
guard (`urtpe/coverage.py`) wraps discovery and aborts before emission when a
coverage flag drops or every identity re-keys — the shape of the 2026-08-24
incident, where four concurrent runs wiped 47 caches.

The overnight sweep `scripts/fetch_remaining_national_portal.py` backfills
projects still missing twur links (WAF-polite: 60–180 s sleeps, `--deadline`
default 06:30, or `--max-minutes`), writes into the same cache, and regenerates the viewer by
spawning `--from-js --links --viewer`. The task `urtpe-nightly-sweep` runs it
on Wednesday at 03:30 with `--wait-minutes 90 --max-minutes 120 --deadline 00:15 --reprobe-days 13 --publish` (daily at 00:30 until
2026-12-24). A project without a match is asked again on the second Wednesday: with the default of 14 days its last
probe is some seconds too young, and it would wait for a third week. Since 2026-11-22 (A8, `2e37855`) it
takes the single-writer lock over `data/` for the crawl, releases it before the
rebuild, rebuilds only when a project changed, and logs each run to
`data/.link_cache/sweep_runs.jsonl`. A productive night leaves two rebuilt payload
files that nothing commits. The coordinator watches both files, so the first new
gazette would stop the cycle with `dirty_tree` (exit 6; measured 2026-11-29, board
U10). The option `--publish` (default off, A9) closes that gap: after a rebuild that
followed an update, the sweep runs `scripts/publish_emission.py --sweep-triggered`.
The task `urtpe-nightly-sweep` has carried `--publish` since 2026-11-29; the nights of 2026-12-04 and 2026-12-10 published one link each.

---

## 8. Gates — ordered, before any artifact is written

Every gate evaluates before the first emitted file is written, so a refused ingestion leaves
raw.tsv, clean.tsv, merged.tsv, projects.json and the viewer payload exactly
as they were. Two refusals come after a write: at exit 2 the change set stands in the archive, and at the coverage
guard (exit 1) the link cache has already changed. A check that runs after the damage is not a check.

| Order | Gate | Module | Refusal |
| --- | --- | --- | --- |
| pre-read | single-writer lock | `urtpe/lock.py` | exit 5 |
| pre-read | every line of the correction ledger can be read | `urtpe/ledger.py` | exit 8 |
| pre-read, rebuild only | the payload document is a whole partition (`check_emitted_partition`) | `urtpe/tripwire.py` | exit 4 |
| after read | structural faults | `urtpe/extract.py` | exit 3 |
| after read | completeness tripwire: 編號 contiguity (minus explained exclusions), unparsed dates, pages with no table | `urtpe/tripwire.py` | exit 4 |
| after merge | census partition: total, disjoint, counts agree | `urtpe/tripwire.py` | exit 4 |
| after merge | reconciliation vs. the archived predecessor | `urtpe/reconcile.py` | exit 2 |
| after links | coverage guard: no project loses its city cases or its national link in the cache, and not every identity changes | `urtpe/coverage.py` | exit 1 |
| on emission | emission-fault check: link/implementation data wholly absent; badge/flag disagreement | `urtpe/emission.py` | warning only |

Exit codes are a contract (`AGENTS.md`):

| Code | Meaning | State on disk |
| --- | --- | --- |
| 0 | success | written |
| 2 | unexplained reconcile changes, `--allow-reconcile-block` not given | change set in the archive written, emission not written |
| 3 | `TableStructureError` | nothing written |
| 4 | `TripwireFailure` (incl. census) | nothing written |
| 5 | `LockHeld` | nothing written |
| 8 | `UnreadableLedgerError` (6 and 7 are codes of the cycle) | nothing written |
| 1 | anything else | not a contract — diagnose before retrying |

Reconciliation compares the new gazette against its archived predecessor.
Per-record content diffing is unsound here — the city edits historical rows
and re-sorts the export, so a deletion, an edit and a re-dating are the same
observation. Three signals are authoritative: approvals newer than the
predecessor's newest date, net record change, and calendar. Historical
movement is reported, never treated as removal. Blocking conditions are the
ones the data does support: the list shrinking, the newest cohort withdrawn,
a total re-key. Each comparison is persisted per publication to
`urtpe-gazettes/change_sets/`.

On the `--from-js` path the partition gate runs on the payload document as it
is on disk, before the loader rebuilds families from nodes
(`urtpe/cli.py`), with clean.tsv's recnos as the independent reference.

---

## 9. Graph emission (stage 7) — `urtpe/graph.py`

`build_graph_document` (`urtpe/graph.py`) attaches the discovered links
and emits schema v2:

```json
{
  "schema_version": 2,
  "generated_at": "...", "source": "...", "published_date": "2026-10-28",
  "counts": {"projects": 675, "records": 1444},
  "projects": [ <project graph>, ... ]
}
```

Per project (`build_project_graph`, `urtpe/graph.py`):

- **nodes** — one per record, sorted by (ymd, recno): `recno`, `date` (ISO),
  `stage`, `stage_index`, `track`, `area`, `is_current` (the anchor),
  `case_name`, `name_raw`, `land`, `section`, `first_parcel`, `parcels`,
  `aliases`, `land_count`, `orig_count`, `named_anchor`, `area_section`,
  `implementer`, `planner`, `review_flags`, `auto_fixes`, `district`,
  `district_land`, the per-track stages, and — when present — `links`,
  `implementation`, `recovery`.
- **edges** — deduplicated `{from, to, kind}`:
  - `revision`: the chain ordered by date converging on the anchor
  - `track`: per-track chains (事業計畫, 權利變換, …)
  - `section`: A/B 區段 branches within one stage/track
- project-level `links`, `implementation`, `rewards`, `published_date`.
- `rewards_by_case` on the current node only (`one-form-for-every-row`): the rewards of each case of the
  current approval, and of each case that `implementation_by_area` names (four split units have the newest case of an area on an older row).
  `rewards` of the project is one set over all its cases, and a case that nobody approved can supply it.

Flag hygiene at emission: duplicates collapse (the 2026-10-06 dataset carried
1,162 copies of one flag — one per `--links` run) and order is a stable key
(case id, then text), so a merge that reorders a family cannot reorder its
flags (`urtpe/graph.py`).

Artifacts written across a full run:

| File | Writer | Content |
| --- | --- | --- |
| `data/raw.tsv` | `io.raw_to_tsv` | every row verbatim + parse_error |
| `data/clean.tsv` | `io.clean_to_tsv` | 24 columns, all derived fields |
| `data/merged.tsv` | `io.merged_to_tsv` | clean + project_id + is_current |
| `data/projects.json` | `io.write_json` | the full graph document |
| `data/patched_values.json` | `patched_values.build` | what the gazette gave for each patched value; git-ignored; PDF ingest only |
| `data/ledger_outcome.json` | `ledger.outcome_document` | what the correction ledger did, and each entry that was not applied; git-ignored; PDF ingest only |
| `data/review_report.txt` | `report.review_report` | tripwire, reconcile, ledger, fixes, flags, families, borderline pairs |
| `data/crawl_log.tsv` | `links.write_crawl_log` | per-project discovery status |
| `viewer/projects.data.js` | `viewer.write_projects_js` | `window.PROJECTS = {…};` — the approvals of the viewer |
| `viewer/patched_values.data.js` | `viewer.write_patched_values_js` | `window.PATCHED_VALUES = {…};` — the published part of `patched_values.json`; PDF ingest only; the page draws its 修正 marks from it |

A run against the repo's own tree refreshes `viewer/` even without `--viewer`
(`urtpe/cli.py`). Note the diff of more than 25 MB: `projects.json`,
`projects.data.js` and the three TSVs are tracked; stage deliberately. A rebuild does not write the TSVs.

**`data/patched_values.json`** (`urtpe/patched_values.py`, since 2026-12-24) has
one entry for each field that a patch changed: field, original, new value,
reason, source and date. The gazette of 2026-12-17 gives 19 entries: 13 fixes
and 6 corrections. The one of 2026-11-25 gives 18 completions more.

| `source` | What changed the value |
| --- | --- |
| `completion` | the reader completed a cut 地號 cell from another archived gazette (§3.3) |
| `recovery` | the city's APIs gave a cut 地號 cell or an empty date cell |
| `auto_fix` | a cleansing fix (§4.1) |
| `ledger` | a field correction (§5) |


- **The key** is the land core of the 案名 and the approval date, both as
  `projects.json` shows them. 德惠813-1 is printed with 2017-05-10 and corrected
  to 2018-05-10, so its key has 2018-05-10. Two approvals can share a key;
  `key_records` says so, and then the 案名 decides.
- **Only an ingest of a PDF writes it**, together with the emission. A refused
  run and a `--from-js` rebuild (the sweep, a repair) leave it as it is. It
  belongs to the payload with the same `generated_at`.
- **No file, or `original_recorded: false`, means "not recorded".** An empty
  original with `true` means that the city printed nothing.
- **`raw.tsv` holds the cell after a completion or a recovery.** For these two
  sources, only this file has the text that the PDF prints.

**`viewer/patched_values.data.js`** (`patched-values-on-the-page`, board step 20b) is the part
of it that the site publishes. Each entry holds the 案名 and the approval date as the node shows them,
the field, the source, the old and the new value. It holds no reason, because the notes of the ledger are
written for us, and no `stage_index`, because no page shows that number. An ingest of a PDF writes it
beside `projects.data.js`, and `publish_emission.py` commits both. A refused run and a `--from-js`
rebuild leave it as it is. The page marks each value
of it with 修正, but only when the file has the `generated_at` of the payload, one approval alone fits the
entry, and the value on the page is the last new one. If not, there is no mark and no error. Its `?v=` in
`index.html` holds a digest of its content. To make it without an ingest:

1. Run `python scripts/write_patched_values_js.py`. It refuses (exit 2) when `data/patched_values.json`
   is missing, cannot be read, or belongs to another ingest than the payload of the viewer.
2. Commit `viewer/patched_values.data.js` and `viewer/index.html`. An uncommitted one stops the next gazette (exit 6) and the
   publication of the sweep.

**`data/ledger_outcome.json`** (`urtpe/ledger.py`, `unmatched-ledger-warning`) says whether the
ledger was applied, how many entries were applied, and lists each entry that was not: a key of
it matched no row or more than one. Each key stands
there with its number of rows, so a lost confirmation shows which of its two rows is missing.
It follows the same rule as `patched_values.json`: only an ingest of a PDF writes it, a refused
run and a `--from-js` rebuild leave it as it is, and it belongs to the payload with the same
`generated_at`. An ingest with `--ledger ""` writes `ledger_applied: false`.

---

## 10. The viewer (stage 8) — `viewer/index.html` + `viewer/app.js`

`viewer/ui.js` holds the parts that know nothing about the data: escape a text, colour a
district, a long list, the drop-down filters. `index.html` loads it before `app.js`, in
one scope, so no name may stand in both (since 2026-12-25, board item O4).

`viewer/applications.js` shows the applications of the district pages beside the approvals (since
2026-12-25, `applications-in-the-viewer`, board item O8). It does so only when the payload has
`applications_observed_at` or when an application file is loaded. Both exist since 2026-12-27, so the public page shows them.
The parts "Page structure" and "Milestone cards" below also say what the page is without them, because a missing file leaves that page;
`docs/viewer/applications-page-design.md` describes the page with them. An application is known by
its case number and its 行政區, and a circle without a gazette row is always dashed.

A static `file://` site. No dev server, no fetch — the page loads one
style file, three scripts (`ui.js`, `applications.js`, `app.js`) and four data files (`projects.data.js`, `patched_values.data.js`,
`applications.stamp.js` and the `applications.data.js` that the stamp names), and a script tag bypasses file:// CORS.

`write_projects_js` also rewrites the `?v=` cache-bust in `index.html` and
`dashboard.html` (`urtpe/viewer.py`). There are two versions since 2026-12-25:

- the payload: publication date + a 4-hex digest of date-and-counts;
- the scripts and styles: publication date + an 8-hex digest of their content,
  one for all of them, without a difference between CRLF and LF.

Identical data and scripts yield identical versions, so an unchanged re-run does
not churn the pages. Both pages are owned paths of the cycle, so a commit that
changes a script or style also carries the new version: run `python -m
urtpe.viewer` before the commit (`tests/test_viewer_consistency.py` compares the
two). `consistency_faults` then
verifies the file on disk carries this run's `published_date` and `counts`.

### Page structure

With the applications (`viewer/applications.js`): the header has one line for each page of the city and the block 「怎麼算的？」. The list
holds three kinds of rows, 核定單元, 審議中單元 and 其他單元 (hidden at the start). The filters stand in three groups: 共用 (地區, 事業種類),
核定 (核定年度, 計畫與執行) and 申請 (目前辦理情形, 審議進度, 標記). The list has an order: 最新日期, 最新案件編號 or 核定表編號.
The title of a unit shows its uid. Without them:

- `<header>` — title, links to the dashboard and the 關於 page, meta line
  (`675 個專案 / 1444 筆記錄 · 統計至 2026-10-28`), search box (`#filter`).
- `#filters` — four dropdown dimensions: 地區 (district), 年度 (year),
  事業種類 (track), 計畫與執行 (construction stage: 建照/開工/使照/已失效/
  自行撤回/已駁回 + tracks).
- `#list` — project list, sorted by the 現況 record's recno; each item shows
  district color chip, project_id, construction-stage chip, dead-end chip,
  record count (+ virtual orphans), implementer, base area.
- `#detail` — the selected project: timeline graph, detail table, and then one
  section for each case with its cards (dates, implementation, rewards). Without
  the application file: the cards of the project, as before.

### Timeline graph (SVG)

Columns are tracks (事業概要 → 事業計畫 → 事業計畫、權利變換 → 權利變換),
section branches per column. Rows are content-addressed: approval rows 64 px,
execution-event rows 32 px (`viewer/app.js`, viewer-graph-layout spec).
Three sources interleave by date: real approval nodes, **virtual orphan
nodes** (platform cases no gazette record cites — `links.orphan_nodes`,
rendered with a `(未核定)` tag when undated), and execution events 建照 →
開工 → 使照 (`buildConstructionChain`). The 使照 date has three witnesses
(city, national, building-authority permit data) and the permit record
decides disagreements. With the application file, the line below 建照核發日期 is
the number of the building licence (`links.licences`), and below 使照核發日期 the
number of the use permit, each with its day only when the city states another
one. A date of the last 100 days without a number says
「執照尚未上傳」. Nothing stands below 開工日期; the case that gave a date is in the tooltip.

Badges per node:

- **北** — the node's anchored Taipei case, linking to its
  `r_progress_detail.aspx` page
- **國** — the national portal: bound per-label by stage+track+date
  (`bindNationalLabels`, `viewer/app.js`), or on nodes whose case the
  view page itself names (`view_verified_case_ids`)
- **現況** — the anchor node

### Milestone cards

`renderMilestones` (`viewer/app.js`) renders two `<details>` cards:
推動歷程 (國土署) from `links.milestones_national`, and 階段辦理過程 (台北市)
from `links.milestones_taipei` — or a placeholder with a portal link when the
city data is absent but `twur` exists. 執行階段 (implementation) and 獎勵資料
(rewards) cards render from the third/fourth ashx payload.

With the application file the page has one form for every row (`renderSections`,
`viewer/applications.js`, `one-form-for-every-row`). The newest application that is open and
newer than the approvals has a section, which names the others by number; then comes the
section of the current approval. Each card holds the data of
the case that the title names. The cards of the whole project above are not drawn.

The city gives a case number to each zone of a plan. The page shows the zones as one circle, one row and one section, with
one column for each zone in every card (`planKey`, `joinZones`, `columnCard`). A zone that nobody asked about reads 未讀取.
A value that differs between the pages of the city stands beside the base with its source, in the table and in the section
(`compared`). The base is 更新案件進度查詢 for a case under review and 核定表 for an approval. For this the daily file names
`platform_applicant` and `platform_place` when they differ from the district page, and it carries `detail` for each open zone that
somebody has read. The questions of the lane stay the same.

### Detail table

Essential columns first (recno, date, stage, track, is_current, case_name,
land, section, implementer, planner, **review_flags**, **auto_fixes**,
**recovery**), full columns on expand (parcels, aliases, counts, anchor,
area_section). Recovered rows render provenance badges: 復原, 部分清單,
修正…, A/B併案, 日期±1, and the memo disagreement badge (`viewer/app.js`).

### Policy dashboard — `viewer/dashboard.html` + `viewer/dashboard.js`

A second page over the same payload. It loads `projects.data.js` with the
`?v=` that `index.html` names, flattens each project to one row in the
browser (stage, idle time, the two review intervals, households, public
land) and computes every figure at render time — nothing on the page is
typed by hand, so the figures move with the payload (`policy-dashboard`
spec). Since step 35 (`one-stage-for-each-unit`, decision O-D28) the pipeline
calculates the one stage of each unit and publishes it as `links.stage`; the
dashboard and the graph list read the same field, so the two pages cannot
disagree. The stage reads the building licences, the use permits and, for a
unit with areas, the word of each area's own case; a licence of the unit
counts as a 建照 when the city states no date. A start date that stands before
the building permit of one case is kept and named in `links.stage_note`, and
never corrected. Four sections: stalled cases, review workload and speed, relocation
demand, public land. Its state — district, language, review view — lives in
the URL hash, so a view can be linked.

The review chart has two views, switched in its own card:

- **中位數** (default) — the median of both intervals by year of first
  approval: application → first approval, and application → the approval
  before the building permit.
- **完整** (`#review=full`) — the spread behind those medians. The pre-permit
  interval is a fan: a light band from shortest to longest, a darker band
  from the 25th to the 75th percentile, the median as a line, in straight
  segments. The first-approval interval is one box per year: a thin line, a
  box, a dot at the median. One tooltip per year lists the five values and
  the project count of both intervals. A percentile is read by linear
  interpolation between the two nearest ranks, to one decimal.

The page's own 定義與限制 block states each rule to the reader. Unlike the
viewer's smoke script, the dashboard's render path is in pytest:
`tests/test_dashboard_rules.py` renders the real page through
`node scripts/dashboard_smoke.js` (a stub DOM) and asserts on what it shows.

### Publishing

The site is GitHub Pages at `https://happypig.github.io/urTPE` (canonical
address in `viewer/deploy.json`, case-sensitive). `viewer/` is published from
`main`; a commit touching it leaves the live site stale until pushed —
`python scripts/check_deploy.py` reports fresh / stale / missing per artifact
against the served bytes.

Render-path regression check (manual, not in pytest):
`node scripts/viewer_smoke.js` runs the real `init() → renderList() →
renderDetail()` path against the payload in a stub DOM. It runs the scripts that
`index.html` names, so a script without a tag fails. It accepts the header of a payload
with applications and of one without (since 2026-12-25). The cycle runs it too, after
the tests, and a failure stops the publication (§11). So it holds only what a fault of
the code can break. Since 2026-12-25 it also checks that each change box has a line to
its record and that `viewer/app.css` gives this line a stroke: for months the line was
drawn and nobody could see it. Whether a label or a box fits depends on the data. That
is checked on a frozen fixture, in `tests/test_change_boxes.py`.

---

## 11. Operating the pipeline — the update runbook

The scheduled `urtpe-cycle` task (daily 00:30) runs `scripts/run_cycle.py`. For
a new archived gazette it runs sections 11.1 to 11.3 by itself, then the tests
and the viewer smoke run, and it stops at the first refusal. The exceptions are the renewals of the permit files and of the licence files, and
the poll of the 168 list: when it fails, the cycle goes on. Before the ingest it asks
the city host for an answer, and without one the gazette waits for the next run
(section 11.5). After a finished
ingest it runs two child commands, in this order: `scripts/publish_emission.py`,
then `scripts/publish_release_diff.py`. The pollers never ingest. The
coordinator's own use of git is one read-only `git status`; the commits and the
pushes belong to the two children (openspec `a5-cycle-emission-publication`,
decided 2026-11-23: the person's review gate on the emission is gone, and the
person's role is diagnosis).

`publish_emission.py` commits the ten emission paths (`data/projects.json`,
`data/raw.tsv`, `data/clean.tsv`, `data/merged.tsv`, `data/review_report.txt`,
`viewer/projects.data.js`, `viewer/patched_values.data.js` (since 2026-12-29, §9),
`viewer/index.html`, `viewer/dashboard.html`, `openspec/config.yaml`) in one
path-limited commit, and pushes `main`, then asks the remote whether it holds the
commit. It refuses, and commits nothing, when a tracked file under `urtpe/` or
`scripts/` has an uncommitted change, and when the payload's record count is
lower than the committed payload's: the dataset only grows, so a drop names a
defect. The pages are committed and pushed after the emission they describe, so
they never describe data the viewer does not serve. Two pushes, two Pages builds:
between them the site may show the new data with the old pages, and if the second
child fails that lag stays until a retry (`check_deploy.py` reports it stale).
The nightly sweep can call the same script with `--sweep-triggered`
(A9, only when the sweep runs with `--publish`). That mode skips the
record-count check, because a sweep never changes the record count. It keeps the
other refusals, and it refuses when it cannot count the projects that gained a
`twur` link. It commits with the message `chore: nightly sweep rebuild (twur
links added: N)`, never "gazette". A failure is recorded in `sweep_runs.jsonl` as
`publish: failed` with `publish_exit`, and the sweep exits 1. The next night
retries it.
In that mode the publisher also checks that the change is one a sweep makes (A11).
It refuses, and names the first violations, when another owned path changed, when a
project id or the project order changed, when a changed project did not gain or change
its `twur` link, or when a field other than `links.twur`, `links.milestones_national`,
`links.twur_name` or the node field `national_badges` differs. It checks both payload
files. A night outside that list is not published; the status page shows it, and a
reviewed change widens the list. A refusal does not clear itself: a cache change that
another writer made (a hand refresh) lands in every later night's diff, so a person must
commit or revert it. The default mode never runs this check.
`publish_release_diff.py` regenerates,
commits and pushes only the four generated pages (`docs/release-diff.html`,
`docs/coverage-report.html`, `docs/domain-model.html`, `docs/etl_process.html`),
as one set, when the report or the payload's project or record count changed. Do
not use it to publish a new payload: its path-limited commit excludes the
dataset, the viewer and every other path.

The cycle stops by design at `tests` when a check of the live payload fails. Since
A11 (decided 2026-11-29, U-D12) those checks do not pin a count that a sweep night or
a gazette moves. The badge test compares the payload's own `national_badges` flag with
an independent recomputation of the rule, node by node. The joined-node test keeps floors
at its first documented values. So routine drift does not stop the cycle, and no person
re-pins. A stop at `tests` now names a real defect: a flag that disagrees with the rule,
a badge on a project with no national page, or a population that fell below its floor.
Diagnose it, and resume the hash (section 11.5).

A manual PDF-to-publication run follows these steps.

**What a finished step does not prove.** A finished refresh of the cache does not change the viewer: the payload holds the new answers
only after a rebuild. An ingest that ends with 0 does not prove that the city's answers in the cache are new: it takes what the cache
holds for a known project, and section 11.5 tells where the age stands. So a run by hand also needs the four steps that the cycle does
between the ingest (11.2) and the checks (11.3), in this order: `python scripts/refresh_awaiting_caches.py`, then
`python scripts/find_new_cases.py --apply`, then `python scripts/renew_permit_files.py --apply` and the same with `--files licences`, then the rebuild,
`python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer --links`.

### 11.1 Acquire the inputs

1. Run `git status --short` and check that no other writer owns this output
   tree. Leave another session's changed and staged files alone.
2. Run `python scripts/poll_gazette.py`. A `new_gazette` result archives a
   content-hashed PDF under `D:\project\urtpe-gazettes\`. `unchanged` or
   `reuploaded` means this poll archived no new PDF. A later poll reports the
   page `unchanged` after an earlier one archived it, so read the archive and
   compare the newest gazette's date with the dataset's, not the status word
   alone.
3. Run `python scripts/poll_p168.py` to refresh the archived 168-list snapshot.
   The post-ingest command verifies and copies that snapshot for the coverage
   report; neither poller ingests.
4. Read the archived PDF's date from the poller output and archive index. Use
   that archived path for ingestion, not the publisher's repointed live link.

### 11.2 Ingest the archived PDF

1. Run `python -m urtpe.cli "D:\project\urtpe-gazettes\核定案件-YYYY-MM-DD.pdf" -o data --viewer viewer --links --recover-truncated`.
   Include `--recover-truncated`: without it the CLI excludes publisher-truncated
   rows and sends no recovery request. On 2026-11-12 the flag recovered all
   four excluded rows and changed the emission from 1,444 / 674 to 1,448 / 676.
2. Read the tripwire, reconcile, ledger, recovery and exclusion output. Any
   `[CENSUS]` or `[EMISSION]` line names a real defect. Unmatched ledger entries
   need investigation, not an assumed successful correction.
3. Stop on CLI exit 2, 3, 4, 5 or 8. These are refusals, not transient failures.
   Diagnose the named cause; never pass `--allow-reconcile-block` or
   `--no-archive` to get past it. Exit 0 means the CLI wrote its output; it
   does not mean that git committed it.

### 11.3 Verify, repair and generate

1. Run `python scripts/post_ingest_check.py` from the repository root. It
   compares recno sets and duplicates across `raw.tsv` (編號), `clean.tsv`,
   `merged.tsv`, graph nodes and the viewer payload. It then checks graph and
   viewer equality, project ids, graph structure, the viewer smoke harness,
   standing silent-failure checks, coverage proofs and offline consistency tests.
2. Let the command apply only its named bounded repairs. Named truncation
   residuals permit one re-ingest of the same hash-verified archived PDF with
   `--recover-truncated`. A sole graph/viewer mismatch permits the existing
   `--from-js ... --links` rebuild. Any other fault stops the command. A broken
   record partition never qualifies for a viewer-only repair.
3. Require a successful recheck. Only then does the command update, in order,
   `docs/etl_process.html`, `docs/domain-model.html`, `docs/release-diff.html`
   and `docs/coverage-report.html`. It also updates the current-dataset sentence
   in `openspec/config.yaml` and refreshes `data/p168_all.json` from the verified
   archived snapshot. A final validation checks the generated state.
   A line `[WARN] <project>: <field> shows data of <case>` names a value whose case is not one
   of the project. It changes neither the exit code nor the repairs, and the status page shows
   the same finding. Look with `python scripts/remove_foreign_cases.py`, then run it with
   `--apply`, rebuild and publish in one sitting.
4. Run `python scripts/post_ingest_check.py --check-only` for a later read-only
   verification. It writes nothing and generates no reports. It checks the two
   documentation pages for stale fields; it does not compare release or coverage
   report freshness.
5. Run `python -m pytest` when code or tests changed. The post-ingest command
   runs its named focused tests, not the full suite.

### 11.4 Review and publish

The scheduled cycle does this section by itself after a finished ingest
(`scripts/publish_emission.py`, then `scripts/publish_release_diff.py`). Follow
it by hand only for a run that did not go through the cycle.

To roll back an emission that is already served, run `git revert` on its commit,
push, and fix the cause. The cycle never rewrites history, and it never ingests a
finished hash again.

1. Review the generated pages and `git diff`. Check the payload date and counts,
   dated historical examples, bilingual passages and coverage evidence. Review
   the large dataset diff rather than staging the whole tree blindly.
2. Commit only this run's owned paths, with a path-limited commit. Include the
   tracked TSVs, `data/projects.json`, `data/review_report.txt`, the viewer files
   changed by the emission, `openspec/config.yaml`, all four generated HTML
   reports and any intentionally changed tests or source files. The post-ingest
   command deliberately performs no git operation.
3. Push `main` with `git push origin main`. Confirm that the remote holds the
   commit; a detached `HEAD` can otherwise leave the remote unchanged.
4. Run `python scripts/check_deploy.py` after Pages builds. Every artifact in
   `viewer/deploy.json`, including both documentation pages and both dependent
   reports, must be `fresh`. `stale` after a confirmed push can be propagation
   delay: check the Pages build, then run the comparison again. Never call a
   pushed commit a deployed build before this check passes.

### 11.5 When the cycle stops or the publication fails

The cycle records each run in `cycle_log.jsonl`, and keeps the state of each
gazette hash in `cycle_state.json`, both in the archive root. It writes a local
status page, `cycle_status.html`, beside them. The page warns when no run is
recorded for 36 hours.

A failed poll of the 168 list does not stop a cycle (`poll-168-not-fatal`, 2026-12-24). That list
decides nothing about a gazette. The snapshot of the poll serves the coverage report, which then
uses the last good one. Failed means a non-zero exit, no answer in 300 seconds, an answer that the cycle cannot
read, or a poller that does not start. The record keeps the outcome in `polls.p168` and the cause
in `poll_causes.p168`. The run keeps its own outcome, so a quiet day stays `nothing_new` with exit
0. The page marks the row with the cause, and it warns since when no 168 poll was good. A good
`poll_p168.py` run by hand ends that warning when the page is written again (`cycle_status.py`, or
the next scheduled job).

**The files of the use permits never stop a cycle either** (`permit-files-renewed`). Directly before the rebuild the cycle asks data.taipei for
newer files. Whatever happens there, the gazette is published. The record keeps the result in `permit_files`, and the page shows it on the row of
the run: how many permits are new, or the word and the cause when the held files stayed. `refused` in January means that the current
file started again and the file of the past years does not hold the old year yet. Wait: the next gazette asks again. When it stays for
weeks, or in another month, compare the named permits with the site of the authority. A permit that the authority withdrew must be accepted by a person:
`renew_permit_files.py --apply --accept-loss <number>`, then rebuild and publish in the same sitting. `failed` and `timeout` need no
person, unless each gazette shows them.
The files of the building licences follow the same rules in a step of their own (`renew_licences`, `licence_files` in the record, `--files licences` by
hand), so one pair never holds back the other. The page warns when the newest entry of a pair was more than 100 days old on the day of its last
good renewal: the title of the current dataset names the year, and a new year can get a dataset of its own. Then look for it on data.taipei.

**The page names a known unit that an ingest split** (`split-unit-on-the-status-page`). Each time it is written, it compares the payload with
the identity ledger. It warns when one uid stands on two or more projects, or when one project holds two or more uids, and names them.
Decide first if it is one unit. If it is, append a `confirm_merge` to the correction ledger (two projects) or a `merge` to the identity ledger
(two uids), and ingest the gazette again after a `confirm_merge`. If the city really parted the unit, append a `split` to the identity ledger.
The check stops no job and changes nothing. It cannot see a new approval that stands alone by mistake, because that approval has no uid.

**The page names a value of a case that its project does not hold** (`rejected-case-leaves-every-layer`). It reads the payload and names project,
field and case. `post_ingest_check.py` prints the same findings (section 11.3), and what to do stands there. This check stops no job either.

A failed poll of the gazette page still stops the cycle, but the poll asks up to three times first
(section 2). The reason in the record and on the page is then, for example, `poll_gazette: failed after 3
tries: URLError: …`. No hash is marked, and the next run polls again. When the cycle had to end the poll
(`poll_gazette: timeout`), nobody knows the number of tries, and `poll_log.jsonl` has no row of that check.

**A gazette waits when the city host does not answer.** The refresh step searches parcels on
`gis.uro.taipei`, and one failed search makes it exit 1, after the ingest. So the cycle asks that host
before it starts an ingest, and only then: the parcel search, the header and the dates of a case that
the city certainly holds (`KNOWN_CASES` in `urtpe/city_host.py`, three cases; one with good answers is
enough). A failed request, an error page and an empty answer are no answer. The run then ends as
`city_unavailable` with exit 7. It writes nothing under `data/` and marks no hash, the page shows it as
waiting with the reason, and the next run asks again without a person. It never asks for the 168 list,
so a list that is down alone holds no gazette. When the reason says `empty answers` on several nights
and the site works in a browser, the known cases changed: replace them.

The hash can still stop when the host fails after that question, or when the 168 list hangs: the
ingest and the refresh both read it live and can pass their time limits. Such a hash waits for a
person. When the host answers again, use `--resume` (step 3 below).

**A correction that was not applied** is named above the table of the cycle, in a warning of its own
(`unmatched-ledger-warning`, read from `data/ledger_outcome.json`): what the entry does, each of its keys
with the number of rows that it matched, and its reason. It is no stop, so the cycle finishes. Compare the
land core and the date of the entry with the row in the new gazette. When the city changed the 案名 or the date, append an
entry with the new name that supersedes the old one (§5). An entry that fits two rows needs a person: nothing guesses. The warning ends at the next ingest of a gazette, because
the payload has no correction before that either. The page also warns when the last ingest ran without the
ledger. "No record" means that no ingest has written the file yet, and never that every entry matched.

**A line of the ledger that cannot be read** stands in a warning above that one
(`stop-on-unreadable-ledger-line`). The page reads the ledger itself each time it is written, so the warning comes
before a gazette has to wait. With a new gazette the cycle stops at the ingest as `refused` with exit 8, and the reason
names the lines. Nothing is written. Repair the line in `corrections.jsonl` by hand, and change no other line: an
appended entry cannot supersede a line that nobody can read. Then use `--resume` (step 3 below). Do not go around the
stop with `--ledger ""`.

The page also shows the newest runs of the sweep, read from
`data/.link_cache/sweep_runs.jsonl` (A10). It never writes that file. A night with
`publish: failed` or `rebuild_failed` shows as stopped, and so does a run that reached
nothing: it had projects to ask and asked none, or every search ended in an error (the portal was
down). A second banner warns when no *good* sweep is newer than 8 days. A run that found a lock
held, or that shows as stopped, does not count. Read this table after a quiet morning: a refused
sweep publication leaves the payload dirty, and a `nothing_new` cycle does not show it.

After the runs, the page shows the newest search for new cases and its review list
(`find-new-cases`), read from `data/.link_cache/new_cases.json`. Read the list after a
night with a new gazette: a listed case waits for a person. To add one, use
`admit_unit_cases.py --project <id> --case <case_id> --apply`, then rebuild and commit.

A third section shows when the portals last answered (a12, `last-asked-record`): for each source, the
number of projects that it applies to, those with a record and those without one, the oldest and the
median age in days, and how many are 30 days or more. The ages come from `last_answered.json` of each
project (note 11 of the script list) and never from the time of a file. A project without a record is counted as such.
A cache directory whose project is not in the payload is counted apart. The section has no banner and
changes no file.

The sections follow the schedule: the cycle with its search for new cases, the pending lane and the age of its data (§11.6), the
nightly city refresh (§11.7), the sweep, then the caches. Each run table holds the newest 60 runs, and every table of records shows 10 at a time.

1. Read the newest record. A stop names the failed stage and its exit code.
   `poll_p168` is a failed stage in old records only. A
   stopped hash waits for a person: later scheduled runs only record that it
   awaits diagnosis and run none of its steps again.
2. Diagnose the failed stage as section 11.2 or 11.3 says. Never pass
   `--allow-reconcile-block` or `--no-archive`.
3. After the repair, run `python scripts/run_cycle.py --resume <sha256>`. The
   cycle restarts at the failed stage, not at the first step.
4. A held lock or a dirty working tree stops a run without a diagnosis. The
   tree is dirty when a tracked file in the emission, in the four generated
   pages, or under `urtpe/` or `scripts/` has an uncommitted change (an earlier
   cycle's emission, or code another session is editing). An untracked file does
   not count. The next scheduled run tries the same gazette again. A tree that is
   dirty in an emission path means an earlier emission was not committed (a failed
   publication, or a run made by hand): commit it as section 11.4 says, or run
   `python scripts/publish_emission.py`. Finish or commit a code edit.
5. If only a publication failed, the ingest stays finished, and the record names
   the failed stage (`publish_emission` or `publish_report`). Retry by hand, in
   this order: `python scripts/publish_emission.py`, then
   `python scripts/publish_release_diff.py`. Each also pushes a commit that is
   already ahead of the remote, so a retry after a failed push lands. Use
   `--dry-run` first. The emission publisher exits 2 and commits nothing on
   uncommitted code or on a record-count drop: a person diagnoses the cause. The
   report publisher is not run after a failed emission publisher, because the
   pages would describe an emission that did not land.

### 11.6 The pending lane: one run a day

`python scripts/pending_applications.py daily` reads the 12 district pages, compares them with the last kept reading, builds
`pending/projects.pending.json` when the reading, the payload or the identity ledger changed, asks the case platform about some open cases, and records the run. It writes only under
`pending/`. It publishes only with `--publish`. The Windows task has this option since 2026-12-27; then a good day also changes two files under `viewer/`, in one commit on `main` and one push. A failure stops this lane only: the old dataset stays, and the gazette cycle runs as before.

An application is named by its case number and the 行政區 of the page that prints it (`application-key`, 2026-12-25). A corrected case name is a change of the same
application. Three things go to a person and are never decided by the run:

- the city prints two case names under one number in one 行政區;
- the city prints other land under a number that the identity ledger holds. The output of `build` names it, with the name and the uid of the ledger;
- the city corrects a number. The old number is gone and the new one is new, and each names the other.

The run compares the input files and not the code. **After a change of the code of this lane, run `python scripts/pending_applications.py build` once by hand.**

The dataset also counts what the city printed (`pending-count-chain`, board step 19b): `rows_printed`, `rows_set_aside`, `meeting_labels_left_out` and `rows_repeated`. The first one minus the other three is the number of applications,
unless a row was lost. Each is counted where it happens, and none is the remainder of the others. The daily file carries them, and the block 「怎麼算的？」 in the header of the viewer shows them. The block draws no chain that does not add up.

| File in `pending/` | What it holds |
| --- | --- |
| `readings/<time>.json` | a reading that differs from the one before it |
| `changes.jsonl` | one line for each pair of kept readings: new, gone and changed applications, by `application_id`. `other_land` marks a new case name that states other land |
| `platform_answers.jsonl` | one line for each answer of the case platform: the number, the question, the time, and the row as the city gave it. `more` holds further rows of that answer, each once and only when it differs (since 2026-12-28; six lines of 2026-12-27 hold up to 588 repeats and stay so). Do not delete it: it is not a cache |
| `runs.jsonl` | one line for each run: result, exit code, cause, counts, the age of the data, what the run asked the case platform (`platform`), and with `--publish` what became of the publication (`publish`, `publish_reason`) |

**The case platform** (審議平台, on the page 更新案件進度查詢, `gis.uro.taipei`; `applications-publication` part A). The district pages give no application date, and they are often behind the platform. So after the
build the run asks the platform about the newest open case of each pending unit and of each project. Since `platform-answers-of-projects` (board step 26) it asks about the case of a project also when the link cache holds it, because no refresh reads that case between two gazettes.

- The first question of a case gives its row, its dates and its present step. The run asks the other three (dates of the process, plan, rewards) only when they were never read or when the first answer changed after them.
- The order of a day is: cases without an answer or with an open question, the first round, cases that changed on the district pages since their last answer, then one seventh of all cases with the oldest answers first. A normal day
  has about 83 questions, one a second.
- The first round holds the cases that the link cache holds and the lane never asked about: 100 on 2026-12-30. Each needs four questions, so a night takes 20 of them, first the ones without a plan or rewards. These nights have about 163 questions, and the round ends after five nights. `due` in `runs.jsonl` does not count the cases that wait.
- A case is open when the city's list or the newest word of the platform says so. A case that the list calls approved is not open. The status and the counts stay the ones of the list.
- When the list prints a case of a project under a number that is another case at the platform (`11509011` for 敦化449-12), the run also asks about the number that the project holds (`11510011`).
- The published record takes the newer of the two readings, the link cache or the answer, for each part. The plan of an open case in the link cache has no known time, because a refresh passes over it, so an answer goes before it.
- The run has one clock. No question starts after 300 seconds. A question waits 20 seconds at most and is not repeated. After five failures in a row the run asks no more on that day.
- The reading of the 12 pages ends at 420 seconds. Each try for a page gets only the time that is left.
- A failure of the platform never makes the run bad. The old answers stay with their old times, and the next run goes on. `platform` in `runs.jsonl` holds the numbers: `due`, `requests`, `answers`, `not_reached`,
  `unreadable_lines` and `stopped` (the cause, or empty).
- The platform knows one case for each number, and the district pages print four numbers for two cases each. An answer counts for an application only when the names state the same land (`platform_answers.same_case`).

| Result | Exit code | Meaning |
| --- | --- | --- |
| `updated` | 0 | the pages changed; the reading is kept and the dataset is built |
| `rebuilt` | 0 | the pages did not change; the payload or the identity ledger did, or the last build failed |
| `unchanged` | 0 | nothing changed; only the run record is written |
| `refused` | 1 | a check said no: a page that is not whole, a page that lost more than 5 applications, or a ledger line that cannot be read |
| `failed` | 1 | something broke, for example a request, or the read passed its limit of 7 minutes. A case platform that does not answer is no failure of the run |
| `locked` | 5 | another run holds the lock of `pending/` |

Bad usage gives exit code 2 and no record.

**The publication** (`scripts/publish_applications.py`, `applications-publication` part B). `daily --publish` starts it after a good day. The Windows task has this option since 2026-12-27, so the first scheduled publication is the run of 2026-12-28.

- `viewer/applications.data.js` holds each application that the payload does not hold, one on each line. Today the payload holds none, so all of them are in this file.
  It also names the permanent `project_uid` of each project, one on each line, and each retired uid (`project-uid-on-the-page`). A unit without a project has its `uid` in its own line, when the identity ledger holds one (`uid-for-pending-units`). An entry that the operator appends to the identity ledger is public after the next good run.
- `viewer/applications.stamp.js` holds the time at which the pages last confirmed the data, and the digest of the data file. It changes on each good day, also when no application changed.

`viewer/index.html` loads the stamp first, with the hour in its address, and then the data file with the digest that the stamp names. So a new time never stands over older data, and the time is at most one hour old. When one of the two files is missing or damaged, the page shows the approvals only.

| `publish` in `runs.jsonl` | Exit code of `daily` | Meaning |
| --- | --- | --- |
| no such field | as before | the run was not asked to publish, or its reading was not good |
| `published` | 0 | the remote holds the two files. `publish_reason` is empty, or it names the projects whose uid is in doubt or waits for a merge |
| `skipped` | 0 | the dataset was ready later than 420 seconds after the start. The files of the day before stay |
| `refused` | 1 | a check said no, and no file was changed. `publish_reason` names the check |
| `failed` | 1 | the commit or the push did not land. The next good day publishes the newest state |

`refused` and `failed` never change the result of the reading. The status page marks such a row, and warns when no publication is newer than 36 hours.

**When a publication was refused:**

1. Read `publish_reason` on the status page or in `runs.jsonl`.
2. If the gazette cycle or a writer of `data/` held its lock, do nothing. The next run publishes.
3. If local `main` holds a commit that is not pushed, find its owner. Push it only when it may be public.
4. If the payload or the code has an uncommitted change, commit it or ask its owner. Never discard it.
5. Run `python scripts/publish_applications.py --dry-run`. If it passes, wait for the next run, or run it without the option.

**When a publication names a doubtful uid:** the file is public, and only the named projects have no uid on the page. Their links still open by the `project_id`.

1. Run `python scripts/identity_ledger.py status`. It names each project with two uids and each uid on two projects.
2. Find the cause. A gazette can part one unit into two projects, or join two units.
3. Write the `merge` or `split` entry into a file (`identity_ledger.py draft` does not make one for two projects). Only the operator appends it. The next run publishes the uid.

**When a publication names a project that waits for a merge:** the project has a uid, and a unit with another uid is the same one. The page shows the applications in the project. A link with the uid of the unit alone can find nothing until the merge.

1. Run `python scripts/identity_ledger.py draft --project <project_id> --uid <uid of the unit> --out one.jsonl`.
2. Read the rows of both. Write the reason into `why`.
3. Run `python scripts/identity_ledger.py append one.jsonl --by "<name>"`. Only the operator does this. The other uid is retired, and it still opens the project.

**To give the units under review a permanent uid** (`uid-for-pending-units`). Do this only when the code of that change is on `main`. New units come with each reading, so repeat it from time to time.

1. Do all steps on one day, after the run of 03:00. A gazette or a new reading makes an old draft wrong.
2. First append the approvals and the applications that `draft --reading <file>` gives.
3. Run `python scripts/identity_ledger.py draft --units --reading pending/readings/<newest>.json --out units.jsonl`.
4. Look at the units that the command lists for a person. Leave them, or draft one with `--units --reading <file> --application <case_id>`. Add `--uid <uid>` when it is a unit that the ledger has already, or `--uid new` when it is not.
5. Run `python scripts/identity_ledger.py append units.jsonl --by "<name>"`. The next run publishes the uids.

When the gazette approves such a unit, `draft` gives its approvals the same uid. Until the operator appends them, the page shows the project with the uid of its applications.

The task was registered on 2026-12-24. On 2026-12-27 only its arguments changed: `daily` became `daily --publish`. Its description is still the text of 2026-12-24 and says "publishes nothing"; the option decides, not this text.
The definition of before stands in `D:\project\urtpe-gazettes\scheduler_backup_20261123\urtpe-pending.before-publish-20261227.xml`. **To register it again**, run this in PowerShell:

```powershell
$python = 'C:\Python314\python.exe'; $repo = 'D:\project\urTPE'
$run  = New-ScheduledTaskAction -Execute $python -Argument "$repo\scripts\pending_applications.py daily --publish" -WorkingDirectory $repo
$page = New-ScheduledTaskAction -Execute $python -Argument "$repo\scripts\cycle_status.py" -WorkingDirectory $repo
$at   = New-ScheduledTaskTrigger -Daily -At '03:00'
$set  = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName 'urtpe-pending' -Action $run,$page -Trigger $at -Settings $set -Description 'Pending lane (O9 part 1): reads the 12 district pages, compares, builds the pending dataset when needed, records the run, then writes the status page. Local only, publishes nothing.'
```

**To stop only the publication**, take `--publish` out of the arguments. The lane goes on, and the page keeps the applications of the last publication with their time:

```powershell
$t = Get-ScheduledTask -TaskName 'urtpe-pending'; $t.Actions[0].Arguments = 'D:\project\urTPE\scripts\pending_applications.py daily'; Set-ScheduledTask -InputObject $t
```

**To remove it:** `Unregister-ScheduledTask -TaskName 'urtpe-pending' -Confirm:$false`. The files in `pending/` stay.

Windows shows the exit code of the second action. Read the result of the lane in `runs.jsonl` or on the status page.

**When the page warns** (no good run is newer than 36 hours):

1. Read the cause of the newest run on the page or in `pending/runs.jsonl`.
2. If a request failed, wait for the next run, or start `daily` by hand.
3. If a page lost more than 5 applications, open that page of the city and look for the case numbers that the cause names.
4. If the city really removed them, run once with the option that the cause prints, for example `--accept-drop 大安區:8`. Never put the
   option in the task.
5. If the page is cut or its form changed, do not accept it. The old files stay.

**When a run says 「未採用 … 案件編號有誤」** (`wrong-case-number-row`, 2026-12-29): the city printed something that is no case number, for example `517-1`. The run is good, and all other rows are used. The row has no application and is not on the public page. It
goes away when the city corrects the cell. Nobody repairs the number here. `set_aside` in `runs.jsonl` holds the district, the printed number, the name and the state. More than 3 such rows on one page refuse the reading (step 5).

### 11.7 The nightly city refresh

`python scripts/refresh_nightly.py` asks the city (`gis.uro.taipei`) about some projects: the review dates, the header and the permit data of each case that the
project holds. It searches no new case and asks no national site. Before this job, only the night of a new gazette asked the city, and only about some projects.

**The task `urtpe-refresh` runs it** at 03:30 on every day but Wednesday, since 2027-01-01. Run it by hand only when you mean to: it asks the city, and with `--publish` it commits and pushes `main`.

**Whom it asks.** Each project at least once in 28 days, about 29 in a night. After a lost night the number rises by itself. The projects that changed on a district page since their last
answer (`pending/changes.jsonl`) come first, at most 30. A project that gave no complete answer on three nights stands behind all others, and the status page names it.

**What it may publish.** `publish_emission.py --asked data/.link_cache/asked_projects.json` accepts a change only when all of this is true:

- Only the asked projects differ, and only in fields that the city's answers fill (`urtpe/nightly.py` lists them). `links.stage` and `links.stage_note` belong to them (step 35): a case that the city newly calls 施工中 can change the stage of an asked project.
- No project loses a case, its national link or a node, and no case newly reads 無.
- The project ids, their order and every top-level field are the same.
- `main` holds no commit of other work that waits for a push.

A project that breaks the rule gets its earlier data back. The other projects are published. More than 5 such projects refuse the night.

| Result | Exit code | Meaning |
| --- | --- | --- |
| `published` | 0 | the remote holds the changes |
| `unchanged` | 0 | the city gave the same data; no emitted file was written |
| `not_published` | 0 | a run without `--publish` found changes. The caches hold them, and the next run with `--publish` publishes them. Do not leave this over a Wednesday; see below |
| `foreign_change` | 1 | the caches or the code already give another payload than the committed one. Nobody was asked |
| `unpushed_work` | 1 | `main` holds a commit of other work that is not pushed. Nobody was asked |
| `refused` | 1 | the rule, the check of the viewer or the publisher said no. The earlier data and the earlier times are back |
| `rebuild_failed` | 1 | a rebuild ended with an error. The earlier data are back |
| `publish_failed` | 1 | the commit exists and the push did not land. The next run pushes it |
| `lock_held` | 5 | the cycle, the sweep or a writer of `data/` did not end in time |
| `dirty_tree` | 6 | an emitted file or a file of the code has an uncommitted change |
| `city_unavailable` | 7 | the city did not answer about a known case, and nobody was asked. Or the first three projects gave no complete answer; then the earlier data and times are back |

Bad usage gives exit code 2 and no record. The record is `data/.link_cache/nightly_runs.jsonl`, one line for each run.

**When the page names a project that is held back:**

1. Read the reason. It names the case or the field.
2. Look at the case on the city's page. The city moves a case to a new number at times, and then the old number is empty.
3. Correct the data by hand when the city is right (for example `remove_foreign_cases.py`), then rebuild and publish. If the city is wrong, do nothing: the next question comes in 28 days or less.

**When a night ended with `foreign_change`:**

1. Read the names of the projects in the record.
2. Find the change: a refresh by hand, a merge of code that changes a rebuild, or a new permit file. `git log` and the file times in `data/.link_cache/` help.
3. If the change is good, rebuild and publish it as section 11.4 says. If not, put the caches back. The next night then runs by itself.

**When a night ended with `unpushed_work`:** the record names the commit. Ask its owner. Push it only when it may be public.

**After a run that ended as `not_published`:** start a run with `--publish` on the same day, and never later than Tuesday. If the sweep of Wednesday links a project, its guard refuses the changes of this job. Then the
payload stays uncommitted, each later night ends as `dirty_tree`, and a new gazette stops with exit 6. To repair it: look at `git diff --stat`, then run `python scripts/publish_emission.py --dry-run`, and then the same command without
`--dry-run`. The next night then empties the list by itself.

**When a night ended with `refused` or `rebuild_failed`:** read the cause. The tree is clean, and the next night asks the same projects. When the cause says that the payload in the tree does not equal `HEAD`,
or that the lock was not free for the way back, look at `git status` first.

**When `refused` names a project that "differs and was not asked":** an answer about another project changed it. This can occur with the mark
片段家族合併候選, which stands on a project when another project holds all its cases. The cause is mostly a wrong national link: the asked project
then takes the cases of its neighbour. Each later night asks the same projects and ends in the same way, so a person must act on that day. Look for
the asked project that holds a case of the named one, and correct its link or remove the foreign case (`remove_foreign_cases.py`). Then rebuild and publish.

**A change of the code that changes a rebuild** must be merged, rebuilt and published in one sitting, and not between 03:00 and 06:00. Between the merge and the publication the job ends as `foreign_change`.

**To register the task again** (done on 2026-12-31; on the user's word only, and never before a run by hand with `--dry-run`, one with `--max-projects 3`, and one with `--max-projects 3 --publish`):

```powershell
$python = 'C:\Python314\python.exe'; $repo = 'D:\project\urTPE'
$run  = New-ScheduledTaskAction -Execute $python -Argument "$repo\scripts\refresh_nightly.py --wait-minutes 90 --max-minutes 25 --deadline 00:15 --publish" -WorkingDirectory $repo
$page = New-ScheduledTaskAction -Execute $python -Argument "$repo\scripts\cycle_status.py" -WorkingDirectory $repo
$at   = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday,Monday,Tuesday,Thursday,Friday,Saturday -At ([datetime]'2027-01-01T03:30:00')   # a time that is still to come: with -StartWhenAvailable a past one could start at once
$set  = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 2 -Minutes 30)
Register-ScheduledTask -TaskName 'urtpe-refresh' -Action $run,$page -Trigger $at -Settings $set -Description 'Nightly city refresh: asks the city about the projects that were asked longest ago, and publishes what changed. docs/pipeline/etl_process.md 11.7'
```

**To stop it:** `Disable-ScheduledTask -TaskName 'urtpe-refresh'`. Nothing else depends on it.

Rules that outlast any single run:

- One run per output tree. The lock (`data/.pipeline.lock`) is stale after 6 h
  or a dead PID; check the PID before deleting it.
- Never key anything durable on 編號; it shifts on every publication.
- The ledger, not a dated script, is where manual corrections go.
- `data/.link_cache/` is durable state — the dated backup dirs from past incidents
  exist because it was once lost. Do not delete it casually.
- Tests: `python -m pytest` (measured after the cache-refresh regression: 1,494
  passed, 1 skipped, 4 xfailed from 1,499 collected; the deliberate skip is at
  `tests/test_idempotent_flags.py:117`). `AGENTS.md` names the strict xfails.
