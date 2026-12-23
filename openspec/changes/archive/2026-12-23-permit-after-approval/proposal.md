## Why

A project shows the use permit (使用執照) of a building that stood on its land before the renewal. The match compares parcels
only. When the new building has no use permit yet, the old one is the only match, so it wins.

Measured on 2026-12-23: 47 of the 382 projects with a permit show one that is older than their first approval. The dashboard
reads the permit as a completion date, so it counts such a project as 已完工. 康寧430-48 is one: its permit is of 2005, its
first approval of 2018, and the city says that construction started in 2022.

The same defect hides right permits: an old building on more of the parcels wins over the project's own.

## What Changes

- A permit is a candidate only when it can be of the project's own building: it is not older than the first approval, and its
  building licence (原核發執照) is not of an earlier year than the first approval or the project's own construction dates.
- The test comes before the overlap count, so an old building no longer hides the project's own permit.
- The city's 使照 date is still never used to choose.

Measured with the rule on all 681 projects:

| | now | with the rule |
|---|---|---|
| projects with a permit | 382 | 334 |
| permit date equals a portal's 使照 date | 298 | 305 (none of the 298 is lost) |
| permit with no portal 使照 date to compare | 69 | 22 |
| permit date differs from both portals | 15 | 7 |
| unresolved ties | 15 | 6 |
| completed projects on the dashboard | 403 | 356 |

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-link-discovery`: 1 requirement added: a permit witness is of a building licensed after the project's approval.

## Impact

- `urtpe/permit_sources.py`, the permit step of `urtpe/links.py`, the payload (`links.permit`, the 使照 review flags).
- The dashboard's stage, idle and completed figures change through the data. No viewer code changes. No request.

## Not in this change

- The 7 permits that differ from both portals. Most are of a later building on the same land.
- Three permits of 2019 to 2022 that no date of the city can confirm or refute (see `design.md`).
