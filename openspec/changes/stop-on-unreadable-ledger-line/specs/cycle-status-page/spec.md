## ADDED Requirements

### Requirement: The page names a ledger line that cannot be read

Each time the page is generated, the generator SHALL read the correction ledger. When a line cannot be read, the page SHALL show a warning in the part of the PDF cycle that names every such line by its number and the reason, and says that no gazette is ingested before the line is repaired. The warning is separate from the other warnings of the page.

When every line can be read, or when there is no ledger, the page SHALL be the same as without this requirement. A ledger that cannot be opened SHALL be shown as such. The generator SHALL NOT write the ledger.

#### Scenario: A line is damaged before a gazette comes

- **WHEN** the page is generated while line 4 of the ledger cannot be read
- **THEN** the page shows a warning that names line 4 and the reason
- **AND** the ledger is byte-for-byte unchanged

#### Scenario: The ledger is readable

- **WHEN** every line can be read
- **THEN** the page shows no warning about a line and nothing else on it changes

#### Scenario: Text of the ledger is shown as text

- **WHEN** the reason holds markup from the damaged line
- **THEN** the page shows it as text and does not interpret it
