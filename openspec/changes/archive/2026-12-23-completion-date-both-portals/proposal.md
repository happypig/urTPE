## Why

A planner who reads the policy dashboard sees a completion date that is not the project's own for 5 of the 356 completed
projects. The city and the national portal state the same 使照 day, and the use permit that the pipeline matched is later:
福和165 (2016-01-26, permit 2021-05-20), 石潭479 (2016-03-22, 2022-05-10), 南港384 (2012-01-19, 2013-05-21), 大龍265-7
(2012-09-18, 2026-04-24), 公訓360 (2016-08-05, 2023-09-06). The page takes the latest date, so the total time is up to
13.6 years too long. The later permits are of other buildings: four share no full parcel number with the unit, and 福和165's
lists exactly the 26 parcels of its neighbour 福和10-1.

## What Changes

- When the city's and the national portal's 使照 days are the same, that day is the completion date. A use permit of another
  day is then not a completion date, for the stage, the total time and the last activity.
- Every other case stays as it is: portals that disagree (21 projects), one portal only, or a permit only (23 projects).
- The matched permit in the payload does not change here. Board step 5p corrects the match itself.

Nothing in this change depends on a POC: all 681 projects were measured.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `policy-dashboard`: the completion date when both portals agree.

## Impact

- `viewer/dashboard.js` (derivation), `tests/test_dashboard_rules.py`.
- No payload change, no pipeline change, no new dependency.
