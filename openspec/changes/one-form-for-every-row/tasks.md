"The operator" marks a task that needs the operator's word on that day. No test counts live data (U-D12), no test reads the published files of the live tree, and no test reaches the network. Red tests never go to `main`.

The branch `one-form-for-every-row` starts from `uid-on-the-page` (`8e8c630`, the user's word of 2026-12-29), so the code of steps 25 and 28 is in it.

## 1. Measurement (read-only, done before the build)

- [x] 1.1 The five kinds of rows, the wrong cards, the two pages, the rule for "newer" on the past (`docs/viewer/applications-page-design.md` §11), and the special cases of the current row (`design.md`, D2 to D5)

## 2. Tests first (new files `tests/test_one_form.py` and `tests/test_rewards_by_case.py`; offline; red before 3)

- [x] 2.1 Domain: `rewards_by_case`: another case has the rewards of the project; two cases on one row; a new current approval; a failed request; the loader and the emission without links
- [x] 2.2 Acceptance, the page (node harness): each scenario of `viewer-applications` that this change adds or changes: the section of each kind of row, the 現況 case only, open and newer, the notice, the closed unit, the line below the sections, the table, the header, the legend, the title
- [x] 2.3 Acceptance: no old name on any row; the list of links; every value of the city is escaped
- [x] 2.4 The page without application data: title, legend, table, cards, list of links and the dashed 事業概要 as before
- [x] 2.5 Confirm that 2.1 to 2.4 are red for the right reason, and name the ones that are green because they hold what must not change *(2026-12-29: 42 of 44 red: no field, no section, an old name, an old column, no link in the header. Two are green: the old form without application data, and a text of the payload that is never markup)*

## 3. The names of the sources (one commit)

- [x] 3.1 `viewer/applications.js`, `viewer/app.js`, and every existing test that holds a name, also in a negative assertion

## 4. Domain

- [x] 4.1 `rewards_by_case` in `urtpe/models.py`, `urtpe/links.py`, `urtpe/graph.py`, `urtpe/cli.py`

## 5. Adapter: the page

- [x] 5.1 The sections in place of `renderLead`, the rule for a section, the notes
- [x] 5.2 The table, the legend, the header, the title, the solid circle, the list of links
- [x] 5.3 `viewer/app.css`, `scripts/viewer_smoke.js`, then `python -m urtpe.viewer`

## 6. Proof and documents

- [x] 6.1 A rebuild from a copy of the cache with the network closed: the code before gives the live payload byte for byte, and the new code differs only in `rewards_by_case`
- [x] 6.2 Without application data the page is equal to `8e8c630` for every project; with it, every row renders, and every card belongs to a case of its section
- [x] 6.3 `viewer_smoke.js` on the payload of today and on the rebuilt one; pictures at 1500, 1280 and 390 pixels
- [x] 6.4 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html` (both languages), the design document
- [x] 6.5 The full suite (after a turn from session O9); `openspec validate --all --strict`; the archive rehearsed on a copy after the four changes before it *(2026-12-29, `4525a2e`: 3,910 passed, 1 skipped, 2 xfailed. The short mark in the list came after it and has the page tests)*
- [x] 6.6 The operator sees the finished page *(2026-12-30: four points; O-D20 to O-D24 on the board. Part 1 is section 8)*

## 8. Part 1 of the points of 2026-12-30 (the branch holds `platform-answers-of-projects` since `bd7cdc6`)

- [x] 8.1 Measurement on copies: the groups of zones, what is held for each zone, the endings of the names, the rewards of the four split units, the source of each name (`design.md`, D3, D4, D8 to D10)
- [x] 8.2 Tests first, domain: `name_without_area`; `rewards_by_case` with an older case of an area; the record: 實施者 and 位置 of the platform, `detail` of each open zone, the same questions as before
- [x] 8.3 Tests first, acceptance of the page: the zones in the graph, the table and the section; an unread zone; the marks for each field, and what is no difference; both words in full; the columns of a split unit; every value escaped; the page without application data as before
- [x] 8.4 Confirm that they are red for the right reason *(2026-12-30: 42 red, each for a missing field, group, column or mark; the green ones hold what must not change: the page without application data, and what is no group and no difference)*
- [x] 8.5 Domain and record: `urtpe/links.py`, `urtpe/platform_answers.py`, `urtpe/application_records.py`
- [x] 8.6 The page: `viewer/applications.js`, `viewer/app.js`, `viewer/app.css`, `scripts/viewer_smoke.js`, then `python -m urtpe.viewer`
- [x] 8.7 Proof on copies: a rebuild differs only in `rewards_by_case`; the lane asks the same numbers; without application data the page is equal to the one before; every row renders; pictures
- [x] 8.8 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html` (both languages), `docs/viewer/applications-page-design.md`
- [x] 8.11 The two answers of the operator of 2026-12-30, tests first: 階段辦理過程 of the current cases in 玉成166; a plan counts once in the list, and one notice stands for it
- [x] 8.9 The full suite after a turn from session O9; `openspec validate --all --strict`; the archive rehearsed on a copy *(2026-12-31: 4,227 collected; 4,224 passed, 1 skipped, 2 xfailed. The first run had one failure, `test_viewer_contract`: a read of `n.zones` behind a condition that the test cannot see. The line was rewritten, no row of the page changed, and all 64 test files that read the page ran again)*
- [x] 8.12 `main` of 2026-12-31 (`1aa985f`: steps 8n, 8u, 8q, 8r and 26) is in the branch, and the proofs of 8.7 were repeated on its payload *(a rebuild adds only `rewards_by_case`, on 658 nodes; the lane asks the same 578 numbers in the same order; 0 of 681 pages differ without application data; 1,760 rows render without a fault; full suite 4,383 collected, 4,380 passed, 1 skipped, 2 xfailed)*
- [x] 8.13 One word for a unit (the operator, 2026-12-31), tests first: 核定單元, 審議中單元, 其他單元, and 單元 in each sentence of the page with application data; the title, 專案代碼 and the page without application data stay *(38 tests red before the change)*
- [x] 8.14 The stage of both plans in the table and in the dashed circles, and short labels with a tooltip in 階段 and 事業種類 (the operator, 2026-12-31), tests first
- [x] 8.10 The operator sees the page again *(2026-12-31; the user asked for the word 單元 and for the stage of both plans, and gave the word for the merge)*

## 7. Later, each on the operator's word

- [x] 7.1 The operator: merge, rebuild and publication in one sitting (`design.md`, Migration Plan), after step 26 is on `main` *(2026-12-31, `3c63cce`, together with `building-licence-numbers`; without the licences the payload differs only in `rewards_by_case`, 658 nodes with 688 cases)*
- [ ] 7.2 `check_deploy.py` and a look at the public page; the first weekly sweep and the first gazette night after it are good. Then archive
