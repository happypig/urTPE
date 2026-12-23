## Why

The city platform lists a case under some parcels of a unit and not under others. The
`taipei-case-discovery` spec already says the search asks for **every parcel of the unit**,
but the two standing refresh drivers and the first discovery ask only for the first one.
On 2026-12-23 a hand search of 17 multi-zone projects found three approved cases that the
dataset had never held: 懷生段二小段16's `09503209` and `11301131` (A區, listed only under
44, 45 and 45-2) and 萬隆段二小段463's `09210152` (B區, listed only under 466, 471 and 500).
A viewer reader saw one zone of a two-zone approval and nothing said the other was missing.
Commit `9500507` added the three by hand; the cause is still in the code.

**The cause, traced.** `refresh_project` can search every parcel since `0678b29`
(2026-11-09), but only when its caller passes the parcel list. `load_search_keys`
(`scripts/refresh_awaiting_caches.py`), which feeds the daily cycle and the whole-corpus
refresh, passes the first parcel only. Only `refresh_unplaced_by_cell_section.py` passes the
list, for 11 fixed records.

**Passing the list is not enough**, for three measured reasons:

- **Reach.** The daily refresh selects only projects with a case awaiting approval, and the
  whole-corpus checkpoint of 2026-11-04 marks 682 projects finished. Neither would visit
  懷生16 or 萬隆463 again. 600 of 681 projects have more than one parcel.
- **Foreign cases.** The search guard keeps a case that names the *searched* parcel, or its
  stem, with no count test. Over the 17 projects' recorded answers that rule would admit 3
  cases of other applications (中正段一小段446-1: `09703171`, `10002011`; 蘭雅段一小段52:
  `09701111`). The unit rule of the §8 gate admits none of them, and it accepts all 13 held
  cases that the first parcel does not return, the three above included.
- **Failure and time.** One failed search fails the project, the script exits 1, and the cycle
  stops with the gazette unfinished. The step also has a limit of 1,800 s. The platform stalls
  at times (31 of 377 parcels gave no answer on 2026-12-23), so 1,839 more searches in one
  refresh would make a stopped cycle likely.

## What Changes

- The refresh and the first discovery search the unit's first parcel as today, then at most
  **2 additional parcels** per project and run, taken in a spread order (last parcel first,
  then the middle of the widest gap). For today's 89 daily candidates that is at most 150 more
  searches. **The daily refresh starts at 0** (`--extra-parcels`, decided 2026-12-23): the cycle
  publishes unattended, and a found case could move a project date back. `keep-latest-case-date` removed
  the second reason. After the live round the number stays 0 until the user raises it (design D3).
- A case found **only under an additional parcel** joins on the unit rule
  (`unit_accepts_case_name`), and never when another project holds it.
- Each project cache directory records which parcels were searched and when, in its own file,
  so later runs continue with the parcels not yet asked. `result.json` is not touched for a
  search that finds nothing, because its last-write time is the freshness signal.
- A failed search of an additional parcel is reported and tried again later. It does not fail
  the project or the run. After 3 such failures, or 5 minutes spent on additional searches
  (2 minutes in first discovery), a run asks for no more additional parcels.
- New command `scripts/search_unit_parcels.py` for the projects no refresh selects: dry run by
  default, `--apply` takes the lock and backs up each cache it changes, works round by round over
  the whole corpus, and stops at `--max-searches` or `--max-minutes`.
- One live round of that command (at most 600 searches), then one rebuild. Whether to run more
  rounds is decided on that round's yield.

Not in scope: scheduling the command; the stem rule for the first parcel (F8 option C), which
is what cross-lists 大龍265's cases on 265-7; the 6 projects whose 地號 cell names a second
section, whose `parcels` list holds the first section only (崇仁新村's 青年段二小段18) or the second
section's parcels under the first section's name (中正446-1, 康寧430-48, 康寧262); the
原-parcel question (M6 fix 1); a wider id-stem walk.

**Provisional.** The limit of 2 and the spread order rest on 17 multi-zone projects, a
sample chosen because it is likely to show the gap. The first live round measures the rest.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taipei-case-discovery`: the parcel-search requirement states how "every parcel" is reached
  over several bounded runs and which rule admits a case found under an additional parcel; two
  new requirements cover the search record and the catch-up command.
- `official-link-discovery`: its parcel-search requirement names the first parcel only; it now
  points to the rule for the other parcels.
- `cache-freshness`: a new requirement states that the refresh's additional searches are
  bounded and cannot fail a project or stop the cycle.

## Impact

- `urtpe/links.py`: one shared helper for the additional searches, used by
  `discover_project_links`, `refresh_project` and the new command. `LinksDiscovery.run` creates
  the limits and the map of held cases for first discovery (the CLI's `--links` path).
- `scripts/refresh_awaiting_caches.py` (`load_search_keys` returns the parcel list and the
  cell section), `scripts/refresh_whole_corpus.py`, `scripts/refresh_unplaced_by_cell_section.py`
  (it still asks every parcel, but its additional parcels now pass the unit rule), new `scripts/search_unit_parcels.py`.
- `data/.link_cache/<project>/parcel_search.json` (new, untracked).
- The cycle's `refresh` step: nothing more at the default of 0. At 2, up to 150 more searches and about
  5 more minutes at most, plus the one search in progress when that time ends, inside its 1,800 s limit.
- At 2, a case that the daily refresh finds this way is rebuilt, committed and pushed by the 04:00 cycle
  without a person looking at it, as a case found under the first parcel already is.
- One payload re-emit after the live round. A joined case can change which zone's figures the
  project card shows, as `9500507` did for both projects.
- Docs: `docs/pipeline/etl_process.md` (script table), `docs/portals/urotpe_api.md` §10.13.
