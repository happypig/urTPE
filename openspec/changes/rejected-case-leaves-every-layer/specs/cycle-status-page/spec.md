## ADDED Requirements

### Requirement: The page names a value of a case that its project does not hold

Each time the page is generated, the generator SHALL read the emitted payload and look for values whose case is not in the case list of their project. When there is one, the page SHALL show a warning that names the project, the field and the case. The warning is separate from the other warnings and stands in the part of the PDF cycle. When there is none, the page SHALL say so without a warning, with the number of projects. When the payload cannot be read, the page SHALL say that nothing was checked. In each case the rest of the page SHALL render completely, and the generator SHALL NOT write the payload or send a request.

#### Scenario: A project shows the card of another case

- **WHEN** the execution card of 大安段一小段557 names `09511211`, and the project does not hold this case
- **THEN** the page shows a warning that names the project, `implementation` and `09511211`

#### Scenario: Every value belongs to its project

- **WHEN** no value names a case that its project does not hold
- **THEN** the page says how many projects were checked, without a warning

#### Scenario: The payload cannot be read

- **WHEN** the payload is missing or damaged
- **THEN** the page says that nothing was checked, without a warning, and the rest renders completely

#### Scenario: Names are shown as text

- **WHEN** a project id holds markup
- **THEN** the page shows it as text and does not interpret it
