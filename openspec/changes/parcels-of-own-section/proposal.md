## Why

The city prints some units with land in two sections: `446-1地號、臺北市中正區中正段三小段21、…`. The cleanser keeps one
section name and puts every parcel under it, so 中正段一小段 446-1 owns 38 parcels of another section. Every later step then
asks about different land.

A reader sees the result. 中正446-1 was approved in 2024 and has no construction date, but its use permit is
096使字第0025號 of 2007, of a building on 中正段**一**小段 21, and the dashboard counts the project as 已完工. The same list lets
the unit rule accept a neighbour's case, and the parcel search asks the city for the wrong parcels.

Board step 5i asked for a measurement first. It was done on 2026-12-23 (see `design.md`).

## What Changes

- A record's parcel list holds the parcels of its own section, the first one that the 地號 cell names. The parcels of a further
  section stay in the 地號 cell, which the viewer shows in full.
- The parcel at the joint is kept: `550-2及康寧段四小段11`, `262地號及碧湖段一小段297-6` and `564，南港區南港段四小段474-1` lost 550-2,
  262 and 564.
- A rebuild from the emitted payload corrects these cells too, so the change does not wait for the next gazette.
- A cell that names two sections is never repaired as a single wrong parcel.

Measured on all 1,457 rows: six rows in four projects change (編號 284; 872, 615 and 295; 824; 745). Six more rows name two
sections and already hold the right list.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-cleansing`: 1 requirement added (the parcels of one section), 1 modified (the single-parcel repair names the
  two-section cell as its exception, because such a cell can now yield one parcel).

## Impact

- `urtpe/cleanse.py`, `urtpe/cli.py` (the payload loader), the payload, the `own_parcels` of three caches.
- No request. No new field. No project id and no family changes.

## Not in this change

- **A search of the second section.** It would find nothing (see D2 of `design.md`).
- **The three cases that start with a second land core.** None is a case of a project here (D3).
- **Permits older than the approval.** 康寧430-48 keeps a permit of 2005 that sits on its own parcels. 48 of 383 permits are older
  than the first approval of their project. That is a defect of the witness rule, and it is a new row of the board.
- **`302 及 303地號` in one section.** Five rows join two parcels of one section with 及 and keep the first only.
