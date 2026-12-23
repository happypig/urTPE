## ADDED Requirements

### Requirement: A record's parcel list holds the parcels of one section

A 地號 cell can name parcels in more than one section. The system SHALL put into the record's parcel list only the parcels
that the cell states under its first section. The parcels of a further section SHALL stay readable in the emitted 地號 cell, and
SHALL NOT be searched, matched or compared as parcels of the first section.

The list SHALL end where the cell names another section directly before a number. The parcel in front of that place SHALL be
kept, with any separator that the city prints there. A bracket that names a 區段 is not a section. The parcel count of the record
SHALL NOT change through this rule.

A rebuild from an emitted payload SHALL apply the same rule to a cell that names more than one section, and SHALL keep every
other parcel list as it was emitted.

#### Scenario: Two sections in one cell

- **WHEN** a cell reads `臺北市中正區中正段一小段446-1地號、臺北市中正區中正段三小段21、21-1、…地號等40筆土地`
- **THEN** the parcel list is 446-1

#### Scenario: The parcel at the joint

- **WHEN** a cell reads `…549-5、550-2及康寧段四小段11、15…`, `…261、262地號及碧湖段一小段297-6…` or `…563、564，南港區南港段四小段474-1…`
- **THEN** the list ends with 550-2, 262 or 564

#### Scenario: The same number in both sections

- **WHEN** a cell holds 545 in 玉成段三小段 and 545 in 南港段四小段
- **THEN** the list holds 545 once, as a parcel of 玉成段三小段

#### Scenario: A 區段 label in the list

- **WHEN** a cell reads `懷生段二小段16、17-1、17-5(B區段)、44、45、45-2(A區段)地號等6筆土地`
- **THEN** the list holds all six parcels

#### Scenario: A permit of the same number in the first section

- **WHEN** a building permit sits on 中正段一小段 21 and the unit holds 21 in 中正段三小段
- **THEN** the permit is not attached to the unit

#### Scenario: A rebuild from an older payload

- **WHEN** the payload holds the parcels of both sections in one list and is rebuilt without a new gazette
- **THEN** the emitted list holds the parcels of the first section only
- **AND** the list of a cell with one section is emitted as it was

## MODIFIED Requirements

### Requirement: Repair a single-parcel 地號 cell that contradicts its own 案名

When the 案名 declares exactly 1 筆 and names its exact parcel, and the 地號
cell yields exactly one parcel token that differs from the named parcel, the
system SHALL set the record's parcel set to the named parcel. The system
SHALL record the repair in `auto_fixes` (`地號欄單筆地號與案名矛盾→依案名`)
and SHALL flag the record quoting the printed cell. Cells yielding more than
one token (merge histories), cells that name parcels in more than one section,
cells agreeing with the 案名, and multi-count 案名 SHALL NOT be repaired. The rule runs offline at
parse time; no network request participates in the decision.

#### Scenario: The 615 row's parcels follow the 案名

- **WHEN** a record's 案名 is `擬訂臺北市內湖區文德段二小段615地號1筆土地都市更新事業計畫案` and its 地號 cell is `臺北市內湖區文德段二小段 1 地號1筆土地`
- **THEN** the record exposes parcels `{615}` and `first_parcel = 615`
- **AND** `auto_fixes` carries `地號欄單筆地號與案名矛盾→依案名`
- **AND** a review flag quotes the printed cell

#### Scenario: A cross-section list is untouched

- **WHEN** a record's 案名 declares 1 筆 on 446-1 but its cell lists 40 parcels across two sections (recno 269 shape)
- **THEN** the record exposes the parcels of its own section, `{446-1}`
- **AND** no repair flag or auto_fix is added

#### Scenario: A merge-history cell is untouched

- **WHEN** a record's 案名 declares `518地號1筆(原15筆)` and its cell lists the 14 absorbed parcels (recno 957 shape)
- **THEN** the cell's parcel list is emitted as published

#### Scenario: An agreeing cell gains nothing

- **WHEN** a single-count 案名 names parcel X and the cell's single token is X
- **THEN** no auto_fix and no flag are added

#### Scenario: A multi-count 案名 is untouched

- **WHEN** the 案名 declares 等N筆 with N > 1 and the cell's first token differs from the named parcel
- **THEN** the parcels are emitted as parsed from the cell
