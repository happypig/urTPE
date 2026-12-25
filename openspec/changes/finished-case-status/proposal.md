## Why

A reader of the history graph sees `[施工中]` at buildings that stand. In 142 projects, 262 nodes and 3 virtual cases say
so, although the city calls these cases 完成成果備查 or 已完工.

`links.schedule_from_top` turns the city's header (目前辦理情形) into the status of a case. It reads every 備查 as 施工中,
and it has no rule for 已完工. So such a header derives nothing, and an older 施工中 stays.

Measured offline on 2026-12-25 (copy of the caches behind `e3ed2ca`, 681 projects):

| Header of the city | Cases | Status now |
|---|---|---|
| 執行階段_更新案完成成果備查 | 265 | 施工中: 265 |
| 執行階段_更新案已完工 | 298 | none: 280; 施工中: 12; 已完工: 6 |

557 of 563 finished cases have the wrong status or none. No other header holds 完工 or 備查.

The status also decides whether a refresh asks for the permit data of a case again (`last-asked-record`). A finished case
is skipped, but only when its status says that it is finished. So each refresh still asks for 206 finished cases
(129 完成成果備查, 77 已完工).

The user gave the word for this step on 2026-12-25 (optimization board, step 8i), with two answers: the graph shows
`[已完工]` for both headers and the link list hides both words; the refresh does not read the permit data of a finished
case again.

## What Changes

- The header 已完工 gives the status 已完工, and 完成成果備查 gives 完成成果備查. Any other 備查 stays 施工中.
- The graph writes `[已完工]` at a case with either status. The link list writes neither word.
- A command corrects the held statuses from the held headers. It sends no request, it is a dry run by default, and with
  `--apply` it takes the lock and makes a backup first.
- The data step: one run of the command, one rebuild, one publication.

Not in scope: the headers of an outline approval (業經本府核准) and of a hearing or a public display, which derive no status
today; the permit reading itself, whose rule is in `last-asked-record`; and the stage on the dashboard, which reads dates.

**Accepted cost.** A 使照 date that the city adds after it calls a case finished does not arrive any more. In the full
refresh of 2026-12-25, 1 of 130 完成成果備查 cases without a 使照 date got one.

**Provisional.** The counts are of 2026-12-25. The data task measures again on the live caches.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cache-freshness`: two new requirements (the finished words of a header, and the correction of held statuses).
- `viewer-related-links`: one new requirement (how a finished case reads in the graph and in the link list).

## Impact

- `urtpe/links.py`: `schedule_from_top`, and the correction of held statuses.
- `scripts/correct_finished_statuses.py` (new; a person runs it, no scheduled job does).
- `viewer/app.js`: `scheduleBadgeText` and the words that the link list hides.
- `docs/pipeline/etl_process.md`, `docs/etl_process.html` (English and zh_TW), `docs/pipeline/domain_model.md`, `AGENTS.md`.
  The cycle runs the refresh, so the ETL document rule holds.
- **The payload changes** in `links.case_schedules` and in the `schedule` of virtual cases, and in nothing else. The
  publisher refuses such a change from the sweep (`SWEEP_LINK_KEYS`), so the merge, the data step, the rebuild and the
  publication happen in one sitting.
- **Archive order:** free. All three requirements are ADDED. `last-asked-record` modifies "The refresh re-fetches the
  implementation layer per case"; this change does not touch that text and relies on its finished words, which stand
  in the code since 2026-12-24.
