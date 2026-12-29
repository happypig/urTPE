## Why

A reader of 振興166-2 does not find `10202232`, although it names 振興段四小段168-3, a parcel of all five approvals of the unit. The case declares 42 parcels and the unit 34 and 35, so the land rule leaves it outside (board, O15).
60 applications of 43 projects stand outside in this way. The user decided on 2026-12-29 (O-D16) that the history of a unit shows them, and that each one carries a notice of how much of its land was confirmed.
Today neither is possible: `identity_ledger.py` refuses to draft such a case, and an entry that a person writes by hand would show on the page without a word that a person joined it.

## What Changes

- `identity_ledger.py draft --project … --reading … --application … --strength <code>` drafts a case that names a parcel of the project with a count that the project never declared. The code says how much was confirmed: `parcels_most`, `parcels_part` or `parcel_named`.
  One entry holds one case, so that one can be withdrawn alone. The entry has no reason, and the append refuses it until a person writes one, as before.
- The replayed ledger gives the evidence of each member, and the pending dataset holds the strength of a joined case beside its placement.
- The published record of a joined case has a field of its own, `joined`: the strength, the comparison of the applicant, both parcel counts, and whether its number is later than the first application of the project.
- The page shows the notice where it stays visible for a closed case: at the circle in the graph, in the table and in the notes below the graph. The row of the project has the mark 含人工併入的申請, and 標記 has a filter for it.
- With the ledger of today nothing changes: no entry has a strength, and the published file stays the same byte by byte.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `renewal-unit-identity`: 1 requirement modified (the draft of the applications), 1 added (a case that declares another parcel count).
- `pending-dataset`: 1 requirement added (the strength beside the placement).
- `applications-publication`: 1 requirement added (the field of the record). The capability stands in the open change of that name.
- `viewer-applications`: 1 requirement added (the notice on the page). The capability stands in the open change `applications-in-the-viewer`.

## Impact

- `urtpe/identity.py`, `urtpe/pending.py`, `urtpe/pending_dataset.py`, `urtpe/application_records.py`, `scripts/identity_ledger.py`, `viewer/applications.js`, `viewer/app.js`, tests.
- No request to the city, nothing under `data/`, no new schema number, no change of the placement rule.
- The live ledger does not change here. The 60 entries come later, and only the user appends them.

## Not in this change

- **A wider placement rule.** It would also take neighbours, and nobody measured how many.
- **A UID for a unit under review** (step 22). It can read the same evidence of the ledger, and nothing here closes the way for it.
- **The parcels joined with 及** (step 8q). The two cases of 學府516 need no repair of the reader here, because the parcels of every approval count.
- **The rule for the cards of the detail** (step 29).
