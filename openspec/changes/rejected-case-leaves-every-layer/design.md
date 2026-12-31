## Context

Actors: the refresh (`refresh_project()`), its drivers (the gazette cycle, the nightly city refresh, hand-started passes), the ownership check inside it, `remove_foreign_cases()`, the emission, and the operator.
Flow: portals -> `data/.link_cache/<project>/result.json` -> emission -> `projects.json` and `viewer/projects.data.js` -> the two pages.

A case can leave a project in two ways, and each leaves a record: `view_rejected` (the ownership check) and `foreign_cases` (`remove_foreign_cases()`). The second way already empties every layer with `_drop_case()`.

### The proof (2026-12-31, read only)

| Case | Project | Rejected | Figures written |
|---|---|---|---|
| `09511211`, `09807161`, `10202065` | 大安557, 龍泉169, 中山254 | 2026-11-03 (`viewgate_run_20261104.log`), before `7028bc2`, so the dates stayed | 2026-11-06 (`refresh_rederive_pass.log`): a rejected case was asked |
| `10106081`, `10001252`, `09905162` | 河堤263-19, 犁和89, 雙連208 | in the pass of 2026-11-06 | in the same pass, before the check |

The backup made directly before the pass holds none of these figures, and the next backup holds all six. In 681 caches there are six rejection records, and each has leftovers. No other case outside a case list has data.

## Goals / Non-Goals

**Goals:** no data of a rejected case in the cache or in the payload; the same fault cannot come back; the repair is one existing command.

**Non-Goals:** another ownership rule; one stage for both pages (board step 35); a filter in the emission; a wider publication rule for the nightly job.

## Decisions

**D1. One set decides: a case with a record in `view_rejected` or `foreign_cases` that is not in `city_case_ids`.** A record alone is not enough: 犁和102 held `09608220` in both places until the refresh lifted the record. A case without a record is never dropped, because an empty case list would then empty a cache.

**D2. The name stays in `case_case_names`.** The re-decision of a rejection and the offer to the owner (`verify_view_verified_ids.py`) read it there, and `The refresh records CASE_NAME per case` asks for it. The layer is not in the payload.
*Alternative:* copy the name into the record. Both readers and the published `view_rejected` would change, and the old records would need a second rule.

**D3. The check drops every layer in the run that rejects** (`_drop_case(..., keep_name=True)`). It still runs after the figures are read; to move it before them would change the order of the whole refresh, and it costs one or two requests in the life of a case.

**D4. The refresh skips a recorded case and does not clean it.** The dates loop, the permit loop, the twin pass and the classification use the list without such cases. The leftovers stay for `remove_foreign_cases()`. If the refresh cleaned them, a night would find "the case is gone" (D7).

**D5. No entry point brings a recorded case back.** Until now a rejected case was "known" by its entry in `case_milestones`. Without that entry the parcel search, the 168 list and the title search of the portal would take it as new, and the check would not look at it, because it reads `view_verified_case_ids` only.
So the known set holds `view_rejected` too, and the merge of a former cache folder skips it. A record of the check ends in two ways only, as today: the re-decision under the current rule, or a person.
*Alternative:* let the parcel search lift the record when the returned name fits, as it does for `foreign_cases`. Rejected: `find_new_cases.py` and the search of the additional parcels already leave such a case to a person ("refused for the project's own national page"), and one case must not get two answers.

**D6. `remove_foreign_cases()` reports leftovers apart** (`leftovers`), outside `selected` and outside the limit: the limit protects against a wrong decision, and here the decision is already recorded. It writes no `foreign_cases` entry for them, because that would stop a later lift. A case outside the list without a record is not touched; the check of D8 names it. Backup and file time work as before.

**D7. The nightly job.** `nightly.explain()` counts the keys of `case_milestones` as cases of a project. So for 大安557, 龍泉169 and 中山254 a night that removed the leftovers would be refused ("the case … is gone"), and for the other three it would be accepted. A new rejection in a night takes the case from `links.taipei` and is held back for a person, today and after this change.
That is right: a case that leaves a project is a decision that a person sees. The rule stays, a test pins both results, and the six projects are repaired by hand.

**D8. A foreign value is a warning and never a stop.** `urtpe.emission.foreign_values()` is pure and uses the standard library alone. It reads the case keys of `case_milestones` and `case_schedules`, the sources in `milestones_source`, the `case_id` of the two cards and of the areas, and the cases that a node names.
`post_ingest_check.py` prints each finding as `[WARN]` and keeps its exit code. The status page shows a warning that names project, field and case, beside the one for a split unit, and a line without a warning when there is none.
Can a leftover reach the check in a gazette night? `find_new_cases.py --apply` calls the removal after its questions, before the rebuild. The removal is offline and does not depend on an answer, so it also runs when the city stalls, when a limit ends the questions and when there is nothing to ask. It reads the projects of the payload that the ingest wrote just before, so a new project is included. A test pins the stall and the new project.
Two ways stay open, and neither damages anything: data without a record, and an old card that the emission keeps because the cache of the project holds an error.
*Alternative:* a fault. Rejected: it would keep a whole gazette from its readers because of one project, and the page published before shows the same wrong value.

**D9. No filter in the emission.** It would hide the leftovers, and the merge would change a rebuild, so each night would end as `foreign_change` until the data step.

## Risks / Trade-offs

- [The merge comes before the repair] Nothing changes on the pages until the data step. If a gazette comes first, its night repairs the caches and the ingest publishes the result.
- [Nobody reads a warning] The status page is where the operator looks after each night, and the warning stays until the value is gone.
- [The city renames a rejected case, and the name fits now] The refresh does not ask about the case, so it does not see the new name. `find_new_cases.py` reads the header in the gazette night and lists the case for a person.

## Migration Plan

1. Merge the code. A rebuild gives the same payload as before.
2. The operator runs, on the word of the user, in one sitting and before 23:30: `python scripts/remove_foreign_cases.py` (look), then `--apply` (lock, backup), rebuild, checks, commit, push.
3. Rollback: put the backup folder back and rebuild. The code can stay.
