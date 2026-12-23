## Why

A reader of the viewer's 階段辦理過程 card can see an old date where the city holds a newer one.
吉林段二小段898 has a gazette approval of 2026-03-10, held by city case `11403002`, but its card
shows 核定日期 2023-10-18 from the older case `10906092`. The cause is the merge rule: when two of a
project's cases differ on a label, the case that is **last in the list** wins, and the list is in the
order the cases were found, not in the order the events happened. On the payload of the 2026-12-17
gazette, 560 dates in 111 of 681 projects are earlier than the latest date that one of the project's own
cases holds.

The problem was recorded on 2026-08-25 (`docs/portals/facts_2_portals.md` §12, item 2). It matters now
because `refresh-searches-every-parcel` finds old cases that were missed, and a found case is appended
last. 6 of 13 such held cases would move a date back, so the operator set the additional searches of the
unattended daily refresh to 0 until the merge is corrected (optimization board, steps 5e and 5f).

## What Changes

- For each label, the merged project date is the **latest** date that any of the project's own cases
  holds. The order of the cases no longer decides a date, so a found case can never move a date back.
- When several cases hold that date, the credit (`milestones_source`) stays with the first one, as today.
- The rule applies wherever the dates are merged: first discovery, the refresh, the
  `search_unit_parcels.py` command, and **the emission**. The emission computes the merged dates from the
  per-case dates it already emits, so the caches need no rewrite and no refresh, and their file times stay
  the time of the last city read.
- The payload is emitted again once, in the same sitting as the code. Expected: 610 dates in 119 projects
  change. 50 of them are dates that a case held and the card did not show. No date is lost and none moves
  back. The gazette's latest approval date is on the card in 649 projects, against 616 today.

Not in scope, each measured in `design.md`: dates of withdrawn or lapsed cases (53 dates in 28 projects);
a 建照 that belongs to another zone's building (7 projects); showing the dates of each zone separately;
the nodes with no case of their own, which show the merged dates (8 nodes); raising the additional
searches of the daily refresh to 2, which is step 5f.

**Provisional.** The rule was chosen by comparison of four rules on one payload. The figures above are a
prediction from an in-memory emission, and the re-emit task checks the real diff against them.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taipei-implementation-data`: "Emit milestones source map" names last-write-wins; it becomes the latest
  date, computed at emission from the per-case dates.
- `cache-freshness`: "The refresh re-derives the merged milestone projection" follows the same rule, and
  an appended older case moves no date.
- `viewer-milestone-timeline`: "Per-node milestone attribution" calls the merged dict last-write-wins in
  its explanation. The wording changes, the behaviour of a node does not.

## Impact

- `urtpe/links.py`: `merge_stage_milestones` (the rule) and `attach_links_to_projects` (the emission
  computes the merged dates once and uses them for the project card, for a node without a case of its own,
  and for the orphan nodes).
- `data/projects.json` and `viewer/projects.data.js`: one re-emission. Fields that change:
  `links.milestones_taipei`, `links.milestones_source`, `links.orphan_nodes[].milestones_taipei`, and
  `links.milestones_taipei` of two nodes (南港玉成253-1 編號 522, 木柵623 編號 10).
- The viewer's code does not change. One list chip changes (木柵623, from 開工 2022 to 建照 2024). The
  dashboard loses one review time (玉成253-1, 6.3 years), which came from two cases of project 玉成166.
- The nightly sweep: its explained-diff guard refuses a payload with these changes. The code and the
  payload must be committed together, before 00:30.
- Docs: `docs/pipeline/domain_model.md`, `docs/viewer/sorting_connecting_rules.md`,
  `docs/portals/facts_2_portals.md`, the optimization board. In `refresh-searches-every-parcel`, the stated
  reason for the default of 0 stops being true.
