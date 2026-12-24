## Why

The rule of O5 places an application, and nothing stores the answer. A person who wants to see the 620 applications under review, or to append the first
entries of the identity ledger (O7), would run a script by hand and read its output. The approved graph cannot take them: each of its nodes has a 編號, and
a row without one corrupts it without an error (board, O6). The user ratified a tree and a lock of its own for the pending lane on 2026-11-22 (O-D5).

Board item O2 left one limit that this step must settle. When the city corrects a conflicting `case_id`, the ledger member of the old number is reported as lost with the name that
now stands under that number, which is the *other* case. A person would read that 敦化449-12 became 大同393.

## What Changes

- A command that a person starts reads the 12 district pages and keeps the reading. A second one builds the dataset from it, offline.
- The dataset holds every application with its place, applicant and status, its placement and the evidence for it, the pending units, and the
  "possible same unit" list. Meeting labels are left out and counted.
- An entry of the identity ledger decides before the rule. A disagreement is shown.
- An application date comes from the payload only. When there is none the field stays empty with a flag.
- The dataset names its inputs: the observation time, the reading, the commit and digest of the payload, and the size of the ledger.
- A page, a reading or a payload that is not complete writes nothing, and the old file stays.
- An application of the ledger that is not printed any more is reported with the numbers under which its exact name stands now.

## Capabilities

### New Capabilities

- `pending-dataset`: the reading of the district pages and the dataset that is built from it.

### Modified Capabilities

- `renewal-unit-identity`: 1 requirement modified (the application that is not printed any more).

## Impact

- New: `urtpe/pending_dataset.py`, `scripts/pending_applications.py`, tests, `pending/` in `.gitignore`. Changed: `urtpe/applications.py`.
- No file under `data/` or `viewer/`, no change to the cycle or to a scheduled task.

## Not in this change

- **A schedule, a cadence, a comparison with the last reading, publication** (O9) **and a page** (O8).
- **The case headers.** No request goes to them, so a date that the payload lacks stays empty.
