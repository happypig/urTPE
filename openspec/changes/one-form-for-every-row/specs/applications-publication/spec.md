## ADDED Requirements

### Requirement: The record names what the platform states about the case

When the lane has an answer that names the same case, the record of an application SHALL carry the 實施者 of the platform as `platform_applicant` and the 位置 as `platform_place`, each only when the platform states one and when it is not the one of the district page. Spaces and the form of a
character SHALL NOT count as a difference. The fields `applicant` and `place` SHALL stay the words of the district page. The record SHALL NOT carry the platform's field for the applicant of a 事業概要 (`app_name`), because it often names a private person.

#### Scenario: Another place

- **WHEN** the district page and the platform print two different places for one case
- **THEN** `place` is the one of the district page and `platform_place` the one of the platform

#### Scenario: The same applicant

- **WHEN** both pages state the same 實施者
- **THEN** the record has no `platform_applicant`

#### Scenario: The platform means another case

- **WHEN** the platform holds another case under the number
- **THEN** the record has neither field

### Requirement: The zones of the newest open case carry their data too

When the newest open case of a row is one zone of a plan, the record of each other open zone of the same plan SHALL carry `detail` too, when the link cache or the lane holds the case. The zones of a plan have the same stage, the same kind of plan and the same name without the zone, and each has
a zone of its own; of two cases of one zone the newer one counts. The lane SHALL NOT ask more questions because of this rule. A zone that nobody asked about SHALL have no `detail`.

#### Scenario: Two zones, and both were read

- **WHEN** 11508022 (A區段) and 11508023 (B區段) are open, and the link cache holds both
- **THEN** both records carry `detail`

#### Scenario: A zone that nobody asked about

- **WHEN** 11502006 (北區) and 11502007 (南區) are open, and only 11502007 was asked
- **THEN** only the record of 11502007 carries `detail`, and the lane asks as many questions as before

#### Scenario: An older open case of another plan

- **WHEN** a project has an open 事業計畫 with the number 11412045 and an open 權利變換計畫 with the number 11412046
- **THEN** only the newest one carries `detail`
