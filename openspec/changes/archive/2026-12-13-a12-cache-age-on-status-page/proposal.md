## Why

Measured 2026-12-13: 620 of 651 live national pages (`view.html`) were last fetched 30 or more days ago (median 108 days). The nightly sweep never re-fetches a project that already has a `twur` link, and the whole-corpus refresh does not compare the portal's 資料更新日期 (`page_moved` has no call site). Nothing on the cycle status page shows this. A gap must be visible from the records alone (spec `gazette-cadence`, "Report every check"). Today a person must run a script over `data/.link_cache/` to learn it.

This change shows the age. It does not refresh anything. Refresh options (a national rotation, a Taipei signal) need their own change and the A11 explained-diff guard.

## What Changes

- `scripts/cycle_status.py` also reads `data/.link_cache/` and `viewer/projects.data.js` and shows a third section, "快取新鮮度". For the projects in the payload it shows, per portal: how many have a cache file, the oldest and the median age in days, and how many are 30 or more days old.
  - National: the age of each linked project's `view.html`.
  - Taipei: the age of each project's `result.json`.
- A cache directory whose project is not in the payload (stranded) is counted on its own line and is left out of the age figures.
- No new warning banner. The state is known today and would show on every night until a refresh change lands.
- The page stays read-only: it reads files, writes only its own file, makes no network request and stays outside the repository. A missing cache directory or payload gives an empty section, never an error, and never changes the cycle's result.
- Not changed: `urtpe/cycle.py`, `scripts/run_cycle.py`, the sweep, the Windows tasks, the cycle and sweep tables and their warnings.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cycle-status-page`: two ADDED requirements (the freshness section; reading the cache changes nothing). No MODIFIED requirement, so no scenario of an existing requirement can be dropped.

## Impact

- `scripts/cycle_status.py`: a pure `cache_freshness(...)` function, a reader, a third section.
- `tests/test_cycle_status.py`: new tests (test-first).
- `docs/pipeline/etl_process.md`: one sentence. `docs/etl_process.html` is regenerated with `python scripts/sync_etl_process.py`.
- **Timing:** `scripts/cycle_status.py` is tracked code under `scripts/`. An uncommitted edit there at 00:30 makes the sweep's publisher refuse with exit 2 (`check_code_clean`) on a night that updates a project. Finish, test and commit in one sitting.
- **Overlap with A11** (`a11-live-payload-validation`, 40 of 41 tasks): none. This change touches no publisher and no payload.
- **File time is a proxy.** `save_project_cache` rewrites `result.json` on every refresh of a cache with `view_verified_case_ids` (588 of 730), so a Taipei age means "last written", not "last changed". The section says so.
