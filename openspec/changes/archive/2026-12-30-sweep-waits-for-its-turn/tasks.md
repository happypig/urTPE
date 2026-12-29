## 1. Tests first (red before any implementation)

- [x] 1.1 Looking at a lock (`tests/test_lock.py`): held, stale, dead process, unreadable file, missing directory; nothing is created or removed
- [x] 1.2 The waiting loop, with a fake clock and a fake sleep: free at once; a cycle runs and ends; the lock is free between two steps of a cycle; a cycle comes in between look and take, and the lock goes back; the waiting time is over; the stop time comes first
- [x] 1.3 The sweep (`tests/test_sweep_lock.py`): no option means exit 5 at once; the record holds `waited_s`, `blocked_by`, `stop_at` and `errors`; a portal outage gives as many errors as projects; no read and no write before its turn; the lock of the cycle is never taken
- [x] 1.4 The limits: a duration counts from the lock; the earlier of two limits stops; a duration alone switches 06:30 off; bad numbers exit 2 before any read
- [x] 1.5 The page (`tests/test_cycle_status.py`): `lock_held`, a failed rebuild, a failed publication, an unknown word, a run that asked nobody and a run with only errors do not clear the warning; the last two are shown as stopped; the 33 old records keep their style; the page names the newest good run; no good run at all; the script of the page uses the same time
- [x] 1.6 The hand-run tools: exit 5 with no request and no write when the lock is held; the lock is free after an error; a dry run takes none; another cache directory has a lock of its own. Run each tool as a process in a temporary tree. **Do not import `repair_wiped_caches.py` before 3.3: an import starts the repair**
- [x] 1.7 `run_sweep_until.py` passes its time to the sweep
- [x] 1.8 Acceptance: a cycle and a sweep start together in a temporary tree, as two processes with stub commands; the cycle ends first, the sweep crawls after it, no record reads a held lock
- [x] 1.9 Confirm that 1.1 to 1.8 are red for the right reason

## 2. Domain: the rules without I/O

- [x] 2.1 `holder()` and the waiting loop in `urtpe/lock.py`
- [x] 2.2 The limits: duration, clock time, and the earlier of the two

## 3. Adapters

- [x] 3.1 `scripts/fetch_remaining_national_portal.py`: `--wait-minutes`, `--max-minutes`, the record fields, the docstring
- [x] 3.2 `scripts/cycle_status.py`: the warning counts good runs
- [x] 3.3 The lock in `harvest_case_names.py`, `resolve_fallback_nodes.py`, `curated_resolve.py`, `repair_wiped_caches.py` and `rebuild_cache_union.py`; a `main` for `repair_wiped_caches.py`
- [x] 3.4 `scripts/run_sweep_until.py`
- [x] 3.5 Found during the implementation, tests first: `run_links_from_js.py` and `validate_poc.py` write the cache through `LinksDiscovery` and took no lock; the refusal of the sweep names the holder with its PID

## 4. Proof and documents

- [x] 4.1 `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW), in the same commit as the code; `twur_sweep.py` is a stub; `AGENTS.md`; the board
- [x] 4.2 Full suite in a clone; both `sync_*.py --check`; `openspec validate --all --strict`; a rehearsal of the archive on a copy, after `weekly-sweep-paged-status` *(2026-12-24: 2766 passed, 1 skipped, 2 xfailed; 39 items valid; all three changes applied, 36 specs valid)*
- [x] 4.3 The page over the live records, written to a temporary folder *(2026-12-24: 33 records, none changed its style; the newest good run is 2026-12-24 00:30:06)*
- [x] 4.4 The Windows task: save its XML, then set `--wait-minutes 90 --max-minutes 120 --deadline 00:15 --reprobe-days 13 --publish` and a limit of 4 hours. *(2026-12-24, on the user's word; only the arguments and the limit changed; the XML before is `scheduler_backup_20261224/urtpe-nightly-sweep.before-wait-minutes-20261224.xml` in the archive root)*

## 5. Observed

- [x] 5.1 The first weekly run with the new arguments: the record holds `waited_s` and `stop_at`, and no job met another one *(observed 2026-12-30: `waited_s` 60.0, `stop_at` 05:31:01, status ok; the cycle had ended at 01:21 and the lane at 03:00:03, so no job met another one)*
