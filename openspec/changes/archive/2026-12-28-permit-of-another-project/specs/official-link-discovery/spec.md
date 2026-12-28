## ADDED Requirements

### Requirement: A later building's permit belongs to the project that holds more of its parcels

The system SHALL NOT accept a use permit as a candidate witness of a project when both hold:

1. another project holds strictly more of the permit's parcels than this project does;
2. the year of the permit's building licence (原核發執照) is later than the year of the later of the city's 建照核發日期 and 開工日期 of this project.

When the city states neither date, or the permit states no licence year, the second condition does not hold and the permit SHALL stay a candidate.

What another project holds SHALL be counted from its gazette parcels, for a 建字 permit that fits the first approval of that project. The count SHALL NOT read the city's dates of the other project, and it SHALL include a project that link discovery did not reach.

The system SHALL apply the test before it compares the parcel overlap. The result SHALL NOT depend on the order of the projects. The test SHALL NOT read the 使照 date of either portal. When no candidate is left, the project SHALL carry no permit.

#### Scenario: The permit of the neighbour that got the land

- **WHEN** a permit with a licence of 2017 lies on 26 parcels, one project holds all 26 (福和10-1), and another project holds 8 of them and got its licence and its construction start in 2012 (福和165)
- **THEN** the project with 8 parcels carries no `links.permit`
- **AND** the project with 26 parcels carries the permit

#### Scenario: A gazette splits one unit into two projects

- **WHEN** two projects hold 22 and 20 parcels of one permit with a licence of 2018, and the city states a licence of 2018 for both (萬隆519 and 萬隆623)
- **THEN** both projects carry the permit

#### Scenario: A building licence that the city changed later

- **WHEN** the city states a 開工日期 of 2022 and a 建照核發日期 of 2024, the permit's licence is of 2023, and another project holds more of its parcels
- **THEN** the permit stays a candidate

#### Scenario: A fact is missing

- **WHEN** another project holds more of the parcels, and the city states no construction date for this project, or the permit states no licence year
- **THEN** the permit stays a candidate

#### Scenario: Two projects hold the same number of parcels

- **WHEN** two projects hold 5 parcels each of a permit with a licence of a later year
- **THEN** the permit stays a candidate for both

#### Scenario: Link discovery did not reach the neighbour

- **WHEN** the project that holds all parcels of the permit has no discovery result
- **THEN** its parcels still count, and the permit is not a candidate for the project with fewer parcels and an older licence

#### Scenario: The neighbour's permit covers more of the land than the project's own

- **WHEN** a neighbour's permit lies on two parcels of a project and is refused, and the project's own permit lies on one
- **THEN** `links.permit` names the project's own permit

#### Scenario: A disagreement flag that named the neighbour's permit

- **WHEN** a payload carries a disagreement flag that names a permit, and the permit is not a candidate any more
- **THEN** a rebuild emits the flag that holds now, and not the old one
