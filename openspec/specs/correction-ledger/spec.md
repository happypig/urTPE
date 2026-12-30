# correction-ledger Specification

## Purpose

Records manual data corrections as durable, append-only entries keyed on stable content rather than on the per-gazette 編號, and re-applies them on every rebuild. This replaces one-off scripts that patch emitted output in place, which a rebuild silently reverts.
## Requirements
### Requirement: Record corrections as append-only entries

The system SHALL record each manual correction as an entry appended to a durable ledger, capturing the publication it applies to, the record it matches, the field changed, the new value, the reason, who made it, and when. Entries SHALL only ever be appended; correcting a mistake SHALL mean appending a superseding entry.

#### Scenario: A correction is recorded

- **WHEN** a person corrects the 事業種類 of one record from 其他 to 事業計畫
- **THEN** an entry is appended naming the record, the field, the new value, the reason, the author, and the timestamp
- **AND** no existing entry is modified

#### Scenario: A correction is itself wrong

- **WHEN** a recorded correction is found to be incorrect
- **THEN** a new entry is appended that supersedes it
- **AND** the superseded entry remains in the ledger as history

#### Scenario: An accepted record removal is recorded

- **WHEN** a person verifies with the city that a record was legitimately removed from the list
- **THEN** an entry is appended recording that acceptance, which permits a later ingestion that finds the record missing

### Requirement: Match corrections on stable content, not on 編號

The system SHALL identify the record a correction applies to by its land core and approval date, never by 編號, because 編號 is a position within one publication and shifts whenever approvals are prepended.

#### Scenario: The same case appears at a different 編號

- **WHEN** a correction recorded against a record that was 編號 621 in one publication is applied to a later publication in which that record is 編號 631
- **THEN** the correction is applied, because it is matched on land core and approval date

#### Scenario: A correction no longer matches any record

- **WHEN** a correction's land core and approval date match no record in the gazette being processed
- **THEN** the correction is reported as unmatched rather than being applied to a different record
- **AND** the ingestion itself is not aborted

### Requirement: Apply corrections on every rebuild

The system SHALL apply all applicable ledger entries after cleansing and before project families are formed, so that a full rebuild reproduces every correction rather than reverting it. Every ingestion of a gazette document SHALL read the ledger at its default location (`corrections.jsonl` beside the gazette archive, overridable by environment or by an explicit ledger path) without the operator naming it; an operator SHALL NOT be able to drop every correction by omitting an option. An absent ledger file SHALL mean that no corrections exist and SHALL be reported as such. A rebuild from an already-emitted dataset keeps the families as emitted and therefore keeps every correction applied when they were formed.

#### Scenario: A rebuild reproduces prior corrections

- **WHEN** the pipeline is re-run over a previously ingested gazette
- **THEN** every matching correction is applied again and the emitted records carry the corrected values
- **AND** no manual correction previously applied by other means is lost

#### Scenario: The ledger applies without an explicit option

- **WHEN** a gazette is ingested and the operator names no ledger path
- **THEN** the ledger at the default location is read and its entries are applied
- **AND** the run report states how many corrections were applied

#### Scenario: No ledger file exists yet

- **WHEN** a gazette is ingested and the default ledger file does not exist
- **THEN** the ingestion completes
- **AND** the report states that no manual corrections were applied

#### Scenario: Corrections affect project identity

- **WHEN** a correction changes a field that participates in a project's identity
- **THEN** the corrected value is used when forming project identities
- **AND** the resulting identity change is reported by reconciliation

#### Scenario: A systematic rule replaces an individual correction

- **WHEN** a correction is superseded by a general cleansing rule that handles the case for every record
- **THEN** the rule applies and the ledger entry remains recorded as history

### Requirement: Report applied corrections

The system SHALL report how many ledger entries were applied, how many were unmatched, and which, so that corrections are visible in the normal run output rather than only in the ledger file.

#### Scenario: Corrections are visible in the run report

- **WHEN** an ingestion applies 12 ledger entries and finds 1 unmatched
- **THEN** the review report states both figures and names the unmatched entry
- **AND** the report also states that 12 manual corrections were applied

#### Scenario: Ledger is empty

- **WHEN** the ledger contains no entries
- **THEN** the report states that no manual corrections were applied

### Requirement: Confirm a merge between two records

The ledger SHALL accept a merge-confirmation entry that names two records, each by
its land and approval date (the same content key as a field correction, never
編號), together with the reason, the author and the timestamp. A confirmation
SHALL change no field of either record; it SHALL only state that the two records
belong to one project family. A confirmation SHALL be superseded the same way as
any other entry, by appending a later entry that names it.

When either named record is absent from the gazette being processed, the
confirmation SHALL be reported as unmatched, SHALL link nothing, and SHALL NOT
abort the ingestion.

#### Scenario: A person confirms a flagged merge candidate

- **WHEN** a person appends a merge confirmation naming 編號 1303
  (`臺北市中山區吉林段四小段676地號等1筆土地`, 2010-03-25) and 編號 1347
  (`臺北市中山區吉林段四小段671-3、…、688地號等18筆土地`, 2008-12-31), with the
  reason that the city's case 09703184 names the unit `676地號等18筆`
- **THEN** the entry is appended with both keys, the reason, the author and the
  timestamp
- **AND** no field of either record changes because of it

#### Scenario: One named record is missing

- **WHEN** a merge confirmation names a record whose land and date match no record
  in the gazette being processed
- **THEN** the run report lists the confirmation as unmatched
- **AND** no family is linked because of it
- **AND** the ingestion completes

#### Scenario: Confirmations are counted in the run report

- **WHEN** an ingestion applies 1 field correction and 1 merge confirmation
- **THEN** the review report states 2 manual corrections applied and names the
  merge confirmation with both of its keys

### Requirement: Correct a printed approval date

The ledger SHALL accept a correction whose field is the record's ISO approval
date (`iso_date`). The entry SHALL name the record by its land cell and the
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

- **WHEN** a ledger entry names a record by its land cell and printed date 2017-05-10 and sets `iso_date` to 2018-05-10
- **THEN** after the ledger applies, the record's `iso_date` is 2018-05-10, its year-month-day tuple is (2018, 5, 10), and its printed date text is unchanged

#### Scenario: Another correction on the same record still matches

- **WHEN** the same record also has a ledger entry for its stage, keyed on the same printed date
- **THEN** both entries apply, because matching uses the printed date and not the corrected one

#### Scenario: A malformed date is refused

- **WHEN** an entry sets `iso_date` to `2018/5/10` or to `2018-02-30`
- **THEN** creating the entry raises an error and nothing is appended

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

