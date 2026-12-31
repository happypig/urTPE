## MODIFIED Requirements

### Requirement: The page without application data

The viewer holds application data when the payload states `applications_observed_at`, or when the page has loaded an
application file. Without both, the viewer SHALL show exactly what it showed before this capability: no application
column, filter, mark, note, legend entry or warning, the list in the order of the 編號 of the current approval, the
count `N(+M) 筆`, the title of the page, the cards of the project and the names of the sources.

With application data, this capability holds in place of an older rule at these points only:

- `virtual-milestone-nodes`: the label of an application (the tag 未核定), and the chain between two parts of one unit
- `viewer-graph-layout`: the place of a row without any date
- `history-graph`: the marks and the count of a list row, the link of a unit, the solid circle of an approved 事業概要, and the line and the tooltip of
  建照核發日期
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

## ADDED Requirements

### Requirement: The building licence stands below its date in the graph

With application data, the line below 建照核發日期 in the graph SHALL be the number of the licence from `links.licences`, in place of the case and its 編號. A number SHALL have its day in brackets when
that day is not the date of the city, and only then. Two licences SHALL both show, in the order of their days. Of more than two, the line SHALL show the first one of the city's day, or
the newest when no day agrees, and 「等 N 張」.

The tooltip of the date SHALL name the case that gave the date, with the 編號 of its row when it has one, each licence with its day, and the source 建造執照摘要. The date, its edges and its link
SHALL stay.

A project without a licence number, and every other execution date, SHALL keep the line that `history-graph` describes. The page without application data SHALL NOT change.

#### Scenario: One licence of the same day

- **WHEN** 通化段一小段113 has 建照核發日期 2023/10/17 and the licence 112建字第0240號 of 2023-10-17
- **THEN** the line below the date is 「112建字第0240號」, without a day, and the tooltip names the case

#### Scenario: Another day

- **WHEN** the city states 2020/05/21 and the only licence is 109建字第0188號 of 2020-05-22
- **THEN** the line is 「109建字第0188號（2020/05/22）」

#### Scenario: Two buildings

- **WHEN** 吉林508 has 113建字第0123號 of 2024-06-21 and 114建字第0176號 of 2025-10-15, and the city states 2025/10/15
- **THEN** the line is 「113建字第0123號（2024/06/21）、114建字第0176號」

#### Scenario: Four buildings

- **WHEN** 圓環103-2 has four licences and the city states the day of 107建字第0091號
- **THEN** the line is 「107建字第0091號 等 4 張」, and the tooltip names all four

#### Scenario: No number

- **WHEN** a project has a 建照核發日期 and no `links.licences`
- **THEN** the line names the case and its 編號

#### Scenario: A licence without a date of the city

- **WHEN** the city states no 建照核發日期 for 榮星347, and it has a licence
- **THEN** the graph has no 建照核發日期

#### Scenario: The page without application data

- **WHEN** no application data is loaded
- **THEN** the line names the case and its 編號
