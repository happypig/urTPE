## Context

- **Actors:** the reader of the public page; the operator, who decides each merge and each data step; the city, which prints two pages about a case and one gazette.
- **Events:** a gazette (new payload), the daily file of the applications at 03:00, the answers of the platform about open cases (seven days for one round).
- **Boundaries:** the page only shows. It computes no date, no state and no membership. The payload comes from the link step, which reads the cache; the daily file comes from `application_records.records()`. The flow is PDF -> raw.tsv -> clean.tsv -> merged.tsv -> projects.json (+ viewer).
- The form, the names and the rules are decisions of the user on a mock (2026-12-29). `docs/viewer/applications-page-design.md` §11 holds them with the measurements. This file holds only what the build adds.

## Goals / Non-Goals

**Goals:** each figure on the page belongs to the case that its section names; one form for every row; the names of the city; no warning gets lost; the page without application data does not change by one character.

**In two parts (O-D24, the user, 2026-12-30).** After the finished page of 2026-12-29 the user gave four points (O-D20 to O-D23). This change is part 1: the zones as one, the marks at the differences, and the cards that exist. **Part 2 is a change of its own**, after the steps 32 and 8v: the cards 土地使用及環境設計資料 and 費用資料,
the planner and the architect, the dates of the tab 168專案, and the licence numbers in the graph (all of O-D23; the text 「案…·編號…」 stays until then).

**Non-Goals:** new questions to the platform (steps 26 and 32); a new form for the list, the dashboard or the about page; a change of the project object `rewards`, which other consumers read.

## Decisions

### D1. `rewards_by_case` on the current node, always by case number

The figures have two fields, `implementation` and `implementation_by_case`, because the second came later. One field is enough here: `{case_id: payload}`, also for one case. It stands on the current node only. On every node it would be about 390 KB for data that no part of the page shows.

*Not chosen:* to change `rewards` of the project. The dashboard and `approved-case-supplies-card` depend on its rule. *Not chosen:* the daily file as the carrier: it speaks of applications, and an approval is no application.

The field is assigned on every answered run and set to empty on the other members, as `rebuild-renews-cached-values` asks. The loader of `--from-js` and the graph builder carry it, otherwise the next rebuild drops it without an error.

### D2. The page says "this site has no …", not "the case has no …"

For 23 current approvals the cache has no rewards: the city answered 21 of them with nothing, and nobody asked about the other two. The payload does not say which. So the text speaks of this site: 「本站沒有這個案件的獎勵資料」. It is also true for a payload that was built before this change.

### D3. A section with more than one case has columns

*Changed on 2026-12-30.* First, one card showed the equal dates once, and figures and rewards had a card for each case. The user wants the form that 執行階段 has in a split unit for all cards: one table, one column for each case, with its zone, its number and its approval date above it (O-D22).

18 current rows have two or more cases, and each case has a zone of its own. In 10 of them the dates are equal; 吉林508 has two different 建照核發日期, and now each stands in its column. `renderAreaTable` of `app.js` stays as it is for the page without application data. The new table is a function of `applications.js`, because its header holds links and
a column can say 未讀取.

### D4. The columns of a split unit

`implementation_by_area` holds the newest record of each area that has figures of its own. In 15 of 19 units these are the cases of the current row. In four they are not: 逸仙151, 玉成166, 懷生931 and 萬隆463. The user decided that all cards use the same columns there too. So `rewards_by_case` must hold the rewards of these older cases, and the
section names each column that is not of the 現況 row. The dates of every case are in the payload already.

*玉成166 (the user, 2026-12-30):* both columns are cases of 2021, because the two cases of the current approval (2026-02-03) state the figures of the whole unit. So its cards showed no date of the current approval. Now 階段辦理過程 has the dates of the current cases, and only the figures and the rewards come from 2021, with that date above
each column. The rule reads "no column is of the 現況 row", so the other three split units keep the same columns in all cards.

### D5. A number of another form

`caseOrder()` gives 0 for `20120612`. With "the same or higher" a 0 would be newer in a project whose approvals have no number either. So a number of another form never decides; the date does.

### D6. The gate

The title of the page changes in `init()` behind `hasApplications()`, and not in `index.html`, because the page without the file must stay as it was. New styles stand in the block of the applications. The header holds links, so it is markup now: every value goes through `escapeHtml`.

### D7. Order of the commits

This change, the red tests, the names (one commit, with the existing tests that hold a name), the form, the field, the documents. The names come before the form, so no new text is written twice. A test that says "this word does not show" must get the new word in the same commit, or it passes for the wrong reason.

One assertion is turned round on purpose. Step 16 forbade 「執行階段」 in the block of a case under review, because the name could say that the case is under construction. The user decided on 2026-12-29 that the cards have the names of the city's tabs. The section says that the case is under review, and that its data can
change.

### D8. The group of zones is made on the page and in the record, with one rule

The graph gets its dashed circles from two files: the payload draws a case (`orphan_nodes`), and the daily file brings others. Only the page knows both, so the page makes the group, directly after the list of circles. The record needs the rule too, because only the newest open case of a row had `detail`. So `links.name_without_area()` and
`withoutPart()` are one rule in two languages, as `area_of_case()` and `casePartKey()` are. A test compares them.

The rule on the readings of 2026-12-30: 18 groups, 13 of them open, none with an open and a closed case. A case without a zone never joins (敦化363-1: `10310281`). Of two cases of one zone the newer one joins, and the other one keeps a circle of its own. A case that the list does not print has no state, so it does not join.

A group takes the place, the colour and the label of its newest case. A date that only another zone has counts for the place too. Each number of the group must lead to the circle, because an execution date can name any of them.

*A plan counts once (the user, 2026-12-30).* The list counted case numbers, so one plan with four zones read as 審議中 4. `plansOf()` gives the plans of a row, and the list, the last line of the detail and the notices use it. The head of the detail and the header of the page still count case numbers, and say 案件編號 and 案件. The filters test one application
at a time, as before. One plan had 審議中 and 仍列審議中 at once (成功段三小段3), because the platform has no approval date for one of its three zones: it is one plan, so it has one mark, and the notice names the third zone.

### D9. `detail` for each open zone that somebody read

17 open zones had no `detail`. For four of them the data was there: `11310201` and `11310202` in the answers of the lane, `11508022` and `11506011` in the link cache. The other 13 were never asked, or the number is another case at the platform (`11509014`). They say 未讀取 until step 32 asks them. `leads()` and `wanted()` do not change, so the
lane asks no question more. An answer about such a zone gets older each day, and its time stands in the section.

### D10. The base of a field, and what counts as a difference

- The platform's name of an approved case comes from the payload **before** the page fills it with names of the list. Otherwise the page would say (進度) for a word of the list.
- The site holds no 實施者 of the platform for an approval. It compares the gazette with the list only, and says nothing about the platform.
- 核定日期 is compared with the approval dates of this kind of plan (O-D12). One equal date is enough.
- `sameText()` leaves out spaces, commas, full stops, brackets, 臺/台 and the small words of the user (等, 案, 與, 及). It keeps the hyphen: 14-2 is not 142. 擬定 and 擬訂 stay different.
- The other value stands in full, and its differing part is bold, because two names of 40 characters can differ in one word.

*Not chosen:* a mark for each older approval's figures. *Not chosen:* a filter for these differences; nobody asked for it.

### D11. 目前辦理情形 in full

The second word left out its stage, and 無 of the platform did not show. The user's examples have both words in full, also 無. `platformWord()` still means "a step", for the rule "open" and for the mark; the text of the cell has a function of its own.

### D12. Texts and tests that change on purpose

- The scenario with `11508022` and `11508023` under 同時審議中: they are two zones of one plan, so they stand in one section now.
- `test_one_column_for_the_word_of_both_pages`: the second word in full, and 無(進度).
- `test_one_row_of_the_gazette_for_two_cases` and `test_a_split_unit_keeps_its_table`: columns in place of a card for each case.
- `test_the_second_page_alone_can_have_a_case_open`: the section has the line 目前辦理情形 in the form of the table.

## Risks / Trade-offs

- A name in the table can have a second line now (about 145 of 705 current approvals before the rule for zones and small words). → The mark is small, and only the differing part is bold.
- A zone that is 未讀取 in every card looks like a fault of the page. → The text says that this site has not read it. Step 32 removes the cause.

- The dates card gets shorter (median 26 to 10, three or fewer in 174 projects), and in 412 projects 建照, 開工 or 使照 leave the cards. → The graph still shows them.
- The mark 更新審議辦理情形仍列審議中 is long, and the name of the project gave way to it in the list. → The list has the short mark 仍列審議中 with the full text as its tooltip (the user, 2026-12-29). The graph and the detail keep the full text, so a phone shows it too.

## Migration Plan

1. Steps 25 and 28 are on `main`. This branch holds step 26 since 2026-12-30 (`bd7cdc6`). Step 26 goes to `main` first. Then take `main` into the branch and run the full suite again.
2. In one sitting, on the user's word: merge, backup, rebuild of the payload from the cache under the lock, proof that only `rewards_by_case` differs, publication, `check_deploy.py`. The daily file gets its new fields with the next run of 03:00, or with a publication by hand on the user's word; without them the page shows what the list says. Not on a Tuesday evening, and finished before 23:30.
3. The way back: `git revert` of the merge and of the payload commit together.

## Open Questions

None for the build. The user has not yet seen every derived name (核定單元 for the first kind of row, 辦理情形記載, 進度查詢記載); the finished page shows them.
