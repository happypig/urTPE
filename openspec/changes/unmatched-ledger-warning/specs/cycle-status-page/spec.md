## ADDED Requirements

### Requirement: The page names the corrections that matched no row

The page SHALL show the outcome of the correction ledger at the last ingestion of a gazette, read from the record beside the dataset, in the part of the page that belongs to the PDF cycle. When the record lists entries that were not applied, the page SHALL show a warning with their number that names each of them: what the entry does, each of its keys with the approval date and the number of rows that the key matched, and its reason. When the ledger was not applied at that ingestion, the page SHALL show a warning that says so. These warnings are separate from the other warnings of the page.

The page SHALL name the gazette and the time of that ingestion, and SHALL say that an entry that was appended later takes effect at the next ingestion. When every entry was applied, the page SHALL say how many, without a warning.

The generator SHALL only read the record. A missing or damaged record SHALL be shown as no record, without a warning and never as "every entry matched", and the rest of the page SHALL render as before.

#### Scenario: A confirmation lost one of its rows

- **WHEN** the record lists one merge confirmation whose first key matched 0 rows and whose second key matched 1
- **THEN** the page shows a warning that names both keys with their dates and their numbers of rows, and the reason of the entry
- **AND** the other warnings of the page do not change

#### Scenario: Every entry was applied

- **WHEN** the record says that 14 entries were applied and lists none
- **THEN** the page says that 14 were applied at the ingestion of that gazette
- **AND** it shows no warning for the ledger

#### Scenario: The ledger was switched off

- **WHEN** the record says that the ledger was not applied
- **THEN** the page shows a warning that says so

#### Scenario: No record

- **WHEN** the record is missing, is not valid JSON or has another shape
- **THEN** the page says that there is no record of the ledger and shows no warning for it
- **AND** the rest of the page renders completely

#### Scenario: Only the page is written

- **WHEN** the page is generated
- **THEN** the record is byte-for-byte unchanged and the only file written is the page

#### Scenario: Text of the ledger is shown as text

- **WHEN** the reason of an entry holds markup
- **THEN** the page shows it as text and does not interpret it
