## Why

The city updated the 12 district pages on 2026-12-29 (14:50 to 16:15). The first row of 北投區 prints `517-1` where a case number must stand (擬訂…振興段四小段656地號等24筆…, 業申請幹事會審查). The daily run uses a reading whole or not at all, so this one
cell stops it: no new application, no new state and no publication, each night until the city corrects the cell. On that day the pages held 5 new applications and 15 changed states, and no application was gone.

## What Changes

- A row that is a case row in every way but its number is set aside, and the rest of the reading is used. "Every way" means: six columns, its own district, and a name that states land.
- The row gets no application, because the number is a part of the key (O-D16). It stays in the reading, apart from the case rows.
- The run record names the row on every day on which the pages print it, and the status page shows it.
- More than 3 such rows on one page still refuse the reading, and so does every other form of a bad row.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pending-dataset`: a reading is still used whole or not at all, with one named exception; the record names the row
- `cycle-status-page`: the section of the pending lane names the row

## Impact

- `urtpe/pending_dataset.py`, `scripts/pending_applications.py`, `scripts/cycle_status.py`
- `pending/readings/*.json` gets an optional key `set_aside`. The number of the schema stays, because a new one refuses every kept reading. A reading without such a row is the same byte by byte.
- Nothing changes for the gazette cycle: its search for new cases passes over such a row already. No request is added. The page and the daily file do not change their form.
