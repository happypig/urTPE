The measurement that a POC would give is done (2026-12-23, offline, all 1,457 rows): two rows change, each to its three
cases, and no other row does.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 The label of each of the 31 tails that the caches hold: parts, notes, and a part inside the name
- [x] 1.2 The three cases of 成功段三小段3 and of 木柵段三小段623 bind to their row
- [x] 1.3 A split binds only the cases of the row's date when there are any; without one it binds as before
- [x] 1.4 Two cases with the same label, or one with none, still bind nothing
- [x] 1.5 Viewer: the badge labels of the three 成功段 cases, and a callout box with the label of its badge
- [x] 1.6 Confirm that 1.1–1.3 and 1.5 are red for the right reason

## 2. Domain (`urtpe/links.py`)

- [x] 2.1 The part label from the tail; the notes; the old pattern as the second reading
- [x] 2.2 The date limit of a split in the name step

## 3. Viewer (`viewer/app.js`)

- [x] 3.1 The label of any other part, without 區域
- [x] 3.2 The callout boxes use the label of the badge, and the comparison follows the 基地

## 4. Re-emit (one sitting with the code)

- [x] 4.1 Rebuild and compare: only 編號 2 and 編號 10 change, their flags go, and their six orphan nodes go
- [x] 4.2 Look at both graphs in the browser *(2026-12-23: read from the page in Chrome, no screenshot was possible: 編號 2 has the badges [成功段住宅棟], [臨沂段], [成功段辦公棟] and three boxes, 編號 10 has [A1基地], [A2基地], [B基地] and three boxes; the badge row fits; the smoke test finds no overlap)*

## 5. Checks and close

- [x] 5.1 Full suite, smoke, `post_ingest_check.py --check-only`, `baseline_silent_failures.py`, the sweep guard's dry run
- [x] 5.2 `AGENTS.md` (counts); the board (step 7f)
- [x] 5.3 `openspec validate --strict`; rehearse the archive on a copy; commit path by path; archive
