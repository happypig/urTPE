The measurement that a POC would give is done (2026-12-25, offline, 681 projects and 3,606 names): the section test
refuses two held cases, and no name that fits a unit. The table is in `proposal.md`.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 Fixture: the cache of 文林段四小段176 and its search key, frozen from the copy of 2026-12-24
- [x] 1.2 The guard: the two cases are refused with `other_section`, the two own cases stay; stem and own-parcel form; the cell's section, a name with two sections, a road, no section; the fallback to the land core
- [x] 1.3 The search: the city's answer of 文林176 keeps two cases and names the refused ones; the walk goes on past a body of another section
- [x] 1.4 The removal: the two cases leave every layer without an owner, the merged dates are derived again, the next search does not bring them back
- [x] 1.5 What stays: a case in the cell's section, a case that the national page names, a case in the unit's own section without an owner, a project without section forms; the limit of ten counts both proofs
- [x] 1.6 The three callers give the section forms, and print a removal without an owner
- [x] 1.7 Confirm that 1.2 to 1.6 are red for the right reason

## 2. Domain (`urtpe/links.py`, no I/O)

- [x] 2.1 The land sections of a name, the section forms of a unit (one function for the search and the removal), the verdict `other_section`
- [x] 2.2 The second proof of the removal, and the record with an empty owner
- [x] 2.3 The golden table: exactly two verdicts of the search guard move, both from accept to refuse, and no other column

## 3. Adapters and documents

- [x] 3.1 The search and the three callers
- [x] 3.2 `docs/pipeline/etl_process.md`, `docs/etl_process.html` (English and zh_TW), `AGENTS.md`, and the docstrings that say the search needs no section test

## 4. Checks

- [x] 4.1 Rehearsal on a scratch copy: removal and rebuild offline; the payload differs in 文林176 only *(two clones, offline: the rebuild equals the committed payload; with the removal only 文林176 differs: 6 of the 8 foreign dates become its own dates, and 2 go away)*
- [x] 4.2 Full suite, `openspec validate --strict`, the archive on a copy, the board *(on `88ff390`: 3,130 passed, 1 skipped, 2 xfailed; 2 requirements modified, 9 scenarios new, none lost)*

## 5. Data and close (each on the user's word; the live data after step 8c)

- [x] 5.1 Merge, then the dry run on the live caches after 8c: it selects the two cases and no other *(merged as `76015b0`; dry run of 2026-12-25 12:18: these two)*
- [x] 5.2 The two cases leave (by the refresh of the next gazette night, or by hand), and the page of 文林176 shows none of their dates *(by hand, `76c8509`, published the same day; the backup is `data/.link_cache_backup_20261225_121811_foreigncases`)*
