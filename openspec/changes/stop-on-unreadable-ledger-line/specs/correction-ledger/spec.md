## ADDED Requirements

### Requirement: Refuse a ledger with a line that cannot be read

A reader of the correction ledger SHALL NOT skip a line that it cannot read. A line cannot be read when it is not valid text or JSON, is not an object, has an unknown or a missing field, or has a value that an entry must not have. A blank line is no entry and no fault.

An ingestion of a gazette SHALL stop when the ledger has such a line. It SHALL check the ledger before it reads the document, SHALL name every such line by its number in the file and the reason, SHALL write nothing, and SHALL end with exit code 8, which has no other meaning. A rebuild from an already-emitted dataset reads no ledger and SHALL NOT be stopped by it.

The release-diff report SHALL refuse in the same way: it names the lines, writes no report and leaves the existing one unchanged.

#### Scenario: One line is cut

- **WHEN** a gazette is ingested and line 4 of the ledger is not valid JSON
- **THEN** the ingestion ends with exit code 8 and names line 4 with the reason
- **AND** the emitted dataset, the archive and the record of the ledger are byte-for-byte unchanged

#### Scenario: The damaged line supersedes another entry

- **WHEN** the line that cannot be read supersedes an older, wrong entry
- **THEN** the wrong value is not applied, because nothing is written

#### Scenario: More than one line is damaged

- **WHEN** lines 2 and 5 cannot be read and line 3 is blank
- **THEN** the message names lines 2 and 5, counted as an editor counts them, and not line 3

#### Scenario: A line is JSON but no entry

- **WHEN** a line is a list, a number, an object with an unknown field, or an entry whose flag is a text
- **THEN** the line is named in the same way, and the run does not end with an unhandled error

#### Scenario: A rebuild from the payload

- **WHEN** the ledger has a line that cannot be read and the dataset is rebuilt from the emitted payload
- **THEN** the rebuild completes

#### Scenario: The release-diff report

- **WHEN** the report is generated and the ledger has a line that cannot be read
- **THEN** it ends with a non-zero exit code, names the line, and the existing report is byte-for-byte unchanged

#### Scenario: A readable ledger

- **WHEN** every line of the ledger can be read
- **THEN** the emitted dataset is the same as before this requirement

### Requirement: An append leaves the last entry whole

An append to the correction ledger SHALL start on a line of its own, also when the last line of the file has no line end. It SHALL NOT change an existing entry.

#### Scenario: The last line has no line end

- **WHEN** an entry is appended to a ledger whose last line was saved without a line end
- **THEN** both entries can be read
- **AND** the bytes that the file held before are unchanged
