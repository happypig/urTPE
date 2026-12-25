## Why

A reader of the viewer sees city data of the day when somebody last asked for it, and no job asks for most projects. The gazette cycle asks again for the 103 projects with a case that awaits approval, and only on a night with a gazette. The other 578 were asked by hand on 2026-11-06 and on 2026-12-25 (board U14, step 8c). The full refresh of 2026-12-25 measured the effect: 65 of 681 projects had other data at the city. The review dates or the status of 19 of 527 projects had moved in 49 days, and 29 projects had a new or moved 開工 or 使照 date that no job had read.

On 2026-12-25 the user decided the rhythm (U-D14, which also answers U-D9): each project is asked at least once in 28 days, about 29 a night, at 03:30 on the six nights without a sweep, 30 minutes at most. No scheduled run asks for the whole corpus.

A refresh that only writes the cache would do harm. The next productive sweep rebuilds the payload, its guard refuses a project that changed without a new national link, the payload stays uncommitted, and the next gazette stops with `dirty_tree`. So the job must also publish, and the publisher has no mode for it.

## What Changes

- **A new job, `scripts/refresh_nightly.py`** (board A6, step 8). It asks the city again about the cases that the chosen projects already hold: review dates, header and permit data. It looks for no new case. That stays with `find_new_cases.py` on a gazette night, under its own rules and limits.
- **Its order:** first the projects whose cases changed in `pending/changes.jsonl` since they were last asked, 30 at most, then the projects asked longest ago. The number of the second group is what the 28 days need: 29 a night, and more after a lost night. Without that file the job takes the second group only.
- **A new mode of the emission publisher, `--asked FILE`.** Only projects that the job named may differ, only in the fields that such a question can change, and no project loses a case or a national link. The mode of the sweep, `--sweep-triggered`, does not change.
- **One project cannot hold up the others.** A project whose change breaks the rule gets its old cache back and is named for a person. The rest is published.
- **Nothing is left uncommitted.** The job rebuilds a copy first and looks at the result there. The payload in the working tree changes only when the result is ready to publish.
- **A check before the first request.** When a rebuild without any new data already differs from the committed payload, somebody else's change waits for publication. The job then asks nobody and names the projects.
- **The job and the sweep never run beside each other.** Both hold a lock of their own for their whole run. The gazette cycle goes before both.
- **The status page** shows the runs of the job, the projects that wait for a person, and the oldest answer of the city.
- **A Windows task `urtpe-refresh`**, 03:30 on every day but Wednesday. This step needs the user's word.

**Step 8d (A16, the national pages) is not in this change.** The user decided on 2026-12-25 that it is a change of its own (design D10). This one fixes what it needs from here: the job takes a source, and the publication mode already knows the scope `page`.

## Capabilities

### New Capabilities

- `nightly-city-refresh`: which projects are asked each night, in which order and within which limits; what a run does beside other jobs, on a slow night and after a stop; what it records.
- `asked-payload-publication`: the emission publisher accepts a payload that differs only in projects that a job asked, and refuses everything else.

### Modified Capabilities

- `cycle-status-page`: one new section (ADDED only).

## Impact

- Code: new `urtpe/nightly.py` (rules, no I/O) and `scripts/refresh_nightly.py`; `scripts/publish_emission.py` (one mode); `scripts/fetch_remaining_national_portal.py` (it takes the lock that the two jobs share); `scripts/cycle_status.py` (one section). The question to the city host moves from `scripts/run_cycle.py` to a module that both use. `refresh_project` does not change.
- Data: `data/.link_cache/` gets the list of asked projects and the run record, both git-ignored. The tracked payload gets small commits, on most nights one or none.
- Schedule: one new task. No start time of another job moves.
- Documents: `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW) in the same commit as the code, `AGENTS.md`, the board.
- Order of the archive: free. All three deltas are ADDED only, so none builds on text of the open changes.
- **Not before:** the first weekly sweep (2026-12-30) and the next gazette night are observed, and steps 8i and 8j are live. Both change what the refresh reads or what a rebuild gives (design D11).
- Provisional: the numbers 30 (changed projects), 25 minutes, 3 failures and 60 hours rest on one full pass and on no scheduled run. A review after four weeks reads them again.
- Out of scope: new cases, reward data (never read again once held), the end of the 168 poll (8g), the publication of the applications (14b), and the four generated pages, which stay with the gazette cycle.
