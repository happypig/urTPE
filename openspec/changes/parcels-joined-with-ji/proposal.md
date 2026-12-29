## Why

The city ends many 地號 cells with 及 ("and"): `516、543、546 及 546-1地號等4筆`. The cleanser splits a cell only at `、`, so
`546及546-1` is one token that no rule can read, and both parcels are dropped without a word. The latest approval of 學府516
holds 516 and 543 only. 犁和302, 南港531 and 南港531-4 have nothing but such a pair, so their list falls back to the first parcel
of the 案名, and the record carries the flag 地號無法解析(缺少地號清單) for a cell that is complete.

Every later step reads that list. The parcel search never asks the city for a dropped parcel, and the permit match and the
unit rule do not know it. It is one of the two reasons that keep two applications on 546 outside 學府516; the other one, their
parcel count, belongs to board step 25 and keeps them outside after this change too. The viewer shows the short list beside a
count that contradicts it.

Board step 8q asked for a measurement first. It was done on 2026-12-29, offline, on copies (see `design.md`).

## What Changes

- 及 separates two parcels in a 地號 cell, as `、` does. `618、及620` and `531-4地號及537地號` are read too.
- 及 inside parentheses belongs to a remark (`(現況整併為68及92地號等2筆)`) and separates nothing, also when the closing
  parenthesis was cut away before.
- A record that gets its list from the cell now carries no flag for a missing list.

Measured on the 1,457 approvals of the gazette of 2026-12-17: 85 approvals in 35 projects get a longer list, and 47 of the
parcels stand in no other approval of their project. No approval loses a parcel, in any of the 15 archived gazettes. No family,
project id, link, date or permit changes.

**The merge of this change alone changes no emitted file.** A rebuild keeps the list of a one-section cell as it was emitted, so
the parcels arrive with a PDF ingest.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-cleansing`: 1 requirement added (parcels that the cell joins with 及).

`land-identity-fallback` stays true as it is: the 案名 still supplies the parcel when the cell gives no list.

## Impact

- `urtpe/cleanse.py` (`_parse_land`). With the next PDF ingest: `clean.tsv`, `merged.tsv`, `projects.json`, the viewer payload, and
  the `own_parcels` of 32 caches.
- No request, no new field, no new step of a scheduled job.

## Not in this change

- **Two other faults of the same function** (board step 8r): a lost separator joins two parcels into one false number
  (`163 164`), and an unusual closing phrase takes the last parcel (`383-3 號等26筆`). They need a measurement of their own,
  because some cells print one parcel with a space inside (`573 -6`).
- **A search of the 47 parcels.** The nightly refresh asks no additional parcel of a known project. Whether the city holds a
  case under one of them is not known.
