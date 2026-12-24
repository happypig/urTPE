## Context

The flow is PDF → rows → recovery → `raw.tsv` → cleanse → `clean.tsv` → ledger → merge → `projects.json`. Four steps of it change a value: the reader, which completes a cut 地號 cell from another archived gazette, the recovery, the cleanser and the ledger. The actors are the city, which prints
the value, and the person who appends a correction. The event is an ingest of a PDF. A rebuild from the payload (the sweep, a repair) is another event, and it reads no PDF.

**Measured 2026-12-24**

- The live ledger has 15 lines: 6 field corrections and 9 merge confirmations, one of which supersedes another. A confirmation changes no value. So no original is missing: the six are read again on each ingest.
- The payload of the 2026-12-17 gazette has 1,457 records. 13 have an `auto_fixes` note, and none has a `recovery` field. The city printed the ten cut cells in full in December.
- The land core and the date name one record each, except in two cases with two records each: 逸仙294-4 on 2012-08-22 and 民生134-6 on 2017-08-24. The 案名 is different in both pairs. No patch is on any of the four.
- The payloads of the gazettes of 2026-11-12 (`6b97a83`) and 2026-11-25 (`8a547f9`) had 4 `recovery` nodes each, and each node has the fragment that the PDF prints. So the recovery changed no value there.
- The payload of 2026-11-25 had 18 cells that the reader completed from the gazette of 2026-08-11 (D8). The gazettes of 2026-12-09 and 2026-12-17 have none.

## Goals / Non-Goals

**Goals:** the value that the PDF gave, for each field that one of the four sources changed; a key that a page can make from a node of the payload.

**Non-Goals:** no mark and no hover; no change of the payload; no history of the patches over several gazettes.

## Decisions

**D1. The key is the approval of the identity ledger: the land core of the 案名 and the approval date, both as `projects.json` shows them.** `identity.approval` makes it, so a reader makes the same key from a node. The 地號 cell
cannot be the key, because the recovery changes it. A 案名 with no land core gives `cell:` and the cell, as in the identity ledger.

**D2. The date in the key is the corrected date.** 德惠813-1 is printed with 2017-05-10, and the ledger corrects it to 2018-05-10. Its key holds 2018-05-10, and the printed day is the `original` of its `date` entry. The node holds
only the corrected day, so a key with the printed day could not be found from the payload. And a row whose date cell is empty has no printed day. This is not the key of the *correction* ledger, which matches before the patch
and so uses the printed day and the 地號 cell.

**D3. A list of entries with the 案名 in each, not a map by key.** Two keys name two records each. `key_records` says how many records of the gazette have the key. When it is more than 1, the reader must compare the 案名.

**D4. `original` is the value that the pipeline read from the PDF for the field.** For a field that is a parse of the print (`stage`, `stage_index`, `land_count`, `parcels`, `date`), that is the parsed value and not the text of the cell. For
the 案名, the 地號 and the 行政區 it is the text. When two patches change one field, both entries have the printed value as `original`, and the `new` of the last one is the value in the payload. A patch that changes nothing
makes no entry: the ledger can set a value that the city prints correctly by now.

**D5. An original that is not known is stated, not left empty.** Each entry has `original_recorded`. An empty cell and a missing count are known originals (`""`, `null`), so an empty `original` alone cannot say "not recorded". Today the
only way to such an entry is a note in `auto_fixes` that no recorded change explains, from a later rule. No file, or a patched record without an entry, also means "not recorded". A review flag is no patch and makes no entry.

**D6. The change is recorded where it happens, on the record.** `RawRecord` and `CleanRecord` get a list `patches`, which travels as `recovery` does. The emitters name their fields one by one, so nothing of it reaches the payload or a
TSV. *Alternative:* compare `raw.tsv` with the payload afterwards. It cannot say which patch changed the value, or why. *Alternative:* a key in the `recovery` dict. It is emitted as it is, so the payload would change.

**D7. Only the PDF branch writes the file, together with the emission.** A refused run (exit 2, 3, 4 or 5) keeps the old file. `--from-js` does not open it. The file has the `generated_at` of the ingest, and a rebuild keeps that
stamp in `projects.json`. So a reader sees that the two belong together: they have the same `generated_at`.

**D8. The completion from another gazette is the fourth source, `completion`** (the user's word of 2026-12-24). The first form of this change left it out. The reader puts the complete cell in the place of the cut one before any
later step sees it, and `raw.tsv` holds the completed text too. So the reader itself records the cut text, and a row that is read whole carries nothing new. A row can also have an empty date cell. Then the recovery adds its entry
and keeps the one of the reader. The reason names the gazette and its row (`2026-08-11 編號 45`). That is no key: an archived gazette does not change, so the row stays where it is.

**D9. The date of an entry** is the `at` of the ledger entry. For the other three it is the time of the ingest, because each ingest makes these patches again.

**D10. Field names are the keys of a payload node:** `case_name` and `date`, not `name` and `iso_date`.

## Risks / Trade-offs

- [The file is git-ignored, and the payload is tracked] → a clone has a payload without originals. Part 2 must decide how the file is published. Until then "no file" reads as "not recorded".
- [A fault in the new step stops an ingest at night] → it is built before the first file is written, so a failure leaves the old dataset whole.
- [A later cleansing rule forgets to record its change] → the entry says that the original is not recorded (D5).

## Migration Plan

Nothing to migrate. The first ingest after the merge writes the file. Rollback: `git revert`, and delete `data/patched_values.json`.

## Open Questions

None.
