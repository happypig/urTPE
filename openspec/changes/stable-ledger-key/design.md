## Context

PDF → `raw.tsv` → cleanse → **correction ledger** → merge → `projects.json` and the viewer. This change touches the marked step only. The actors are the city, which prints the gazette; the ingest, which completes a cut cell from another gazette or from the city's API; a person, who alone appends to the ledger; and the release-diff report, which applies the same ledger to every archived gazette. The events are a cell with another text, a 案名 that two approvals share on one day, and a new line of the ledger.

**What a line of today holds.** `match_land_core` holds the text of the cell in all 15 lines. The land core of the 案名 cannot be computed from it:

| Line | The cell says | The 案名 says |
|---|---|---|
| 1, second side | 671-3 … 等18筆 | 676地號等18筆 |
| 4, first side | 河堤段五小段399 | 河堤五小段399 (a misprint) |
| 5, second side | 102 … 等20筆 | 165地號等20筆 |
| 8, first side | 274地號1筆 | 274地號 |
| 9, second side | 萬大段一小段519-2 | 萬華段一小段519-2 (a misprint) |

## Goals / Non-Goals

**Goals:** a correction survives a cell that is printed or completed in another way; no line of the ledger is rewritten; no correction is set on a row that a person did not mean.

**Non-Goals:** no change to the merge, to the reconcile step or to the fields that a line can correct.

## Decisions

**D1. The key is the land core of the 案名 with the printed date.** It is the name of an approval in the identity ledger too. The keys of all rows are read once, before the first correction is set, because a line can correct the 案名 or the date.

**D2. A tracked table names the lines of today.** `urtpe/ledger_land_cores.json` holds 19 names: the text of a cell, the printed date and the land core of the 案名. `scripts/ledger_land_cores_20261230.py` made it from the payloads in Git: in each payload the cell and the date of a line fit at most one row, and the 案名 beside it states the same land core in all of them. The date is part of the name, because lines 4 and 9 hold one cell text for two approvals.

*Alternatives:*
- *Superseding lines that state the land core.* The ledger alone then says what each line matches, and no table is needed. It needs 14 appends by a person, each with the full text of the line that it supersedes, and one wrong text leaves both lines in force. The user said to append nothing in this change. The code reads such lines already, so the user can still choose them later, and the table then has no reader. See the open question.
- *A new optional field of a line.* An older version of the code refuses an unknown field with exit 8, so a revert of the code would stop every ingest.
- *A land core that is computed from the cell.* Wrong for the five sides in the table above.
- *A name that each ingest learns and keeps.* It is one more state file that can be lost, for 15 lines that do not change.

**D3. A line whose land core is known is never matched by its cell.** The one exception is a row whose 案名 states no land core: it has no other name. If a line fits such a row and another row too, it fits two rows.

**D4. A line without a known land core is matched by the cell, as before.** A person can still copy a cell into a line. It works until the text changes, and the outcome then names it, as today. `docs/pipeline/etl_process.md` says how to write a line that does not have this weakness.

**D5. Exactly one row, for each kind of line.** A field correction was set on each row that matched. In the three gazettes of August 2026, 景美501 has two rows with one cell and one date, and lines 10 and 11 set the stage 擬訂 on both, also on the 變更. No line of today fits two rows in a gazette since 2026-09-24.

**D6. One way in.** `CorrectionLedger.apply(records)` resolves the key itself. The parameter `key_of` and `default_key()` go away, so the ingest and the release-diff report cannot use two keys.

## Risks / Trade-offs

- [One correction stands in two places, the ledger and the table] → the table holds a name and no value; a test checks its form; new lines do not need it.
- [Two approvals have one land core and one date: 民生134-6 of 2017-08-24, 逸仙294-4 of 2012-08-22] → a line for one of them is not applied and is named. The cell text has the same two pairs, so nothing gets worse.
- [The city corrects a 案名] → the line finds no row and is named, as a changed cell today. In nine payloads it did not happen.
- [The report shows other figures for an old gazette] → both reports are generated and compared; each difference is named in `tasks.md`.

## Migration Plan

Merge, then the next PDF ingest uses the key. The payload does not change, so no ingest by hand is needed. A revert restores the old key and needs nothing else, because the ledger file is the same.

## Open Questions

**Should the 14 lines in force be superseded by lines that state the land core?** Recommendation: no. The table is enough, a person can read it, and 14 appends are 14 chances for an error. The question stays open for the user, and nothing in this change depends on the answer.
