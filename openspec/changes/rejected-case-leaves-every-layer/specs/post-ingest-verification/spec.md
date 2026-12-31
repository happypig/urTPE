## ADDED Requirements

### Requirement: A value of a case that the project does not hold is named

`post_ingest_check.py` SHALL name each value of the payload whose case is not in the case list of its project: the dates and the status of a case, the source of a merged date, the case of the execution card, of an area and of the rewards card, and each case that a node names for its links, its figures or its rewards. The message SHALL name the project, the field and the case. A finding SHALL be a warning: it SHALL NOT change the exit code, start a repair or stop the reports. A project without link data SHALL give no finding.

#### Scenario: The card of another project

- **WHEN** the execution card of a project names a case that is not in the case list of the project
- **THEN** the command prints a warning that names the project, `implementation` and the case

#### Scenario: Only dates stayed

- **WHEN** the card of a project is right, and its dates hold a case that is not in its case list
- **THEN** the command prints a warning that names the case
- **AND** the exit code is the same as without it

#### Scenario: Every value belongs to the project

- **WHEN** each case of the values is in the case list of its project
- **THEN** this check reports nothing
