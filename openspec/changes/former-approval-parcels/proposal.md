## Why

The gazette named the unit 犁和段一小段 165地號等20筆 in 2009 and 102地號等3筆 since 2018. Its latest 案名 has no 原, so the
program does not know that 165 was the unit's own parcel. The refresh gate therefore reads the unit's first case
`09608220` as a case of another project and takes it, with its dates, out of the cache. Only the folder of the old project
id brings it back, and `view_rejected` keeps a record that is wrong (board, step 7h; M6 fix 2; the row of `09608220`).

M6 fix 2 proposed to add **all parcels of all earlier approvals**. Measured 2026-12-25, offline, over 681 projects and
4,581 pairs of case number and name (the city's district pages, the caches):

| Rule | Projects | Parcels | Names that start to pass | Of these, a neighbour's |
|---|---:|---:|---|---|
| All parcels of every approval (M6 fix 2) | 60 | 420 | 5 cases | **4: `09908111`, `09908113`, `10212171`, `10212172`** |
| The first parcel of an earlier approval | 2 | 2 | 1 case, `09608220` | 0 |
| **The same, when that approval's own 地號 cell holds it** | **1** | **1** | **1 case, `09608220`** | **0** |

The four are cases of 福和段一小段 10-1地號等26筆. The approval of 福和165 of 2007 held the parcel 10-1 and 26 parcels, so
both the parcel and the count would fit. The gate accepts them as the search does, so "for the gate only" is no way out.
The earlier measurement (0 false accepts) read only the names that a project's own cache holds.

The second row has a misprint: the gazette of 2017 names 木柵389 `385地號等5筆`, the cell of that row starts at 389, and the
city names the case 389.

## What Changes

- A unit's own parcels also include the first parcel of each of its earlier approvals, when that approval lies in the
  unit's own section and its own 地號 cell holds the parcel. No other parcel of an earlier approval is added.
- Every builder of the list gives it: discovery and the emission, the search key, and the backfill. The count rule still
  applies, and the parcel stands last, so the first-parcel search does not change.

**Provisional.** The numbers are those of 2026-12-25. No threshold changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taipei-case-discovery`: the definition of a unit's own parcels.
- `cache-freshness`: the refresh gate names that definition.

## Impact

- `urtpe/links.py` (`own_parcel_list`, `own_parcels_of`, `anchor_search_key`), `scripts/backfill_own_parcels.py`.
- One cache gets a longer `own_parcels` at the next emission (犁和102), and no payload value changes. One more parcel to ask at
  the city, once.
- The next refresh of 犁和102 lifts the wrong record, and the national page then confirms the case. The nightly refresh does
  not take this project, because none of its cases awaits an approval. It needs a full refresh, or one by hand.
- No open change modifies one of the two requirements, so the archive order is free.
