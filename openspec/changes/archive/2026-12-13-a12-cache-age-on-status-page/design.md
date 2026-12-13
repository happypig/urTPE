## Context

The status page is written by `scripts/cycle_status.py` at the end of every cycle run (`_finish` in `scripts/run_cycle.py`, best effort). It already reads two records: `cycle_log.jsonl` (archive root) and `data/.link_cache/sweep_runs.jsonl` (A10). This change adds a third read: the cache directory itself.

Measured on 2026-12-13: 730 cache directories, 677 in the payload, 53 stranded. Reading the payload takes 0.15 s. Statting 730 `result.json` and 650 `view.html` files is fast.

## Goals / Non-Goals

**Goals:**
- The age of the national and the Taipei cache is visible on the page the person already opens.
- Nothing new runs: no writer, no schedule, no network.

**Non-Goals:**
- No refresh, no rotation, no signal check. Those are separate changes.
- No new banner and no new alert.
- No change to the cycle table, the sweep table, `urtpe/cycle.py`, `run_cycle.py` or the sweep.

## Decisions

**D1. Pure function, thin reader.** `cache_freshness(entries, now)` takes a list of `{project, national_age_days, taipei_age_days, linked}` values and returns the figures. A reader builds the entries from the cache directory and the payload ids. `render(...)` gains an optional `freshness` argument. Without it the page renders as before, plus no third section.

**D2. "Live" comes from the payload.** A directory counts as live when its slug (`re.sub(r"[^\w\-]", "_", project_id)`, the rule of `_project_cache_dir`) matches a project id in `viewer/projects.data.js`. The 53 stranded directories are counted separately. Reason: 28 stranded directories hold a `view.html` that is 30 or more days old, and they would raise the figures for projects nobody sees.

**D3. File time, named as such.** National age is the `view.html` mtime. Taipei age is the `result.json` mtime. The section says "last written". `save_project_cache` rewrites `result.json` on every refresh of a cache that has `view_verified_case_ids`, so a young Taipei age does not prove the content was checked at the city. The proposal records this.

**D4. One threshold.** `CACHE_STALE_DAYS = 30`, the figure the person asked about. It sits beside `STALE_HOURS`.

**D5. Paths.** The cache directory is `ROOT / "data/.link_cache"` and the payload is `ROOT / "viewer/projects.data.js"`, resolved from the module `ROOT`, as the sweep record is. `write_page` gains optional `cache_dir` and `payload` arguments for tests.

**D6. A failure is an empty section.** A missing directory, an unreadable payload or a damaged `result.json` gives a section that says no cache reading is available. It never raises, and never changes the cycle table or the cycle's result.

## Risks / Trade-offs

- **Edit timing.** See the proposal. One sitting, committed before 00:30.
- **The page is a snapshot** written at 04:00 and when a cycle finishes. The ages are as of that moment. The section prints its generation time.
- **mtime can be reset by a copy or a restore.** A restored backup shows young ages. Accepted: the five `.link_cache_backup_*` directories are not read, only `data/.link_cache/`.
- **Cost on every cycle run.** About 1,400 stats and one 8.5 MB read, under a second. Measured 0.15 s for the payload.
