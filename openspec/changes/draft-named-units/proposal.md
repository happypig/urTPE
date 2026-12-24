## Why

The identity ledger is still empty. The user chose nine units for its first entries (board, O7): they hold the nine amendments under review and one of the four conflicting numbers, so they
show each form that the design must carry. The user, who alone appends, needs a draft of these units and no more: 萬隆519 and 萬隆623 become one project at the next ingest, so a draft of all
projects would make a uid too many. `identity_ledger.py draft` drafts every project or the leftovers of one, and it knows no applications.

## What Changes

- `draft --only <project_id>` (it can be repeated) limits the rule-made draft to the named projects. The doubt check still compares with every project.
- `draft --reading <file>` adds the applications of a reading of the district pages. The ones that the rule decides get an entry of their own per unit. The others are listed for a person with the
  evidence, the applicant included.
- `draft --project <project_id> --reading <file> --application <case_id>` drafts one application that a person decided, without a reason. The append refuses it until the person writes one.
- The drafts of the nine units and the evidence are in `docs/inspections/identity-draft-2026-12-24/`. They were proved on a temporary ledger.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `renewal-unit-identity`: 1 requirement modified (the draft), 1 added (the applications of a draft).

## Impact

- `urtpe/identity.py`, `urtpe/pending.py`, `scripts/identity_ledger.py`, tests, one folder of documents. No request, nothing under `data/` or `viewer/`.
- The live ledger does not change. Only the user appends.

## Not in this change

- **Other projects and pending units.** No pending unit gets a uid.
- **A corrected `case_id`** (O-D3).
