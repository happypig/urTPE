## ADDED Requirements

### Requirement: A permit witness is of a building licensed after the project's approval

The system SHALL accept a use permit as a candidate witness of a project only when both hold:

1. its 發照日期 is not earlier than the project's first approval, the earliest gazette date of its records;
2. the year of its building licence (原核發執照) is not earlier than the year of the first approval, nor than the year of the
   earlier of the city's 建照核發日期 and 開工日期, where the city states one.

A permit record that states no licence year SHALL be judged by the first condition alone. The system SHALL apply the test before
it compares the parcel overlap, so a permit of an earlier building SHALL NOT displace the project's own. The test SHALL NOT read
the 使照 date of either portal. When no candidate is left, the project SHALL carry no permit.

The 使照 disagreement flag SHALL be derived again at each emission. A flag of an earlier emission that does not hold any more
SHALL NOT stay on a record.

#### Scenario: The permit of the building that was demolished

- **WHEN** the only permit on a project's parcels is of 2005-07-15 and its first approval is of 2018-11-06 (康寧430-48)
- **THEN** the project carries no `links.permit`

#### Scenario: An old building covers more of the parcels

- **WHEN** a permit of 2006 lies on two parcels of a project approved in 2013, and a permit of 2017 with a licence of 2014 lies on one (辛亥518)
- **THEN** `links.permit` names the permit of 2017

#### Scenario: A neighbour's building finished after the approval

- **WHEN** a permit is dated after a project's first approval and its building licence is of an earlier year than that approval
- **THEN** the permit is not a candidate

#### Scenario: A licence older than the project's own

- **WHEN** a project approved in 2015 got its building licence in 2022, and a permit of 2025 has a licence of an earlier year than 2022 (辛亥524)
- **THEN** the permit is not a candidate

#### Scenario: A building licence that the city changed later

- **WHEN** the city's 建照核發日期 is of 2024 and its 開工日期 is of 2022, and the permit's licence is of 2022 (木柵623)
- **THEN** the permit is a candidate

#### Scenario: An old construction date in the permit record

- **WHEN** a permit states a 開工日期 of 2012 and a licence of 2016 for a project approved in 2015 (華興286)
- **THEN** the permit is a candidate

#### Scenario: A flag that named the permit of an earlier building

- **WHEN** a payload carries a disagreement flag that names a permit, and the permit is not a candidate any more
- **THEN** a rebuild emits the flag that holds now, and not the old one

#### Scenario: The 使照 date does not take part

- **WHEN** a permit passes both conditions and differs from both portals' 使照 dates
- **THEN** it stays a candidate and the disagreement flag names it
