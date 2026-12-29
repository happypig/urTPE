# patched-values Specification

## Purpose
Keeps, beside the emitted dataset, the value that the gazette gave for each field that the pipeline or a person changed, so that a reader can tell a changed value from a printed one and see both.
## Requirements
### Requirement: Record the original value of each patched field

Each ingestion of a gazette document SHALL write a file `patched_values.json` beside `projects.json`, with one entry for each field of a record that a patch changed. A patch is a completion of a cut 地號
cell from another archived gazette, a recovery from the city's APIs, a cleansing fix that is noted in `auto_fixes`, or a field correction of the correction ledger. The entry SHALL state the field under its name in the emitted node, the original value, the new value, the reason, the source and
the date. The original SHALL be the value that the pipeline read from the document. When more than one patch changed a field, each entry SHALL state the value that was read from the document as the original, and the last
entry SHALL state the emitted value as the new one. The date SHALL be the timestamp of the ledger entry for a correction, and the time of the ingestion for the other three. A merge confirmation, an accepted removal, a review flag and a patch
that leaves the value as it was SHALL make no entry. The file SHALL name the sources that it covers.

#### Scenario: A cleansing fix

- **WHEN** a gazette prints the 案名 `…土地都市更新計畫案` and the cleanser completes it to `…土地都市更新事業計畫案`
- **THEN** an entry for `case_name` holds the printed 案名, the emitted 案名, the note of the fix and the source `auto_fix`

#### Scenario: A ledger correction written before this file existed

- **WHEN** a ledger entry of 2026-11-05 sets the land count of 吉林676 (2010-03-25) to 18, and the gazette prints `676地號1筆`
- **THEN** an entry for `land_count` holds the original 1, the new value 18, the reason and the timestamp of the ledger entry, and the source `ledger`
- **AND** no person supplied the original

#### Scenario: A cell completed from another gazette

- **WHEN** a gazette cuts the 地號 cell of 虎林38 (2026-03-12) and the reader completes it from the gazette of 2026-08-11
- **THEN** an entry for `land` holds the cut text, the completed cell and the source `completion`
- **AND** its reason names the gazette that the list came from

#### Scenario: Two sources change one row

- **WHEN** a row has a cut 地號 cell that another gazette completes, and an empty 核定日期 cell that the APIs recover
- **THEN** there is an entry for `land` with the source `completion` and one for `date` with the source `recovery`

#### Scenario: A recovered parcel list

- **WHEN** the city's APIs complete a cut 地號 cell
- **THEN** an entry for `land` holds the printed fragment, the completed cell, the case ids and the source `recovery`

#### Scenario: A recovery that keeps the fragment

- **WHEN** a recovered row keeps its printed 地號 and its printed date
- **THEN** no entry is made for it

#### Scenario: One fix changes two fields

- **WHEN** a 地號 cell is empty and its text is at the end of the 案名
- **THEN** there is an entry for `land`, whose original is empty, and one for `case_name`, whose original is the whole printed 案名

#### Scenario: Two patches on one field

- **WHEN** the cleanser fixes a 案名 and a ledger entry then corrects it
- **THEN** both entries hold the printed 案名 as the original
- **AND** the second one holds the emitted 案名 as the new value

#### Scenario: The city prints the corrected value by now

- **WHEN** a ledger entry sets a value that the record already has
- **THEN** no entry is made

### Requirement: Name the record by its land core and its emitted approval date

Each entry SHALL name its record by the land core of the 案名 and the approval date, both as the emitted dataset shows them, and SHALL also hold the 案名. It SHALL NOT name its record by 編號; a reason can cite a row of a named gazette. When the approval date itself was corrected or recovered,
the key SHALL hold the new date, and the value that was read from the document SHALL be the original of the entry for the date. Each entry SHALL state how many records of the gazette have its key.

#### Scenario: The approval date is corrected

- **WHEN** the ledger corrects the date of 德惠813-1 from 2017-05-10 to 2018-05-10
- **THEN** its entry has 2018-05-10 in the key and 2017-05-10 as the original of the field `date`
- **AND** the key is the one that a reader makes from the emitted node

#### Scenario: Two approvals of one unit on one day

- **WHEN** two records have the same land core and date, and one of them is patched
- **THEN** the entry states that 2 records have the key
- **AND** its 案名 tells which of them it is

### Requirement: Never infer an original

When the original value of a patched field is not known, the entry SHALL say that it is not recorded and SHALL state no value for it. An original that is known to be empty SHALL be distinguishable from one that is not recorded. A
reader SHALL take a missing file as "not recorded" and not as "nothing was patched".

#### Scenario: A fix without a recorded change

- **WHEN** a record has a note in `auto_fixes` that no recorded change explains
- **THEN** its entry says that the original is not recorded

#### Scenario: The document printed nothing

- **WHEN** the city left the 核定日期 cell empty and the APIs gave the date
- **THEN** the entry for `date` holds an empty original and says that it is recorded

### Requirement: Only an emitted ingestion changes the file

The file SHALL be written only by a run that reads a gazette document and emits the dataset. A rebuild from an emitted dataset SHALL leave it unchanged, and SHALL NOT make one when there is none. A run that is refused SHALL leave it
unchanged. The file SHALL carry the publication date and the generation time of the dataset that it belongs to. Writing it SHALL change no other output, and it SHALL NOT be tracked by git or be published.

#### Scenario: The sweep rebuilds the dataset

- **WHEN** a run with `--from-js` rebuilds the dataset in a folder that holds the file
- **THEN** the file is byte-identical afterwards

#### Scenario: Reconciliation blocks an ingestion

- **WHEN** an ingestion stops with exit code 2
- **THEN** the file of the earlier ingestion is unchanged

#### Scenario: A gazette without a patch

- **WHEN** an ingestion patches no field
- **THEN** the file exists and its list of entries is empty

#### Scenario: The dataset is the same as before

- **WHEN** one gazette is ingested with and without this capability
- **THEN** `projects.json` differs in nothing but the generation time, and the TSVs and the review report are identical

