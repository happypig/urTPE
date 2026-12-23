## ADDED Requirements

### Requirement: The part label of a case name separates the cases of one approval

The system SHALL read the part label of a case from the text after the last 案 of its name, whatever words the city
uses, when that text starts with a dash or a bracket. A note is not a part label: a bracket about a 圖冊, a bracket with
原 (a former count or parcel), and 核定公告. When the tail holds no label, the system SHALL look for the area suffix
inside the name (`-A區`, `(A區段)`), as before.

When two or more live cases match a gazette row in the same name tier and each has a distinct, non-empty label, the row
is one approval in parts and the cases SHALL bind to it together. When at least one of these cases was approved on the
row's date, only the cases that were approved on that date SHALL bind. When two of the cases have the same label, or one
has none, none SHALL bind, and the row keeps its flag.

#### Scenario: Cases labelled by building bind to one row
- **WHEN** 編號 2 (成功段三小段3, 2026-12-15) matches 11505036 `(成功段區域住宅棟)`, 11505037 `(臨沂段區域)` and
  11505038 `(成功段區域辦公棟)`, all approved on 2026-12-15
- **THEN** the three case ids bind to the row, and the flag 節點未能對應平台案件 goes
- **AND** none of them is an orphan node

#### Scenario: Cases of one 區段 on different 基地 bind to one row
- **WHEN** 編號 10 (木柵段三小段623, 2026-11-12) matches cases whose names end in `(甲區段)(A1基地)`, `(甲區段)A2基地`
  and `(甲區段)B基地`
- **THEN** the three labels are distinct and the three case ids bind to the row

#### Scenario: A note is not a part
- **WHEN** a case name ends in `(含釐正圖冊)`, `(釐正權利變換結果圖冊)`, `(原468地號等58筆)` or `核定公告_`
- **THEN** the case has no part label from that text

#### Scenario: A part that was approved on another day stays out
- **WHEN** three cases of a row were approved on its date and a fourth case of the same stage, with another label, is under review
- **THEN** the three bind and the fourth does not

### Requirement: A count is not a parcel in a case name

When the system tests whether a case name names a parcel, a number that follows 等 or that stands before 筆 (also through
a bracket, as in `等12(原13)筆`) SHALL NOT count as that parcel.

#### Scenario: A neighbour with the unit's count is refused
- **WHEN** 雅祥段一小段6 owns a parcel 21 and declares 21 parcels, and a case is named `…雅祥段一小段228-5地號等21筆土地…`
- **THEN** the case does not belong to the unit
