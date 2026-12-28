## 1. Tests first (offline; red before any implementation)

- [x] 1.1 One test for each scenario of the delta, through the emission step with two projects
- [x] 1.2 The result does not depend on the order of the projects; the neighbour's city dates take no part
- [x] 1.3 Confirm that they are red for the right reason *(2026-12-28: 7 red, because 福和165 still got the permit of the neighbour; 8 green, because they state what must stay)*

## 2. Domain (`urtpe/permit_sources.py`)

- [x] 2.1 The count of a project's parcels for each permit, from the gazette facts, and the largest count for each permit
- [x] 2.2 The test and its place in the match

## 3. Adapter (`urtpe/links.py`)

- [x] 3.1 The permits get a loop of their own, after the links of all projects

## 4. Proof on a scratch clone, network off

- [x] 4.1 The code of `main` gives the live payload byte for byte, so a later difference comes from this change
- [x] 4.2 With this change only `links.permit` of 福和165 differs; a second rebuild changes nothing
- [x] 4.3 The payload of 2026-12-23, with 萬隆519 and 萬隆623 apart: no project loses a correct permit *(the payload `649b3a4`)*
- [x] 4.4 The project page and the dashboard of 福和165, before and after *(1 of 680 pages differs, by one line; no dashboard row)*

## 5. Documents and checks

- [x] 5.1 The board, `AGENTS.md`
- [x] 5.2 Full suite; both `sync_*.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-28: 3,759 passed, 1 skipped, 2 xfailed; 50 items valid; the rehearsal added 1 requirement and lost no line)*

## 6. Release (one sitting, on the user's word)

- [x] 6.1 Merge to `main`, rebuild the live payload, compare it with the proof, publish, check the deployed files *(2026-12-28, 10:36, `71ffe34`)*
- [x] 6.2 Archive
