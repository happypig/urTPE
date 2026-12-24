## Why

A person who reads a case in the Viewer sees some values that the city did not print: a 案名 that the cleanser completed, a stage that a person corrected in the ledger, a 地號 list that the city's API completed.
The payload marks some of these records and keeps none of the printed values where a page can find them (board, O11). The user ratified a sidecar for them on 2026-11-22 (O-D7) and gave the word for this step on
2026-12-24.

The board says that a person must supply the originals of the old ledger entries. That is wrong. The ledger is applied again on every PDF ingest, to a record that was just read from the PDF, so the replaced
value is in hand each time.

## What Changes

- A PDF ingest writes `patched_values.json` beside `projects.json`. It has one entry for each field that a patch changed: the field, the original value, the new value, the reason, the source and the date.
- Three sources are covered: the API recovery, the cleanser's `auto_fixes`, and the field corrections of the ledger.
- An entry is named by the land core of the 案名 and the approval date, as `projects.json` shows them. It holds no 編號.
- A rebuild with `--from-js` reads no PDF and does not touch the file.
- `projects.json`, the TSVs and the review report do not change.

## Capabilities

### New Capabilities

- `patched-values`: the original value of each field that a patch changed.

### Modified Capabilities

None. The ledger needs no new field.

## Impact

- New: `urtpe/patched_values.py`, tests. Changed: `urtpe/models.py`, `urtpe/cleanse.py`, `urtpe/recovery_pass.py`, `urtpe/extract.py` (one line in `to_raw_records`), `urtpe/ledger.py`, `urtpe/cli.py`.
- `data/patched_values.json` is git-ignored by the rule `data/*`. No publisher and no `OWNED_PATHS` changes.
- The file appears in `data/` at the first PDF ingest after the merge.

## Not in this change

- **The marks and the hover** (O11 part 2), and so nothing under `viewer/`.
- **A completion from another gazette.** The reader can complete a cut 地號 cell from another archived gazette. That changes a value too, and it is not one of the three sources (`design.md`, D8).
- **The silent normalisation of the 案名** (計劃→計畫, compatibility ideographs, spaces). It is not in `auto_fixes`, and `name_raw` keeps the printed form.
- An append to the ledger, and `urtpe/links.py`.
