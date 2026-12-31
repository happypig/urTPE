## Why

A page of the national portal can name a case number of another project. The ownership check (`reject-foreign-view-cases`) then rejects the case and takes it from the case list, but leaves its figures, its status and its header in the cache.
A reader sees them as data of the wrong project. On 2026-12-31 the review of the dashboard (board step 34) found six such projects among 681. 大安557 shows the site, the households and the start of construction of 吉林603, 犁和89 shows the site of
寶清353-2, and the dashboard gives a wrong stage for 大安557 and 龍泉169.

The writer is proved. `scripts/refresh_rederive_pass.py` of 2026-11-06 read the figures of all six through `refresh_project()` (`2d9cccf`), and its log names each case. There are two ways, and both are open today:

- The refresh asks about every case that has an entry in `case_milestones`, also about a rejected one that kept its dates (大安557, 龍泉169, 中山254).
- The refresh reads the figures first and its ownership check rejects the case later in the same run. The check drops the list entry and the dates only (河堤263-19, 犁和89, 雙連208).

`remove_foreign_cases()` cannot find such data, because it starts from the case list. No check of the payload looks for it.

## What Changes

- A case that the ownership check rejects leaves every layer of the cache. Its rejection record and its name stay, because a later check needs both.
- A refresh does not ask about a case that has a record of leaving and that the project does not hold. No search, list, portal page or former cache folder brings it back while the record stands.
- `remove_foreign_cases()` also finds and removes the data that such a case left behind. Its callers, one of them in the gazette night, remove it without a new step.
- `post_ingest_check.py` and the status page name each value of the payload whose case is not one of the project. This is a warning and never stops a gazette.

The rule that rejects a case, the offer to its owner, the emission and the publication rule of the nightly job stay as they are.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cache-freshness`: a rejected case leaves every layer, is not asked again and does not come back; leftovers are found and removed
- `post-ingest-verification`: a value whose case is not one of the project is named
- `cycle-status-page`: the page warns about such a value

## Impact

`urtpe/links.py`, `urtpe/emission.py`, `scripts/remove_foreign_cases.py`, `scripts/refresh_awaiting_caches.py`, `scripts/find_new_cases.py`, `scripts/post_ingest_check.py`, `scripts/cycle_status.py`; `docs/pipeline/etl_process.md`, `docs/etl_process.html`, `AGENTS.md`.
The merge alone does not change a rebuild. The repair of the six caches is a data step of its own: an operator runs it after the merge, then rebuilds and publishes in one sitting.
