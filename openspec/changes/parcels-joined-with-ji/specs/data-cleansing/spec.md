## ADDED Requirements

### Requirement: Parcels that a 地號 cell joins with 及 are in the parcel list

The city writes 及 between the last two parcels of many 地號 cells. The system SHALL read 及 between two parcels as a separator,
in the same way as `、`, so that each of the two parcels is in the record's parcel list. This SHALL also hold when the cell
prints a `、` beside the 及, or 地號 after each parcel.

A 及 inside parentheses SHALL separate nothing, also when the closing parenthesis is absent: no number of a remark may become a
parcel of the unit. A 及 in front of another section SHALL end the list, as the requirement on the parcels of one section says.

The parcel count and the section of the record SHALL NOT change through this rule, and a first parcel that the 案名 names SHALL
stay the first parcel. A record whose cell gives a parcel list SHALL NOT carry the review flag for a missing list.

A rebuild from an emitted payload SHALL keep the list of a cell with one section as it was emitted.

#### Scenario: The last two parcels are joined

- **WHEN** a cell reads `臺北市大安區學府段一小段 516、543、546 及 546-1地號等4筆土地`
- **THEN** the parcel list is 516, 543, 546, 546-1

#### Scenario: A comma stands in front of 及

- **WHEN** a cell reads `臺北市中山區中山段一小段 614、615、616、617、618、及 620 地號等6筆土地`
- **THEN** the parcel list ends with 618 and 620

#### Scenario: Each parcel has its own 地號

- **WHEN** a cell reads `臺北市南港區南港段一小段531-4地號及537地號等2筆土地`
- **THEN** the parcel list is 531-4, 537

#### Scenario: The cell holds nothing but the pair

- **WHEN** a cell reads `臺北市信義區犁和段三小段 302 及 303 地號等2筆土地`
- **THEN** the parcel list is 302, 303
- **AND** the record carries no review flag for a missing list

#### Scenario: A remark in parentheses

- **WHEN** a cell reads `…95、96地號等23筆土地(現況整併為68及92地號等2筆)`, or a remark with 及 stands between two parcels
- **THEN** the remark adds no parcel to the list

#### Scenario: Another section follows

- **WHEN** a cell reads `…430-48、549-5、550-2 及康寧段四小段 11、15、37 地號等66 筆土地`
- **THEN** the list ends with 550-2

#### Scenario: A rebuild without a new gazette

- **WHEN** the payload holds the list 302 for the cell `…302及303地號等2筆土地` and is rebuilt without a new gazette
- **THEN** the emitted list is 302, and an ingest of the gazette gives 302, 303
