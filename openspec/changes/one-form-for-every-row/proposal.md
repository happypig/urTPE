## Why

A reader opens a project of the viewer to see its approvals, and an application that is under review. Today the detail has two forms: an application has a block of its own, and an approved case has loose cards. The cards name no case. Below an approval, 847 of 15,956 dates (101 projects), the
rewards of 11 projects and the figures of 3 come from a case that is still under review, without a word about it. 福和472-1 shows ten dates and all rewards of `11412029`, which nobody has approved. That breaks the rule that a pending application must never read as an approval (O-D9).

The page also uses names of its own for the pages of the city (更新處列表, 審議平台, 公報), so a reader cannot find the source. And the list of links shows a status such as 「[自行撤回]」 without its source.

The user decided the new form on a mock with real data on 2026-12-29 (optimization board, steps 29 and 27, items O19 and O17; design: `docs/viewer/applications-page-design.md` §11).

## What Changes

- **One form for every row.** Below the table stands one section for each case that the page speaks about, with its number, its name, the 實施者 and the cards 階段辦理過程, 執行階段 and 獎勵資料. A closed unit has a section with the word of the city's list.
- **The section of an approval shows only the 現況 case.** The older approvals stay in the graph and in the table.
- **An application has a section only when it is open and newer** (O-D18). "Newer" compares the first seven digits of the case number, or the application date. "Open" means that one of the two pages of the city says so.
- **The payload gets one field:** the current approval carries the rewards of its own cases (`rewards_by_case`). Today the payload keeps one set for each project, and 393 projects would show no rewards.
- **The names of the sources** are the names of the city's pages: 事業計畫核定一覽表 (核定表), 更新審議辦理情形, 更新案件進度查詢. All in one commit.
- **The table** has a new order, one column for 目前辦理情形, and 國土管理署 in place of 里程碑.
- **The header** has two lines with links to the two pages, the page has a new title, and the legend names the 現況 circle. The circle of an approved 事業概要 is solid.
- **The list of links** names the source of a status (step 27).

- **The zones of one plan stand as one** (the user, 2026-12-30, O-D22): one dashed circle, one row in the table, one section, and in each card one column for each zone. A zone without figures says 未讀取.
- **A difference between the pages of the city is marked** (O-D20): the base is 更新案件進度查詢 for an application and 事業計畫核定一覽表 for an approval, and another value stands beside it with its source.
- **The record of an application** gets the 實施者 and the 位置 of the platform when they differ, and the data of each open zone that somebody read.

This is part 1 of two (O-D24). Part 2 comes after the steps 32 and 8v: the cards 土地使用及環境設計資料 and 費用資料, planner and architect, 168專案, and the licence numbers.

Not in this change: new questions of the daily run (board steps 26 and 32), the title and the words of `about.html` and `dashboard.html`, the text of the pipeline 「階段與平台案件狀態不一致」, any request to a city site, any entry in a ledger.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `viewer-applications`: one form for every row, the rule for a section, the table, the header, the legend and the names
- `taipei-implementation-data`: the current approval carries the rewards of its own cases, and of the older cases that are columns of a split unit
- `applications-publication`: the 實施者 and the 位置 of the platform, and the data of each open zone

`viewer-applications` stands only in open changes today. This change comes after `applications-in-the-viewer`, `applications-publication`, `joined-application-notice`, `project-uid-on-the-page` and `platform-answers-of-projects`, and its archive after theirs.

## Impact

- `viewer/applications.js`, `viewer/app.js`, `viewer/app.css`, `viewer/index.html` (new `?v=`), `scripts/viewer_smoke.js` (it reads the header, which now holds links).
- `urtpe/models.py`, `urtpe/links.py`, `urtpe/graph.py`, `urtpe/cli.py`: the new field.
- The payload grows by about 315 KB of 9.7 MB (measured with a rebuild). **Code and rebuilt payload must reach `main` in one sitting.** If only the code is there, the page says that this site has no rewards of an approval, the next weekly sweep refuses its publication (the explained-diff guard), or a gazette night brings the
  field unplanned.
- When step 8 (`nightly-city-refresh`) is on `main`, the field must stand in the list of node fields that `urtpe/nightly.py` allows. The branch that comes second does this.
- Step 22 (`uid-for-pending-units`) changes the text of the uid tooltip. The branch that comes second takes the new names into it.
- The counts of this text are from the gazette of 2026-12-17.
