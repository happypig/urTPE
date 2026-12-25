The measurement that a POC would give is done (2026-12-25, offline, 681 projects). The table is in `proposal.md`.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 The area of a case name, the same in Python and in the viewer
- [x] 1.2 The record of the whole unit: found, tie, two values of one area, an excluded case, no split
- [x] 1.3 The record of each area, and `base_area` in its three forms
- [x] 1.4 The payload: the dates, their sources and the rewards stay; a reload keeps the fields; a link run removes old ones
- [x] 1.5 The viewer: the table, the project list, a project without areas
- [x] 1.6 The dashboard: a start and a completion that stand only in the project's own milestones; 福和165's rule
- [x] 1.7 Confirm that 1.1 to 1.6 are red for the right reason

## 2. Implementation

- [x] 2.1 `urtpe/links.py`, `urtpe/cli.py`, `urtpe/graph.py`
- [x] 2.2 `viewer/app.js`, `viewer/app.css`, `viewer/dashboard.js`, then `python -m urtpe.viewer`
- [x] 2.3 `docs/pipeline/domain_model.md`, `AGENTS.md`

## 3. Checks

- [x] 3.1 Rehearsal on a scratch copy: a rebuild, offline. `implementation` differs in the 7 split units only, the new fields stand in the 19 projects with areas only, no date, reward or node moves
- [x] 3.2 The dashboard on the new payload: the 7 split units and the projects of 8k only; 龍泉771 and 玉成166 read 施工中
- [x] 3.3 The construction chain of every project page, before and after; both smoke tests; a look at the page in the browser
- [ ] 3.4 Merge of the current `main`, full suite, `openspec validate --strict`, the archive on a copy, the board

## 4. Data and close (each on the user's word, in one sitting by day)

- [ ] 4.1 Merge to `main`, one rebuild, `post_ingest_check.py`
- [ ] 4.2 The publication, and `check_deploy.py`
