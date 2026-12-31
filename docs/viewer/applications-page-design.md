# One viewer for approvals and applications (gen-2): design

Board step 16 (O8), 2026-12-24, second version. Step 16 built the viewer part on 2026-12-25 (`applications-in-the-viewer`); §10 lists the differences from the mock. The data (§6) is step 14b.
It also gives the form of step 14b (O9 part 2) and the frame for step 17 (O4) and for the pending chain of O10. The board holds the state of each step (`docs/inspections/optimization.md`).

The first version of today proposed a separate page. The user decided against it: applications go into the existing viewer, in one list. This version replaces the first one. The user answered the four questions of §9 on the same day and added four points on 2026-12-25. This text holds all of them.

- **Mock:** `docs/temp.o8-gen2-mock.html` in this worktree. Git ignores it. It is a patched copy of `viewer/app.js` and `viewer/app.css` with all real data, not a sample.
  Its black strip on top holds the states and the difficult examples. (`docs/temp.o8-viewer-mock.html` is the mock of the first version. Do not use it.)
- **Data:** the copy of `pending/projects.pending.json` with the reading of 2026-12-24 07:33, the payload of the gazette of 2026-12-17 (`290d2aa`), and this worktree's
  copy of `data/.link_cache/` for the answers of the 審議平台. A new reading changes the counts.
- **Live answers:** on 2026-12-25, 01:16 to 01:52, the 審議平台 was asked for the newest case under review of each row that the cache does not hold. The answers are in `docs/temp.o8-platform-answers.jsonl` (git ignores it).
  Use this file for tests. Nobody has to ask the city again for the mock.

## 1. The user's points and the result

| # | Point | Result |
|---|---|---|
| 1 | The UID comes into the existing viewer | Works. But only 9 of 681 projects have a UID today, and no unit without a project has one (§5) |
| 2 | One list, two looks | Works. An approval looks as today. An application unit has a hollow dashed dot, a dashed violet edge and a light violet ground |
| 3 | The graph is shared | Works. **The unchanged code already drew 1,066 of the 1,070 units.** The other 4 each missed one node, because the case name has no known stage or type |
| 4 | The detail is shared, by case number | Works, with one limit: the number alone is no key, because 4 numbers name 8 cases. The key is the number and the 行政區 (§7) |
| 5 | The filter is extended, in better groups | Works. With "approvals only", four test selections of the approval filters give the same numbers as today |
| 6 | Applications without an approval: option A. With an approval: into the project, option B | Works, and needs a snapshot file (§6). **My number for option B was wrong:** the data is not 21 hours old, but 7 to 12 days |
| 7 | A dashed line from the change box to its node | Done in the mock. Today the line is in the page, but it has no style, so nobody can see it (§4) |
| 8 | The sections of one node (A／B 基地) side by side | Done in the mock (§4) |

The first version said that one time axis is not possible, because 498 of the 621 applications under review have no date. That was too strong. The graph needs an order, and the case number gives one.

## 2. The list and the filters

**The list** holds 1,762 rows: 681 projects and 1,081 units without a project.

| Type (a button, on or off) | Rows | At the start |
|---|---:|---|
| 核定單元 | 681 | on |
| 審議中單元 (472 pending units, and one case that a person must place) | 473 | on |
| 其他單元 (withdrawn, rejected, expired, and 核定／核准 that the gazette does not show) | 608 | off |

- **The order is 「最新日期」, the newest first (decided by the user).** 「最新案件編號」 and 「公報編號」 are the other two orders.
  - A project stands at the date of its latest approval, also when it has a newer application.
  - A unit stands at the application date of its newest application under review. A closed unit uses its newest application.
  - Each row prints its date with the name of the field: 「最近核定 2026-11-12」 or 「申請計畫日期 2023-05-10」.
- **The kind in the case name selects the date (the user's rule).** It was tested on the 2,051 held cases with a name and dates. **All 2,051 have the date that the rule asks for.**

| Kind in the case name | Date |
|---|---|
| 事業計畫 | 申請計畫日期 |
| 事業計畫及權利變換計畫 (併送) | 申請計畫日期. It is equal to 申請權變日期 in 687 of the 700 cases. In 9 cases it differs, and 4 have no 申請權變日期 |
| 權利變換計畫 | 申請權變日期 |
| 事業概要 | 申請概要日期 |

- **470 of the 473 units under review now have this date**, and all 101 projects with a newer application under review. The list pages do not print it. The cache had 6 of the 473, and the 審議平台 gave the rest.
  The other 3 say 「編號 …，申請計畫日期未記錄」: `11409034` and `11303011` are not on the platform (asked twice), and `11510016` opens the other case of that number there.
- A unit without a date stands at the year and month of its case number, **for the order only**. This month is not the application date: in 52 of the 470 units, the date is more than 3 months older. The page never shows it as a date.
- The 608 closed units have no date yet. They are off at the start. Their dates need 608 more requests.
- A row of a project says 「核定 3 筆，另有申請 2 件」. A row of a unit says 「申請 2 件」. The mark 「審議中」 is always dashed.

| Filter group | Filters | Asked of |
|---|---|---|
| 共用 | 地區 · 事業種類 | both. For a project, 事業種類 reads the gazette rows only, as today |
| 核定 | 核定年度 · 計畫與執行 | projects only. The page says so when one is in use |
| 申請 | 目前辦理情形 (8 groups) · 審議進度 (11 phrases) · 標記 (9) | **one** application must pass all of them |

- A status that only the closed units have switches these units on. When a hidden type has a match, the page says 「另有 … 個符合，但類型未勾選」, and one click shows it.
- The search also reads the case numbers, the names of all applications, the applicant and the place. It reads the UID only for a text that starts with `u-` (§5).
- 審議中 gives 621 applications in 591 rows. In 22 of them, the gazette already has the approval of that case. They have the mark 「列表仍列審議中」.

## 3. The graph and the detail

**A pending application never reads as an approval**

- A solid circle is a gazette row. A dashed circle is an application. The legend says 「申請（不在核定公報中）」.
- The label of a dashed circle is the city's own phrase. When it contains 核定, 核准 or 執行階段, it is 「列表記載「業經本府核准」」.
- 「(未核定)」 stays only on 3 drawn cases that the city's page does not print. *(Corrected 2026-12-25: this said 4. The second drawing of `09611281` has a date, so it never had the tag. It links to the other project.)*

**Order.** A row with a date stands at its date. A row without one stands at the place of its case number, after the last dated row with a lower number. No date is calculated from the number.
Today such a row stands above every approval, also above older ones. The rule moves cases in 9 existing projects. In the other 627 projects with nothing added, no node moves.

**Fifty applications that the graph does not draw today** (in 45 projects) get a node:

- 6 are in the payload, but the graph has no node for them.
- 17 are missing in the payload.
- 27 have exactly the name of a case that the project already draws under another number, and the city's page prints both numbers. Example: 仁愛段一小段 92 has `11505026` and `11510009`, so its mark says 「審議中 2」.
  The page keeps both nodes and says 「同名案件在本單元另有編號 …，未合併」. Nobody has checked whether the two numbers are one application.

**The table** has one row for each node, in the order of the graph. New columns: 案件編號 (first), 申請日期 and the two columns of 目前辦理情形. An application has 「—」 in the gazette columns.
**A row without an approval has the dashed violet bar of its row in the list** (the user's point, 2026-12-25). A row with an approval has no bar.

**The names of the two sources.** The mock first said 「案件頁狀態」 and 「個案標頭」. Both were bad names. 「標頭」 is a translation of our code word "case header", and 「案件頁」 can mean both sources. The city calls the field 「目前辦理情形」 in both places, so only the source differs:

| Source | Address | Name on the page | Age |
|---|---|---|---|
| The table 更新審議辦理情形 of the 都市更新處, one page for each district | `uro.gov.taipei` | 目前辦理情形（更新處列表） | read each day |
| The case page of the 都市更新審議服務平台 (基本資料) | `gis.uro.taipei` | 目前辦理情形（審議平台） | read case by case, with its own time |

One line above the table gives the time of each source. The page never picks one of them as "the" status.

**The newest case under review is open below the table** (the user's point, 2026-12-25). The block has the dashed bar, the case number, 「審議中，尚無公報核定」 and the time of the read. It shows three cards of the 審議平台: 階段辦理過程, 計畫數據（申請中）, 獎勵資料（申請中）.

- For a project, the block is an addition. The cards of the approved case stay as they are below it (board step 5k).
- The city's name for the second card is 「執行階段」. The block does not use it, because the case is not in that stage.
- 「還沒有這個案件的…」 (the city has nothing) and 「未讀取」 (nobody asked) are two different texts.
- Other cases of the same row that are also under review stand as links in the block.

| Situation | What the reader sees |
|---|---|
| The two sources say different things (133 applications; 105 of them are the newest case under review of a row) | both phrases, and the mark 「與列表不同」. The platform is often one step further. In 7 cases it says 自行撤回 or 駁回, and the list still says 審議中 |
| The platform has a 核定日期 for a case that the list shows as under review (`11310201`, `11310203`, `10405281`) | a warning with the date, and the approval that the gazette has in this project a few days before, under a new number. The mark is 「列表仍列審議中」 and not 「審議中」. Nothing is joined |
| The platform does not know the number, or opens another case (3) | 「審議平台查無這個編號」, or 「審議平台的這個編號是另一件案件」 |
| The page says 核定／核准, and no gazette row was found (222) | the mark 「公報沒有找到」 |
| A number is printed for two cases (8 cases) | the mark 「編號重複」, and the name of the other case |
| Two numbers may be one case, but the names are not equal (`11509014` and `11510014`, 寶清 353-2) | two nodes, and 「可能就是本圖的 …，未自動合併」 |
| The page prints a wrong number (2: `11509015` is `11510015`, `11509011` is `11510011`) | one node, 「更新處列表印為 …」 |
| A person must place the case (20) | the mark 「待人工確認」 with the possible projects. 9 stand in the project that draws them today. 11 are rows of their own |
| The case is drawn in two projects (`09611281`, 萬隆 519 and 623) | a link to the other project |
| Nobody asked the platform, or nobody recorded when | 「未讀取」, or 「讀取時間未記錄」 |
| No application date, applicant or place | 「—」. Never calculated |

**Links.** `#project=<project_id>&uid=<uid>` for a project with a UID: the UID decides, and the `project_id` is for a page without the daily file. `#uid=<uid>` alone opens too. Without a UID, `#project=` for a project and `#application=<application_id>` for a unit.
A unit that has a UID (step 22, `uid-for-pending-units`) gets `#application=<application_id>&uid=<uid>`. The application goes first, because it is what the reader looked at. The UID opens the unit when the city prints another number, and the project after the approval.
An application link still opens after the approval, inside the project. With the key of §7 it also opens after the city corrects a name. When the city corrects the **number**, the link finds nothing and says so. It must never open another case.

## 4. The change boxes

Measured on the 681 projects of today:

| | Today | New |
|---|---:|---:|
| Connectors that a reader can see | 0 of 964 | 964 of 964 |
| Connectors that end at their node | 539 of 964 | 964 of 964 |
| Projects with a label or a box that is cut off | 92 | 0 |
| Nodes with two or more sections, drawn side by side | 0 of 44 | 44 of 44 (19 projects) |

- **Why nobody sees the line:** `viewer/app.js:1547` draws it, and no style sheet has a rule for `.callout-leader`. The spec `viewer-graph-layout` already asks for a line to the node's own circle, so this is a defect.
  The smoke check compares coordinates only, so it could not find it.
- **Side by side:** the labels (實施方式, 基地面積, 原戶數, 使用分區) stand once on the left, and each section has one column. A red value still compares with the same section of an earlier node.
- **Width:** a box with five sections is up to 317 px wider. The new canvas uses the free space on both sides. For the same 681 projects and a window of 1500 pixels, the text is
  larger in 642, smaller in 8 (by 17% at most; 6 of the 8 have boxes with sections), and equal in the rest. The median goes from 9.2 px to 10.5 px.

**This part needs no new data.** It can be the first small change, before everything else.

## 5. The UID

`project_uid` is an optional field in both files. The viewer shows it beside the title, finds it in the search and uses it in links. It is the only key that can hold an application and its later approval together.

| | Today | After the drafts of the existing rule |
|---|---:|---|
| Projects with a UID | 9 of 681 | 673. The rule drafts 664 more. A person must look at 28 approvals and 84 applications |
| Units without a project | 0 of 1,070 | 0. The draft tool does not make a UID for them |

- Only a person appends to the ledger (O-D1). The draft was made on a scratch file. Nothing was appended.
- The ledger format already allows a UID for a unit that has applications only. Checked in memory: the later approval can join the same UID, and after a `merge` entry the application has the UID of the project.
- A merge retires a UID. So the payload must also give the retired ones, or an old `#uid=` link finds nothing.
- The viewer does not wait for this. Without a UID, a project uses `project_id`, and a unit uses the id of its newest application.

**Built on 2026-12-29 (step 28, `project-uid-on-the-page`).** All 680 projects have a UID since 2026-12-27, and part C of step 14b does not come. So the daily file holds the list and not the payload:

- `project_uids` is {`project_id`: UID}, and `retired_uids` is {old UID: the UID that holds the unit now}. The publisher makes both each day from the ledger.
- The UID stands behind the title of the detail, small, as a link to `#uid=<uid>`. The row of the list does not show it. A unit has none (step 22).
- A project whose UID is in doubt has none on the page. The row of the run on the status page names it.
- The digits of a UID are random. In 680 of them a text of two digits stands about 24 times by chance, so the search reads a UID only for a text that starts with `u-`.

## 6. Step 14b: two ways of publication

| | Applications without an approval | Applications of a project with approvals |
|---|---|---|
| File | `viewer/applications.data.js` (1.5 MB, 220 KB compressed, with the details; 1.0 MB without) and `viewer/applications.stamp.js` | `viewer/projects.data.js` and `data/projects.json` (+1.3 MB) |
| Applications today | 1,601 | 2,066 |
| Who commits | the pending lane, after 03:00 (option A) | the gazette cycle, with the emission (option B) |
| Age of the status | less than a day. After 36 hours a banner shows | up to the next gazette: 7 to 12 days between the last emissions. The time stands above the table. No banner |

**The exact rule.** An application is in the daily file, unless its `application_id` stands in `links.applications` of the published payload. The question is not "is it approved?" and not "does the payload know the case number?".

- An application that fits a project but came after the last snapshot is in the daily file, with its `project_id`. The viewer puts it into that project. In the mock these are 44.
- Directly after 14b, no payload has `links.applications` yet. By the exact rule, all 3,667 applications are then in the daily file. By the number, 2,066 would be in neither file.
- So the viewer itself must find the node of an application when it loads (number and 行政區, the key of §7; the mock still uses the number and the name, also `printed_as`). Without this, a case that the payload draws would stand twice. In the mock, Python does this (`on`).

- When both files hold an application, the payload wins. This happens after each gazette, until the lane runs again.
- When the daily file names a project that the payload does not have, the application is a row of its own. Nothing is dropped.
- The consequence: one filter, 審議中, reads statuses of two ages. The headline and the detail print the time of each.
- When the city corrects the number of a case between two gazettes, the id changes. (With the key of today, a corrected name does the same.) The old version then stands in the payload and the new one in the daily file, until the next emission.
  14b must find such a pair (same project, same number, other name) and show the newer one only.

*Replaced on 2026-12-25 by the change `applications-publication`: there is no snapshot file. Since 2026-12-29 the payload fields do not come either (O-D17): the daily file is the only carrier of the applications. The two paragraphs and the six points below show the idea of 2026-12-24.*

**The snapshot (new).** The gazette cycle rebuilds the payload from itself after the ingest (`--from-js`), and the weekly sweep does the same. The loader keeps none of the new fields. This was tested.
The sweep's publisher also refuses each change that is not a national-portal link (A11). So:

1. The ingest copies the newest good reading to `data/applications_snapshot.json`. Git ignores this file, like `data/patched_values.json`.
2. Each rebuild reads this snapshot and never `pending/`. Two rebuilds then give the same payload.
3. The snapshot also holds the UID of each project and application at that moment. If a rebuild read the live ledger, new UIDs would change many projects, and the sweep's publisher would refuse. New UIDs appear with the next gazette.
4. The rule of `urtpe/pending.py` places the reading again on the **new** projects, because `project_id` can change with a gazette.
5. Without a good reading, the ingest keeps the old snapshot with its time. A failure of the lane never stops the cycle (O-D4).
6. A test must show that a sweep rebuild leaves the new fields as they are.

**The answers of the 審議平台 (new).** The order needs the date, and the block of the newest case under review needs the details. Four requests with the case number give them (`gis.uro.taipei/ashx/`):

| Request | Gives | Of 473 units |
|---|---|---:|
| `get_project168_top.ashx` | case name, 目前辦理情形, the application dates | 470 |
| `Get_project168_second.ashx` | 階段辦理過程 | 470 |
| `Get_project168_third.ashx` | plan data | 448 |
| `Get_project168_fourth.ashx` | rewards | 447 |

Measured on 470 numbers: 1,880 requests with a pause of 1 second took 35 minutes, with no failure. **One request is enough for the date:** the first two gave the same date in all 468 cases that the platform knows.

1. **Look in the cache first.** It holds 98 of the 101 newest cases of the projects, but only 6 of the 473 units.
2. **Compare the case name before you use an answer.** The section and the first parcel (also as 原 parcel) must agree. The exact name is too strict: 8 names have a corrected word or a new number of parcels. The mock then prints both names. The rule refused `11510016` correctly.
3. **A person starts the first read.** It takes 35 minutes, and the daily task must stop after ten.
4. **Then read a case again when its row in the list changes, when it becomes the newest one, or after seven days.** The list alone is not enough, because the platform is often further than the list.
   Send the first request for about 70 cases each day, and the other three only when that answer changed. This is about two minutes.
5. Keep the time of each read. A failure here never makes the daily reading bad, and the old answer stays with its time.
6. **Do not use `applied_on`** (`urtpe/new_cases.py`) for this date. `application_date` of the pending dataset uses it today, and it gives the earliest of three dates. In 530 of 1,560 held cases this is another date than 申請計畫日期.

A case of 2024 that has a number of 2026 then stands at 2024. This is what the city records.

**The publisher of the daily file** (`scripts/publish_applications.py`) runs in the task `urtpe-pending`, after `daily`. It builds under `pending/` and copies into `viewer/` after all checks.
It makes one path-limited commit of the two files, with the push rules of `publish_emission.py`. It refuses, and commits nothing, when one of these is true:

1. The last run of the lane was not good.
2. The dataset was built from a payload that is not the committed one.
3. The cycle or a writer of `data/` holds its lock.
4. A commit ahead of `origin/main` touches another path. A push sends all of them.
5. The checkout is not on `main`, or the code of the lane has an uncommitted change.

The two files must **not** be in `cycle.OWNED_PATHS`. If they were, a failed publication would stop the gazette cycle (exit 6).

**A failed day.** A failed run writes nothing. The browser compares the time in the stamp file with its own clock. The stamp file changes after each good run, also on a day with no change.
The page loads `applications.stamp.js?t=<hour>` first, and then `applications.data.js?v=<digest from the stamp>`. A new time then never stands over old data.

| State | What the reader sees |
|---|---|
| The lane failed for 36 hours | 「申請單元的資料可能已過時：更新處列表最後一次確認是 …，距今 … 小時。核定單元不受影響。」 |
| The stamp file is missing | 「無法確認申請資料的時間 …」 |
| The data file is missing | 「未載入申請資料 …」 and the 681 projects as usual |

**Also in 14b:** the texts of `viewer/about.html` that say that the site holds approved cases only (`tests/test_about_page.py`), the new files in `viewer/deploy.json`, and the publication result in `pending/runs.jsonl`.

## 7. The order of the work

| Order | Step | Content | Needs |
|---:|---|---|---|
| before the UIDs and before 14b | 23 (O14) | the key of an application (below). It changes no file under `viewer/`, so it can run beside 21, 17 and 16 | nothing |
| 1 | 21 (O12) | the change boxes and the canvas (§4). Changes the specs `history-graph` and `viewer-graph-layout` | nothing |
| 2 | 17 | the shared parts out of `init()` into `viewer/ui.js`: `escapeHtml`, `districtColor`, the windowed list, the dropdown | 1 |
| 3 | 16 | list, filter groups, graph and table for both types, in `viewer/app.js` | 2 |
| 4 | 14b | the snapshot, the payload fields, the answers of the 審議平台, the daily file and its publisher | 3, and step 23 |
| 5 | 22 (O13) | UIDs for the 472 units under review (§5) | 4 |
| after 23 and after the next ingest | no step | the draft of the UIDs for the 664 projects, and the user's append (§5) | step 23, and the ingest that joins 萬隆519 and 萬隆623 |
| after 14b | 19b | the pending chain below. The gazette chain (step 19) is a section of `docs/release-diff.html` since 2026-12-25 and needs nothing from here | 4 |

- **Steps 16 and 17 are no longer parallel.** Both change `viewer/app.js`.
- **Step 16 can go to `main` before step 14b only with one more rule.** Without `applications_observed_at` and without a daily file, the viewer must draw no application column, filter, mark or banner, and it must keep the count 「(+2)」 of today.
  The mock does not have this rule. With the payload of today its code does not fail, but it would print 「更新處列表未刊載」 for about 2,000 cases, and that is false. If the rule is not built, 16 and 14b must go to `main` together.
- `scripts/viewer_smoke.js` passes on the new code except for one check: the text of the header changed on purpose. 16 test files name `app.js`.

**The key of an application: the case number and the 行政區 (decided and built 2026-12-25, change `application-key`).** Before it, the code made `application_id` from the case number and the case name, so the id changed when the city corrected a name.

| Measured on the reading of 2026-12-24 | Result |
|---|---|
| Applications, and different keys of number and 行政區 | 3,667 and 3,667 |
| The four numbers that name two cases each | the two cases stand in two districts each |
| Case names without a district | 2 (`08911041`, `08902251`; corrected 2026-12-25, this table said 3). So the 行政區 is the one of the page that prints the row, and not a part of the name |
| Names whose district is not the one of the page | 0 |
| Applications in a project of another district | 0 of 2,101 |
| Members of the live identity ledger in the old form | 38. All names give a district, and the 38 new keys are different |

**Why it comes before the UIDs of the projects.** The scratch draft holds 2,001 applications in the old form, and the ledger is append-only. An append before the change would leave 2,001 old members that the new code must translate for ever.

**The append also waits for the next ingest of a gazette.** The payload of 2026-12-17 holds 萬隆519 and 萬隆623 as two projects, and they are one unit. The scratch draft gave them two UIDs. The user's correction entry of 2026-12-23 joins them at the next ingest.
Step 23 does not wait for it, because the ingest does not read the identity ledger.

The change of step 23 must answer these points. They are proposals:

- New ledger entries hold the 行政區 in a field of its own. The 38 old members stay as they are, and the reader translates them.
- One reading proves the key only for that day. Two different names under one number **and** one 行政區 are two applications today. With the new key they would become one without a word, so the code must refuse or flag them.
- When the name under one key changes to other land, a person must look at it. If not, a number that the city uses again would move a UID to another case.
- The case name stays in each entry as evidence. The check of the platform answers (§6) stays too: `11510016` still opens the other case.
- `pending_daily.compare` paired a renamed case before this change. Now a renamed case is one changed application, and only a corrected number shows as one gone and one new.

No link breaks, because no `application_id` is published yet. The mock keeps the old ids.

**The data shape (14b gives it; 16 and the pending chain read it).** Until 14b exists, take the data blocks of the mock.

```text
application = {id, case_id, case_name, district, place, applicant, applied, status, group, step, stage, track,
               header: {state: phrase|word_only|none|not_held, text?, at?, differs?}, on?: node|orphan, late?, printed_as?, conflict?, maybe?, why?, fits?, held_by?, project_id?, known_as?,
               joined?: {strength: parcels_most|parcels_part|parcel_named, applicant: same|different|unknown, declared?, counts: [n], later?: true},
               detail?: {at?, dates: {label: date}, plan: {}|null, rewards: {}|null}, platform_name?, platform_note?: unknown|other_case,
               platform_approval?: {label: date}, gazette_near?: {date, cases}}      -- applied: the date by the kind of the case; null: nobody asked
                                        -- joined: a person put the case into this project although it declares another parcel count (board, O15)
window.PROJECTS            + applications_observed_at;  each project + links.applications: [application]
window.APPLICATIONS        = {schema_version, observed_at, payload, counts, steps, project_uids?: {project_id: uid}, retired_uids?: {uid: uid}, units: [{name, district, members, project_uid?, applicant_changes?, possible_same?}], applications}
window.APPLICATIONS_STAMP  = {schema_version, confirmed_at, observed_at, data_sha256}
```

**The pending chain (O10).** The first form of this chain counted `case_id`, which is no key. The page shows its chain itself since `pending-count-chain` (「怎麼算的？」 in the header), so read the numbers of today there. This chain adds up (reading of 2026-12-24 07:33):

```text
3,670 rows of the 12 pages  −  3 meeting labels  =  3,667 applications
3,667  =  2,101 in a project  +  20 for a person  +  1,546 without a project (1,070 units)
3,667  =  2,066 in the payload  +  1,601 in the daily file
621 under review  =  22 with a gazette approval of that case  +  599 without one
```

## 8. Checks and limits

**Checked on all 1,762 rows:** each of the 3,667 applications stands exactly once. Each graph has all its nodes, and each node has one table row. No box, label or connector covers another one. No unit without a project has a solid circle.
The filters, the search, the keyboard, the links and the four states were checked in Chrome at 1500 pixels, and the page width also at 390 pixels.

**Limits**

- Both files of the mock come from one reading. So nobody has seen two ages side by side, or a name that the city corrected.
- The page repeats what the city prints. 成功段三小段 3 got its approval on 2026-12-15 under `11505036` to `11505038`. The city's page still has `11310201` to `11310203` as 申請報府核定中, for what look like the same three parts.
  The page shows both and joins nothing.
- 243 of the 1,557 applications without a project have no applicant in the list.
- Only the newest case under review of each row was read. Older cases of the same row say 「未讀取」. In 18 projects the cache has the dates of the newest case and no plan data.
- The cached answers have no read time. Since step 8b the refresh writes `last_answered.json` for each project. 14b can read it from there. Never use the time of a file.
- `擬定` in two case names is not read as 擬訂. The mock shows 「階段未辨識」. A small change of `derive_stage_from_case_name` corrects it.
- Nobody else has tried the mock. No screen reader and no other browser was used. The full test suite was not run, because no code of the repository changed.

## 9. The user's decisions (2026-12-24 and 2026-12-25)

| # | Question | Decision |
|---:|---|---|
| 1 | UIDs for the approved projects | **All that the rule can draft: 664.** A session drafts, the user checks and appends. The 28 approvals and 84 applications for a person wait |
| 2 | UIDs for units without an approval | **Yes, the 472 under review, in a later step** after 14b. The draft tool needs a small extension |
| 3 | The first view | **As in the mock** (projects and units under review, the 608 others one click away), **in the order of the date**: 申請計畫日期 for a unit, the latest approval date for a project, with or without a newer application |
| 4 | Names of private persons | **Print them as the city does.** No list of exceptions |

- For decision 1, the draft was tested in memory together with the 23 live entries: 663 projects complete, 10 in part, 8 without a UID. No project had two UIDs, and no UID was on two projects. Make the draft again on the day of the append, after step 23 and after the next ingest (§7).
- Decision 3 needs the answers of the 審議平台 (§6). The user gave the word for the read of 2026-12-25. The regular read is a part of step 14b.

**Added on 2026-12-25**

| # | Point | Result |
|---:|---|---|
| 5 | Take the date from the cache, and if it is not there, from the 審議平台. The kind in the case name selects the field | Done in the mock (§2, §6) |
| 6 | Below the graph, mark each case without an approval with the bar of the list | Done in the mock (§3) |
| 7 | Show the details of the newest case under review | Done in the mock (§3) |
| 8 | Is 「個案標頭」 a good label? | No. Both columns are now 「目前辦理情形」 with the name of the source (§3) |
| 9 | The 7 cases that the 審議平台 shows as 自行撤回 or 駁回, while the 更新處列表 still says 審議中 | **They stay under 審議中, with a warning.** The list is the source of this group. The mock shows 「⚠ 平台記載…」 in the row, and the detail names both sources |
| 10 | The key of an application | **The case number and the 行政區** (§7). Built on 2026-12-25. The user decided it before a second reading could show how often the city corrects a name |

No question of this design is open. The board holds these decisions as `O-D9` to `O-D14`, and the new steps as 21 (`O12`), 22 (`O13`) and 23 (`O14`).

## 10. What step 16 built differently (2026-12-25)

- **One gate.** Without `applications_observed_at` and without `window.APPLICATIONS`, nothing of this design shows. The page is then equal to the page before, pixel by pixel.
- **The viewer finds the circle of an application itself**, by case number and 行政區 (§6, §7). It does not read `on`, so 14b must not write it. The result is the same for all 2,066 applications of the payload.
- **The viewer also finds "approved, but still 審議中" itself**: the case stands on a gazette row and its group is 審議中. A `late` in the data is accepted too.
- **No mark is cut off.** The mock lost 15 warnings at a width of 1280 pixels. Now the name of the row gives way.
- **「申請報府核定中」** (45 applications) stands in 列表記載「…」 too, because it contains 核定 (§3; the user agreed on 2026-12-25).
- **The column of the 審議平台 says 「—」** for a drawn case that the 更新處列表 does not print. The mock repeated the text of the other source there.
- **No UID.** The title, the search and the links did not use `project_uid`. Step 28 added it (§5), and step 22 added the one of a unit without an approval.
- **No loader.** The page has no tag for `applications.stamp.js` and `applications.data.js`, because a tag for a missing file is a 404. 14b adds them before `applications.js`, and it must write its times in local time (`2026-12-25T03:04:05+08:00`), because the page prints them as they are.
- Without the application file, the header does not call the number a total of the city, and no case reads 「未刊載」. The file alone, without applications in the payload, gives the same page as both: this is the first state after 14b (§6).
- **A platform date such as `2016/09/12` is compared as a date.** The older code compared it as a text, so 13 pairs of circles and execution dates stood the wrong way round. A separate fix of 2026-12-25 corrects the page without applications too.

## 11. Step 29: one form for the three kinds of rows (2026-12-29, decided)

*With step 27, the source of a status in the list of links. The mock is `docs/temp.o8-step29-mock.html` (git-ignored). The OpenSpec change is `one-form-for-every-row`, built on a branch from `uid-on-the-page` (steps 25 and 28). Its merge waits for the user's word.*

**The user's word (2026-12-29, through the coordinator session):** the graph, the list and the detail follow one form for approvals only, approvals with applications, and applications only. While a project has an approval, its detail shows only a newer and open application.

**Measured** with the functions of the page, on the payload of the 2026-12-17 gazette and the daily file of 2026-12-29 (the same numbers as Part III, O19, of the board):

| Row | Rows | Sections below the table in the new form |
|---|---:|---|
| project, approvals only | 278 | 核定案件 |
| project, other applications, all closed | 301 | 核定案件, and one line about the closed ones |
| project with an open application | 101 | 申請中的案件 (98 of them), then 核定案件 |
| unit under review | 473 | 申請中的案件 |
| unit, closed | 606 | 最新的申請 |

### One section for one case

Today an open case has a block and an approved case has loose cards. In the new form each case has a **section**: a title with the case number and its mark, the case name, the 實施者, the 位置 of an application, the source and its time, and then the cards.

- The cards have one order: 階段辦理過程, 推動歷程（國土署）(approvals only), 執行階段, 獎勵資料. The titles are the names of the tabs of 更新案件進度查詢, also for an open case. They stand side by side, and one below the other on a narrow page. A value of 0 is not listed.
- An application has the dashed violet bar and the title 「審議中案件」. An approval has a solid bar and 「核定 <date>，見核定表」. The open case stands first, because it is the newer one.
- A split unit keeps its card with one column for each area (step 8k). The table has the whole width of the section, and a field with 0 in every area is not listed. In 4 of the 19 units one area has its newest case on an older row of the gazette, so each column names its case and its approval date.

### What the cards of an approval may show

**A finding.** A pending application must never read as an approval (O-D9). Below an approval, three cards break this today:

| Card today | Where a case under review supplies it, without a word |
|---|---|
| 階段辦理過程 | 101 projects, 847 of 15,956 dates. The payload keeps the latest date of each kind over all cases of a project |
| 獎勵資料 | 11 projects. No approved case has rewards, so the payload takes the ones that exist (`approved-case-supplies-card`, 2026-12-23) |
| 執行階段 | 3 projects, for the same reason (12 projects together with the row above). In one more project a rejected case supplies it |

Example: 福和472-1 shows ten dates and all rewards of `11412029`, which is under review.

**Decided 2026-12-29 (the user, on the mock):** the section of an approval shows only the data of its **現況** case, because an older approval can hold other data. The older approvals stay in the graph and in the table.

| Card | Where the data of the 現況 case is | Projects |
|---|---|---:|
| 階段辦理過程 | in the payload (`links.case_milestones`) | 680 |
| 執行階段 | in the payload (`implementation` of the current node) | 677 |
| 獎勵資料 | in the link cache for 656 projects; in the payload for only 263, because it keeps one set for each project | 656 |

- **The rewards need a new field in the payload** (the rewards of the current node, as `implementation` has it). That is a change of the emission: a change of the spec `history-graph`, a rebuild and a publication, on the user's word. No request to the city is needed.
- The dates card gets shorter: the median goes from 26 dates to 10, and 174 projects show three or fewer.
- In 412 projects the dates of 建照, 開工 or 使照 belong to an older case, so they leave the cards. The pink points of the graph still show them. A 使照 date that a permit gave to the 現況 case (43 projects) stands only in the merged list, and the card must take it from there (`milestones_source`).
- The card of the 國土署 belongs to the whole unit and names no case. It stays as it is.
- When the 現況 case has no figures or no rewards, the section says so.

### The names of the sources

**Decided 2026-12-29 (the user).** The page uses the names that the city gives to its own pages.

| Today | New |
|---|---|
| 更新處列表 | 更新審議辦理情形 |
| 審議平台 | 更新案件進度查詢 |
| 核定公報 | 事業計畫核定一覽表 (short: 核定表) |
| 公報編號 | 核定表編號 |
| 公報沒有找到 | 未列核定表 |
| 審議中，尚無公報核定 | 審議中，見更新審議辦理情形 |
| 申請（不在核定公報中） | 審議案件（見更新審議辦理情形） |
| 申請中的案件 | 審議中案件 |
| 計畫數據（申請中）, 獎勵資料（申請中） | 執行階段, 獎勵資料 |

These follow from them, and the user has not seen them one by one: 公報核定 → 核定（見事業計畫核定一覽表）; 公報尚無核定 → 未列核定表; 公報已有核定 → 核定表已列; 列表記載 → 辦理情形記載; 平台記載 → 進度查詢記載; 與列表不同 → 與更新審議辦理情形不同; 列表仍列審議中 → 更新審議辦理情形仍列審議中, and in the list the short 仍列審議中 with the full text as its tooltip (the user, 2026-12-29).

- The names change only behind the gate. The page without applications keeps its words.
- The text 「階段與平台案件狀態不一致」 (267 approvals) comes from the pipeline and stands in the payload. It is not changed here.
- **The legend says 審議案件 and not 審議中** (decided 2026-12-29): the dashed circle is also the sign of a closed case. In 907 rows (301 projects, 606 units) every dashed circle is closed.

### Title, legend and table

**Decided 2026-12-29 (the user, on the mock).**

- **Title:** 「臺北市都市更新核定(審議)案件 · 專案歷史圖」. `dashboard.html` and `about.html` have the same first words with another end, and the user has not spoken about them.
- **Header:** two lines beside the title, together as high as the title. Each name is a link to the page of the city. 「事業計畫核定一覽表：680 個單元、1457 筆核定，統計至 2026-12-17」 and 「更新審議辦理情形：3,667 案件，審議中 621 件（22 件已有核定案件）。2026-12-29 03:00 確認」.
- **Legend:** a solid dark red circle 「現況」, when the project has an approval. The graph draws that circle already.
- **Cards:** no case number, because it stands in the title of the section. *Exception:* 18 projects have two or three cases in one row of the gazette. There the title names more than one, so each card keeps its number.
- **Columns, in this order:** 核定表編號, 案件編號, 現況, 階段, 事業種類, 案名, 申請日期, 核定日期, 目前辦理情形, 地號, 區段, 實施者, 更新規劃單位, 審查標記, 自動修正, 復原, 國土管理署. 「展開全部」 still adds the six others at the end.
- **國土管理署** was 里程碑. It holds only the badge 國 with the link to the view page. The badge 北 goes, because the case number has the same link.
- **目前辦理情形 is one column.** With the same word on both pages it stands once (2,355 applications). With two words: 「事業計畫階段─業已辦理公開展覽(審議)/實施者自行撤回(進度)」 and the mark 「與更新審議辦理情形不同」 (161). 「(審議)」 and 「(進度)」 have the full name of the page as a tooltip. The second word leaves out the
  stage when it is the same. When only the list is read, its word has 「(審議)」 (1,151), so that nobody reads it as the word of both.
- **A joined case** (step 25) stands in the graph and in the table, with 「人工併入」. The mock shows it with the code of step 25 on 永昌446-1 (`09412011`). The entry in the ledger is not appended, so the join there is a trial.

### A case is open when one of the two pages says so

**Decided 2026-12-29 (the user).** A case has a section with the data of the tabs when 更新審議辦理情形 **or** 更新案件進度查詢 has it under review. When the two differ, the section says so.

- Today this adds one case: `11506010` (延吉85), which the list calls 「其他」 and the platform 「業已提出申請審查」. The platform is asked only about cases that the list has open and about cases of a project, so for a closed unit nobody can know more.
- **18 sections of projects have no 執行階段 and no 獎勵資料 today** (17 have only the dates). The daily run does not ask about a case that the link cache holds (`platform_answers.wanted`), and the cache holds only the dates of these. So `wanted` must also take a case whose tabs are missing, and `leads` a case that only the platform has open. That is 18 more
  cases in a round of seven days. Three more sections stay empty: the platform does not know the number of two, and names another case for the third.
- Board step 26 (O16, way A, decided) asks these questions: the 18 cases come first, and `leads` also takes a case that only the platform has open. Step 29 only uses its data. Step 26 comes first, because the answers need up to seven days.

### The other parts

- **The list** does not change. It has one form since step 16.
- **The graph** changes in one point beside the names. An approved 事業概要 is drawn dashed (`app.js`, class `ghost`; 20 circles in 20 projects). That style is older than the applications, and today a dashed circle means "application". With applications on the page these circles are solid.
- **What the sections leave out** is said once, below them: 「其他已結束或未列核定表的申請 N 件。只列在上方的圖與表格。」 (361 projects). A case that is not newer, but that the list still calls 審議中, is named there with its number (5 cases in 3 projects: `11310201` to `11310203`, `10806141`, `10405281`).
- **No warning gets lost.** The section keeps each text of today's block: 「更新案件進度查詢已有 核定日期 …」 with the near approval of the gazette, two different words of the two sources, 「查無這個編號」, 「另一件案件」, and the difference between "the city has nothing" and "nobody asked". A case without a section
  gives its warning to the notes above the table (`11310203`, `10405281`).
- **A closed unit** shows the word of the city's list, the applicant and the place. It has no cards, because the site reads 更新案件進度查詢 only for open cases, and the text says so. To ask about them would need about 2,400 questions, and nobody has asked for that data.
- **Step 27:** the list of links says 「更新案件進度查詢：自行撤回」 and not only 「[自行撤回]」. The word itself does not change.
- **The UID** (step 28) stands behind the title, small, only where a UID exists.
- **The notice of step 25** stands in the graph, in the table and in the notes above the table. The sections do not repeat it, because none of its 60 cases is open.
- **Two marks must not look alike.** 人工修正 (step 20b) is about a value: a filled mark directly behind the value, which opens on a click or a tap. 人工併入 (step 25) is about a case: a dashed outline behind the case number, like 審議中. So filled means "a changed value", and a dashed outline means "a fact about a case".
- **The gate stays.** Without the application file the page is the page of the approvals, also with the dashed 事業概要 and the old cards.

### O-D18

**Decided 2026-12-29 (the user, through the coordinator session):**

1. The graph and the table keep every application. Only the sections follow the rule.
2. An application is **newer** when the first seven digits of its number are the same as or higher than those of each approved case, **or** its application date is later than the latest approval. Without a date the number decides. Today that is 106 applications in 98 projects.

The test of point 2 on the past, repeated here from the payload alone: of 776 later approvals, the number alone would have hidden 35 while they were open, the date alone 11 (the board has 10), and both together 4. `10705046` (通化497) shows why the date alone is not enough: it was filed three weeks
after `10705045`, it is still open, and `10705045` was approved in the meantime.

**Seven digits** (decided 2026-12-29): the last digit is not a safe order, because 64 of 1,357 pairs of one project were filed the other way round. With the whole number the rule would hide 4 of the 776 applications of the past while they were open, and with seven digits it hides 1. Today the result is the same: 106
applications in 98 projects.

### For the change, after the user's word

1. Red tests first: the five rows, the rule for "newer" (also the four of the past that it hides), that each date, figure and reward belongs to the 現況 case, the names of the sources, the closed unit, the page without the file (equal to the commit before), a phone width.
2. Files: `viewer/applications.js` (the sections replace `renderLead`), `viewer/app.js` (three calls and the class `ghost`), `viewer/app.css`. Steps 25 and 28 change `applications.js` too, so 29 comes after 25 and agrees with 28 on the head.
3. The prototype drew all 1,759 rows without an error. It is not the code of the change.
4. The change modifies the spec `viewer-applications`. The archive of `applications-in-the-viewer` creates it, so that archive comes first.
5. The new field of the rewards and the rebuilt payload reach `main` in one sitting. Otherwise the explained-diff guard of the weekly sweep refuses its publication, or a gazette night brings the field unplanned. When step 8 (`nightly-city-refresh`) is on `main`, the field must also be sorted in `urtpe/nightly.py`.
6. All names change in one commit, after steps 25 and 28. Search the texts of step 22 (`uid-for-units`) too.
7. The change holds the page and the rewards of the 現況 case in the payload. The questions of the daily run are step 26.
8. The counts of this section are from the gazette of 2026-12-17. Measure them again after the next one.

## 12. Step 29, part 1 of the points of 2026-12-30 (built on the branch, not on `main`)

*The decisions are O-D20 to O-D24 on the board. The rules and their reasons are in `design.md` of `one-form-for-every-row`, D3, D4 and D8 to D12. What needs data that no job reads yet (more cards, all zones, 168專案) is part 2, after steps 32 and 8v.*

**The zones of one plan are one.** The city gives a case number to each zone. The graph has one dashed circle with one badge for each zone, the table has one row, and the section has one column for each zone in every card. An equal value stands once. A different value stands with its zone. The case numbers stand in the badges, in the table and in the title of the section, and not below the circle.

**A zone that nobody asked about says 未讀取.** The lane asks only about the newest zone of a plan. Such a zone has one grey column in each card. When the list gives it the same word as the other zone, the word stands once, and a small line names the zone that was not read.

**Each difference is marked, in the table and in the section.** The base is 更新案件進度查詢 for a case under review and 事業計畫核定一覽表 for an approval. The other value stands below it with 「(審議)」 or 「(進度)」, and the part that differs is bold. When the other value only lacks a part, the page says 少「…」.

**Measured on copies of 2026-12-30** (681 projects, 1,079 units, 3,672 applications):

| What | Number |
|---|---:|
| groups of zones | 18, of these 13 open |
| sections of applications with columns | 12, of these 10 with a zone that was not read |
| approvals with columns | 19 |
| approvals with another 案名 / 實施者 / 核定日期 | 90 / 23 / 12 |
| open cases with another 案名 / 位置 / 實施者 | 7 / 3 / 1 |
| projects whose page changes without application data | 0 |
| questions of the lane that change | 0 of 578 |

**What a reader must know:**

- 玉成166 has the approval of 2026-02-03 as 現況, but the city gives the figures of the whole unit to both of its cases. So 階段辦理過程 shows the dates of 2026, 執行階段 and 獎勵資料 show the columns of 2021-08-03 with that date, and the note of the section says so (the user, 2026-12-30).
- The site holds no 實施者 of the platform for an approval. So a missing mark there does not prove that the platform agrees.
- The list counts a plan with several zones once, in 「審議中」 and in 「另有申請 N 件」, and one notice stands for the plan and names its case numbers (the user, 2026-12-30). This changed 17 rows. The head of a detail and the header of the page still count the case numbers of the city.
- The page says 單元 for a row with and without an approval: 核定單元, 審議中單元, 其他單元 (the user, 2026-12-31). A UID names a unit, and 專案 beside 申請單元 named one thing with two words. 審議中單元 counts only the units without an approval, and its tooltip says so. The title 專案歷史圖, 專案代碼 (the `project_id`) and the page without application data keep 專案.
- One case can have another stage for each plan: 83 approvals in 61 projects, and 158 applications (41 under review). The circle and the table give both, 事業計畫 first. The table writes them short, with the full words as a tooltip: 變三/變更, and 事計、權變 (the user, 2026-12-31). The graph keeps the full words. The city writes 擬訂, so the label is 擬訂 too.

## 13. The numbers of the building licence and of the use permit (board step 38, `licence-numbers-in-the-graph`, on `main` since 2026-12-31)

*Decided: O-D23 (the form) and O-D36 (this part now).*

The line below 建照核發日期 is the number of the licence, and no longer 「案…·編號…」, because the 編號 changes with each gazette. The day stands in brackets only when it is not the date of the city.
The number of the 使照 stands below its date in the same style, and nothing stands below 開工日期 (the user, 2026-12-31). Two building licences both show. Of three or more, the line shows one and 「等 N 張」, and the tooltip names all of them. The tooltip also keeps the case that gave the date, and its 編號.

Measured on the public data of 2026-12-31: all 537 projects with a 建照核發日期 have a number. 503 have one licence of the same day, 14 have one of another day, and 20 have two to four.
A date of the last 100 days without a number says 「執照尚未上傳」 (the user, 2026-12-31). 16 older dates have no line: their permits are in the files, and our match misses them (board step 8z).
Eight projects have a licence and no date of the city. Their graph does not change before step 35.
