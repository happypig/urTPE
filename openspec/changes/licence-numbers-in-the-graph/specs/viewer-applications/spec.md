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
