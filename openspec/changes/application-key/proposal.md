## Why

The city prints an application under a number, and four numbers name two cases each. So the key of an application became the number and the case name (`application-identity`, O2). A case name is text that the city corrects. Each correction
would make a new `application_id`, break a link to the case, and part the application from the unit that a person gave it in the identity ledger.

The user decided on 2026-12-25 (O-D14) that the key is the number and the 行政區 of the page that prints the row. The change comes now because the ledger is append-only: it holds 38 applications in the old form, and the draft for the other
projects holds 2,001 more. The user gave the word for this change on 2026-12-25.

## What Changes

- `application_id` and the member of the identity ledger depend on the case number and the 行政區. **The `application_id` of every application changes once.** None is published yet.
- An entry of the ledger holds the 行政區 in a field of its own. It keeps the case name as evidence. The 38 old members stay as they are, and the reader takes their 行政區 from the case name.
- Two case names under one number and one 行政區 are flagged and go to a person. Neither the rule nor the ledger places them.
- An application of the ledger whose printed name states other land goes to a person, with the name and the uid of the ledger. It does not keep the uid without a word. A person confirms it with `identity_ledger.py draft --application`.
- The daily comparison does not pair a renamed case any more, because the key stays. It marks a new name that states other land. A corrected number is still one application gone and one new, each with the other number.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `renewal-unit-identity`: 5 requirements modified (one of them has a new name), 3 added.
- `pending-dataset`: 2 requirements modified.

**Archive order: after `pending-daily-run`.** The requirement "Log what changed between two kept readings" is in the delta of that change and not in the live spec yet. This change starts from that text.

## Impact

- `urtpe/identity.py`, `urtpe/applications.py`, `urtpe/pending.py`, `urtpe/pending_dataset.py`, `urtpe/pending_daily.py`, `scripts/pending_applications.py`, tests, documents. `scripts/identity_ledger.py` changes in its help text only.
- The daily task `urtpe-pending` runs this code. Its command, its time and its files do not change. After the merge a person runs `build` once, because the daily run compares the source files and not the code.
- No request, nothing under `data/` or `viewer/`, no line of a ledger.

## Not in this change

- **A corrected case number.** The key changes with it. The report names the new number, and a person decides.
- **The draft for the other projects and its append.** It waits for this change and for the next ingest of a gazette.
- **A sign on the status page** for a name that states other land. The dataset, the output of `build` and the change log hold it.
