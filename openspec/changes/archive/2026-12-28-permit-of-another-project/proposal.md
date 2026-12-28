## Why

The page of 福和165 shows 110使字第0068號 of 2021-05-20, the use permit of its neighbour 福和10-1. Its own building got its use
permit on 2016-01-26, and both portals say so. The permit lies on 26 parcels. 福和10-1 holds all 26. 福和165 holds 8 of them, from
its approvals of 2007 to 2015; its approval of 2016 holds none. Its own permit is 105使字第0024號, on four parcels that the gazette
never lists for it (`docs/portals/urotpe_api.md` §10.16). So the neighbour's is the only match, and it wins.

`permit-after-approval` cannot see this. It refuses a permit that is too old for the project, and this one is too young. Its licence is 106建字第0107號 of 2017, and the city says that 福和165 got its own licence on 2012-02-06 and started on
2012-10-22.

## What Changes

- A permit is not a candidate for a project when both hold: another project holds more of its parcels, and its building licence is
  of a later year than both of the city's construction dates of the project.
- The test comes before the overlap count, as in `permit-after-approval`.
- The emission step chooses the permits after it has the links of all projects, because the rule compares projects.

Measured offline, on two payloads:

| | 2026-12-27, 680 projects | 2026-12-23, 681 projects (萬隆519 and 萬隆623 are two) |
|---|---|---|
| today's permit is reproduced in | 680 | 681 |
| permits that another project holds on more parcels | 1 | 2 |
| projects that change | 福和165 | 福和165 |
| correct permits that are lost | 0 | 0 |

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-link-discovery`: 1 requirement added: a use permit of a later building belongs to the project that holds more of its parcels.

## Impact

- `urtpe/permit_sources.py`, the permit step of `urtpe/links.py`, and one project of the payload (`links.permit` of 福和165 goes).
- No viewer code, no request, no scheduled job, no dashboard figure: the dashboard takes the 使照 of 福和165 from the portals.

## Not in this change

- The pending unit and the identities of the same two projects (board step 24).
- The age of the permit files (board step 8n).
