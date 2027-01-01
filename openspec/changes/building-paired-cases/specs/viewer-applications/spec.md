## MODIFIED Requirements

### Requirement: The number of the licence stands below its date in the graph

With application data, the line below 建照核發日期 in the graph SHALL be the number of the building licence from `links.licences`, and the line below 使照核發日期 SHALL be the number of the use permit
from `links.permit`, both in the same place and the same style. The text of 使照核發日期 itself SHALL be the date only. A number SHALL have its day in brackets when that day is not the date above it, and only
then. Two building licences SHALL both show, in the order of their days. Of more than two, the line SHALL show the first one of the city's day, or the newest when no day agrees, and 「等 N 張」.

The line below 使照核發日期 SHALL render the project's own use permits from `links.permit.permits` — each record a number with its day — exactly as the line below 建照核發日期 renders `links.licences`:
two own use permits SHALL both show, in the order of their days, and of more than two the line SHALL show the first one of the city's day, or the newest when no day agrees, and 「等 N 張」. The page SHALL
read a list of plain numbers as a record list, and the number that names the witness SHALL carry the witness's day, so a payload of an earlier run does not break the page.

When `links.buildings` stands (board step 40), the three construction rows SHALL read the dates of the rule from the records, and each building SHALL show below each row. The 建照核發日期 row SHALL show the
earliest licence day, the 開工日期 row the earliest start of the building records and of the city cases, and the 使照核發日期 row the latest use permit day — and only then, when every building holds a permit;
while one building is open, the row shows no date. Below each row, one line per building, in the order of their licence days: the licence below 建照核發日期, its start below 開工日期, and its use permit with
its day below 使照核發日期. A building without a use permit SHALL show 「使照尚未取得」 there. The line of a building that no zone pairs with SHALL show under no zone, as its own line. Where the site area pairs
a building with one area of the unit, the lines SHALL stand under one column per zone (A區, B區), the zone of the row's date above them; units with one zone SHALL show the lines as `棟1` to `棟N`. A unit whose
payload holds no `links.buildings` SHALL keep the lines of the paragraphs above: the licences, the permits, and the city dates. The 執照尚未上傳 rule keeps its 100-day limit on both fallback shapes. When a
source backs the rule date — the city's `milestones_source`, or the implementation record, whenever the rule date equals the city value (the comparison normalised: the files give ISO, the page gives
slash-western) — the tooltip of the row SHALL keep 「日期取自案…」 and the graph SHALL draw the edge from the node that anchors that case (O32, board step 42 part 1). A rule date that the city value does not
back SHALL name the case of the building that supplies the row's date — the building whose own day, start or permit the row shows, through the `cases` of its record (board step 42 part 2): the tooltip SHALL
say 「日期取自案…」 naming every paired case, with the 編號 of the node that anchors the first of them, and the graph SHALL draw the edge from that node. A supplying building without `cases` SHALL name no
case and SHALL draw no edge: the buildings below the row carry the numbers.

No execution date SHALL have a line with the case or the 編號. Below 建照核發日期 or 使照核發日期 without a number the line SHALL be 「執照尚未上傳」 when
the date is at most 100 days before the generation of the payload. An older date without a number SHALL have no line, and its tooltip SHALL say that the licence is not matched yet. The tooltip of a date SHALL name the case that gave it, with the 編號 of
its row when it has one, each own use permit with its day, and the source 建造執照摘要 or 使用執照摘要. When several own use permits fit, the tooltip SHALL name each with its day; the word 無法確定 SHALL NOT show, and the numbers SHALL show. The date, its edges and its link SHALL stay. The page without application data SHALL NOT change.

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

- **WHEN** 敦化段四小段363-1 has 使照核發日期 2025/04/29 and the own use permits 114使字第0058號 of 2025-04-29 and 114使字第0062號 of 2025-05-06
- **THEN** the date reads 「使照核發日期：2025/04/29」 and the line below it is 「114使字第0058號、114使字第0062號（2025/05/06）」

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

- **WHEN** a project's own use permits are three, two of them share the city's day, and no 開工 date decides (萬隆463: 099使字第0375號 and 099使字第0376號 of 2010-11-04, 099使字第0378號 of 2010-11-05)
- **THEN** the line below 使照核發日期 is 「099使字第0375號 等 3 張」
- **AND** the tooltip names each with its day, and no text says 無法確定

#### Scenario: A licence without a date of the city

- **WHEN** the city states no 建照核發日期 for 榮星347, and it has a licence
- **THEN** the graph has no 建照核發日期

#### Scenario: The page without application data

- **WHEN** no application data is loaded
- **THEN** the lines name the case and its 編號, and the number of the use permit stands beside its date

#### Scenario: Two permits of one licence both show

- **WHEN** a project holds two own use permits that name one licence (奇岩13: 101使字第0158號 of 2012-06-08 and 103使字第0151號 of 2014-06-19), and the city states 使照核發日期 2014/06/19
- **THEN** the line below the date is 「101使字第0158號（2012/06/08）、103使字第0151號」
- **AND** the tooltip names both permits with their days

#### Scenario: The permit of another building no longer stands alone

- **WHEN** 懷生931 holds three own use permits — 104使字第8588號 of 2015-05-22, 105使字第0011號 of 2016-01-11 and 105使字第0086號 of 2016-05-17 — and the city states 2016/05/17
- **THEN** the line below the date is 「105使字第0086號 等 3 張」
- **AND** the tooltip names all three with their days and the source 使用執照摘要

#### Scenario: The rule date the city value backs

- **WHEN** a project holds buildings whose earliest licence day equals the city's 建照核發日期, and `milestones_source` names the case that gave it
- **THEN** the tooltip of the 建照核發日期 row keeps 「日期取自案…」, and the edge from the node that anchors the case draws

#### Scenario: The rule date that moved, and the supplying building pairs with no case

- **WHEN** the rule date differs from the city value and the supplying building pairs with no case (玉成166: the licence 110建字第0360號 of 13,079 m²)
- **THEN** the row names no case and draws no edge; the buildings below the row carry the numbers

#### Scenario: The moved rule date names the supplying building's round

- **WHEN** 木柵623's 建照核發日期 rule date is 2022-02-17, the city states 2024/11/08, and the supplying building 111建字第0057號 pairs with the cases 09907222 and 11509004
- **THEN** the tooltip of the row says 日期取自案09907222、案11509004·編號848, and the edge from the node that anchors 09907222 draws

#### Scenario: The rule dates of a two-building unit

- **WHEN** 大龍265 holds `links.buildings` with starts 2022-04-27 and 2022-06-14, licence days 2021-12-20 and 2022-01-04, permit days 2026-11-20 and 2026-04-24, and every building holds a permit
- **THEN** 建照核發日期 reads 2021-12-20, 開工日期 reads 2022-04-27, and 使照核發日期 reads 2026-11-20
- **AND** the row 建照核發日期 shows one line per building with its licence, and the row 使照核發日期 one line per building with its permit

#### Scenario: Two buildings of one zone

- **WHEN** 圓環103-2 holds four building records with no zone, licence days 2017-11-27 to 2018-05-23, and three use permits
- **THEN** the 建照核發日期 row reads 2017-11-27 and shows four lines, 棟1 to 棟4
- **AND** the 使照核發日期 row shows no date and three permit lines, and 棟4 shows 「使照尚未取得」

#### Scenario: Two zones in columns

- **WHEN** 大龍265 pairs each building with one area, A區 and B區
- **THEN** the three rows show one column per zone, each with its own date above its building lines
- **AND** the row 使照核發日期 shows 2026-11-20 over A區 and 2026-04-24 over B區

#### Scenario: A building that no zone pairs with

- **WHEN** 萬隆463's licence 095建字第0022號 pairs with no case, and two buildings pair with A區 and C區
- **THEN** the unpaired building shows as its own line under no zone column
- **AND** nothing is guessed about its zone

#### Scenario: A unit without the building list keeps the city dates

- **WHEN** a payload holds no `links.buildings`
- **THEN** the three rows read `milestones_taipei` as before, and the lines are the ones of the licences and the permits
