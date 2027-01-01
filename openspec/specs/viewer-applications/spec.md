# viewer-applications Specification

## Purpose
Shows the applications beside the approvals in the viewer: which rows, circles, filters and texts exist when application data is loaded, and that the page without it stays as it was.
## Requirements
### Requirement: The page without application data

The viewer holds application data when the payload states `applications_observed_at`, or when the page has loaded an
application file. Without both, the viewer SHALL show exactly what it showed before this capability: no application
column, filter, mark, note, legend entry or warning, the list in the order of the 編號 of the current approval, and the
count `N(+M) 筆`.

With application data, this capability holds in place of an older rule at these points only:

- `virtual-milestone-nodes`: the label of an application (the tag 未核定), and the chain between two parts of one unit
- `viewer-graph-layout`: the place of a row without any date
- `history-graph`: the marks and the count of a list row, and the link of a unit
- `viewer-filtering`: the filters, the order and the total of the list; the rows of the record table, its new columns, and
  the name 公報編號 for its column 編號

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

A solid circle SHALL be a gazette approval, and every application without one SHALL be a dashed circle. The label of a
dashed circle SHALL be the kind of the application and the last part of the status that the city's page prints. When that
part speaks of an approval or of the execution, the label SHALL say that the list states it: `列表記載「…」`. An application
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
- **THEN** its circle is dashed and its label is `擬訂 · 列表記載「業經本府核定」`
- **AND** the table marks it 公報沒有找到

#### Scenario: The gazette has the approval and the list still says under review

- **WHEN** a gazette row holds the case and the city's page still prints it as under review
- **THEN** the circle is solid, the list row has the mark 列表仍列審議中 and not the mark 審議中

### Requirement: An application is known by its case number and its district

The viewer SHALL put an application on the circle that draws its case when the case number is equal and the application is
of the district of the project. It SHALL NOT match by the number alone or by a name. When the payload and the application
file hold the same number and district, the payload SHALL win, and the application SHALL show once. An application that no
circle draws SHALL get one of its own.

#### Scenario: One number for two cases

- **WHEN** the number 11510011 stands in 松山區 and in 大同區, and a project of 松山區 draws it
- **THEN** only the application of 松山區 is on that circle, and both say that the number is printed for another case too

#### Scenario: The city corrects a name

- **WHEN** both files hold 11202222 of 南港區 under two names
- **THEN** the application shows once, with the content of the payload

#### Scenario: A project gets an application from the application file

- **WHEN** the application file names a project of the payload for an application that the payload does not hold
- **THEN** the graph and the table of that project hold it, and the line of the sources gives both times

#### Scenario: The application file names a project that the payload does not hold

- **WHEN** a gazette has renamed or joined a project, and the application file of the day before still names the old project
- **THEN** each of its applications stands in a row of its own that names the old project, it counts as an application unit until
  the next publication of the file, and none is dropped

### Requirement: One list for projects and units

The list SHALL hold every project and every unit without a project. Buttons SHALL show or hide three kinds: 公報核定專案,
審議中的申請單元 and 其他申請單元; the last one is off at the start. The first order SHALL be the newest date: the latest
approval of a project, also when it has a newer application, and the application date of the newest case under review of a
unit. The kind of the case selects that date: 申請計畫日期 for 事業計畫 and for 事業計畫、權利變換, 申請權變日期 for 權利變換,
申請概要日期 for 事業概要. Each row SHALL print its date with the name of the field. A unit without a date SHALL say so; the
month of its case number SHALL decide its place only and SHALL NOT show as a date. The reader can also order by the case
number and by the 編號.

A unit SHALL have a dashed bar and a hollow district mark. A project row SHALL give the number of its approvals and the
number of its other applications. In a narrow list the name of a row SHALL give way, and no mark SHALL be cut off, because a
mark can be a warning.

#### Scenario: The first view

- **WHEN** the page opens with a project approved on 2026-12-08, a unit with the 申請計畫日期 2024-12-12 and a withdrawn unit
- **THEN** the project stands first and says 最近核定 2026-12-08, the unit follows and says 申請計畫日期 2024-12-12, and the
  withdrawn unit is hidden

#### Scenario: A unit without an application date

- **WHEN** the newest case under review of a unit is 11409034 and nobody recorded its date
- **THEN** the row says 編號 11409034，申請計畫日期未記錄, and no date of September 2025 is on the page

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

- **WHEN** the reader searches a case number of a withdrawn unit while 其他申請單元 is off
- **THEN** the page says 另有 1 個符合，但類型未勾選, and one click shows the unit

### Requirement: The place of an application in the graph

A circle with a date SHALL stand at its date, also among the execution dates, and a date in the form 2016/09/12 SHALL count as
that day. A circle without any date SHALL stand after the last dated row with a lower
case number, and above all rows when there is none. No date SHALL be derived from a number. Two parts of one unit that run
side by side SHALL have no line of succession between them.

#### Scenario: An application without a date

- **WHEN** a project has approvals of the cases 10209291 and 10209292, and nobody recorded a date for its application
  11510011
- **THEN** the application stands below both approvals

#### Scenario: An application between two execution dates

- **WHEN** a project has 建照核發日期 2023-02-01 and 開工日期 2023-09-20, and an application of 2023/06/01
- **THEN** the circle of the application stands between the two

### Requirement: The table and the newest case under review

The table SHALL have one row for each circle, in the order of the graph. The case number with its link SHALL be the first
column. The application date with the name of its field, and the 目前辦理情形 of the 更新處列表 and of the 審議平台, SHALL be
columns of their own beside the gazette columns. A row without an approval SHALL have the dashed bar of a unit in the list. A line above the table SHALL give the
time of each source, and `讀取時間未記錄` when nobody recorded it.

When the row holds a case under review without an approval, the newest one SHALL be open below the table with the dates, the
plan data and the rewards that the 審議平台 holds. `還沒有這個案件的…` (the city has nothing) and `未讀取` (nobody asked) are two
different texts. The cards of the approved case SHALL stay as they are.

#### Scenario: The two sources differ

- **WHEN** the list says 事業計畫階段─業已提出申請審查 and the platform says 事業計畫階段─實施者自行撤回
- **THEN** both texts show with their source, the application stays under 審議中, and the list row has the warning
  ⚠ 平台記載撤回

#### Scenario: The platform opens another case

- **WHEN** the platform holds another case under the number of the application
- **THEN** the page says so and shows no data of that case

### Requirement: The page names what is not certain

The viewer SHALL show a mark or a note for each of these, and SHALL NOT join, move or correct anything: a number that is
printed for two cases, a number that the city printed wrongly, the same name under two numbers, two applications that may be
one, two units that may be one, a changed applicant, a case that a person must place (with the possible projects), and an
approval date of the platform for a case that the list shows as under review. An applicant, a place, a date or a status that
the city does not print SHALL show as `—` or as not recorded.

A drawn case that belongs to another row SHALL link to that row. A drawn case that the city's page does not print SHALL say
so, in the column of that page only. Without the application file the page cannot know this, and SHALL say 未載入.

#### Scenario: A case for a person

- **WHEN** a case fits two projects
- **THEN** its row says 待人工確認 and links both projects, and each project says at its circle that the place is not decided

#### Scenario: A case that two projects draw

- **WHEN** 萬隆段二小段 519 and 623 both draw 09611281, and the application stands in the row of 519
- **THEN** the table of 623 links to the row of 519

### Requirement: A link opens the same application or nothing

Selecting a unit SHALL write `#application=<application_id>` of its newest application, and a project keeps `#project=`. An
application link SHALL open the row that holds the application, also when it has moved into a project. A link that names
nothing on the page SHALL say so, and SHALL NOT open another case. A link to a hidden kind SHALL show that kind.

#### Scenario: The unit was approved since

- **WHEN** a link names an application that a project of the payload now holds
- **THEN** the page opens that project

#### Scenario: The application is not on the page

- **WHEN** a link names an application that neither file holds
- **THEN** the detail says that it was not found, and no row is selected

### Requirement: The page says how old each reading is

The header SHALL name the date of the gazette data and, separately, the time of each reading of the city's pages. A warning
line SHALL show when the application file is missing, when the time of its last confirmation is unknown, and when that time is
36 hours ago or more. The warning SHALL say that the approved projects are not affected.

#### Scenario: The daily file is old

- **WHEN** the last confirmation of the application file is 40 hours ago
- **THEN** a line gives that time and its age, and the list stays usable

### Requirement: The page shows and finds the uid of a project

When the application file names a uid for a project of the payload, the detail SHALL show it beside the title, as a link to `#uid=<uid>` and with a text that says that it is a permanent number of this site. A search text that starts with `u-` SHALL find the project by this uid and by each retired uid that leads to it. Another search text SHALL NOT find a project by a uid, because its random digits would match a part of a case number. The row of the list SHALL NOT show it. A project without a uid SHALL look as it
did before, and no text SHALL say that something is missing. A uid for a project that the payload does not hold SHALL show nowhere.

Without application data the page SHALL show no uid, as `The page without application data` asks.

#### Scenario: A project with a uid

- **WHEN** the file names `u-0123456789` for a project, and the reader opens that project
- **THEN** the uid stands beside the title and links to `#uid=u-0123456789`

#### Scenario: The search

- **WHEN** the reader searches `u-0123456789`
- **THEN** the list holds that project only

#### Scenario: A search for a number

- **WHEN** the reader searches a number that stands in the uid of a project and in no other text of it
- **THEN** the list does not hold that project

#### Scenario: A new project

- **WHEN** a gazette added a project and the file does not name it
- **THEN** its detail shows no uid, and every other part of it is there

#### Scenario: The file is older than the payload

- **WHEN** the file names a `project_id` that the new gazette has renamed
- **THEN** no row shows that uid until the next publication of the file, and no application is lost

#### Scenario: A unit without an approval

- **WHEN** the reader opens a unit that has applications only, and the file names no uid for it
- **THEN** its detail shows no uid

### Requirement: A link with a uid opens the project after its name changed

Selecting a project that has a uid SHALL write `#project=<project_id>&uid=<uid>`, in place of the rule of `history-graph` that writes `#project=<project_id>` alone; the write stays a `replaceState`. A project without a uid keeps `#project=<project_id>`, and so does a unit without a uid keep the link of its newest application. When a link holds a uid, the page SHALL follow a retired uid to the one that holds the
unit now, and SHALL open the project of that uid. When the page knows no project for the uid, it SHALL open the project that the link names by its `project_id`. When both name a project and the two differ, the uid SHALL decide. When neither names one, the page SHALL say so and SHALL NOT open another project.

#### Scenario: A gazette renamed the project

- **WHEN** a reader kept `#project=<old id>&uid=<uid>`, and the file names the new `project_id` for this uid
- **THEN** the project opens under its new name

#### Scenario: Only the uid

- **WHEN** the link is `#uid=<uid>` and the file names a project of the payload for it
- **THEN** that project opens, and its row is in the list

#### Scenario: A retired uid

- **WHEN** the link holds a uid that was merged into another one
- **THEN** the project of the other uid opens

#### Scenario: The page does not know the uid

- **WHEN** the link holds a uid that the file does not name and a `project_id` of the payload
- **THEN** the project of the `project_id` opens

#### Scenario: Nothing is found

- **WHEN** neither the uid nor the `project_id` of the link names a project of the page
- **THEN** the detail says that the project was not found and names the uid, and no row is selected

#### Scenario: An old link

- **WHEN** the link is `#project=<project_id>` without a uid
- **THEN** the project opens as before

#### Scenario: The application file is missing

- **WHEN** the page has no application data and the link is `#project=<project_id>&uid=<uid>`
- **THEN** the project opens by its `project_id`, and the page is the page of the approvals

### Requirement: The page explains its counts

With application data, the page SHALL have a block that is closed at first and that shows how the printed rows of the city become the applications, the projects, the units and the cases under review of the page. The block SHALL open with a mouse, with the keyboard and with a tap.
Every number from the applications down SHALL come from the rows that the page draws. The cases under review SHALL be shown in three parts: those that the gazette already approved, the others in approved projects, and those in units without an approval.
The block SHALL NOT draw a chain that does not add up: it SHALL give both numbers and say that they differ. It SHALL NOT stop the page or change another part of it. Without application data there SHALL be no block.

#### Scenario: The numbers agree with the header

- **WHEN** a reader opens the block
- **THEN** its applications and its cases under review are the numbers of the header, and each line is the sum of its parts

#### Scenario: The file and the page hold different applications

- **WHEN** the file states more applications than it holds
- **THEN** the block names both numbers and draws no chain

#### Scenario: A file without the row counts

- **WHEN** the daily file states no number of printed rows
- **THEN** the block says so, and shows the lines from the applications down

#### Scenario: A gazette is newer than the daily file

- **WHEN** the payload no longer has the project of an application
- **THEN** the block counts the application among the units, as the list shows it, and the chain adds up

#### Scenario: No application data

- **WHEN** the page has the approvals only
- **THEN** there is no block, and the page is the same as before

### Requirement: The page says that a person joined an application

An application that a person joined SHALL show this at its circle in the graph, at its number in the table, and in a note below the graph. The note SHALL say how much of the land was confirmed, both parcel counts, whether the applicant is an implementer of the project,
and that the number is later than the first one of the project when it is. The strength and the applicant are two statements. The words SHALL be 抽查的地號多數相同，筆數相近 for `parcels_most`, 抽查的地號有相同者，但筆數不同，可能是範圍調整 for `parcels_part`, and
只確認案名的地號在本單元內，其他範圍未確認 for `parcel_named`. The notice SHALL NOT depend on the block of the newest case under review, because a closed case has none.

The row of the project SHALL have the mark 含人工併入的申請, and 標記 SHALL have a filter for these applications. A joined application SHALL NOT show 待人工確認 for this reason. A part that the record does not state SHALL be left out, and SHALL NOT show as 0. In a row that is no project of the payload, the page SHALL NOT compare the case with
a project.

#### Scenario: A withdrawn case

- **WHEN** a project holds a withdrawn application that a person joined with `parcel_named`
- **THEN** its circle, its table row and one note say that it was joined by a person, and the note says that only the parcel of the case name was confirmed
- **AND** the row of the project has the mark 含人工併入的申請

#### Scenario: The filter

- **WHEN** the reader selects 人工併入的申請 under 標記
- **THEN** only the projects with such an application show

#### Scenario: A case name without a count

- **WHEN** the case name of a joined application states no parcel count
- **THEN** the note has no sentence about the counts, and no 0筆 is on the page

#### Scenario: The project is gone

- **WHEN** the application file names a project that the payload does not hold any more, and one of its applications was joined
- **THEN** the application has a row of its own without a notice that compares it with 本專案

#### Scenario: No joined application

- **WHEN** no application of the page was joined with a strength
- **THEN** the page is the same as before, except that 標記 names the new filter with the number 0

### Requirement: The page shows, finds and opens a unit by its uid

When the application file names a uid for a unit, the detail SHALL show it beside the title, as for a project, with a text that says that the number stays in principle, also when the unit is approved or the city corrects a case number. Neither this text nor the one of a project SHALL promise more, because a merge of two units retires one number; a link with the retired one still opens. The search by a text that starts with `u-` SHALL find the unit by it, and by each retired uid that leads to it. The row of the list SHALL NOT show it.

Selecting such a unit SHALL write `#application=<id>&uid=<uid>`, with its newest application. When a link holds both, the page SHALL open the row that holds the application, and SHALL follow the uid only when no row holds it. A link that holds only the uid SHALL open the unit, and after its approval the project. A unit without a uid SHALL look and link as before.

#### Scenario: A unit with a uid

- **WHEN** the reader opens a unit for which the file names a uid
- **THEN** the uid stands beside the title, and the address holds the application and the uid

#### Scenario: The number of the application was corrected

- **WHEN** a reader kept `#application=<old id>&uid=<uid>`, and the list does not print that application any more
- **THEN** the unit of the uid opens

#### Scenario: The unit was approved

- **WHEN** a reader kept `#uid=<uid>` of a unit, and the file now names a project for this uid
- **THEN** that project opens

#### Scenario: Neither is known

- **WHEN** the page knows neither the application nor the uid of the link
- **THEN** the detail says that the application was not found, and no row is selected

