# departure-causes Specification

## Purpose
Keeps the observed reason a family left the gazette next to the release-diff report
that names it, so "消失" is never read as "the city removed it" without evidence, and the
evidence survives the pages it came from.
## Requirements
### Requirement: The snapshot records an observed cause for each departed family
The system SHALL keep a tracked snapshot with one entry per family that left the
gazette between two releases. An entry SHALL be keyed on the family's 案名 land core,
the approval date of its latest row, and the release in which it was no longer printed.
It SHALL never be keyed on 編號 or `project_id`. An entry SHALL carry a cause class,
the verbatim evidence behind it, and the date the evidence was observed.

#### Scenario: An expired 概要案 is recorded with its verbatim status
- **WHEN** a departed family's latest row is an 事業概要案 and the city's status table
  gives 事業概要業已失效 for its case
- **THEN** the entry's cause class is summary-expired
- **AND** the entry holds the status text exactly as printed, the 案號, the source URL,
  and the observation date

#### Scenario: A family with an official abolition notice records the notice and its dates
- **WHEN** the city's 核定案 announcement list holds a 公告廢止 or 撤銷 notice for the
  family's 案名
- **THEN** the entry records the notice title, its announcement date and its effective
  date as the action date
- **AND** the action date is kept apart from the release the family left in

#### Scenario: A family with no stated cause is recorded as such
- **WHEN** no terminal status and no abolition or revocation notice is found for a
  departed family
- **THEN** the snapshot holds an entry whose cause class is none-found
- **AND** the entry lists any non-terminal case it did find (for example a case under
  review), so the absence is explicit and not a gap

### Requirement: Only families absent from the later PDF are recorded
The system SHALL record a cause only for a family whose rows are no longer printed in
the later PDF. A family whose rows are still printed there SHALL get no entry, because
its departure from the diff is a reading artefact (a corrected district cell that merged
it into another family, or a publisher-truncated cell the reader excluded).

#### Scenario: A family merged by a district correction is skipped
- **WHEN** a family reads as departed but its 案名 and parcels are printed in the later
  PDF under a corrected district cell
- **THEN** no entry is written for it
- **AND** the build reports it as skipped, with the reason

#### Scenario: A family whose cell was truncated is skipped
- **WHEN** a family reads as departed and the later PDF still prints its section and
  first parcel, but the reader excluded the row as publisher-truncated
- **THEN** no entry is written for it

### Requirement: An entry says whether the approval was ever announced
The system SHALL record, for each departed family, whether the city's 核定案
announcement list holds a notice for the family's latest approval, with the notice title
and date when it does.

#### Scenario: An approval with no announcement is visible
- **WHEN** the announcement list holds no notice for a departed family's latest
  approval date and 案名 land core
- **THEN** the entry records that no approval notice was found
- **AND** it does not claim the approval never happened

#### Scenario: An approval with an announcement records it
- **WHEN** the announcement list holds a 公告核定 notice dated the family's latest
  approval date for the same 案名 land core
- **THEN** the entry records the notice title and date

### Requirement: The snapshot is add-only
The system SHALL add missing entries when the build runs and SHALL NOT rewrite an
existing entry. When a status observed now differs from the stored one, the build SHALL
print the difference and leave the file unchanged for that entry.

#### Scenario: A rerun leaves recorded entries untouched
- **WHEN** the build runs again and every departed family already has an entry
- **THEN** the snapshot file is byte-identical afterwards

#### Scenario: A changed status is reported, not written
- **WHEN** a family's status in the city's table differs from its stored entry
- **THEN** the build prints the stored and the observed status
- **AND** the entry in the file is unchanged

### Requirement: The release-diff report shows the cause beside each departed family
The report SHALL show, beside every family listed as 消失, its recorded cause class and
the action date when one is recorded. A family with no entry SHALL read 未記錄, which is
different from an entry whose cause class is none-found. The report's counts SHALL not
change because of the snapshot.

#### Scenario: A recorded family shows its cause and date
- **WHEN** a 消失 family has an entry with an action date
- **THEN** the report shows the cause class and that date beside the family

#### Scenario: A family without an entry reads 未記錄
- **WHEN** a 消失 family has no entry in the snapshot
- **THEN** the report shows 未記錄 beside it, not a cause

#### Scenario: A missing snapshot does not break the report
- **WHEN** the snapshot file is absent or unreadable
- **THEN** the report is generated with every 消失 family reading 未記錄
- **AND** no count in the report differs from a report generated with the file present

