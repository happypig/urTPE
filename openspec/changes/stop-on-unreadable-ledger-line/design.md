## Context

The ledger is outside the repository and is written by hand: a person appends an entry, sometimes with an editor. Measured on scratch copies on 2026-12-25:

| Damage | Before this change |
|---|---|
| one of 15 lines is cut | 14 read, no message |
| the cut line supersedes another entry | the superseded, wrong value is in force again |
| a field that the code does not know | the line is skipped, no message |
| a line that is `[]` or `5` | `AttributeError`, exit 1, no line number |
| the last line has no line end, then `append()` | two entries on one line, both lost |
| the live file (a copy) | 15 lines, 15 entries, ends with a line end |

The readers are the ingest (twice: the corrections and the accepted removals), the release-diff report (each archived gazette, and the count chain), `doc_measurements.py` (only when the review report has no count) and two one-shot scripts. A rebuild with `--from-js` does not read it.

## Decisions

**D1. Stop, and do not go on with a warning (the user, 2026-12-25).** The cycle commits and pushes the emission in the same run, so a warning would be read after the wrong value is published. *Alternative:* name the line and go on. It keeps a new gazette from waiting, and it publishes a dataset that is known to be wrong.

**D2. One reader for all, `ledger.read_ledger(path)`.** It gives the entries and the faults: the number and the reason of each line that cannot be read. `entries()` raises `UnreadableLedgerError` when there is a fault. So no reader can skip a line without a decision. The page is the one that takes the faults as data.

**D3. What cannot be read.** A line that is not UTF-8, not JSON, not an object, has an unknown or a missing field, a value that `Correction` refuses, or a value of another type where the code needs text or a flag. The last one would otherwise fail later without a line number, or count the text `"false"` as true. A blank line is no entry and no fault. The file is split at the line feed only: `ensure_ascii=False` can write characters inside a text that `splitlines()` takes as the end of a line.

**D4. Name every line at once.** A person then repairs the file once. The numbers count all lines, blank ones too, as an editor shows them.

**D5. Before the PDF is read.** The ingest reads the ledger first, before the archive check, the PDF and the recovery requests. It reads it again where it applies it; a line that is damaged between the two raises there, still before the first write.

**D6. Exit 8.** The code needs a name of its own: 1 is no contract, and 3 and 4 speak about the PDF. 6 and 7 are free for the CLI, but they mean a dirty tree and a silent city host in the records of the cycle, where the code of the ingest stands too. 8 means one thing in both.

**D7. The record names the lines.** The cycle holds only `ingest exited N` today. For exit 8 it takes the last line that the ingest wrote to stderr, through `one_line()`. That function cuts at 300 characters, so the message gives the numbers of all lines first and the reasons after them. The outcome is `refused`, as for 2, 3 and 4. The hash is marked as stopped and waits for `--resume` after the repair.

**D8. The page reads the ledger itself.** The board asks that the page names the line too. A record of the ingest would show the fault only after a gazette had to wait. The page is written at least once a day, so it shows the fault first. It never writes the ledger, and a readable ledger adds nothing to the page.

**D9. The report refuses before it reads the gazettes.** It exits 2 with the message and writes no file. Its publisher then commits nothing, as for each failed generation. Going on would change the families of every old gazette.

**D10. `append()` looks at the last byte.** The identity ledger does the same. It still reads and changes no existing entry.

## Risks

- **A new gazette waits for a person.** This is the price of D1. The page shows the fault earlier (D8), and the ledger changes only by hand.
- **`--ledger ""` goes around the stop.** It is an explicit opt-out, and the page warns about it (`unmatched-ledger-warning`). The runbook says to repair the line instead.
- **A strict type check could refuse a line that worked before.** All 15 live lines pass it (a copy, 2026-12-25).

## Migration

Code only. Rollback: `git revert`.
