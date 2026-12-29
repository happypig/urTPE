## Context

Actors: the gazette cycle (its steps `refresh` and `find_new_cases`), the weekly sweep, a person who starts a refresh by hand, the city platform `gis.uro.taipei`, the national portal `twur.nlma.gov.tw`, and the maintainer who reads the status page.

Event: a portal answers for one project. Boundary: `data/.link_cache/`, written under the lock of `data/`.

## Goals / Non-Goals

Goals: proof of the last answer; permits that can change are read again; a full pass by hand is possible, polite and safe to stop. Non-goals: a new schedule, a wider selection in the cycle, a new publication mode.

## Decisions

### D1 — One file for each project, six sources

`last_answered.json` lies beside `result.json`, as `parcel_search.json` does. It is not a field of `result.json`, because the last-write time of that file means "when the cases were last read". It is not one central file, because `project_id` changes. Losing it reads as "no record".

| Source | The request |
|---|---|
| `search` | the parcel search with the unit's first parcel |
| `dates` | the review dates of a case |
| `headers` | the header of a case |
| `permits` | the 開工 and 使照 data of a case |
| `national_page` | the linked national page |
| `national_search` | the title search of the national portal |

One "Taipei" time would be false: `find_new_cases.py` asks for all 681 projects with the parcel search only, while most headers are from 2026-11-06. First discovery reads dates and no headers, so these two are apart.

### D2 — A time means: every request of that source was answered

The time is the start of the project's own reading, so it is never later than the answer. It is written after the cache is saved. A reading that ends early writes no time.

"No exception" is not "answered". The city adapters read a block page as "no data", and `fetch_view_page` returns a stored copy. So the two functions that open a connection count the answers, and the adapters count a reply that is no answer. `refresh_project` listens around each kind of request (`links.listening`). A test double opens no connection, so it can never write a time. The adapters keep their signatures and their return values: a block page still reads as "no data" where it does today. One rule uses the new knowledge: a case is labelled 無 only when both services *answered* with nothing (D13), so two block pages are no evidence.

How a block page is recognised: the city answers with JSON; every page of the national portal has `都更查詢` in its title, also an empty result list, and a project page has its 最後更新 date too (checked on all stored pages, 2026-12-24).

### D3 — Who writes a time

The list comes from the functions that open a connection and from their callers (`fetch_url`, `_post_taipei_api`, `urlopen`), not from a search for write calls.

| Job | Sources |
|---|---|
| `refresh_project`: `refresh_awaiting_caches.py`, `refresh_whole_corpus.py`, `refresh_rederive_pass.py`, `refresh_second_id_source.py`, `refresh_unplaced_by_cell_section.py`, `verify_view_verified_ids.py` | `search` (with a search key), `dates`, `headers`, `permits`, `national_page` (when it was asked), `national_search` |
| first discovery: `urtpe.cli`, `run_links_from_js.py`, `validate_poc.py`, `restore_twur_override_project.py` | `search`, `dates`, `permits`, `national_page` |
| `find_new_cases.py --apply` | `search` |
| the weekly sweep | `national_search` for a match and a miss, never for an error; also `national_page` for a match |
| `harvest_case_names.py` | `search` |
| `repair_wiped_caches.py` | `national_page` |

These ask and write no time, because they read single cases or keep nothing for the project: `search_unit_parcels.py` (it has `parcel_search.json`), `admit_unit_cases.py`, `walk_unit_siblings.py`, `resolve_fallback_nodes.py`, `curated_resolve.py` (it leaves out the unit's own first parcel), the offer step. The gazette poll, the 168 poll and the pending lane ask for lists and have records of their own. The dated one-off scripts are history.

### D4 — When a held permit is read again

`permit_can_change`: the case has an approval date, its status is not closed and not 無, it has no 使照, and its status is not 已完工 or 完成成果備查. The status alone cannot decide: 128 cases with a 使照 still read 施工中, and 207 have no status.

| Rule | Gazette night | Whole corpus |
|---|---|---|
| only 施工中 with no 使照 | +51 | 334 |
| **no 使照 (chosen)** | **+178** | **1,330** |
| no 成果報備 date | +181 | 1,620 |

The first rule would miss the start of the work of a case that is only approved. The third would ask for ever for 290 old buildings.

The rewards are not read again (+178 for figures that change with an approval, which is a new case).

- A reply with data replaces the held data, as for the review dates. The report names each date that came, changed or went.
- An empty reply or a block page keeps the held data. The report names it.
- A failed second reading keeps the held data and does not fail the project: the gazette cycle stops at the first step that ends with an error, and the cache lost nothing. `permits` then gets no time.
- The second readings share a limit: 3 failures or 5 minutes in a run of the cycle, 3 failures in a slice of the whole-corpus refresh, where a project with a permit left out is not finished. One stalled request can take 127 s, and the step has 30 minutes.

### D5 — The 168 list once in a run

`links.CaseList168` keeps the first answer that holds rows. An empty list is the known failure of this service (2026-12-04 to 12-06), so it is asked again, three times at most in a run.

### D6 — The delay is between requests

`links.paced(seconds)` works in the two functions that open a connection, so it covers a retry and every form of a search. An injected adapter would switch the other adapters off (`refresh_project` uses its own only when none is injected).

### D7 — `--national`

The page is asked without the stored copy. It counts as a page only with its title and its 最後更新 date (all 682 stored pages have both). Only then are both copies written: the copy by address and `view.html`. Its dates then replace the held ones, and the report names each difference. A page without any date keeps the held dates. The date of the page is no signal: on 2026-12-13 it had moved on 27 of 30 pages, and the data on one.

### D8 — The slice

Lock, coverage guard, projects, checkpoint, free the lock. The guard finds a loss after the writes and does not undo them. On a loss the run ends with exit 1 and no checkpoint for the slice, and the alert file names the projects.

A project is finished when no source that was asked failed. `--reset` moves the checkpoint to a dated name, under the lock.

**The header skip is taken out of the specification.** The requirement of 2026-11-04 says that a finished case skips its header. The code never did that. With D2 a skipped header would mean that no project with a finished case gets a time, and step 8c must measure the change rate of all cases. The scenario keeps its name and now describes the permit data, which a finished case does skip.

### D9 — Found by a review of the finished code

- A page that is asked because no copy is stored (29 projects) is stored only when it is a page of a project. Before, a block page became "the page" and nobody asked again.
- A case that a national page names gets its empty dates entry before its dates are read. Before, a stall there lost the dates for ever, because a refresh asks for the cases that have an entry.
- The pause of `--delay` is no time of a search. Before, the limit of 300 s for additional parcels would have closed on the pauses.

## Risks / Trade-offs

- [A full pass is longer than U14 said: 7,822 requests in the replay against 6,530] → the additional parcels (two for each project) were not counted there. With the working delay of 1 s a pass takes 2.5 to 3.6 hours, in slices that each hold the lock for about half an hour.
- [A module-level listener in `links.py`] → one thread, one process, always inside a `with`; the module has such a value already (`LAST_TAIPEI_API_ERROR`).
- [After this change the page shows "no record" for most projects] → that is the truth. The first gazette night fills `search`, step 8c fills the rest.
- [A block page still reads as "no data" in the refresh] → not changed here, because a new error would stop the cycle. The missing time now shows it.

## Migration Plan

No migration. Old folders have no record. To go back, revert the commits; the new files are ignored by the old code.

## Open Questions

None.
