## Why

A resident or planner who opens a project page can read the use permit of a neighbour's building as the project's own. The
matcher compares 母號 only, so 233-2 and 233 count as one parcel. Board step 5p asked for a hand check of six decisions, and the
permits' full parcel numbers settle all six: none shares one parcel with its project. The matcher still keeps three of them (南港379-1,
雙連208, 金華455-3), and the dashboard calls those projects completed while the city calls them approved.

Outside the six, the same fault gives 天山121 the permit of its neighbour 天山114 (the city: 施工中), replaces the own permit of 南港384,
大龍265-7 and 公訓360, gives 石潭479 a neighbour's, and leaves 河堤263-19 and 寶清57-2 undecided between two permits.

## What Changes

- The permit index and the project's parcels use the full parcel number (母號 and 子號). A 子號 of zero is the 母號 itself.
- Expected on the 681 projects: 11 change. Permits 334 -> 331, undecided 6 -> 3, confirmed by a portal date 305 -> 310, none lost.
  Four projects leave 已完工 (南港379-1, 雙連208, 金華455-3, 天山121): 356 -> 352.
- The live reading of the six is recorded in `docs/portals/urotpe_api.md`.
- Known remainder: 福和165 keeps the permit of 福和10-1. An earlier plan of 福和165 held 8 of that permit's 26 parcels, and the city's
  own building stands on parcels that the gazette never lists. The dashboard already uses the portals' date there.

Nothing in this change depends on a POC: the rule was run over every project against the archived permit files.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-link-discovery`: the permit match compares full parcel numbers.

## Impact

- `urtpe/permit_sources.py`, the permit step in `urtpe/links.py`, their tests, and the rebuilt payload.
- One-shot probes that build 母號 keys (`scripts/probe_*permit*`, `probe_verify_jinhua719.py`) describe the old rule and are left as records.
