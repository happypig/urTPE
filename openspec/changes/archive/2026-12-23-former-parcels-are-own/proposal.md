## Why

The city renames a unit when it merges its parcels. The new 案名 names the old first parcel in brackets:
"623地號1筆(原519地號等23筆)". The older cases of the unit keep the old name. The program reads a unit's parcels
from the 地號 cell only, so it does not know that 519 is the same land, and the refresh gate then rejects the unit's
own older cases.

No case is lost today, because no scheduled run has read these units since (board M6, "Exposure"). The next
refresh of one of them would cut its cases: a new pending application on the unit is enough, and a whole-corpus
refresh would do it for all.

Measured 2026-12-23, offline, over the 681 projects and every case name their caches hold:

| Project | 原 parcel | Own cases that the gate refuses now and accepts then |
|---|---|---|
| 萬隆段二小段 461 | 468 | `09506160`, `09506161` |
| 萬隆段二小段 623 | 519 | `10303241`, `10303242` |
| 華江段三小段 274 | 215-2 | `10104272` |
| 龍泉段一小段 217-7 | 217-6 | none known |

No case that is refused today starts to pass. The board's measurement of 2026-11-30 (M6, M7) had one more case,
`09611281` of 萬隆623. Its name declares 519地號等56筆. The unit had the count 56 until the gazette of 2026-12-09
printed the 地號 cell of that row in full; the ledger entry that joins the row to the unit holds the old text and
no longer matches, so 519地號等56筆 is a project of its own again. That is a ledger matter and not part of this change.

## What Changes

- A unit's own parcels are the parcels of its 地號 cell and also the former parcels that its latest 案名 names after
  原, when they are in the unit's own section. 中正段一小段 44 names 原224-1 of 臨沂段二小段, so 224-1 is not added.
- Every reader of the list gets it: the search guard, the refresh gate, the sibling walk, the admission, the
  removal rule and the additional searches. The count rule still applies to each of them.
- The former parcels come last in the list. The first parcel, which the daily refresh asks for, does not change.

**Provisional.** The four projects are those of 2026-12-23. No threshold changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cache-freshness`: the gate's definition of the unit's own parcels.
- `taipei-case-discovery`: one new requirement that defines the list for every reader.

## Impact

- `urtpe/links.py`: one pure function; `own_parcels_of` and `anchor_search_key` use it. The backfill script too.
- Four caches get a longer `own_parcels` at the next emission. No payload value changes.
