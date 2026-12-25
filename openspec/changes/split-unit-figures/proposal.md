## Why

The city files the areas of a large unit as cases of their own (`-A區`, `-B區`). The 執行階段 card and the project list show
one record, the one with the most fields, and that is often the record of one area. So 懷生段二小段16 shows a site of
3,914 m² and 123 old doors, although the unit has 5,041 m² and two areas with 130 and 35 old doors.

Measured offline on 2026-12-25 (681 projects, caches behind `649b3a4`):

- 19 projects have two or more areas. In 9 of them a record states the whole unit; 7 of these 9 show an area instead
  (榮星53, 逸仙151, 玉成166, 懷生16, 木柵623, 萬隆463, 雙園505).
- The figures of the areas do not simply add up. In 雙園505, 20 of 23 comparable figures do not: both areas state the 56
  old doors of the unit. The city also writes whole figures under the name of one area.

The dashboard has a second defect with the same root (board step 8k). It reads the construction dates from the case
milestones and from the statistics record, not from the dates that the project page shows. 龍泉771 reads 已領建照未開工 there,
although its page shows a start date. A split unit whose statistics come from an outline without dates would join it.

The user chose the form on 2026-12-25: one column for each area and no column for the whole unit, for all 19 projects; the
list names what its figure belongs to, `基地面積 5,041 (A區+B區)`; steps 8j and 8k in one change.

## What Changes

- The `implementation` object of a split unit is the record of the whole unit, where the city has one. No field is filled
  from an area. The dates of the page do not change.
- New optional payload fields: `implementation_by_area` (the newest record of each area) and `base_area` (the figure of
  the list and what it belongs to).
- The 執行階段 card is a table with one column for each area. The project list names the areas of its figure. It shows a sum
  only when a record of the city confirms it.
- The dashboard also reads the start and the completion from the project's own city milestones.

## Capabilities

### Modified Capabilities

- `taipei-implementation-data`: three requirements more (the record of the whole unit, the records of the areas, the
  table); the sentence about the payload with the most fields names the exception.
- `official-link-discovery`: the one-payload rule names the record of the whole unit; the dates stay.
- `viewer-filtering`: the base area of the list comes from `base_area` where it exists, and names its areas.
- `policy-dashboard`: the project's own city milestones are a source of the start and of the completion.

No open change modifies one of these four capabilities, so the archive order is free.

## Impact

- `urtpe/links.py`, `urtpe/cli.py`, `urtpe/graph.py`, `viewer/app.js`, `viewer/app.css`, `viewer/dashboard.js`; no request.
- The payload changes in 19 projects. The guard of the sweep mode refuses such a payload, so the merge, one rebuild and
  one publication by hand happen in one sitting. No cache changes.
- The dashboard changes for the 7 split units and for the projects that 8k corrects.
