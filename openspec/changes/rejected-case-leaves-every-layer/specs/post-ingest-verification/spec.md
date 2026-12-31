## ADDED Requirements

### Requirement: A value of a case that the project does not hold is a fault

`post_ingest_check.py` SHALL name each value of the payload whose case is not in the case list of its project: the dates and the status of a case, the source of a merged date, the case of the execution card, of an area and of the rewards card, and each case that a node names for its links, its figures or its rewards. The message SHALL name the project, the field and the case. A project without link data SHALL be no fault.

#### Scenario: The card of another project

- **WHEN** the execution card of a project names a case that is not in the case list of the project
- **THEN** the command fails, and the message names the project, `implementation` and the case

#### Scenario: Only dates stayed

- **WHEN** the card of a project is right, and its dates hold a case that is not in its case list
- **THEN** the command fails and names the case

#### Scenario: Every value belongs to the project

- **WHEN** each case of the values is in the case list of its project
- **THEN** this check reports nothing
