## Why

`CorrectionLedger.entries()` goes on to the next line when a line of the correction ledger cannot be read. The correction is lost, the ingest ends with 0, and no output, record or page says so. When the lost line supersedes an older entry, the older and wrong value comes back into the dataset, and the cycle publishes it. The user decided on 2026-12-25 that such a line stops the ingest (board step 8h).

## What Changes

- **BREAKING** for a damaged ledger only: a PDF ingest stops when a line of the ledger cannot be read. It names every such line by its number, writes nothing and ends with a new exit code, 8. Today it skips the line, or ends with exit 1 and no line number when the line is valid JSON but no object.
- The check runs before the PDF is read, so a stop costs seconds and sends no recovery request.
- Every other reader of the ledger refuses in the same way. The release-diff report names the lines and writes no report, so the committed report stays.
- The cycle records the refusal with the numbers of the lines, and the hash waits for `--resume`.
- The status page reads the ledger each time it is written and names a line that cannot be read, so a person can repair it before the next gazette comes.
- `append()` starts a new line when the file does not end with one. Today two entries land on one line, and both are lost.
- A readable ledger gives the same dataset, report and page as before.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `correction-ledger`: two requirements added, the refusal and the append.
- `pdf-cycle-coordinator`: one requirement added, the reason in the record.
- `cycle-status-page`: one requirement added, the warning.

No existing requirement changes, so this change can be archived in any order with the open ones, `unmatched-ledger-warning` included.

## Impact

- Changed: `urtpe/ledger.py`, `urtpe/cli.py`, `urtpe/cycle.py`, `scripts/run_cycle.py`, `scripts/cycle_status.py`, `scripts/release_diff_report.py`. New: `tests/test_unreadable_ledger_line.py`.
- `test_malformed_ledger_line_is_skipped_not_fatal` holds the old behaviour and is replaced.
- The live ledger is readable: 15 lines, 15 entries (a copy, 2026-12-25). So the first run after the merge behaves as before.

## Not in this change

- **A repair of the line.** A person repairs it by hand. An appended entry cannot supersede a line that nobody can read.
- **An entry that matches no row.** It stays a warning (`unmatched-ledger-warning`).
- **The identity ledger.** It stops at such a line already.
