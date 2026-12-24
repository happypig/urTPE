## ADDED Requirements

### Requirement: The release-diff report draws the chain from the gazette to the viewer's counts

The first section of the release-diff report SHALL show how the gazette of the emitted dataset becomes the two counts of the viewer, in this order: the rows that the PDF prints, the rows that the reader excluded with their 編號, the projects
and records of the report's own read, the projects and records that recovered rows add, and the projects and records of the viewer. The printed rows SHALL come from the 編號 of the PDF, the recovered rows from the comparison of the records, and the
last line from the dataset. No step SHALL be calculated as the difference between two others, and no number SHALL be stored for the section.

The section SHALL draw the chain only when it holds: the printed rows without the excluded rows are the records of the read, and the projects of the dataset without the recovered rows that the read lacks are the same groups of records as the projects
of the read. Equal totals alone SHALL NOT be enough.

When the chain does not hold, the section SHALL NOT draw it. It SHALL give both pairs of counts and the reason in its place. It SHALL name a manual correction as the reason only when the correction is later than the ingestion of the dataset and a
merge of the same rows without the later corrections gives the projects of the dataset. Otherwise it SHALL say that the cause is not known.

When there is no readable dataset, or its gazette is not in the archive, the section SHALL say so. In each of these cases the rest of the report SHALL be generated and the generator SHALL succeed.

The section SHALL NOT depend on the time at which the dataset was generated, so that two reports of the same data are equal.

#### Scenario: Recovered rows make projects

- **WHEN** the PDF prints rows that the reader excludes, and the dataset holds them as recovered rows, some alone in a project and some in a project of the read
- **THEN** the section shows the printed rows, the excluded rows with their 編號, the read, the added projects and records, and the counts of the viewer
- **AND** it names the projects that recovered rows make

#### Scenario: Nothing was recovered

- **WHEN** the read and the dataset hold the same records in the same projects
- **THEN** the chain is drawn and its recovery step adds 0 projects and 0 records
- **AND** the report prints no sentence about recovery

#### Scenario: An excluded row was not recovered

- **WHEN** the reader excludes a row and the dataset does not hold it
- **THEN** the chain is drawn, and the section names the 編號 that is in neither count

#### Scenario: The totals agree and the projects do not

- **WHEN** both counts are equal, and one project of the read is two in the dataset while two others are one
- **THEN** the chain is not drawn
- **AND** the section says that the totals agree and that projects differ

#### Scenario: A correction is later than the ingestion

- **WHEN** a merge confirmation was appended after the ingestion, and the same rows without it give the projects of the dataset
- **THEN** the chain is not drawn, and the section gives both counts and names the confirmation and the day of its entry
- **AND** it says that the next ingestion of a gazette applies it

#### Scenario: A later correction does not explain the difference

- **WHEN** a correction was appended after the ingestion, and the projects still differ without it
- **THEN** the section says that the cause is not known and does not name the correction as the reason

#### Scenario: The printed numbers have a gap

- **WHEN** the highest 編號 of the PDF is not the sum of the rows that were read and those that were excluded
- **THEN** the chain is not drawn, and the section gives the three numbers

#### Scenario: The dataset is missing or belongs to another gazette

- **WHEN** no dataset can be read, or its gazette is not one of the archived releases
- **THEN** the section says which of the two it is, the other sections are as before, and the generator succeeds

#### Scenario: Only the generation time differs

- **WHEN** a rebuild emits the same dataset with another generation time
- **THEN** the report of the same releases is the same text
