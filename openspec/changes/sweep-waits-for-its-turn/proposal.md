## Why

Since 2026-12-24 the national-portal sweep (the Windows task `urtpe-nightly-sweep`) runs once a week and no longer every night (board U-D13). It still ends at once when it finds the single-writer lock held. That cost one night before; it costs one week now. It becomes likely after a late start: when the maintainer's computer was off at 03:30, Windows starts the missed jobs together, as on 2026-12-17 at 09:38:34 (cycle) and 09:38:36 (sweep). No sweep has lost its turn yet: none of the 33 records reads `lock_held`. The first weekly run is due on 2026-12-30 at 03:30 (board U13, item A13, step 8a).

Three faults around it hide or enlarge the loss. The status page counts any record as a sweep, so a run that did nothing because of a lock clears the warning. `--deadline 05:30` means the next day after a late start, and Windows then ends the run with no record. Seven hand-run scripts write the link cache and take no lock, which is the shape of the incident of 2026-08-24.

## What Changes

- The sweep waits for its turn. With `--wait-minutes N` it waits until no cycle runs and no writer holds `data/`, then it crawls. Only when the time is over does it record `lock_held` and exit 5. Without the option it ends at once, as today, and now also when a cycle is running.
- The sweep never enters between two steps of a running cycle: it looks at the lock that the cycle holds for its whole run, and it never takes that lock.
- `--max-minutes N` limits the crawl by duration, counted from the moment the sweep has the lock. `--deadline` stays; when both are given, the earlier one stops the crawl.
- The run record says how long the sweep waited, for which lock, and when the crawl had to stop.
- The status page warns when no **good** sweep is newer than 8 days. A run that found a lock held, that failed, that asked nobody, or whose every search failed does not count. Today a sweep during an outage of the portal records `ok`. The record gets a number of errors.
- The hand-run cache writers `harvest_case_names.py`, `resolve_fallback_nodes.py`, `curated_resolve.py`, `repair_wiped_caches.py`, `rebuild_cache_union.py`, `run_links_from_js.py` and `validate_poc.py` take the single-writer lock of the tree they write and exit 5 when it is held. `repair_wiped_caches.py` and `validate_poc.py` no longer run when they are imported. (`twur_sweep.py`, which the runbook lists as a sixth, is a stub of 34 lines that writes nothing. The runbook and the page will say so.)
- `run_sweep_until.py` passes its stop time to the sweep. Its override has had no effect since the stop time became an option (board, open item).
- The Windows task gets the new arguments and a longer limit. This step needs the user's word.

## Capabilities

### New Capabilities

- `single-writer-turns`: every tool that writes the link cache takes the lock of the output tree, and a tool can look at a lock without changing it.

### Modified Capabilities

- `fetch-remaining-portal`: the sweep waits for its turn; the crawl can be limited by duration; the record counts failed searches.
- `cycle-status-page`: the sweep warning counts good runs only, and a run that reached nothing is shown as stopped.
- `pdf-cycle-coordinator`: the schedule limits the sweep by duration and not by the clock.

## Impact

- Code: `urtpe/lock.py`, `scripts/fetch_remaining_national_portal.py`, `scripts/cycle_status.py`, the seven writers above, `scripts/run_sweep_until.py`. `scripts/run_cycle.py` does not change.
- Data: `sweep_runs.jsonl` gets new fields in new records. Old records stay readable.
- Schedule: the arguments and the time limit of `urtpe-nightly-sweep`.
- Documents: `docs/pipeline/etl_process.md` and `docs/etl_process.html` in both languages, in the same commit as the code (the ETL document rule of the board), `AGENTS.md`, the board.
- Order of the archive: three requirements in two deltas extend text that `weekly-sweep-paged-status` changes and that is not in the live specs yet. That change must be archived first.
- Out of scope: the pending lane, a failed 168 poll (step 8f), the last-asked record (step 8b), and any change to the gazette cycle.
- Provisional: the numbers 90, 120 and 60 seconds rest on four gazette nights and 33 sweeps. The review of the sweep's interval (`weekly-sweep-paged-status` 4.2) reads them again.
