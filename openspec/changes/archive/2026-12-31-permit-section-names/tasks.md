## 1. Tests first (red before any implementation)

`tests/test_permit_section_names.py`, with the real texts of the files and of the gazette:

- [x] 1.1 The other letter: 犁和302 gets its number; also when the gazette writes 犂 and the file 犁
- [x] 1.2 The leading place name: 崇仁新村711-3 gets its number
- [x] 1.3 The files know the printed section: the shorter name is not compared
- [x] 1.4 The 案名 names no such place; another 小段; another district: no permit
- [x] 1.5 The neighbour is compared with the holder of the longer name
- [x] 1.6 The renewal of the files: a held permit whose section changes its letter is no lost permit
- [x] 1.7 Confirm that the tests are red for the right reason *(4 red: the letter in two tests, the place name, the neighbour; 10 guards are green before and after)*

## 2. Domain

- [x] 2.1 `urtpe/permit_sources.py`: `section_name()`, used by the parser of the files
- [x] 2.2 `urtpe/links.py`: the keys of a project use it, and the shorter name when the files do not know the printed one

## 3. Proof on a copy, network off

- [x] 3.1 The rebuild with the held files: exactly two projects differ from the published payload, each in `links.permit` only *(2026-12-30, 681 projects, no connection tried: 犁和段三小段302 gets 112使字第0183號, 崇仁新村711-3 gets 097使字第0005號; both payload files; the TSV files and the review report stay)*
- [x] 3.2 The same with the files of 2026-12-26: 玉泉40 is the only third one
- [x] 3.3 The two project pages and the dashboard, before and after *(both pages show 執照 with number and day beside 使照核發日期; the other 679 pages and the dashboard stay)*

## 4. Documents and checks

- [x] 4.1 `AGENTS.md` (the entry about the use permit, the test count) and the board rows of 8u
- [x] 4.2 The related tests; `scripts/check_board.py --check`; both `sync_*.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy *(510 passed in one process; the archive after `permit-files-renewed`: 1 added, none changed or removed)*
- [x] 4.3 Full suite before the merge (one turn for all sessions) *(2026-12-31, on the joined tree `0867a91`: 4,261 passed, 1 skipped, 2 xfailed of 4,264)*

## 5. Release (the user's word)

- [x] 5.1 After `permit-files-renewed` is on `main`: merge, backup, rebuild, check of the two projects, publication, in one sitting *(2026-12-31, in the sitting of 8q and 8r, payload `f966d80`: 犁和段三小段302 has `112使字第0183號` and 崇仁新村青年段一小段711-3 has `097使字第0005號`)*
- [x] 5.2 Archive, after `permit-files-renewed` *(2026-12-31, on the operator's word. It goes before `permit-files-renewed`: both orders give the same requirements, tried on copies)*
