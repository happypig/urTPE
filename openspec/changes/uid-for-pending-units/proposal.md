## Why

A reader who keeps a link to a unit under review keeps the number of one application. The city gives a unit a new number at a later step, and it corrects numbers. Then the link opens nothing. 473 units are under review, and none of them has a permanent uid, because the operator's draft tool makes one only for a project of the gazette.

The operator decided on 2026-12-24 that these units get a uid too (O-D11; optimization board, step 22, item O13). The ledger format allows it, but a trial of 2026-12-28 showed that an entry alone makes the page worse: the unit falls into rows of one application each, no check reports it, and a later approval of the same land gets a second uid. So the code comes first, and
the operator appends nothing before it is on `main`.

## What Changes

- A uid whose unit stands on no project of the gazette (a *waiting uid*) no longer takes its applications out of the pending units. It says which applications belong together. The land rule says where they stand, as before.
- `identity_ledger.py draft --units --reading <file>` drafts one uid for each unit under review, with all its applications. A unit that has a uid gets its new applications only. A doubtful unit is listed for the operator.
- When the gazette approves such a unit, the normal draft gives the approvals the waiting uid and makes no second one. When the project already has a uid, the operator can draft a merge.
- The daily file and the page show the uid of a unit, find it, and open a link with it, before and after the approval, also in the days between the gazette and the operator's append.

Not in this change: an entry in the ledger (the operator appends after the merge), a uid for a unit without a case under review, a uid in the payload, a change of the land rule.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `renewal-unit-identity`: a draft for units without an approval; a later approval keeps their uid; a draft of a merge
- `pending-dataset`: a pending unit can have a uid, and a uid that stands on no project does not place an application
- `applications-publication`: the daily file names the uid of a unit
- `viewer-applications`: the page shows a uid of a unit, finds it, and opens a link with it

## Impact

- `urtpe/identity.py`, `urtpe/pending.py`: the rules of the draft. `urtpe/pending_dataset.py`: the placement and the units. `urtpe/application_records.py`: the file and its check.
- `scripts/identity_ledger.py`: `--units` and `--uid`. `scripts/pending_applications.py`: the lines about a merge that is due. `scripts/publish_applications.py`: one more argument for the list.
- `viewer/applications.js`, `viewer/app.js`, and the new `?v=` in `viewer/index.html` and `viewer/dashboard.html`.
- No new schema number, because a new one refuses every kept reading. Without a waiting uid in the ledger, the dataset and the daily file stay the same byte by byte.
- **Gated on measurement:** the rule "same land core, so same uid" was tested on old gazettes before the design was fixed (`design.md`, "Measured").
- **Order:** the branch starts from the one of step 28 (`uid-on-the-page`), which holds step 25. So the merge comes after both, and the archive too.
