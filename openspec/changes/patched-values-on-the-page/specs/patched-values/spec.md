## ADDED Requirements

### Requirement: Give the page the patched values in a file of its own

An ingestion that writes the payload of the viewer SHALL also write `patched_values.data.js` beside it, from the entries that the ingestion records in `patched_values.json`. A page that is opened from a local folder SHALL be able to load it.
Each entry SHALL state the 案名 and the approval date as the emitted node shows them, the field under its name in the node, the source, the original value, whether the original is recorded, and the new value. The entries SHALL keep their order, so the
last one of a field states the emitted value. The file SHALL carry the publication date and the generation time of its dataset. It SHALL hold no reason or note, no 編號, and no entry for the internal number of the stage. The payload SHALL stay as it is without this file.

#### Scenario: A corrected approval date

- **WHEN** the ledger corrects the date of 德惠813-1 from 2017-05-10 to 2018-05-10
- **THEN** the file has an entry with the 案名, the date 2018-05-10, the field `date`, the source `ledger`, the original 2017-05-10 and the new value 2018-05-10
- **AND** the note of the ledger entry stands nowhere in the file

#### Scenario: A corrected stage

- **WHEN** the ledger corrects 階段 and the number that follows it
- **THEN** the file has an entry for `stage` and none for `stage_index`

#### Scenario: Two patches on one field

- **WHEN** the cleanser fixes a 案名 and a ledger entry then corrects it
- **THEN** both entries stand there in this order, each with the printed 案名 as the original

#### Scenario: An original that is not recorded

- **WHEN** the original of a patch is not known
- **THEN** its entry says so and states no value

#### Scenario: A gazette without a patch

- **WHEN** an ingestion patches no field
- **THEN** the file exists and its list of entries is empty

### Requirement: Only an ingestion or a person renews the file of the page

A rebuild from an emitted dataset SHALL leave the file unchanged and SHALL NOT make one. A run that is refused SHALL leave it unchanged. A command that a person starts SHALL make the file from `patched_values.json` without an ingestion, and SHALL give the
same file as the ingestion. It SHALL refuse, and write nothing, when `patched_values.json` is missing or cannot be read, when its generation time is not the one of the viewer's payload, and while another run holds the output tree.

#### Scenario: The sweep rebuilds the dataset

- **WHEN** a run with `--from-js` rebuilds the dataset and the payload of the viewer
- **THEN** the file is byte-identical afterwards, and it still has the generation time of the payload

#### Scenario: Reconciliation blocks an ingestion

- **WHEN** an ingestion stops with exit code 2
- **THEN** the file of the earlier ingestion is unchanged

#### Scenario: The first file

- **WHEN** `patched_values.json` belongs to the payload, no file of the page exists, and a person starts the command
- **THEN** the file is the one that the ingestion would have written

#### Scenario: The record belongs to another ingestion

- **WHEN** the generation time of `patched_values.json` is not the one of the viewer's payload
- **THEN** the command names both times, exits non-zero and writes nothing

### Requirement: Mark a patched value on the page

The page SHALL mark a value that a patch changed, and the mark SHALL open with a mouse, with the keyboard and with a tap. It SHALL state the kind of the change, the original value and the new value, and no more. It SHALL say that the original is not recorded when the
entry says so. The page SHALL draw a mark only when the file and the payload have the same generation time, exactly one approval has the 案名 and the date of the entry, and the value on the page is the last new value of the field. An entry that names no field SHALL be marked at the automatic corrections of its approval, without a value. Several changes of one field SHALL be one mark, with the first original and the last value. For a value that the gazette does not print but that was read from it, the page SHALL say so. Without the file, or with
a damaged one, the page SHALL be the same as before. The page SHALL NOT state or suggest that a value without a mark is as printed.

#### Scenario: A date that a person corrected

- **WHEN** a reader opens the mark at the date of 德惠813-1
- **THEN** the page says that it is a correction by hand, that the gazette prints 2017-05-10, and that the site uses 2018-05-10

#### Scenario: A parcel list that the cleanser corrected

- **WHEN** a reader opens the mark at a parcel list
- **THEN** the page says that the original was read from the gazette, and not that the gazette prints it

#### Scenario: The value on the page is another one

- **WHEN** the value of the field in the payload is not the last new value of the entry
- **THEN** the page draws no mark for this field

#### Scenario: The file belongs to another payload

- **WHEN** the generation times of the file and of the payload differ
- **THEN** the page draws no mark and shows no error

#### Scenario: Two approvals fit one entry

- **WHEN** two approvals of the payload have the 案名 and the date of an entry
- **THEN** the page draws no mark for this entry
