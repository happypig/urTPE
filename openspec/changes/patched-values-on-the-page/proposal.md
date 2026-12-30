## Why

A reader of the Viewer sees 德惠813-1 with the approval date 2018-05-10. The city's gazette prints 2017-05-10, a person corrected it in the ledger, and nothing on the page says so. The gazette of 2026-12-17
has 19 such changes: 13 fixes of the cleanser and 6 corrections of the ledger. Since `patched-value-sidecar` (board step 20) each PDF ingest records them in `data/patched_values.json`, but Git ignores
that file and no publisher takes it, so no page can read it.

The user agreed on 2026-12-29 to a file of its own for the page, and to marks that show only the kind of the change, the old value and the new value (board step 20b, O11 part 2).

## What Changes

**Part 1: the file (now)**

- A PDF ingest writes `viewer/patched_values.data.js` beside `viewer/projects.data.js`. It holds the entries of `data/patched_values.json` without our notes.
- `scripts/publish_emission.py` commits it together with the payload. The gazette cycle watches it like every other path that this publisher commits. `viewer/deploy.json` names it, so `check_deploy.py` compares it.
- `scripts/write_patched_values_js.py` makes the file from `data/patched_values.json` without an ingest. The first file comes from it.

**Part 2: the page (after board step 29)**

- The page draws a mark at each patched value, and the mark opens a text with the kind, the old value and the new value.

`viewer/index.html`, `viewer/app.js` and `viewer/applications.js` do not change in part 1, so the page looks and works as before.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `patched-values`: a published file for the page, and the marks. The capability comes from `patched-value-sidecar`, which is not archived yet, so this change is archived after it.
- `pdf-cycle-coordinator`: the emission publisher commits one path more. `find-new-cases` modifies the same requirement, so this change is archived after it too.

## Impact

- Part 1: `urtpe/patched_values.py`, `urtpe/viewer.py`, `urtpe/cli.py`, `urtpe/cycle.py`, `scripts/publish_emission.py`, `scripts/write_patched_values_js.py` (new), `viewer/deploy.json`,
  `viewer/patched_values.data.js` (new, generated), tests, documents.
- The payload, the TSVs, the review report and `data/patched_values.json` do not change.
- The scope is provisional in one point: two of the four sources, the completion from another gazette and the recovery, have no entry in the live file today. Their entries are checked with test data only.

## Not in this change

- **A reason for each correction by hand.** The ledger notes are long, in English, and written for us. A short Chinese reason for each correction can come later.
- **The silent normalisation of the 案名** (`計劃` to `計畫`, forms of one character). It has no entry in the sidecar, so the page must never say that a value without a mark is as printed.
