## Context

The flow PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` does not change. The second flow gets its end: district pages → reading → placement (O5) → dataset. The
actors are the city, the person who starts the two commands, and the person who appends to the ledger. The events are a new reading, a new payload and a new ledger entry;
each of them makes the dataset old, and none of them rebuilds it.

**Measured 2026-12-24.** Each of the 12 pages holds one header row and then case rows only: six cells, the district of the page in the first one, a number of seven or eight digits in the
second. No row of another form exists in the 3,682 table rows. So the reader can refuse any other row.

## Goals / Non-Goals

**Goals:** a dataset that can be built again from named inputs; no partial file.

**Non-Goals:** no durable identity for a pending unit; no choice between the page and the case header.

## Decisions

**D1. Two commands, and the reading is a file.** Acquisition does not ingest (`gazette-cadence`). A second build after a ledger entry needs no request.

**D2. A reading is used whole or not at all.** A page must end, hold the six known columns, and hold rows of its own district only. All 12 districts must be there, and nine of ten cases that our
projects hold must be listed (the test of `find-new-cases`). The build checks a kept file again, with the row counts that the reader wrote. *Not covered:* a page
that loses fewer than a tenth of its rows and is still whole HTML. A comparison with the last reading belongs to O9.

**D3. Every application is an entry**, the ended ones too, with `under_review` as the mark. O8 must show how a case ended.

**D4. The placement is on the application, and a pending unit is a list of `application_id`s.** The unit has no number and no uid. Its name is the land core of its latest application.
The dataset says so in a field that a reader sees.

**D5. The ledger decides before the rule.** `project_uid` is the uid of the application, or else the uid of the project that it is placed in. An application that the ledger holds is never
pending. When the name fits another project than the one with that uid, `rule_disagrees` names it.

**D6. `application_date` is the earliest application date that the payload holds for this case.** It is read only from a project that holds the *case* (O5, D3), so the 信義 row of `11510016`
does not get the date of the 大安 case.

**D7. The payload is named by commit and by digest.** The commit is empty when the file differs from it. The digest is of the bytes that were parsed.

**D8. The lost application and its new number.** `lost()` returns the numbers under which the exact name is printed now, each with its uid if it has one. It moves nothing: 316 names stand under two
or more numbers, so a second number can be a second filing.

**D9. Its own lock, `pending/.pipeline.lock`.** The build only reads `data/projects.json`. That file is replaced as a whole by the pipeline, and the digest shows which one was read. *Alternative:* the lock of `data/`. It
would make a person wait for the nightly sweep and would let this command stop a gazette.

**D10. 台北市 is read as 臺北市 for a comparison of land.** The first build showed a unit named `台北市大安區…`: three cases of 1997 print the city so, and the parser takes no district from them. They
fit no project, but they were in more than one pending unit. `urtpe/links.py` does not change, because the searches use the same parser.

**D11. Only projects that share a number with the name are asked.** The first build took 38 seconds. Every rule of the policy needs a common number before the hyphen. The results over the
3,667 applications were compared before and after, and only the three of D10 differ.

## Risks / Trade-offs

- [A person builds with an old reading] → the observation time is the first field, and the command prints it.
- [`pending/` is not in git] → a lost tree costs one reading of 12 pages. The decisions are in the ledger.

## Migration Plan

Nothing to migrate. Rollback: `git revert`, and delete `pending/`.
