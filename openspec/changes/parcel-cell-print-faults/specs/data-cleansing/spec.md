## ADDED Requirements

### Requirement: A blank between two numbers of a 地號 cell is read by their order

The city prints blanks inside its 地號 cells, and most of them mean nothing. The system SHALL NOT join two numbers into one parcel
because a blank stands between them. It SHALL read such a place by the order of the two parcel numbers, the part in front of the hyphen:

- the second number is larger: two parcels;
- the second number is the same and the first one has no hyphen: one parcel, the second print, because the city printed its start twice;
- the second number is smaller: the city lost a hyphen. Neither print SHALL become a parcel of the unit, and the number SHALL NOT be
  repaired by inference.

A blank beside a hyphen SHALL NOT separate: the parcel goes on behind it.

A rebuild from an emitted payload SHALL keep the list of a cell with one section as it was emitted.

#### Scenario: The start of a parcel is printed twice

- **WHEN** a cell reads `…296 -1、297 -1、298 298-1、377、…`
- **THEN** the parcel list holds 298-1, and neither 298298-1 nor 298

#### Scenario: A whole parcel is printed twice

- **WHEN** a cell reads `…、813 、814 814、 815 、816 、…`
- **THEN** the parcel list holds 814 once, and no 814814

#### Scenario: A separator is lost

- **WHEN** a cell reads `…161、162、163 164、165地號等22筆土地`
- **THEN** the parcel list holds 163 and 164, and no 163164

#### Scenario: A blank beside a hyphen

- **WHEN** a cell reads `…573-4、573-5、 573 -6、573 -7、574、…`
- **THEN** the parcel list holds 573-6 and 573-7, and neither 6 nor 7

#### Scenario: A hyphen is lost

- **WHEN** a cell reads `…680-5、680-10、680 11、680 12地號等79筆土地`
- **THEN** the parcel list ends with 680-10, and holds none of 68011, 68012, 11 and 12

#### Scenario: A rebuild of a cell with two sections

- **WHEN** the first section of a two-section cell reads `…360 、 361 、361 361-1、361 -3…`
- **THEN** a rebuild without a new gazette gives 360, 361, 361-1 and 361-3

### Requirement: The closing phrase of a 地號 cell takes no parcel away

The system SHALL take the closing phrase off the last parcel of a 地號 cell in every form that the city prints: with or without 地,
號, 等, 共 and 筆, with blanks inside, printed twice, or cut after its first character. The last parcel SHALL be in the record's
parcel list, and no count of a closing phrase SHALL become a parcel. A record whose cell gives a parcel list SHALL NOT carry the
review flag for a missing list. The parcel count of the record SHALL NOT change through this rule.

#### Scenario: 地 is absent

- **WHEN** a cell reads `…、381、382及383-3 號等26筆土地`
- **THEN** the parcel list ends with 382 and 383-3

#### Scenario: 筆 is absent

- **WHEN** a cell reads `…、914、915、916 地號等22土地`
- **THEN** the parcel list ends with 916, and holds no 22

#### Scenario: 共, or no 地號 at all

- **WHEN** a cell reads `…、767、768 地號等共 57筆土地` or `…、709 -1、713 -1等 40筆土地`
- **THEN** the parcel list ends with 768 or 713-1

#### Scenario: The phrase is printed twice

- **WHEN** a cell reads `…、 88、89 地號等 地號等 24 筆土地`
- **THEN** the parcel list ends with 89

#### Scenario: A cell with one parcel

- **WHEN** a cell reads `臺北市中山區中山段二小段 202 等 1 筆土地`
- **THEN** the parcel list is 202
- **AND** the record carries no review flag for a missing list
