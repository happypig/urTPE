## Why

A person confirmed on 2026-11-10 that 萬隆519 and 萬隆623 are one unit, and appended the confirmation to the correction ledger. The ledger finds an approval by the whole text of its 地號 cell and its printed date. The ingest of the gazette of 2026-12-09 gave another text for one of the two cells, so the line found no row, and the unit was two projects until 2026-12-27. The user appended a second line with the new text. The next change of a cell does the same to any of the 14 lines in force.

The spec already says "land core and approval date". The code never did that. The identity ledger names an approval by the land core of its 案名 and its date, because the cell text was rejected there by a measurement (`identity-ledger`, D1). The user gave the word for this change on 2026-12-30 (board step 8s).

**Measured 2026-12-30** on the payloads of nine ingests in Git (gazettes 2026-10-01 to 2026-12-23): the cell text changed for 17 approvals, and the land core of the 案名 for none. The raw PDFs do not show it. The text changes where the ingest completes a cut cell from another source.

## What Changes

- A line of the correction ledger finds its approval by the land core of the 案名 and the printed date. Both are read before any correction of the ledger is set.
- An approval whose 案名 states no land core (10 of 1,459) keeps the text of the cell as its name.
- The 15 lines of today hold the text of a cell. A small tracked table gives the land core of the 案名 for each of these texts. The ledger file does not change. A new line states the land core itself.
- A line that states the text of a cell, and that the table does not know, is matched by the cell, as before. The program never computes a land core from a cell.
- **A field correction whose key fits two rows is not applied, and the outcome names it.** Until now it was set on every row that matched. Only a merge confirmation asked for exactly one row.
- The release-diff report reads the ledger through the same code, so it has the same key.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `correction-ledger`: the key of a correction, the date correction (it names its approval as every line does) and the record of the outcome are modified; one requirement is added for the lines that hold the text of a cell.

## Impact

- Changed: `urtpe/ledger.py`, `urtpe/cli.py`, `scripts/release_diff_report.py` (one call each), `scripts/publish_release_diff.py` (the table is a source of the report). New: `urtpe/ledger_land_cores.json`, `scripts/ledger_land_cores_20261230.py`, `tests/test_ledger_key.py`.
- The payload of the newest gazette stays the same byte for byte. The proof is in `tasks.md`.
- No publisher, no `OWNED_PATHS` and no scheduled task changes.

## Not in this change

- **An accepted removal.** It names a row of the *previous* gazette, which `reconcile` compares cell by cell. It keeps the text of the cell. No line of the ledger uses it.
- **A rewrite or an append of the ledger.**
- **The UID as the key.** The UID is found through the land core and the date, so it adds a dependency and no strength. Alone it cannot name an approval: the two approvals of 景美501 have one UID and need opposite stages.
- **The parcels of a cell** (board steps 8q and 8r). They change how a cell is read and not the key. This change must not go into the same ingest as those two, because a changed result would then have two possible causes.
