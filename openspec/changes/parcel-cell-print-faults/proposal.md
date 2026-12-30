## Why

Two print forms of the city make the cleanser read a parcel that does not exist, or drop the last one (board step 8r).

**A blank between two numbers.** The cleanser takes every blank out first, so `298 298-1` becomes the parcel 298298-1 and
`163 164` becomes 163164. 21 approvals in 10 projects hold such a parcel, which does not exist, and four of these projects hold the
right one in no approval. The search of the city was asked for 259259.

**An unusual closing phrase.** The cleanser knows `地號等N筆` only. The city also prints `383-3 號等26筆`, `916 地號等22土地`,
`768 地號等共 57筆`, `713 -1等 40筆` and `89 地號等 地號等 24 筆`. Then the last parcel stays joined to the phrase and is dropped: 9 approvals
in 7 projects. A tenth, `202 等 1 筆`, gets its parcel from the 案名 under a flag that calls a complete cell unreadable.

The parcel search, the permit match and the unit rule read that list, and the viewer shows it. The measurement was done on 2026-12-29,
offline, on copies (see `design.md`).

## What Changes

- A blank between two numbers is read by the order of the numbers. The second one is larger: two parcels (`163 164`). The same number
  again: one parcel, whose start is printed twice (`298 298-1` is 298-1). The second one is smaller: a hyphen is lost (`680 11`), and
  neither number becomes a parcel.
- A blank beside a hyphen never separates: `573 -6` is 573-6, as today.
- The closing phrase is taken off the last parcel in every form that the city printed.

Measured on top of `parcels-joined-with-ji`, on the 1,457 approvals of the gazette of 2026-12-17: 29 approvals in 16 projects get
another list, 9 parcels are new to their project, 11 false ones go, and one false flag goes. No list loses a parcel that the city
prints. No family and no project id changes in any of the 15 archived gazettes, and no link, date or permit in the newest one.

**The merge of this change alone changes one project.** A rebuild cuts the list of a two-section cell again, and 公訓360 has one of
these prints. So the merge, the ingest and its publication belong in one sitting, with no scheduled run between them.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-cleansing`: 2 requirements added (a blank between two numbers; the closing phrase after the last parcel).

## Impact

- `urtpe/cleanse.py` (`_parse_land`). With the next PDF ingest: `clean.tsv`, `merged.tsv`, `projects.json`, the viewer payload, and the
  `own_parcels` of 9 caches.
- It stands on `parcels-joined-with-ji` (board step 8q), which changes the same function. Both go to `main` in one merge.
- No request, no new field, no new step of a scheduled job.

## Not in this change

- **Former parcels in the list** (編號 972 辛亥518, 1165 辛亥161-5): the cell names the parcels of the `(原 …)` part after its closing
  phrase, and the list holds them. What a unit owns after a merger of its parcels is a decision about meaning.
- **A section without 段** (`文林段三小39`, `東湖段一小17-2`).
- **`703-2704`** (長春559-5): the separator is lost without a blank, so only an inference could part the two.
