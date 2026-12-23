## ADDED Requirements

### Requirement: An application that is not approved supplies a card last

A case whose status is 審查中, 自行撤回, 已駁回, 已失效 or 已撤銷 SHALL supply the project's `implementation` object, its construction dates or its `rewards` object only when no other case of the project has a non-empty payload of that kind. The rule SHALL be applied to each object on its own. Among the cases that may supply it, the payload with the most fields SHALL win, as before. A case without a status SHALL rank with the approved cases, and a 無 case SHALL supply nothing, as before.

The rule SHALL apply even when the remaining payload is smaller. The conflict flags SHALL still name the disagreeing values of a case that supplies nothing.

#### Scenario: An application under review does not replace the approved rewards
- **WHEN** 文德段二小段232 holds `11511010` (審查中) with 24 reward fields and F 1,104.19, and `10311011` (施工中) with 20 fields and F 4,965.93
- **THEN** the emitted rewards come from `10311011`, with F 4,965.93
- **AND** a flag names the other value of F

#### Scenario: A withdrawn application does not outrank a case without a status
- **WHEN** 文林段四小段176 holds `11106281` (自行撤回) with 26 reward fields and `10601041`, which has no status, with 20
- **THEN** the emitted rewards come from `10601041`

#### Scenario: Only the application has figures
- **WHEN** a project's approved case has an empty rewards payload and its application under review has a filled one
- **THEN** the rewards come from the application

#### Scenario: Each card on its own
- **WHEN** the approved case has rewards and no execution data, and the application under review has both
- **THEN** the rewards come from the approved case and the execution data from the application

#### Scenario: A short answer of the approved case stands
- **WHEN** the approved case has one execution field and the application under review has 28
- **THEN** the execution data come from the approved case

#### Scenario: A rejected plan case supplies no construction date
- **WHEN** a rejected 擬訂 case and an approved 擬訂 case both hold 開工日期, with different values
- **THEN** the project shows the date of the approved case, and that case is its source
