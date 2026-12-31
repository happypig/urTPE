## MODIFIED Requirements

### Requirement: The page without application data

The viewer holds application data when the payload states `applications_observed_at`, or when the page has loaded an
application file. Without both, the viewer SHALL show exactly what it showed before this capability: no application
column, filter, mark, note, legend entry or warning, the list in the order of the 編號 of the current approval, the
count `N(+M) 筆`, the title of the page, the cards of the project and the names of the sources.

With application data, this capability holds in place of an older rule at these points only:

- `virtual-milestone-nodes`: the label of an application (the tag 未核定), and the chain between two parts of one unit
- `viewer-graph-layout`: the place of a row without any date
- `history-graph`: the marks and the count of a list row, the link of a unit, and the solid circle of an approved 事業概要
- `viewer-filtering`: the filters, the order and the total of the list; the rows and the columns of the record table, their
  order, and the names 核定表編號 for its column 編號 and 國土管理署 for its column 里程碑
- `viewer-milestone-timeline` and `taipei-implementation-data`: the cards 階段辦理過程, 推動歷程, 執行階段 and 獎勵資料, which
  stand in the section of a case
- `viewer-related-links`: the source of a status in the list of links

Every other rule stays.

#### Scenario: The payload of today

- **WHEN** the payload has no `applications_observed_at` and no application file is loaded
- **THEN** header, filters, list and detail are equal to those of the viewer before this capability
- **AND** no text says that the city's page does not print a case

#### Scenario: Only the payload has applications

- **WHEN** the payload states `applications_observed_at` and the application file is missing
- **THEN** the applications of the approved projects show, a line says that the units without an approval are missing, and
  the header does not call the number a total of the city

#### Scenario: Only the application file has applications

- **WHEN** the application file holds every application, each one of a project with its `project_id`, and the payload holds
  none, as directly after the first publication
- **THEN** every application stands at the same place as when the payload holds a part of them, the header gives the total
  of the city, and a drawn case that the list does not print says so

### Requirement: A pending application never reads as an approval

A solid circle SHALL be a gazette approval, and every application without one SHALL be a dashed circle. This SHALL also hold for an
approved 事業概要, whose circle is solid. The label of a
dashed circle SHALL be the kind of the application and the last part of the status that the city's page prints. When that
part speaks of an approval or of the execution, the label SHALL say that the page states it: `辦理情形記載「…」`. An application
SHALL have `—` in every gazette column of the table and SHALL NOT show a 核定日期 as its own date. `(未核定)` SHALL stay
only on a drawn case for which the row holds no application.

A project without a new approval keeps its approval as its state: the mark 審議中 of a list row is always dashed and never
replaces a mark of the approval.

#### Scenario: A case under review

- **WHEN** a unit has one application with the status 事業計畫階段─業經審議會審議通過
- **THEN** its graph has one dashed circle with the label `擬訂 · 業經審議會審議通過` and no solid circle
- **AND** its row in the table has the dashed bar and `—` as 核定日期

#### Scenario: The list states an approval that the gazette does not show

- **WHEN** an application has the status 事業計畫階段─業經本府核定, and no gazette row holds the case
- **THEN** its circle is dashed and its label is `擬訂 · 辦理情形記載「業經本府核定」`
- **AND** the table marks it 未列核定表

#### Scenario: The gazette has the approval and the list still says under review

- **WHEN** a gazette row holds the case and the city's page still prints it as under review
- **THEN** the circle is solid, the list row has the mark 仍列審議中, whose tooltip names the page 更新審議辦理情形, and not the mark 審議中
- **AND** the graph says 更新審議辦理情形仍列審議中 in full

#### Scenario: An approved 事業概要

- **WHEN** a gazette row of a project has the kind 事業概要
- **THEN** its circle is solid

### Requirement: One list for projects and units

The list SHALL hold every project and every unit without a project. Buttons SHALL show or hide three kinds: 核定單元,
審議中單元 and 其他單元; the last one is off at the start. Each is a unit of land, so with application data the page SHALL say 單元 and
not 專案 for one; 專案代碼, the title and the names of the city stay. 審議中單元 SHALL say in a tooltip that a case under review of a 核定單元 is not in its number. The first order SHALL be the newest date: the latest
approval of a project, also when it has a newer application, and the application date of the newest case under review of a
unit. The kind of the case selects that date: 申請計畫日期 for 事業計畫 and for 事業計畫、權利變換, 申請權變日期 for 權利變換,
申請概要日期 for 事業概要. Each row SHALL print its date with the name of the field. A unit without a date SHALL say so; the
month of its case number SHALL decide its place only and SHALL NOT show as a date. The reader can also order by the case
number and by the 核定表編號.

A unit SHALL have a dashed bar and a hollow district mark. A project row SHALL give the number of its approvals and the
number of its other applications. In these numbers and in the mark 審議中 the zones of one plan SHALL count once. A plan with a zone whose approval the gazette holds already, or probably holds because an approval stands near the date of the platform, SHALL have the mark 仍列審議中 and SHALL NOT have the mark 審議中 too. A date at the platform alone SHALL NOT give this mark. In a narrow list the name of a row SHALL give way, and no mark SHALL be cut off, because a
mark can be a warning.

#### Scenario: The first view

- **WHEN** the page opens with a project approved on 2026-12-08, a unit with the 申請計畫日期 2024-12-12 and a withdrawn unit
- **THEN** the project stands first and says 最近核定 2026-12-08, the unit follows and says 申請計畫日期 2024-12-12, and the
  withdrawn unit is hidden

#### Scenario: A unit without an application date

- **WHEN** the newest case under review of a unit is 11409034 and nobody recorded its date
- **THEN** the row says 編號 11409034，申請計畫日期未記錄, and no date of September 2025 is on the page

#### Scenario: A plan with four zones

- **WHEN** a unit has four applications under review, and they are the four zones of one plan
- **THEN** its row says 申請 1 件 and has the mark 審議中 without a number, and its detail names the four case numbers

#### Scenario: One zone has the approval date

- **WHEN** the platform states an approval date for two of the three zones of a plan, and the gazette has an approval of the project near that date
- **THEN** the row has the mark 仍列審議中 once, and no mark 審議中 for the third zone

#### Scenario: A narrow list

- **WHEN** the list is too narrow for the name and the marks of a row
- **THEN** the name ends with an ellipsis, and every mark is visible

### Requirement: Filters in groups, and one application must pass all of them

The filters SHALL stand in three groups. 共用 (地區, 事業種類) SHALL ask both kinds of row; for a project 事業種類 reads the
gazette rows. 核定 (核定年度, 計畫與執行) SHALL ask projects only, and the page SHALL say so while one is in use. 申請
(目前辦理情形, 審議進度, 標記) SHALL ask the applications, and one application must pass all filters of the group. A status that
only hidden units have SHALL show them. When hidden kinds hold a match, the page SHALL give their number, and one click
SHALL show them. The search SHALL also read the case numbers, the names, the applicants and the places of the
applications.

#### Scenario: Two filters of one group

- **WHEN** a unit has one application under review and another one whose number is printed twice, and the reader selects 審議中
  and 案件編號重複
- **THEN** the unit shows only if one application is both

#### Scenario: A match that is hidden

- **WHEN** the reader searches a case number of a withdrawn unit while 其他單元 is off
- **THEN** the page says 另有 1 個符合，但類型未勾選, and one click shows the unit

### Requirement: The table and the newest case under review

The table SHALL have one row for each circle, in the order of the graph, and keeps every application and every approval. Its columns SHALL be, in this order: 核定表編號, 案件編號, 現況, 階段, 事業種類, 案名, 申請日期, 核定日期, 目前辦理情形, 地號, 區段, 實施者,
更新規劃單位, 審查標記, 自動修正, 復原, 國土管理署; 「展開全部」 adds the six others at the end. The case number SHALL be a link to its page. 申請日期 SHALL give the name of its field. 階段 SHALL say the same as the circle of the row: when a case has another stage for 事業計畫 than for 權利變換, the table and the circle, solid or dashed, SHALL give both, 事業計畫 first (變更(第三次)/變更).
The table SHALL write 階段 and 事業種類 with short labels, each with the full words as a tooltip: 擬訂, 變更, 變一, 變二 and so on for 變更(第N次), and 概要, 事計, 權變. 變更 without a number SHALL stay 變更. 國土管理署 SHALL hold only the badge 國 with the link to the national page. A row without
an approval SHALL have the dashed bar of a unit in the list. A line above the table SHALL give the time of each source, and `讀取時間未記錄` when nobody recorded it.

目前辦理情形 SHALL be one column for the two pages of the city. When both state the same, the word SHALL stand once and without a source. When they differ, both words SHALL stand in full and with their source, always in this order: 「…(審議)/…(進度)」. 無 is a word of the page like each other one.
The mark 與更新審議辦理情形不同 SHALL stand beside them when both pages state a step. When only 更新審議辦理情形 was read, its word SHALL have 「(審議)」. The two short names SHALL have the full name of the page as a tooltip.

When the row holds an application that `Which applications have a section` names, the newest one SHALL be open below the table with the dates, the
plan data and the rewards that 更新案件進度查詢 holds. `還沒有這個案件的…` (the city has nothing) and `未讀取` (nobody asked) are two
different texts.

#### Scenario: The two sources differ

- **WHEN** the list says 事業計畫階段─業已提出申請審查 and the platform says 事業計畫階段─實施者自行撤回
- **THEN** the cell says 事業計畫階段─業已提出申請審查(審議)/事業計畫階段─實施者自行撤回(進度), the application stays under 審議中, and the list row has the warning
  ⚠ 進度查詢記載撤回

#### Scenario: The two sources agree

- **WHEN** both pages state the same word for a case
- **THEN** the cell holds this word once, with neither 「(審議)」 nor 「(進度)」

#### Scenario: The platform says 無

- **WHEN** the list says 事業計畫及權利變換計畫階段─申請報府核定中 and the platform says 無
- **THEN** the cell says 事業計畫及權利變換計畫階段─申請報府核定中(審議)/無(進度), without the mark

#### Scenario: Only one page was read

- **WHEN** nobody read 更新案件進度查詢 for a case
- **THEN** its word has 「(審議)」, and the cell does not say that the other page agrees

#### Scenario: The platform opens another case

- **WHEN** the platform holds another case under the number of the application
- **THEN** the page says so and shows no data of that case

#### Scenario: Two stages in one case

- **WHEN** a case is the third change of 事業計畫 and the first change of 權利變換, and its name says 變更 for the second one
- **THEN** its circle says 變更(第三次)/變更, its row says 變三/變更 and 事計、權變, and the tooltip says 事業計畫：變更(第三次)；權利變換：變更

### Requirement: The page names what is not certain

The viewer SHALL show a mark or a note for each of these, and SHALL NOT join, move or correct anything: a number that is
printed for two cases, a number that the city printed wrongly, the same name under two numbers, two applications that may be
one, two units that may be one, a changed applicant, a case that a person must place (with the possible projects), and an
approval date of the platform for a case that the list shows as under review. The last one SHALL stand in the section of the case, and in the notes above the table when no section speaks about the case, also when its section only names it beside the newest plan. The zones of one plan SHALL have one note of each kind: it names each case number with its zone, says an equal text once, and gives a zone with another text its own sentence. When the platform states an approval date for a part of the zones, the note SHALL name the
other zones too. An applicant, a place, a date or a status that
the city does not print SHALL show as `—` or as not recorded.

A drawn case that belongs to another row SHALL link to that row. A drawn case that the city's page does not print SHALL say
更新審議辦理情形未刊載. Without the application file the page cannot know this, and SHALL say 未載入.

#### Scenario: A case for a person

- **WHEN** a case fits two projects
- **THEN** its row says 待人工確認 and links both projects, and each project says at its circle that the place is not decided

#### Scenario: A case that two projects draw

- **WHEN** 萬隆段二小段 519 and 623 both draw 09611281, and the application stands in the row of 519
- **THEN** the table of 623 links to the row of 519

#### Scenario: A warning about a case without a section

- **WHEN** the platform holds a 核定日期 for an application that the list calls 審議中 and that is not newer than the approvals
- **THEN** a note above the table names the case and the date

#### Scenario: A warning about a part of the zones

- **WHEN** the platform holds the same 權變核定日期 for 11310201 and 11310203, and none for 11310202, and the three are the zones of one plan
- **THEN** one note names 11310201 and 11310203 with their zones and the date once, and says that the platform has no approval date for 11310202

### Requirement: The page says how old each reading is

Beside its title, the header SHALL have two lines, together as high as the title. The first SHALL name 事業計畫核定一覽表 with the number of projects and approvals and the date of the gazette data. The second SHALL name 更新審議辦理情形 with the number of cases, of cases under
review and of those that are approved already, and the time of the last confirmation. Each name SHALL be a link to that page of the city. When the payload holds applications of its own, the header SHALL also give the time of that reading. A warning
line SHALL show when the application file is missing, when the time of its last confirmation is unknown, and when that time is
36 hours ago or more. The warning SHALL say that the approved projects are not affected.

#### Scenario: The daily file is old

- **WHEN** the last confirmation of the application file is 40 hours ago
- **THEN** a line gives that time and its age, and the list stays usable

#### Scenario: The time file is missing

- **WHEN** the application file is loaded and the file with its time is not
- **THEN** the header gives the numbers without a time, the warning line says that the time is unknown, and the page works

## ADDED Requirements

### Requirement: One form for every row

Below the table, a project with approvals only, a project with other applications, a unit under review and a closed unit SHALL have the same form: one section for each case that the page speaks about. A section SHALL give the case number as a link, its mark, the case name, the 實施者
and, for an application, the 位置. Its cards SHALL have one order and the names of the tabs of the city: 階段辦理過程, 推動歷程（國土署） (approvals only), 執行階段, 獎勵資料. A field with the value 0 SHALL NOT be listed, and the page SHALL say so. The title gives the case number, so a card SHALL NOT repeat it, except when the section
stands for more than one case. Then each of the cards 階段辦理過程, 執行階段 and 獎勵資料 SHALL be one table with a column for each case, headed with its zone and its case number, and for an approval with its approval date. The table SHALL have the whole width of the section.

The section of an application SHALL have the title 審議中案件 and a dashed bar, and SHALL say that the data can change until the approval. The section of an approval SHALL have the title 核定案件, a solid bar and the date of the approval. The application SHALL stand first.

A unit without an application under review SHALL have one section for its newest application: the word of 更新審議辦理情形, its date, the 實施者 and the 位置. It has no cards, and the section SHALL say why. What the graph and the table hold and no section shows SHALL be said once below the sections,
with the numbers of the cases that the list still calls 審議中.

#### Scenario: Approvals only

- **WHEN** a project has two approvals and no other application
- **THEN** the detail has one section, 核定案件, for the current one

#### Scenario: An open application beside an approval

- **WHEN** a project has an approval and a newer application under review
- **THEN** the section 審議中案件 stands first, the section 核定案件 follows, and both have their cards in the same order

#### Scenario: A closed unit

- **WHEN** a unit has only withdrawn applications
- **THEN** one section gives the word of the list for the newest one, and says why it has no cards

#### Scenario: Closed applications of a project

- **WHEN** a project has an approval and two withdrawn applications
- **THEN** no section shows them, the graph and the table hold both, and one line says that there are two

### Requirement: The section of an approval shows the current approval only

The section 核定案件 SHALL show only the data of the cases of the current approval, because an older approval can hold other data, and a case under review is no approval: its own dates with those that a permit gave to it (`milestones_source`), its figures and its rewards
(`rewards_by_case`). When one row of the gazette stands for more than one case, each card SHALL have a column for each case. When this site holds no dates, no figures or no
rewards of the case, the section SHALL say so, and in a table of columns the column SHALL say so.

The columns of a split unit SHALL be the areas of `implementation_by_area`, in all three cards, also when the newest case of an area stands on an older row. Then the section SHALL say that this column is not of the 現況 row. When no column is of the 現況 row, the card 階段辦理過程 SHALL show the dates of the current cases, and only 執行階段 and
獎勵資料 SHALL keep the older columns with their approval date. A table SHALL list a field when at least one column has a value other than 0. The card 推動歷程（國土署） speaks of the whole unit and names the national page.

#### Scenario: A case under review has the only rewards

- **WHEN** the project object `rewards` comes from a case under review, and the case of the current approval has none
- **THEN** the section says that this site has no 獎勵資料 of this case, and shows no reward

#### Scenario: An older approval has a later date

- **WHEN** the 建照核發日期 of a project belongs to an older approval
- **THEN** the section does not show it, and the graph still does

#### Scenario: A permit gave the date

- **WHEN** the date 使照核發日期 stands only in the merged list, and its source is the case of the current approval
- **THEN** the card 階段辦理過程 shows it

#### Scenario: Two cases on the current row with different dates

- **WHEN** the current row stands for the cases of area A and area B, and their 建照核發日期 differ
- **THEN** the card 階段辦理過程 has a column for A and a column for B, each with its own date

#### Scenario: An area has its newest case on an older row

- **WHEN** the current row holds the case of area B only, and the newest case of area A was approved with an earlier row
- **THEN** the cards 階段辦理過程, 執行階段 and 獎勵資料 have the same two columns, each with its case number and its approval date
- **AND** the section says that the column of area A is not of the 現況 row

#### Scenario: No column is of the current row

- **WHEN** the current cases of 玉成166, approved on 2026-02-03, have the figures of the whole unit, and the newest figures of each area are of 2021-08-03
- **THEN** 階段辦理過程 has a column for each current case with the approval date 2026-02-03
- **AND** 執行階段 and 獎勵資料 have the columns of 2021-08-03, and the section says so

#### Scenario: A field of a split unit is 0 in one area

- **WHEN** 公益設施面積 is 0 in area A and 77 in area B, and 捐贈道路成本 is 0 in both
- **THEN** the table lists 公益設施面積 with both values, and does not list 捐贈道路成本

### Requirement: Which applications have a section

An application can have a section only when it is open and newer. When a row holds more than one of them, the newest one has the section, together with the other zones of its plan, and the section SHALL give the numbers of the others as links. The graph and the table SHALL keep every application.

It is **open** when 更新審議辦理情形 has it under review, or when 更新案件進度查詢 has it under review and the first page does not call it approved, and no gazette row holds it. When the two pages differ, the section SHALL say so and give both words.

It is **newer** than the approvals when the first seven digits of its case number are the same as or higher than those of every approved case, or when its application date is later than the latest approval. The last digit SHALL NOT count, because the city does not always give it in the
order of the applications. Without a date the number decides. A number of another form is no order: such an application is newer only by its date. In a row without an approval every open application is newer.

#### Scenario: Two applications of one month

- **WHEN** 10705045 was approved on 2024-08-15, and 10705046 with the application date 2023-09-18 is still under review
- **THEN** 10705046 has a section

#### Scenario: Two open applications in one row

- **WHEN** a 事業計畫 11412045 and a 權利變換計畫 11412046 are both under review and newer than the approval
- **THEN** 11412046 has the section, and the section names 11412045 under 同時審議中

#### Scenario: Two zones of one plan in one row

- **WHEN** 11508022 (A區段) and 11508023 (B區段) are both under review for the same plan
- **THEN** one section has both numbers, each with its zone, and does not name one of them under 同時審議中

#### Scenario: An application of an earlier time

- **WHEN** the approved case is 11505036 of 2026-12-15, and the application 11310201 has the date 2024-12-13
- **THEN** it has no section, and the line below the sections names its number

#### Scenario: Only the second page has it open

- **WHEN** the first page prints no state of review for a case, and 更新案件進度查詢 says 業已提出申請審查
- **THEN** the case has a section with a notice that the two pages differ

#### Scenario: A later date and a lower number

- **WHEN** an application has a lower number than the approved case and a later application date than the approval
- **THEN** it has a section

### Requirement: The zones of one plan stand as one

The city gives a case number to each zone of a plan. Applications of one row SHALL stand as one when they have the same stage, the same kind of plan and the same name without the zone, when each has a zone of its own, and when all are open or all are closed. A case without a zone, a second case
of a zone, a case that the list does not print, and a case that a gazette row holds SHALL NOT join them.

Such a group SHALL be one dashed circle with a badge for each zone and without the case numbers, and one row in the table. A row of the gazette with more than one case SHALL follow the same rules in the table: all numbers stand in one cell, each with its zone; a value that is equal for all zones SHALL
stand once, and different values SHALL have their zone; the name of the case SHALL stand without the zone. A zone that nobody asked the platform about SHALL be named with 未讀取, and SHALL NOT count as equal or as empty. In a card its column says the same. The zones SHALL have one order in the badges, the change boxes, the table and the cards.

#### Scenario: Three zones of one plan

- **WHEN** a project has the open applications 11310201 (成功段辦公), 11310202 (成功段住宅) and 11310203 (臨沂段) of one plan, with the same status
- **THEN** the graph has one dashed circle with three badges, and no case number in its label
- **AND** the table has one row with the three numbers and their zones in one cell, the status once, and the name without a zone

#### Scenario: A case without a zone

- **WHEN** a rejected application has no zone, and two withdrawn applications of the same land are A區 and B區
- **THEN** the graph has two dashed circles, one for the case without a zone and one for the two zones

#### Scenario: Two zones with another status

- **WHEN** the platform says 業經幹事會審查 for A區 and 業已辦理公開展覽 for B區
- **THEN** the cell 目前辦理情形 holds both words, each with its zone

#### Scenario: A zone that nobody asked about

- **WHEN** 11502006 (北區) and 11502007 (南區) are one plan, and only 11502007 was asked
- **THEN** the cell 申請日期 gives the date once and says 未讀取 for 北區, and in each card the column of 北區 says 未讀取

#### Scenario: Without application data

- **WHEN** the page has no application data
- **THEN** each drawn case has a circle of its own, as before

### Requirement: A difference between the pages of the city is marked

Each field of a case SHALL have one base: for an application 更新案件進度查詢, when it was read and names the same case, and otherwise 更新審議辦理情形; for an approval 事業計畫核定一覽表. When another page states another value for the same field, this value SHALL stand beside the base with its source, in the section and in the
table. The compared fields are 案名 and 實施者, 位置 for an application, and 核定日期 for an approval. 目前辦理情形 has its own form. The card of 國土管理署 SHALL NOT be compared.

Spaces, commas, full stops, brackets, 臺 and 台, the words 等, 案, 與 and 及, and a zone that only one page writes SHALL NOT count as a difference. Two different zones do count. A page that states nothing, or that nobody read, SHALL NOT get a mark, and the page SHALL NOT say that it agrees.

#### Scenario: Another applicant beside an approval

- **WHEN** the gazette says 國防部政治作戰局 and 更新審議辦理情形 says 國防部政治作戰局、冠德建設股份有限公司 for the same case
- **THEN** the section and the table give the first one, and beside it the second one with (審議)

#### Scenario: The platform has another place

- **WHEN** an application under review has another 位置 on 更新案件進度查詢 than on 更新審議辦理情形
- **THEN** the section gives the one of 更新案件進度查詢, and beside it the other one with its source

#### Scenario: Small words

- **WHEN** the gazette says 14-2地號等6筆土地 and the platform says 14-2地號6筆土地
- **THEN** no mark shows

#### Scenario: The approval date of the platform

- **WHEN** the gazette says 2022-04-25 and the platform says 2022-04-26 for the plan of that row
- **THEN** the cell 核定日期 gives 2022-04-25, and beside it 2022-04-26 with (進度)

#### Scenario: A plan with two approval dates

- **WHEN** a row of 事業計畫、權利變換 has the date of its 權變核定日期, and the 核定日期 of the platform is another day
- **THEN** no mark shows, because one of the two dates of this kind of plan is the date of the row

### Requirement: The names of the sources

With application data, the page SHALL call each source by the name that the city gives to its page: 事業計畫核定一覽表 (short: 核定表) for the gazette, 更新審議辦理情形 (short: 辦理情形) for the district pages, 更新案件進度查詢 (short: 進度查詢) for the case platform. No other name of these
sources SHALL stand in a text that the viewer writes. A text that the pipeline wrote into the payload stays as it is.

The title of the page SHALL be 臺北市都市更新核定(審議)案件 · 專案歷史圖. The legend SHALL have a solid dark red circle 現況 when the row has an approval, and SHALL call the dashed circle 審議案件（見更新審議辦理情形）, because a closed case has a dashed circle too.

#### Scenario: Every kind of row

- **WHEN** the reader opens each row of the page
- **THEN** no text of the viewer contains 更新處列表, 審議平台, 公報 or 申請中

#### Scenario: A row without an approval

- **WHEN** the reader opens a unit
- **THEN** the legend has the dashed circle and no circle 現況

### Requirement: The list of links names the source of a status

With application data, a status beside a case in 相關連結 SHALL name its source: `更新案件進度查詢：自行撤回`. The word itself and the rule for which status shows do not change.

#### Scenario: A withdrawn case

- **WHEN** the platform says 自行撤回 for a case in the list of links
- **THEN** its status is 更新案件進度查詢：自行撤回

#### Scenario: Without application data

- **WHEN** the page has no application data
- **THEN** the status is [自行撤回], as before
