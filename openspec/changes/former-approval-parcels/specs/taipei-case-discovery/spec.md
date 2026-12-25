## MODIFIED Requirements

### Requirement: A unit's own parcels include the former parcels its name states

The list of a unit's own parcels SHALL hold the parcels of its latest approval's 地號 cell, the first parcel first, and after them the former parcels that the 案名 of that approval states after 原 (`(原519地號等23筆)`, `274地號(原215-2地號)`). A former parcel SHALL be added only when the section in force at that place of the name is the unit's own section. A count after 原 (`(原35筆)`) SHALL NOT be read as a parcel, and a parcel SHALL NOT be listed twice.

The list SHALL then hold the **first parcel** of each earlier approval of the unit, because the city names a case by the first parcel that the unit had at that time and does not rename it. Such a parcel SHALL be added only when that approval lies in the unit's own section and its own 地號 cell holds the parcel. No other parcel of an earlier approval SHALL be added: a parcel that left the unit can be the first parcel of a neighbour today. A node that is no approval of the gazette SHALL NOT add a parcel. The order of these parcels SHALL NOT depend on the order of the records.

Every rule and every search that uses the unit's own parcels SHALL use this list. The count rule SHALL apply to a former parcel, and to the first parcel of an earlier approval, as it does to any other own parcel. The first-parcel search SHALL NOT change.

#### Scenario: A unit renamed after a parcel merger
- **WHEN** the latest 案名 of a unit in 萬隆段二小段 reads `461地號1筆…(原468地號等58筆)` and its 地號 cell holds 461 only
- **THEN** the unit's own parcels are 461 and 468
- **AND** the city's case `…468地號等58筆…` passes the unit rule, because 58 is one of the unit's counts

#### Scenario: A former parcel of another section
- **WHEN** a unit in 中正段一小段 is named `中正段一小段44地號1筆(原5筆)及臨沂段二小段227地號等3筆(原224-1地號等18筆)`
- **THEN** 224-1 is not added to its own parcels

#### Scenario: A count is not a parcel
- **WHEN** a 案名 reads `689地號(原726地號)等40筆(原35筆)`
- **THEN** 726 is a former parcel and 35 is not

#### Scenario: A former parcel with a foreign count
- **WHEN** a case names the unit's section, a former parcel of the unit, and a count that the unit never had
- **THEN** the case is refused, as for any other own parcel

#### Scenario: A unit that an earlier approval names by another first parcel
- **WHEN** a unit in 犁和段一小段 was approved in 2009 as `165地號等20筆`, with 165 in its 地號 cell, and its latest approval reads `102地號等3筆` with the cell 102, 159, 161
- **THEN** the unit's own parcels are 102, 159, 161 and 165
- **AND** the city's case `…165地號等20筆…` passes the unit rule, because 20 is one of the unit's counts

#### Scenario: A parcel that left the unit
- **WHEN** the approval of 福和段一小段 165地號等26筆 of 2007 holds the parcel 10-1 in its 地號 cell, the latest approval does not, and 10-1地號等26筆 is another unit today
- **THEN** 10-1 is not one of the own parcels of the unit 165
- **AND** the case `…10-1地號等26筆…` is refused for it, although 26 is one of its counts

#### Scenario: A misprinted first parcel
- **WHEN** an earlier 案名 reads `木柵段三小段385地號等5筆` and the 地號 cell of the same row holds 389, 390, 391, 398 and 412
- **THEN** 385 is not added
