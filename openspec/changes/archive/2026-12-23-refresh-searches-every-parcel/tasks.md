## 1. Tests first (offline; red before any implementation)

- [x] 1.1 `tests/test_additional_parcels.py`, order: 463/466/471/499/500 gives 463, 500, 471, then 466, 499; one parcel gives no additional parcel; two parcels give the last one; never-answered parcels come before answered ones, then the oldest answer first; a parcel new to the unit comes first
- [x] 1.2 Same file, decision: 懷生16's `09503209` and `11301131` and 萬隆463's `09210152` are accepted under an additional parcel; `09703171`, `10002011` (中正446-1) and `09701111` (蘭雅52) are refused; a case held by another payload project is refused and named with its holder; a `view_rejected` id is refused; a case the first-parcel search also returned keeps the guard's verdict; when the 案名 and the cell name different sections, a body of refused cases under the first form does not end the search; a refused case is in the report and the record, and `search_rejected` is unchanged
- [x] 1.3 Fixture for 1.2: a small file under `tests/fixtures/` with the recorded platform rows of these four units (parcel, case id, case name, schedule), with a note that it was recorded on 2026-12-23
- [x] 1.4 Same file, record: answered and empty answers are recorded with the date; a failed search is not, and a body that is not JSON counts as failed (the first-parcel search keeps its present reading of such a body); the record round-trips, follows an aliased directory, and an absent or unreadable file reads as empty; `result.json` keeps its last-write time when no case joins
- [x] 1.5 Same file, budget: 2 per project; the third failure in one run stops every later additional search; failures need not be in a row; slow *successful* searches close the budget at `max_seconds` (injected clock); no budget means no additional search
- [x] 1.6 `tests/test_refresh_additional_parcels.py`: `load_search_keys` returns the parcel list (first parcel first) and the cell section; `refresh_project` with that key asks the first parcel plus 2, appends a found case and re-reads it; an additional-parcel failure leaves `error` empty and names the parcel; a first-parcel failure still fails the project and asks nothing more
- [x] 1.7 `scripts/refresh_awaiting_caches.py`: exit 0 when only additional searches failed, exit 1 when a first-parcel search failed; the summary line counts asked, not answered and found, and names the limit that ended the searches. `scripts/refresh_whole_corpus.py`: the same key reaches `refresh_project`, with a new budget for each slice
- [x] 1.8 First discovery (`discover_project_links`): asks the first parcel plus 2, applies the same rule, and a failed additional search does not set `error`; `LinksDiscovery.run` shares one budget and one holder map over its projects; the node resolver's all-parcel step still asks every parcel
- [x] 1.9 `tests/test_search_unit_parcels_script.py`: the dry run issues no request and writes nothing; rounds cover every project before a second parcel; `--max-searches` and `--max-minutes` stop the run; the third failure stops it and is reported; a changed cache is backed up first; held cases keep place, dates and status; a joined case carries name, schedule, header, milestones, implementation and rewards; a second run after full coverage issues no request; a held lock exits 5 and writes nothing
- [x] 1.10 Update the test doubles whose signature changes (`tests/test_refresh_awaiting_lock.py`, `tests/test_refresh_whole_corpus.py`, `tests/test_refresh_whole_corpus_lock.py`, `tests/test_bind_unplaced_by_cell_section.py`); pin that `refresh_unplaced_by_cell_section.py` still asks every parcel, so 臨沂段三小段412's `10305021` under 414 is found
- [x] 1.11 Confirm that the new tests are red for the right reason (missing helper, key field and script), not for a fixture error
- [x] 1.12 Found cases whose own reads fail: in `refresh_project` (milestones, header, implementation, rewards), in first discovery and in the command, the case leaves no trace, the parcel stays unanswered and the exit code does not change; a held case whose read fails still fails the project
- [x] 1.13 The targeted refresh's default asks for no additional parcel, the cycle's step passes no number, and the summary says that the searches are off

## 2. Domain: order, decision and budget (`urtpe/links.py`, no I/O)

- [x] 2.1 The spread order and the choice of the next parcels from a parcel list and a record
- [x] 2.2 The decision for a case found only under an additional parcel, built on `unit_accepts_case_name`
- [x] 2.3 `ParcelSearchBudget` (per project, total, failures, elapsed time; the clock is injected)

## 3. Adapters: search, record and callers

- [x] 3.1 Load and save `parcel_search.json` through `resolve_cache_dir`
- [x] 3.2 `search_additional_parcels` over the raw search form, one section form at a time, with the strict reading of a non-JSON body (design D5)
- [x] 3.3 `refresh_project` uses it in place of its loop over `parcels_to_try`; its docstring names the two rules
- [x] 3.4 `load_search_keys` returns five fields; `refresh_awaiting_caches.py`, `refresh_whole_corpus.py` and `refresh_unplaced_by_cell_section.py` pass the budget (values in design D6) and the holder map
- [x] 3.5 `discover_project_links` uses it after the first-parcel search; `LinksDiscovery.run` creates the budget and the holder map and prints what was not answered
- [x] 3.6 `--extra-parcels` in `refresh_awaiting_caches.py`, default 0 (design D3, decided 2026-12-23)

## 4. The command

- [x] 4.1 `scripts/search_unit_parcels.py` (dry run by default; `--apply`, `--max-searches`, `--max-minutes`, `--delay`; lock; backup `…_unitparcels`; report of joined, refused and held-elsewhere cases with names)
- [x] 4.2 Dry run on the live caches; compare its counts with the design's table (600 projects, about 10,500 parcels) and report any difference

## 5. Live round and re-emit (by day, in one sitting, on the user's word)

- [x] 5.1 `--apply --max-searches 600`; keep the report. Check the joined cases by hand (all of them up to 30, else 30) against the unit's 案名 and parcels *(2026-12-23: 417 searches in 30 minutes, then 184; 22 cases in 19 projects, all 22 checked by name and lead parcel. The first run stopped inside the round, and the next one would not have finished it: the order is corrected, red test first)*
- [x] 5.2 Rebuild with `python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer --links`; compare with the committed payload: only projects with a joined case change, the project ids, their order and the record count stay the same, and no id gains a second holder *(19 projects change, exactly those with a joined case; ids, order and counts equal; no second holder)*
- [x] 5.3 List each project whose card changed its zone or its figures *(`docs/portals/urotpe_api.md` §10.14; no list chip changes; the rewards card of 文德232 reads the new application)*
- [x] 5.4 Run the viewer smoke, `post_ingest_check.py --check-only` and the full suite; re-pin live counts where a joined case moves them *(2,162 passed, 1 skipped, 4 xfailed; one live count re-pinned, `tests/test_unit_count_rule.py` 22 to 25, the three cases under an old first parcel)*
- [x] 5.5 Report the yield (cases found per 100 searches, projects with a find) so the user can decide on more rounds and on a schedule *(11 cases per 601 searches that the first parcel does not return, and 11 new applications that it does. A second round, 469 searches: no missed case, 1 new application)*

## 6. Close

- [x] 6.1 Docs: the script table and lock notes in `docs/pipeline/etl_process.md`, the `data/.link_cache/` note and the test counts in `AGENTS.md`, the result of the round in `docs/portals/urotpe_api.md`; run `sync_etl_process.py --check`
- [x] 6.2 `openspec validate refresh-searches-every-parcel --strict`; rehearse the archive on a copy of `openspec/` and compare the synced specs with `scripts/probe_spec_unprotected.py` *(rehearsed 2026-12-23: 3 added, 2 modified, 33 specs valid)*
- [x] 6.3 Commit path by path; archive on the user's word *(2026-12-23; the daily refresh stays at 0 additional parcels)*
