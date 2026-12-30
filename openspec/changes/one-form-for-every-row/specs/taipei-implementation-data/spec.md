## ADDED Requirements

### Requirement: The current approval carries the rewards of its own cases

The node of the current approval SHALL carry an optional `rewards_by_case`: for each case that is anchored to it, and for each case
of `implementation_by_area` of the project, the non-empty fourth.ashx payload of that case, with its `case_id`. The second part is
for a split unit whose newest case of an area stands on an older row, because the page shows the same columns in all cards. No other
node SHALL carry the field. A current approval without such a payload SHALL carry no field.

The field SHALL be assigned from the cache on every run that reads it, also on a rebuild from the emitted payload, so that
neither an old value nor the value of a former current approval stays. A project without a discovery result, or whose result
names a failed request, keeps what the payload holds. A rebuild without a link run SHALL keep the field as it was emitted.
The project object `rewards` does not change, and `schema_version` stays.

#### Scenario: The rewards of the project come from another case
- **WHEN** the project object `rewards` comes from a case under review, and the case of the current approval has rewards of its own
- **THEN** `rewards_by_case` of the current node holds the rewards of the approved case only, and `rewards` is as before

#### Scenario: One row of the gazette for two cases
- **WHEN** the current approval stands for two cases, and both have rewards
- **THEN** `rewards_by_case` holds both, each under its case number

#### Scenario: An area has its newest case on an older row
- **WHEN** the current approval stands for the case of area B, and `implementation_by_area` names an older case for area A
- **THEN** `rewards_by_case` of the current node holds the rewards of both cases, and the older node carries no field

#### Scenario: A new approval becomes the current one
- **WHEN** a payload holds the field on an approval that is not the current one any more, and it is rebuilt with the cache
- **THEN** only the node of the new current approval can carry the field

#### Scenario: The city does not answer
- **WHEN** a payload is rebuilt, and the discovery result of a project names a failed request
- **THEN** the current node keeps the field that the payload holds

#### Scenario: A rebuild without links
- **WHEN** a payload with the field is rebuilt without a link run
- **THEN** the emitted payload holds the same field
