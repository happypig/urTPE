## Why

The maintainer cannot see when the city or the national portal last answered for a project (board U14, item A14, step 8b). The status page shows the last write of two files. An offline script wrote 543 of those files in 49 seconds on 2026-11-15, and a national page that was read again in November went into another file. So the page is no proof, and the full refresh by hand (step 8c) would leave none either.

Two more faults stand in the way of step 8c. `refresh_project` never reads a held permit again, so the 使照 of 334 cases that are under construction arrives through no job. And `refresh_whole_corpus.py` cannot do a second pass: its checkpoint of 2026-11-04 has no reset, `--delay` is read by nothing, a project that failed counts as finished, no coverage guard runs, no national page is asked again, and the 168 list is downloaded for each project (three requests each time, measured on 2026-12-24).

## What Changes

- Each project cache gets a file `last_answered.json`: for each of six sources, the time when the portal last answered every request of that source. Every job that asks for a whole project writes it. A cached copy, a block page, a failed request and a test double never do.
- The status page shows these times in place of the file times. A project without a time is counted as "no record". Nothing is filled in from file times.
- The refresh reads the permit data of a case again while the case can still change: approved, not closed, no 使照, and not 已完工 or 完成成果備查. A failed second reading keeps what the cache holds and does not fail the project. The second readings of a run have a time limit and a failure limit.
- `refresh_whole_corpus.py` gets `--reset`, a `--delay` between any two requests, `--national`, the coverage guard around each slice, and exit 1 when a project failed. A project counts as finished only when every source that was asked has answered.
- The 168 list is read once in a run, in the full refresh and in the refresh of the gazette cycle.
- `refresh_rederive_pass.py` takes the lock of the output tree. It locked the cache folder, which excludes no other writer.

**Requests on a gazette night** (counted offline on 2026-12-24, 103 projects and 350 cases): 1,116 today, +178 for the second readings, -306 for the shared list, so 988. At 0.17 s (median) to 0.67 s (mean) for a request, the second readings take 0.5 to 2 minutes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cache-freshness`: the record of the last answer; the second reading of a held permit; the whole-corpus refresh; one reading of the 168 list in a run.
- `cycle-status-page`: the section on the caches shows the last answers and no file times.

## Impact

- Code: a new module `urtpe/answers.py` (standard library only), `urtpe/links.py`, `scripts/refresh_whole_corpus.py`, `scripts/refresh_awaiting_caches.py`, `scripts/find_new_cases.py`, `scripts/fetch_remaining_national_portal.py`, `scripts/harvest_case_names.py`, `scripts/repair_wiped_caches.py`, `scripts/refresh_rederive_pass.py`, `scripts/cycle_status.py`.
- Data: a new small file in each project folder of `data/.link_cache/`. Losing one costs an earlier question, never a case. `result.json` and its last-write time keep their meaning.
- Out of scope: the full refresh itself (8c), a nightly task (8), the sweep that reads linked pages again (8d), the S3 offer pool, the polls of `run_cycle.py`.
- **What stays open.** The cycle refreshes only the projects with a case that waits for an approval. It reaches 51 of the 334 cases under construction with no 使照. The others wait for 8c and 8.
- Provisional: the limits of the second readings (3 failures, 5 minutes) rest on the speed of one hand refresh (2026-12-23).
