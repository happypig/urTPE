## Why

A person confirmed on 2026-11-10 that 萬隆519 and 萬隆623 are one unit, and appended the confirmation to the correction ledger. The gazette of 2026-12-09 prints one of the two 地號 cells in full. The entry holds the old, cut
text, so it matched no row at the ingest of 2026-12-16, and the unit was two projects for a week. The ingest named the entry in its output. A scheduled cycle has no reader for that output, and the status page showed a
finished run. The user gave the word for this change on 2026-12-24.

## What Changes

- A PDF ingest writes `ledger_outcome.json` beside `projects.json`: whether the ledger was applied, how many entries were applied, and each entry that was not applied because a key of it matched no row or more than one.
- For each such entry the record has both keys of a confirmation and the number of rows that each key matched. So a reader sees which of the two cells changed.
- The status page names each of these entries in a warning of its own. It also warns when the last ingest ran without the ledger.
- A rebuild with `--from-js` reads no PDF. It does not write, change or empty the record.
- `projects.json`, the TSVs, the review report and the printed output do not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `correction-ledger`: one requirement added, the record of the outcome.
- `cycle-status-page`: one requirement added, the warning. No existing requirement changes, so this change can be archived before or after the five open changes that touch the page.

## Impact

- Changed: `urtpe/ledger.py`, `urtpe/cli.py`, `scripts/cycle_status.py`. New: `tests/test_unmatched_ledger_warning.py`.
- `data/ledger_outcome.json` is git-ignored by the rule `data/*`. No publisher and no `OWNED_PATHS` changes.
- The file appears in `data/` at the first PDF ingest after the merge. Until then the page says that there is no record.

## Not in this change

- **A stop of the cycle.** An unmatched entry is a warning. A correction of a record that is not published yet is normal (`correction-ledger`).
- **A repair of an entry.** The ledger is append-only, and only a person appends to it.
- **A ledger line that cannot be read.** `CorrectionLedger.entries()` skips it without a word, so it is in no count. That is a fault of its own.
