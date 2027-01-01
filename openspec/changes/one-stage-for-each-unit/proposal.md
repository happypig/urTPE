# Proposal: one stage for each unit, calculated in the pipeline

## Why

The graph and the dashboard each calculate the stage of a unit today, and they
disagree. The dashboard reads the case milestones with the licence and use-permit
witnesses; the graph list reads the unit's own three dates. The O24 review measured
the disagreement (findings 3 and 4), and the user decided on 2026-12-31
(decision O-D28): **one stage, calculated once in the pipeline**, read by both pages.
The stage reads the building licences and the use permits, and a unit is 已完工 only
when each area is completed.

Measured again on the payload of 2027-01-01 (after steps 8y and 8z), 21 projects show
another stage than the page shows today, and the four stages move from
351 / 167 / 144 / 19 to 346 / 169 / 139 / 27. The list stands in `design.md`.

## What Changes

- The pipeline calculates one stage for each project and publishes it as a new
  payload field, `links.stage`, with the four stage words. A second field,
  `links.stage_note`, names a start date that stands before the building permit
  (kept, never corrected — the user's word).
- The rule is the dashboard's measured rule (a Python port of it equals the real
  dashboard on all 681 projects), with two additions that the review found missing:
  a licence of the unit counts as a 建照 when the city states no date, and a split
  unit is 已完工 only when each of its areas is completed.
- The dashboard reads `links.stage` and stops calculating its own.
- The graph list badge and the 計畫與執行 filter read `links.stage`.
- The merged unit dates 建照 / 開工 / 使照 belong to step 40 (`building-dates-on-the-graph`,
  another session). The stage does not read them, so the two changes cannot disagree;
  this change is implemented after step 40 is on `main`.

## Impact

- Specs: `policy-dashboard` (the four-stage requirement), `history-graph` (the list
  badge), `viewer-filtering` (the construction-stage filter).
- Code: `urtpe/links.py` (the rule, at attach time), `viewer/dashboard.js`,
  `viewer/app.js`.
- A rebuild changes the payload of every project (one new field), so the change goes
  to `main` with its rebuild in one sitting, after step 40.
- Board step 33 (filters and 檢查模式, decided O-D35) renames the filter afterwards;
  this change keeps the four stage words as the filter's construction options.
