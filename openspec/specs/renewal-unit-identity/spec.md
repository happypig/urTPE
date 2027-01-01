# renewal-unit-identity Specification

## Purpose
Gives each renewal unit one durable identity (`project_uid`) that survives a changed `project_id`, a new gazette and a corrected
decision, so that approvals and applications can point to the same unit.
## Requirements
### Requirement: Name a renewal unit by a durable uid

The system SHALL identify a renewal unit by a `project_uid` that is made once and recorded. The uid SHALL be opaque: it SHALL NOT be
derived from `project_id`, `case_id`, 編號 or a parcel, and a uid that was made SHALL NOT be used for another unit, also after the
entry that made it is withdrawn.

#### Scenario: The project id moves

- **WHEN** an approval of a unit was assigned to a uid, and a later gazette adds an approval that changes the unit's `project_id`
- **THEN** the project is reported with the same uid

#### Scenario: A uid is mistyped

- **WHEN** a person appends an assignment to a uid that no entry made, and does not state that the unit is new
- **THEN** the append is refused and the ledger is unchanged

#### Scenario: A withdrawn uid

- **WHEN** the entry that made a uid is withdrawn, and a later entry states the same uid for a new unit
- **THEN** the append is refused

### Requirement: Record identity in an append-only ledger

The system SHALL keep identity decisions in an append-only file that is separate from the correction ledger and outside the
repository, with an override for its location. Each entry SHALL carry its own id, the action, the uid, the approvals, the evidence, the
reason, the author and the time. An entry without an author or a reason SHALL be refused. A mistake SHALL be corrected by an
entry that supersedes or withdraws the wrong one; no line SHALL be rewritten.

A set of entries SHALL be appended as a whole or not at all, after the complete ledger was checked with them.

#### Scenario: A wrong assignment is corrected

- **WHEN** a person appends an entry that supersedes an assignment and names other approvals
- **THEN** only the approvals of the new entry point to the uid
- **AND** the superseded entry is still in the file

#### Scenario: One entry of a set is wrong

- **WHEN** a person appends ten entries and one of them assigns an approval that already has another uid
- **THEN** none of the ten is written and the refused entry is named

#### Scenario: A line cannot be read

- **WHEN** the ledger holds a line that is not a valid entry
- **THEN** the reader stops and names the line number, and no unit is reported as new

#### Scenario: No ledger exists

- **WHEN** the report is made and the ledger file does not exist
- **THEN** every project is reported as having no uid
- **AND** no file and no folder is made

### Requirement: Match an approval by land core and approval date

The system SHALL name an approval in the ledger by the land core of its 案名 and its approval date. When the 案名 has no land core, the
地號 cell SHALL take its place. 編號, `project_id` and `case_id` SHALL NOT be part of the name.

#### Scenario: The city prints a cut 地號 cell in full

- **WHEN** an approval was assigned while its 地號 cell was cut, and a later gazette prints the whole cell under the same 案名 and date
- **THEN** the approval still has its uid

#### Scenario: The 編號 shifts

- **WHEN** a new gazette puts five approvals before an assigned one
- **THEN** the approval still has its uid

### Requirement: Merge and split units

The ledger SHALL accept an entry that merges one unit into another, and an entry that splits named approvals of a unit into a new unit.
After a merge, every approval of the merged unit SHALL resolve to the surviving uid. A merge that would lead back to its own unit, a split
of an approval that the unit does not hold, and an assignment to a merged uid SHALL be refused.

#### Scenario: Two uids are one unit

- **WHEN** a person merges unit A into unit B
- **THEN** the approvals of A and of B resolve to B

#### Scenario: A merge was wrong

- **WHEN** a person withdraws the merge of A into B
- **THEN** the approvals of A resolve to A again

#### Scenario: A split

- **WHEN** a person splits one of three approvals of a unit into a new unit
- **THEN** that approval resolves to the new uid and the other two keep theirs

#### Scenario: A circle of merges

- **WHEN** A is merged into B, and a person merges B into A
- **THEN** the append is refused

### Requirement: Report how the ledger and the projects agree

The system SHALL compare the ledger with the emitted projects without a change to either, and SHALL name: the projects whose
approvals all have one uid; those with one uid and further approvals without one; those with no uid; those with two or more uids;
the uids that are on two or more projects; and the ledger approvals that no emitted record matches. It SHALL NOT choose between two uids.

#### Scenario: A project holds two uids

- **WHEN** the approvals of one project point to two uids
- **THEN** the project is reported with both, and no entry is drafted for it

#### Scenario: The merge parts a unit

- **WHEN** approvals with one uid are in two projects
- **THEN** the uid is reported with both projects

#### Scenario: An approval disappears

- **WHEN** an approval of the ledger matches no emitted record
- **THEN** it is reported by its land core and date with its uid

### Requirement: Draft only what the evidence rule decides

The system SHALL draft an assignment for an approval only when the land core of its 案名 fits its own project by the unit rule and its
案名 fits no other project of the district. A parcel of another project SHALL count as a fit only when the 案名 states its full number. The parcels of a project SHALL be the ones that "Place an application by its land" names. Every other approval SHALL be listed for a person with the reason. The draft SHALL write nothing
to the ledger. It SHALL NOT draft a new uid for a project that a lost approval of the ledger can be: one with the same land core, or with the
same section and date.

It SHALL also compare a project without a uid with the units of the ledger that stand on no project, by the case names of their applications. When exactly one of them fits the project by the land core and fits no other project, the draft SHALL assign the approvals to its uid. When two of them fit, when one fits by one of its parcels only or fits two
projects, or when it has approvals that no record matches, the project SHALL be listed for a person with the uid or uids. The draft SHALL NOT make a new uid in any of these cases, also when a person drafts the project by hand without stating the uid.

The draft SHALL accept a list of projects and SHALL then hold entries and approvals for a person of these projects only. It SHALL still compare them with every project. A name that is
no emitted project SHALL be refused.

#### Scenario: An approval that fits one project

- **WHEN** a project has no uid, its approvals fit it by land core and fit no other project, and no unit of the ledger without a project states its land
- **THEN** one entry for a new unit is drafted with those approvals and the evidence `land_core`

#### Scenario: A new approval of a known unit

- **WHEN** a project has one uid and a new gazette adds an approval that fits it by land core only
- **THEN** an assignment of that approval to the existing uid is drafted

#### Scenario: An approval that fits two projects

- **WHEN** the 案名 of an approval also fits a second project
- **THEN** it is listed for a person with both projects, and no entry holds it

#### Scenario: A neighbour with the same number before the hyphen

- **WHEN** the 案名 of an approval names parcel 232, and a neighbour of the section owns 232-4 and declares the same count
- **THEN** the neighbour makes no doubt, and the approval is drafted

#### Scenario: The key of a known unit changed

- **WHEN** an approval of the ledger matches no record, and a project with no uid has a record of the same section and date
- **THEN** the project is listed for a person with the uid it can be, and no new uid is drafted

#### Scenario: Named units only

- **WHEN** 萬隆519 and 萬隆623 are two projects, as in the payload `46d58b4`, a person drafts 萬隆623 only, and its approvals of 2017 and 2022 also fit 萬隆519
- **THEN** no other project has an entry, and those approvals are listed for a person with 萬隆519

#### Scenario: A neighbour had the parcel in an earlier approval

- **WHEN** the approvals of 福和10-1 state parcel 10-1 and 26 parcels, and 福和165 had both in 2007 and not in its latest approval
- **THEN** the neighbour makes no doubt, and the approvals are drafted

#### Scenario: A mistyped project

- **WHEN** a person names a project that is not emitted
- **THEN** the draft is refused

#### Scenario: The gazette approves a unit that has a uid

- **WHEN** the ledger holds three applications for 福和段二小段60-19 under one uid, and a gazette adds a project of the same land core
- **THEN** the approvals are drafted for that uid, and no new uid is made

#### Scenario: Two units with a uid fit one project

- **WHEN** the ledger holds 振興段四小段166-2 and 168-3 as two units without a project, and a gazette adds the project that holds both parcels
- **THEN** the project is listed for a person with both uids, and no entry holds its approvals

#### Scenario: A person drafts such a project by hand

- **WHEN** a person drafts that project by its name and states no uid
- **THEN** the draft is refused and names the uids; with one of them stated, the approvals are drafted for it

### Requirement: Flag a case id that names two cases

The system SHALL flag every application whose `case_id` is also printed in another district, and the flag SHALL hold the other names.
For a flagged application the system SHALL list the other case ids under which the emitted projects hold the exact same case
name. It SHALL NOT change a `case_id`, choose one side of the conflict, or list an id for a name that is only similar.

#### Scenario: Both sides are flagged

- **WHEN** `11510016` is printed for a 信義區 case and for a 大安區 case
- **THEN** both applications are flagged, each with the name of the other

#### Scenario: The projects hold the case under another id

- **WHEN** the 松山區 case of `11509015` is held by a project under `11510015` with the exact same name
- **THEN** the application lists `11510015` as evidence
- **AND** its `case_id` is still `11509015`

#### Scenario: The held name differs by a suffix

- **WHEN** a project holds the A基地 case as `(A基地及道路用地)` and the row prints `(A基地)`
- **THEN** no id is listed for the application

#### Scenario: The city corrects its id

- **WHEN** a later reading prints each of the two cases under an id of its own
- **THEN** no application is flagged

### Requirement: Assign an application to a unit

The identity ledger SHALL accept an application, named by its `case_id` and its district, as a member of a unit, under the same rules as an
approval. Each entry SHALL also hold the case name as evidence; the name SHALL NOT be a part of the comparison. A unit SHALL be able to hold several applications. A shared `case_id` SHALL NOT assign an application to a unit.

#### Scenario: Two applications of one unit

- **WHEN** a person assigns the A基地 and the B基地 application to the uid of 寶清353-2
- **THEN** both resolve to that uid, beside the approvals of the unit

#### Scenario: The other side of a conflict

- **WHEN** the 松山區 application of `11509011` has a uid
- **THEN** the 大同區 application of `11509011` has none

#### Scenario: A name that is not in its normal form

- **WHEN** an entry names an application with white space in the case name or with a `case_id` that is not eight digits
- **THEN** the append is refused

#### Scenario: An entry without its evidence

- **WHEN** an entry names an application without a case name, or with a district that is none of the 12
- **THEN** the append is refused

#### Scenario: One application in two units

- **WHEN** an application has a uid, and an entry assigns the same `case_id` and district under another case name to a second uid
- **THEN** the append is refused

### Requirement: Report an application that is not printed any more

The system SHALL name every application of the ledger whose `case_id` no row of a reading prints in its district, with its uid and with the case names that the reading prints
under the same `case_id`. It SHALL also name every other application of the reading that has the exact same case name, by its `case_id` and its district, with its uid if it has
one. It SHALL NOT move the uid to one of them.

#### Scenario: The city changes a case name

- **WHEN** an assigned application is printed with a changed case name under the same `case_id` in the same district
- **THEN** it is not reported as an application that is not printed any more

#### Scenario: The city corrects a number that it printed for two cases

- **WHEN** the 敦化449-12 application of `11509011` has a uid, and a later reading prints that exact name under `11510011` and only the 大同393 case under `11509011`
- **THEN** the application is reported with its uid, and the report says that the exact name now stands under `11510011`, which has no uid
- **AND** the name of the 大同393 case is reported as what `11509011` names now

#### Scenario: The city moves a case to another district

- **WHEN** an assigned application of 大安區 is printed with the same `case_id` and name on the page of 信義區 only
- **THEN** the application is reported with its uid, and the report says that the exact name now stands under that `case_id` in 信義區, which has no uid

### Requirement: Mark a row that names a meeting and not a case

The system SHALL mark an application as a meeting label when its whole case name is the number of a council meeting (`N次審議會`, with or without
`第`). The row SHALL be kept with its `case_id` as printed. A case name that has no land core, or that only contains such words, SHALL NOT be
marked. The identity ledger SHALL refuse a meeting label as a member of a unit.

#### Scenario: The three rows of 大安區

- **WHEN** a reading holds `516次審議會`, `511次審議會` and `第522次審議會`
- **THEN** the three applications are marked and are still in the reading

#### Scenario: A real case without a parcel

- **WHEN** a reading holds 擬訂臺北市萬華區崇仁新村土地都市更新事業計畫及權利變換計畫案
- **THEN** it is not marked

#### Scenario: A person assigns a label

- **WHEN** an entry names `516次審議會` as a member of a unit
- **THEN** the append is refused

### Requirement: Keep meeting labels out of the counts of projects

The system SHALL part the applications of a reading into cases that name their land, cases that a person must place because their name has no land
core, and meeting labels. Each application SHALL be in exactly one group. Meeting labels SHALL NOT be in a count of applications or of
projects, and a summary that leaves them out SHALL state how many it left out.

#### Scenario: A reading is counted

- **WHEN** a reading holds 10 applications that name their land, 8 without a land core and 3 meeting labels
- **THEN** the summary states 18 applications, 8 of them for a person, and 3 meeting labels left out

#### Scenario: Two sides of a conflict

- **WHEN** a `case_id` is printed for two cases
- **THEN** both applications are counted

### Requirement: Place an application by its land

The system SHALL place an application in a renewal unit when its case name names the same district and section as exactly one emitted project, and either
that project's land core or one of its parcels by the full parcel number, together with a parcel count that the project declared. The number before a hyphen SHALL NOT stand
for a full parcel number, and a parcel that the name states in another section SHALL NOT count.

The parcels of a project SHALL be the unit's own parcels as `taipei-case-discovery` lists them: the parcels of its latest approval, the former parcels that the 案名 of that approval
states, and the first parcel of each earlier approval. Any other parcel of an earlier approval SHALL NOT count, because it can belong to a neighbour today. The counts SHALL be the counts of all
approvals.

The system SHALL NOT place an application by its `case_id` or its applicant. It SHALL leave to a person, with the reason: an application that fits
two or more projects; one that fits a project and whose `case_id` is printed for two cases; one whose `case_id` is printed with two case names in its own district; one that shares only the number before the hyphen with a project; one that a project
holds as a case and whose name does not fit that project; and one without a land core. Every other application SHALL be pending.

#### Scenario: A neighbour with the same number before the hyphen

- **WHEN** `11511010` names 文德段二小段232, one project has parcel 232 and another has parcel 232-4, both with 4 parcels
- **THEN** it is placed in the project with parcel 232

#### Scenario: Only the number before the hyphen fits

- **WHEN** a name states parcel 57 and the only project of the section that it resembles has parcel 57-2 and the same count
- **THEN** it is not placed, and it is listed for a person with that project

#### Scenario: Two units own the parcel

- **WHEN** 萬隆519 and 萬隆623 are two projects, as in the payload `46d58b4`, and an application names 萬隆段二小段519地號等23筆, which is a parcel of the first and the `(原519地號等23筆)` of the latest 案名 of the second
- **THEN** it is listed for a person with both projects

#### Scenario: A number that is printed for two cases

- **WHEN** `11510016` is printed for a 信義區 case and a 大安區 case, and a 大安區 project holds that number
- **THEN** the 大安區 application is listed for a person with that project
- **AND** the 信義區 application is pending

#### Scenario: A parcel count is no parcel

- **WHEN** `11510012` names 228-5地號等21筆, and a project of the section has a parcel 21 and 21 parcels
- **THEN** it is pending

#### Scenario: The name starts in another section

- **WHEN** a project has parcels in a second section, and an application names a parcel of that second section only
- **THEN** it is not placed in that project

#### Scenario: Two names in one district

- **WHEN** the page of 內湖區 prints `11511010` for 文德段二小段232 and for land that fits no project
- **THEN** the application is listed for a person with the project of 文德232, and it is not placed

#### Scenario: A neighbour had the parcel in an earlier approval

- **WHEN** `10212172` names 福和段一小段10-1地號等26筆, and 福和165 had the parcel 10-1 and the count 26 in 2007, and its latest approval does not hold the parcel
- **THEN** it is placed in 福和10-1

#### Scenario: The first parcel of an earlier approval

- **WHEN** a unit began at another parcel in an earlier approval, and an application names that parcel with a count of the unit
- **THEN** it is placed in that unit

### Requirement: Group pending applications by land core

The system SHALL group the pending applications whose land cores fit by the unit rule into one pending unit, also when the applicant or the parcel count differs. It SHALL mark each
change of the applicant between two filings, with both names as printed. When two different applicants have an application under review at the
same time in one pending unit, the unit SHALL be listed for a person. The number of a filing SHALL be used for the order of the filings only.

#### Scenario: A new applicant files for the same land

- **WHEN** 大陸建設 withdrew an application for 雙連段一小段3 and 皇翔建設 files one later
- **THEN** both are in one pending unit, and the change of the applicant is marked

#### Scenario: Two applicants at once

- **WHEN** two applications for one land core are under review and name two applicants
- **THEN** the pending unit is listed for a person

#### Scenario: Different land of one applicant

- **WHEN** 聖得福建設開發 has three applications under review for the parcels 521, 546-6 and 570 of one section
- **THEN** there are three pending units, and no pair of them is reported as possibly the same

### Requirement: Report a possible same unit

The system SHALL report two pending units of one section as possibly the same when an applicant of the earlier one files the later one, every application of the earlier one was withdrawn,
rejected, expired or revoked, and the later filing is under review. The report SHALL hold the place text of both. The system SHALL NOT join them.

#### Scenario: A rejected case is filed again with another first parcel

- **WHEN** the application for 青年段一小段136 was rejected and the same applicant files one for 136-3 that is under review
- **THEN** the two pending units are reported with both place texts, and they stay two units

#### Scenario: The earlier status is unknown

- **WHEN** an application of the earlier unit has the status 無
- **THEN** the pair is not reported

### Requirement: Compare applicants as evidence only

The system SHALL compare two applicants without regard to the width of a character, white space, 臺 or 台, and the company form, and SHALL keep the printed text. A blank
applicant, or a text which says that none is stated, SHALL be no evidence for or against. An application that is placed or listed for a person SHALL
show whether its applicant is the implementer of the unit's latest approval.

#### Scenario: A blank applicant

- **WHEN** `11508005` prints no applicant
- **THEN** it is placed by its land, and the comparison of the applicant is stated as unknown

#### Scenario: A printed text with a stray character

- **WHEN** `11505026` prints `德運建設股份有限公司 嗎`
- **THEN** the text is kept as printed

### Requirement: Draft the applications of a unit

When a reading of the district pages is given, the system SHALL draft the applications of each drafted unit in an entry of their own, apart from its approvals. It SHALL draft an application only when it is placed in the unit by its land core. It SHALL list for a
person, with the applicant and the implementer of the unit's latest approval: every application that the placement leaves to a person and that fits the unit; one that fits by a
parcel only; one whose exact name a project holds under another `case_id` while its own is not held; and every application of a unit that has no single uid. It SHALL
NOT draft a pending application by itself.

A person SHALL be able to draft one such application for a unit that has a uid. A person SHALL also be able to draft one that the placement leaves outside, as "Join an application that declares another parcel count" says. That entry SHALL have no reason, and an append SHALL refuse it until a reason is written.

#### Scenario: The applications of a new unit

- **WHEN** a unit without a uid is drafted with a reading that prints three applications for its land core
- **THEN** one entry makes the unit with its approvals, and a second one assigns the three applications to the same uid

#### Scenario: A number that is printed for two cases

- **WHEN** the reading prints `11509011` for the 敦化449-12 case and for another case
- **THEN** the 敦化449-12 application is listed for a person with its applicant, and no entry holds it

#### Scenario: The name stands under a second number

- **WHEN** a project holds the exact name of `11505026` under `11510009` and does not hold `11505026`
- **THEN** `11505026` is listed for a person with `11510009`, and `11510009` is drafted

#### Scenario: A person decides

- **WHEN** a person drafts `11509011` for 敦化449-12, which has a uid
- **THEN** the entry assigns that application to the uid without a reason, and the append refuses it as it is

### Requirement: Name an application by its case id and its district

The system SHALL give each application of the district pages an `application_id` that depends on its `case_id` and on the district of the page that prints it only, and
SHALL keep the `case_id` as printed, filled to eight digits, as a separate field. The case name SHALL NOT be a part of the `application_id`, and a district SHALL NOT be taken from the case name.
The published fields of the row SHALL be kept as printed.

#### Scenario: One id is printed for two cases

- **WHEN** `11509011` is printed for 大同段一小段393地號等19筆 and for 敦化段二小段449-12地號28筆
- **THEN** there are two applications with two `application_id` values and the same `case_id`

#### Scenario: One case is filed twice

- **WHEN** the same case name is printed under `11409051` and `11501031`
- **THEN** there are two applications

#### Scenario: Two parts of one unit

- **WHEN** `11509014` and `11509015` are printed for 寶清段二小段353-2地號等21筆, and the two names differ only in `(A基地)` and `(B基地)`
- **THEN** there are two applications

#### Scenario: The status changes

- **WHEN** a later reading prints another status, place or applicant for the same id and district
- **THEN** the `application_id` is the same

#### Scenario: The city corrects a case name

- **WHEN** a later reading prints another case name for the same id and district
- **THEN** the `application_id` is the same

#### Scenario: A case name without a district

- **WHEN** the page of 中正區 prints `08911041` for 公館地區都市更新案
- **THEN** the application is named by `08911041` and 中正區

### Requirement: Flag two case names under one number and one district

When a reading prints two different case names under one `case_id` and one district, the system SHALL hold them as one application that keeps every row, SHALL flag it, and SHALL leave it to a person. Neither the placement rule nor
an entry of the identity ledger SHALL give it a unit, and no draft SHALL hold it. White space and the width of a character SHALL NOT make a different name. It SHALL be under review when one of its rows is. The other applications of the reading SHALL be used as before.

#### Scenario: Two names in one district

- **WHEN** the page of 大安區 prints `10900001` for two different cases
- **THEN** there is one application, it is flagged, and it holds both rows as printed
- **AND** it is listed for a person, and every other application is placed as before

#### Scenario: The ledger holds the number

- **WHEN** the ledger assigns that `case_id` and district to a unit
- **THEN** the application has no uid in the dataset, and its entry shows the uid and the name of the ledger

#### Scenario: The names differ in a space

- **WHEN** two rows of one `case_id` and one district differ only in white space or in the width of a character
- **THEN** the application is not flagged

#### Scenario: A meeting label beside a case

- **WHEN** one `case_id` is printed in one district for `516次審議會` and for a case
- **THEN** the application is flagged and is not left out as a meeting label

### Requirement: Keep the uid of an application while its name states the same land

When the printed case name of an application differs from the one in its latest standing entry of the ledger, the application SHALL keep its uid only when both names state the same land by the land-core rule. White space and the width of a
character SHALL NOT count as a difference. In every other case the system SHALL leave the application to a person, SHALL show the uid and the case name of the ledger, and SHALL NOT give the application a uid. A draft SHALL list it for a person and SHALL NOT hold
it.

A person SHALL be able to draft an entry that assigns such an application to the same unit under its new name. That entry SHALL have no reason, and an append SHALL refuse it until a reason is written. After the append the new name SHALL be the one that is compared.

#### Scenario: A new stage of the same land

- **WHEN** the ledger holds an application as 擬訂…文德段二小段232地號等4筆…事業計畫案, and the page prints 變更…文德段二小段232地號等5筆…權利變換計畫案 for it
- **THEN** the application keeps its uid

#### Scenario: The city uses a number again

- **WHEN** an application has a uid, and the page prints a case of another section under the same `case_id` in the same district
- **THEN** the application is listed for a person with the uid and the name of the ledger, and it has no uid in the dataset

#### Scenario: Another first parcel

- **WHEN** the name in the ledger states parcel 232 and the printed name states parcel 232-4
- **THEN** the application is listed for a person

#### Scenario: A name without a land core changes

- **WHEN** the name in the ledger or the printed name has no land core, and the two names differ
- **THEN** the application is listed for a person

#### Scenario: A person confirms the case

- **WHEN** a person drafts that application for the project of its uid, writes the reason and appends the entry
- **THEN** the application has its uid again, and the older entry is still in the file

### Requirement: Read an entry that names an application without its district

The reader SHALL accept a member that holds a `case_id` and a case name and no district, and SHALL take the one district that the case name states. When the case name states none or more than one, the reader SHALL stop and name the line. It SHALL NOT change the
line. Every entry that the system writes SHALL hold the district in a field of its own.

#### Scenario: The entries of 2026-12-24

- **WHEN** the ledger holds an entry of the old form for `11509011` and 敦化段二小段449-12 of 松山區
- **THEN** the 松山區 application of `11509011` has the uid of that entry, also after the city corrects the name on the same land
- **AND** the file is byte-identical after the read

#### Scenario: Old and new entries in one file

- **WHEN** an entry with a district is appended to a ledger of old entries
- **THEN** all of them are read, and only the new line holds a district

#### Scenario: An old entry without a clear district

- **WHEN** an entry of the old form names 公館地區都市更新案
- **THEN** the reader stops and names the line number

### Requirement: Join an application that declares another parcel count

A person SHALL be able to draft an application for a project that has a uid, when the case is printed in the district of the project and its name states, in the section of the project, the full number of a parcel that one of the approvals holds. The person SHALL state one of three strengths: `parcels_most` (most of
the asked parcels, and a similar count), `parcels_part` (some of them, and another count) or `parcel_named` (only the parcel of the case name). The strength SHALL be the evidence of the entry. One entry SHALL hold one application, and it SHALL have no reason, as any entry that a person drafts.

The draft SHALL be refused, and SHALL name the cause, when the name states no such parcel; when the land rule takes the case by itself, for this project or for another one; when the name declares a parcel count that an approval of the project declared; when the number is printed with two case names in the district; and when the application has a uid. When the parcel is also one of another project, the
command SHALL say so. The land rule itself SHALL NOT change: without an entry the application stays outside.

When the city prints a joined case with a name of other land and a person confirms it for the same unit, the new entry SHALL keep the strength, unless the person states another one or the new name fits the project by the land rule.

#### Scenario: The outline of a larger unit

- **WHEN** a person drafts `10202232` (振興段四小段168-3, 42 parcels) for 振興166-2, whose approvals all hold 168-3 and declare 34 and 35, with the strength `parcels_most`
- **THEN** one entry assigns the application to the uid of the project with that evidence and without a reason

#### Scenario: No strength is stated

- **WHEN** a person drafts the same case without a strength
- **THEN** the draft is refused as before, and the message names the option

#### Scenario: A parcel that the latest approval lost

- **WHEN** the case names a parcel that only an earlier approval of the project holds
- **THEN** the draft is made

#### Scenario: A mistyped project

- **WHEN** a person drafts a case for a project of the same section that has no such parcel
- **THEN** the draft is refused

#### Scenario: Only the number before the hyphen

- **WHEN** the case names parcel 232, and the approvals hold 232-4 and not 232
- **THEN** the draft is refused

#### Scenario: One number in two districts

- **WHEN** a number is printed for two cases in two districts, and only one of them names a parcel of the project
- **THEN** the entry holds the application of the district of the project

#### Scenario: The rule places the case

- **WHEN** a person states a strength for a case that the land rule places in that project or in another one
- **THEN** the draft is refused and names the project

#### Scenario: The case declares a count of the project

- **WHEN** the rule leaves a case to a person because its name has no land core, and the name declares a parcel count of an approval of the project
- **THEN** the draft with a strength is refused

#### Scenario: The city corrects the name of a joined case

- **WHEN** a joined case is printed with other land, and a person drafts it again for the same project without a strength
- **THEN** the new entry has the strength of the old one

#### Scenario: The corrected name fits by itself

- **WHEN** a joined case is printed with the first parcel and a parcel count of the project, and a person drafts it again
- **THEN** the new entry has no strength

### Requirement: Draft a uid for each unit under review

On request, the system SHALL draft an entry for each pending unit that has an application under review and no uid. The entry SHALL make a new uid and SHALL hold every application of the unit, the closed ones too. For a unit that has a uid, the entry SHALL assign only the applications that have none. A unit without an application under review and without a uid SHALL get none.
The draft SHALL read a reading of the district pages and the ledger, SHALL write nothing to the ledger, and SHALL NOT change what the other drafts give.

The draft SHALL list a unit for a person, with the reason, and SHALL NOT hold it when one of its numbers is printed for two cases, when two applicants have an application under review at once, when the ledger holds its land for a unit that stands on a project, in a case name or in an approval, when only an approval states it for a unit that the gazette dropped, or when its land fits two units that stand on none. A person SHALL be able to draft one unit by one of its
case numbers, and to state the uid of the unit that it belongs to. Such an entry SHALL have no reason, and an append SHALL refuse it until a reason is written.

#### Scenario: A unit with a closed and an open case

- **WHEN** 福和段二小段60-19 has a withdrawn outline and a plan under review, and neither has a uid
- **THEN** one entry for a new unit holds both applications

#### Scenario: A unit whose cases are all closed

- **WHEN** every application of a pending unit was withdrawn, and it has no uid
- **THEN** no entry holds it

#### Scenario: A new application of a known unit

- **WHEN** a pending unit has a uid, and the city prints one more application for the same land
- **THEN** one entry assigns that application to the uid, and no new uid is made

#### Scenario: The city corrects a number

- **WHEN** the only application of a unit with a uid is not printed any more, and the list prints a new number for the same land
- **THEN** the new number is drafted for the same uid

#### Scenario: A joined case under a new number

- **WHEN** a person joined a case of another parcel count to a project, and the list prints the same land under a new number that fits no project
- **THEN** the unit is listed for a person with the uid of the ledger, and no new uid is drafted

#### Scenario: Land that only an older approval states

- **WHEN** a gazette gave a project another name and other parcels, and the list prints a case for the land of its first approval, which no project holds any more
- **THEN** the unit of that case is listed for a person with the uid of the project, and no new uid is drafted

#### Scenario: The gazette dropped the project

- **WHEN** a uid holds approvals only, the gazette does not print them any more, and a case for the same land is under review
- **THEN** its unit is listed for a person with that uid, and a person can draft the case for it

#### Scenario: A number of two cases

- **WHEN** the number of an application is printed for a case of another district too
- **THEN** its unit is listed for a person, and a person can draft it by hand

### Requirement: Draft a merge of a unit without a project

A person SHALL be able to draft the merge of a unit that stands on no project into the unit of a project, or into another unit that stands on none. The entry SHALL have no reason, and an append SHALL refuse it until a reason is written. The draft SHALL be refused when the ledger does not know the uid, when it was merged away, or when it stands on another project. A draft of the applications of a project SHALL
name each application whose uid waits for such a merge.

#### Scenario: The gazette widens a project

- **WHEN** a project has a uid, and after a new gazette the land of a unit with its own uid fits it
- **THEN** the draft of the applications names the case and both uids, and a person can draft the merge

#### Scenario: A uid of another project

- **WHEN** a person states the uid of another emitted project
- **THEN** the draft is refused and names that project

