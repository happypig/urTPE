## ADDED Requirements

### Requirement: Keep the outcome of the ledger beside the dataset

An ingestion of a gazette document that writes a dataset SHALL also write a record of what the ledger did, in a file of its own beside the dataset. The record SHALL name the gazette and carry the generation time of the dataset that it belongs to. It SHALL say whether the ledger was applied, how many entries were applied, and SHALL list every entry that was not applied because a key of it matched no record, or because a key of a merge confirmation matched more than one. For each listed entry it SHALL hold what the entry does, its reason, and each of its keys with the number of records that the key matched.

An accepted removal and a superseded entry SHALL NOT be listed. The dataset itself SHALL NOT hold any of this. An ingestion that ran without the ledger SHALL say so in the record and SHALL NOT leave the record of an earlier ingestion in place.

A run that reads no gazette document, and an ingestion that is refused, SHALL NOT write, change or empty the record.

#### Scenario: The city prints a cell in another way

- **WHEN** a merge confirmation names two records and the new gazette prints the 地號 cell of the first one with more text
- **THEN** the ingestion completes and the record lists the confirmation with its reason
- **AND** it says that the first key matched 0 records and the second key 1

#### Scenario: Every entry matches

- **WHEN** a gazette is ingested and every effective entry is applied
- **THEN** the record gives the number of applied entries and an empty list

#### Scenario: An ambiguous confirmation is listed

- **WHEN** one key of a merge confirmation matches two records
- **THEN** the record lists the confirmation and says that this key matched 2 records

#### Scenario: Entries that wait for nothing are not listed

- **WHEN** the ledger holds an accepted removal and an entry that a later one supersedes, and neither names a record of the gazette
- **THEN** the record lists neither of them

#### Scenario: A rebuild from the emitted dataset keeps the record

- **WHEN** the dataset is rebuilt from the emitted payload after an ingestion with one unmatched entry
- **THEN** the record is byte-for-byte unchanged
- **AND** a rebuild into a directory without a record creates none

#### Scenario: A refused ingestion keeps the record

- **WHEN** an ingestion is refused after the ledger was applied
- **THEN** the record of the earlier ingestion is byte-for-byte unchanged

#### Scenario: An ingestion without the ledger

- **WHEN** a gazette is ingested with the ledger switched off, after an ingestion with it
- **THEN** the record says that the ledger was not applied
