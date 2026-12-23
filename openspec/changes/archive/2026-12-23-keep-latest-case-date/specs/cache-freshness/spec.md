## MODIFIED Requirements

### Requirement: The refresh re-derives the merged milestone projection

After the per-case pass, the refresh SHALL re-derive the project's merged
milestone projection from the cases' own per-case milestones over the project's
case ids, and SHALL write that projection and its per-label source map into the
cache. For each label the projection holds the latest date that one of those cases holds,
whatever the order of the ids (`taipei-implementation-data`, "Emit milestones source map").
The refresh previously rewrote each case's milestones and left the
merged projection as it was, so the two drifted apart: measured on 2026-11-06,
85 of the 719 caches that hold per-case milestones diverged from a merge over
their own case ids, 84 lost or altered a label, 66 carried a conflicting
value, and 14 projects emitted no construction date that a case actually holds
(`松山區-寶清段四小段-599地號等27筆` showed no 建照核准 date while its cache held
`2006/05/12` under case `09303270`).

The re-derivation SHALL project the cases **exactly**: a label whose value no
case carries any more SHALL be dropped from the projection, because the city
withdrew or re-dated it (`士林區-光華段四小段-282地號等2筆`'s 審議通過日期 reads
`2026/09/23` today, not the stored `2026/03/18`). The withdrawn-approval rule
(the per-case conflict rule) still governs the per-case layer and is unchanged
by this requirement.

The re-derivation SHALL NOT displace the implementation layer's dates: those
are added at emission time from the data3 payload, not from the merged
projection.

#### Scenario: A case appended after the merge reaches the projection

- **WHEN** a project's cache holds cases `11011241` and `11011242`, whose merged
  projection says `召開幹事會日期 = 2022/11/15`, and the case id `11508023` is
  appended with `召開幹事會日期 = 2026/10/02`
- **THEN** the refreshed projection holds `召開幹事會日期 = 2026/10/02`
- **AND** the source map names the case that won the label

#### Scenario: An older case appended after the merge moves no date

- **WHEN** a refresh appends a case whose date for a label is earlier than the date the
  projection holds, and the case that holds the projection's date is unchanged
- **THEN** the refreshed projection keeps its date and its source for that label

#### Scenario: A withdrawn label leaves the projection

- **WHEN** a project's merged projection holds `公告公展日期 = 2011/01/10` and no
  case carries that label any more (`大同區-市府段二小段-220-2地號等54筆` shape)
- **THEN** the refreshed projection does not hold `公告公展日期`

#### Scenario: A re-dated label carries the new value

- **WHEN** a project's merged projection holds `審議通過日期 = 2026/03/18` and its
  case now reads `2026/09/23`
- **THEN** the refreshed projection holds `審議通過日期 = 2026/09/23`
- **AND** a case re-dated to an earlier day gives the projection that earlier day, unless
  another case holds a later one: the stored projection is never an input

#### Scenario: A project whose cases did not move keeps its projection

- **WHEN** the cases' per-case milestones are unchanged by the refresh, and the stored
  projection was written under the same rule
- **THEN** the refreshed projection equals the stored one
