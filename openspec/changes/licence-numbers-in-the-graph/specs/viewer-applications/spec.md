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
  an execution date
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

### Requirement: The number of the licence stands below its date in the graph

With application data, the line below 建照核發日期 in the graph SHALL be the number of the building licence from `links.licences`, and the line below 使照核發日期 SHALL be the number of the use permit
from `links.permit`, both in the same place and the same style. The text of 使照核發日期 itself SHALL be the date only. A number SHALL have its day in brackets when that day is not the date above it, and only
then. Two building licences SHALL both show, in the order of their days. Of more than two, the line SHALL show the first one of the city's day, or the newest when no day agrees, and 「等 N 張」.

No execution date SHALL have a line with the case or the 編號. So 開工日期 has no line. Below 建照核發日期 or 使照核發日期 without a number the line SHALL be 「執照尚未上傳」 when
the date is at most 100 days before the generation of the payload. An older date without a number SHALL have no line, and its tooltip SHALL say that the licence is not matched yet. The tooltip of a date SHALL name the case that gave it, with the 編號 of
its row when it has one, each licence with its day, and the source 建造執照摘要 or 使用執照摘要. When several use permits fit and none can be chosen, the tooltip SHALL name them as 無法確定, and no number SHALL show.
The date, its edges and its link SHALL stay. The page without application data SHALL NOT change.

#### Scenario: One licence of the same day

- **WHEN** 通化段一小段113 has 建照核發日期 2023/10/17 and the licence 112建字第0240號 of 2023-10-17
- **THEN** the line below the date is 「112建字第0240號」, without a day, and the tooltip names the case

#### Scenario: A licence of another day

- **WHEN** the city states 2020/05/21 and the only licence is 109建字第0188號 of 2020-05-22
- **THEN** the line is 「109建字第0188號（2020/05/22）」

#### Scenario: Two buildings

- **WHEN** 敦化段四小段363-1 has 111建字第0042號 of 2022-01-26 and 111建字第0055號 of 2022-02-15, and the city states 2022/02/15
- **THEN** the line is 「111建字第0042號（2022/01/26）、111建字第0055號」

#### Scenario: Four buildings

- **WHEN** 圓環103-2 has four licences and the city states the day of 107建字第0091號
- **THEN** the line is 「107建字第0091號 等 4 張」, and the tooltip names all four

#### Scenario: The use permit

- **WHEN** 敦化段四小段363-1 has 使照核發日期 2025/04/29 and the use permit 114使字第0058號 of 2025-04-29
- **THEN** the date reads 「使照核發日期：2025/04/29」 and the line below it is 「114使字第0058號」

#### Scenario: The start of the construction

- **WHEN** a project has a 開工日期
- **THEN** no text stands below it, and its tooltip names the case

#### Scenario: A new date without a number

- **WHEN** the city states 使照核發日期 2026/12/01, the payload is of 2026-12-31, and no use permit is found
- **THEN** the line below the date is 「執照尚未上傳」

#### Scenario: An old date without a number

- **WHEN** the city states 使照核發日期 2016/03/22 and the payload of 2026-12-31 holds no use permit
- **THEN** no line stands below the date, and the tooltip says 尚未對應到建管處的使用執照

#### Scenario: A use permit that cannot be chosen

- **WHEN** `links.permit` of a project is `ambiguous`
- **THEN** no number stands below 使照核發日期, and the tooltip names the candidates

#### Scenario: A licence without a date of the city

- **WHEN** the city states no 建照核發日期 for 榮星347, and it has a licence
- **THEN** the graph has no 建照核發日期

#### Scenario: The page without application data

- **WHEN** no application data is loaded
- **THEN** the lines name the case and its 編號, and the number of the use permit stands beside its date
