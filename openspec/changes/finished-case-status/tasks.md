The measurement that a POC would give is done (2026-12-25, offline, 681 projects): 557 of 563 finished cases have the wrong
status or none, and no other header holds the two words. The table is in `proposal.md`.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 The rule: every header of the city that the caches hold, with its status; another form of 備查; the closing words win
- [x] 1.2 The refresh: a finished header replaces 施工中, 已核准 and no status; it sends no permit request in the same run and later; a later 施工中 wins
- [x] 1.3 The command: a look, the correction, the second run, 無 and closing statuses, the file time, the backup, a held lock, a folder that no project uses
- [x] 1.4 The viewer: the graph writes `[已完工]` for both words, at a node and at a virtual case; the link list writes neither
- [x] 1.5 Confirm that 1.1 to 1.4 are red for the right reason

## 2. Implementation

- [x] 2.1 `urtpe/links.py`: the rule and the correction
- [x] 2.2 `scripts/correct_finished_statuses.py`
- [x] 2.3 `viewer/app.js`, then `python -m urtpe.viewer`
- [x] 2.4 `docs/pipeline/etl_process.md`, `docs/etl_process.html` (English and zh_TW), `docs/pipeline/domain_model.md`, `AGENTS.md`

## 3. Checks

- [x] 3.1 Rehearsal on scratch copies: the command and a rebuild, offline. Every finished case has the right word; the payload differs in statuses only; no stage or figure of the dashboard moves; 09611281 is still in 萬隆623 *(557 cases in 342 projects; 563 of 563 right; no other field of the payload, no file time and no dashboard row moved; 206 permit requests less)*
- [x] 3.2 The smoke tests of the viewer and of the dashboard over the payload with the new statuses
- [x] 3.3 Merge of the current `main`, full suite, `openspec validate --strict`, the archive on a copy, the board

## 4. Data and close (each on the user's word, in one sitting by day)

- [x] 4.1 Merge to `main`, a look on the live caches, then `--apply`, one rebuild, `post_ingest_check.py`
- [x] 4.2 The publication, and `check_deploy.py`
