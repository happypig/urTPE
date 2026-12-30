## MODIFIED Requirements

### Requirement: Match corrections on stable content, not on 編號

The system SHALL identify the record a correction applies to by its land core and approval date, never by 編號, because 編號 is a position within one publication and shifts whenever approvals are prepended.

The land core SHALL be the one that the 案名 of the record states, and the date SHALL be the printed one. Both SHALL be read before any correction of the ledger is applied. A record whose 案名 states no land core SHALL be identified by the text of its 地號 cell and the printed date.

A correction SHALL be applied only when its key fits exactly one record. When it fits two or more, the correction SHALL NOT be applied to any of them, and the outcome SHALL name it with the number of records.

Every reader that applies the ledger SHALL use this key, also the release-diff report for an older gazette.

#### Scenario: The same case appears at a different 編號

- **WHEN** a correction recorded against a record that was 編號 621 in one publication is applied to a later publication in which that record is 編號 631
- **THEN** the correction is applied, because it is matched on land core and approval date

#### Scenario: A correction no longer matches any record

- **WHEN** a correction's land core and approval date match no record in the gazette being processed
- **THEN** the correction is reported as unmatched rather than being applied to a different record
- **AND** the ingestion itself is not aborted

#### Scenario: The cell has another text and the 案名 has not

- **WHEN** a correction states a land core, and the 地號 cell of that approval has another text than in the gazette before
- **THEN** the correction is applied

#### Scenario: Another approval has the same cell

- **WHEN** a correction states a land core, and a record of the same date has the cell of that approval and a 案名 with another land core
- **THEN** the correction is not applied to that record

#### Scenario: A 案名 without a land core

- **WHEN** a correction holds the text of the 地號 cell of a record whose 案名 names a place and no parcel
- **THEN** the correction is applied

#### Scenario: A field correction fits two records

- **WHEN** two records have one land core and one printed date, and a correction of the stage names them
- **THEN** neither stage changes
- **AND** the outcome names the correction and says that its key matched 2 records

#### Scenario: One correction changes what another one matches

- **WHEN** one correction changes the 案名 or the date of a record, and a second correction names the same record as it is printed
- **THEN** both are applied

### Requirement: Correct a printed approval date

The ledger SHALL accept a correction whose field is the record's ISO approval
date (`iso_date`). The entry SHALL name the record by its land core, as every
correction does, and the
approval date **as printed**, so that the match key stays the gazette's own
content and the entry keeps matching on every rebuild. Applying the entry
SHALL replace the record's `iso_date` with the corrected day and set the
record's year-month-day tuple to match; the printed date text SHALL be kept
unchanged, because it is what the gazette says. Every later step — merge,
member order, the node's date in the graph, the dashboard's figures — SHALL
read the corrected day.

The corrected value SHALL be a calendar day in ISO form (`YYYY-MM-DD`); an
entry with any other value SHALL be refused when it is created, as an entry
naming an unknown field is refused.

#### Scenario: A printed year is corrected

- **WHEN** a ledger entry names a record by its land core and printed date 2017-05-10 and sets `iso_date` to 2018-05-10
- **THEN** after the ledger applies, the record's `iso_date` is 2018-05-10, its year-month-day tuple is (2018, 5, 10), and its printed date text is unchanged

#### Scenario: Another correction on the same record still matches

- **WHEN** the same record also has a ledger entry for its stage, keyed on the same printed date
- **THEN** both entries apply, because matching uses the printed date and not the corrected one

#### Scenario: A malformed date is refused

- **WHEN** an entry sets `iso_date` to `2018/5/10` or to `2018-02-30`
- **THEN** creating the entry raises an error and nothing is appended

### Requirement: Keep the outcome of the ledger beside the dataset

An ingestion of a gazette document that writes a dataset SHALL also write a record of what the ledger did, in a file of its own beside the dataset. The record SHALL name the gazette and carry the generation time of the dataset that it belongs to. It SHALL say whether the ledger was applied, how many entries were applied, and SHALL list every entry that was not applied because a key of it matched no record or more than one. For each listed entry it SHALL hold what the entry does, its reason, and each of its keys with the number of records that the key matched.

An accepted removal and a superseded entry SHALL NOT be listed. The dataset itself SHALL NOT hold any of this. An ingestion that ran without the ledger SHALL say so in the record and SHALL NOT leave the record of an earlier ingestion in place.

A run that reads no gazette document, and an ingestion that is refused, SHALL NOT write, change or empty the record.

#### Scenario: The city prints a cell in another way

- **WHEN** a merge confirmation holds the texts of two 地號 cells, the new gazette prints the first cell with more text, and no land core is known for that text
- **THEN** the ingestion completes and the record lists the confirmation with its reason
- **AND** it says that the first key matched 0 records and the second key 1
- **AND** when the land core of the first one is known, the confirmation is applied and the record does not list it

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

## ADDED Requirements

### Requirement: Read an entry that holds the text of a cell

An entry written before 2026-12-30 holds the text of the 地號 cell where a newer entry states the land core. The system SHALL know the land core of the 案名 for each of these entries from a list that is kept with the code, and SHALL then match the entry as one that states it. The list SHALL name an approval by the cell text and the printed date together, because two approvals can have one cell. The ledger file SHALL NOT change for this.

An entry that holds the text of a cell and is not in the list SHALL be matched by that text and the printed date. The system SHALL NOT compute a land core from the text of a cell, because the first parcel of a cell can be another one than the parcel of the 案名.

An accepted removal names a record of the gazette before, and SHALL be matched by the text of its cell without spaces and list separators.

#### Scenario: The confirmation of 萬隆519 and 萬隆623

- **WHEN** the entry of 2026-11-10 or the entry of 2026-12-23 is applied to a gazette whose cell for 519地號等56筆 has the text of the other entry
- **THEN** the confirmation joins the two records in both cases

#### Scenario: Two approvals with one cell

- **WHEN** an entry holds the cell 萬大段一小段519-2 … 等35筆 with the date 2017-04-18, and the 案名 of that approval says 萬華段一小段519-2地號等35筆
- **THEN** the entry finds the approval of 2017-04-18 and not the one of 2022-12-08

#### Scenario: The first parcel of a cell is not the one of the 案名

- **WHEN** an entry that is not in the list holds the cell 臺北市中山區吉林段四小段676地號等1筆土地, and a record of the same date has another cell and the 案名 676地號等1筆
- **THEN** the entry is not applied to that record, and the outcome names it
