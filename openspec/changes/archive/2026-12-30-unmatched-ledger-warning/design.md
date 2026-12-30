## Context

The actors are the person who appends a correction, the scheduled cycle that ingests a gazette at night, and the person who reads the status page. The event is a new gazette that prints a 地號 cell in another way than the one before.
The ledger finds a row by the text of that cell and the approval date, so the entry then finds nothing. `LedgerOutcome.unmatched` knows it, the ingest prints it, and `data/review_report.txt` holds it. Nobody reads either after a
night that ended well.

The flow is PDF → rows → cleanse → **ledger** → merge → `projects.json`. A rebuild from the payload (the sweep, a repair) starts after the ledger and never applies it.

## Goals / Non-Goals

**Goals:** a person who opens the status page after a gazette sees each correction that did not take effect, and why.

**Non-Goals:** no new gate, no exit code, no change of what matches, no change of an emitted file.

## Decisions

**D1. A file of its own, `data/ledger_outcome.json`, written with the emission.** The payload is published, and this is operational. *Alternative:* a field in the record of the cycle. An ingest by hand and a repair by
`post_ingest_check.py` write no such record, so the page would show the state of an older ingest. *Alternative:* parse `review_report.txt`. A `--from-js` rebuild writes that file again without a ledger section.

**D2. `urtpe.cli` writes it, not `CorrectionLedger.apply()`.** The release-diff report applies the same ledger to every archived gazette. An old gazette matches fewer entries, and that is no fault.

**D3. It is built before the first file is written, as `patched_values.json` is.** A refused run (exit 2, 3, 4 or 5) keeps the record of the last dataset, because the dataset is also the old one.

**D4. An ingest without the ledger (`--ledger ""`) writes `ledger_applied: false`.** An empty list would read as "every entry matched", and the old record would describe another dataset. The page warns, because then no correction is
in the payload.

**D5. The record gives the number of rows for each key.** A confirmation has two keys. In the case of 2026-12-09 one matched and the other did not. The number also separates "no row" from "two rows" (an ambiguous key), which the
ledger does not apply either. Both are in `LedgerOutcome.unmatched` today.

**D6. An entry that removes nothing is not listed.** `accept_removal` never matches a row, and a superseded entry is history. The ledger already leaves both out of `unmatched`.

**D7. No record is not "nothing unmatched".** A missing or damaged file gives a plain line that says so. It is no warning, because it is the normal state until the first ingest after the merge.

**D8. The page says which ingest the list belongs to.** A person who appends a corrected entry sees the old warning until the next PDF ingest, because the payload does not have the correction before it either. The page says that.

**D9. Place: in the part of the cycle, above its table, as the warning about the 168 list.** It is a result of the cycle's ingest. It is a list and no table with pages, because it has normally no entry. The order of the sections that
`weekly-sweep-paged-status` fixes stays.

## Risks / Trade-offs

- [An entry that is unmatched for a good reason warns for ever] → today no entry is in that state. A person ends it with a superseding entry. If such entries become normal, a later change can let an entry say so.
- [The page is written by a tree that has no `data/` of its own, such as a worktree] → it says that there is no record, as the other sections do.

## Migration Plan

Nothing to migrate. Rollback: `git revert`, and delete `data/ledger_outcome.json`.

## Open Questions

None.
