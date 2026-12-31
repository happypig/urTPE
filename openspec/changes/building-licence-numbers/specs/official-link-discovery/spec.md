## ADDED Requirements

### Requirement: A project names the building licence of each of its buildings

The system SHALL read the building licences (建造執照) of the building authority from two held files of data.taipei: the past years
(`2d9396af-863b-496a-9893-0d2f2a8d8b71`) and the current year (`43624c8e-c768-4b3c-93c4-595f5af7a9cb`). It SHALL give a project a licence when

- a use permit of the project names it as `原核發執照`; or
- its kind is 新建, its day is not before the first approval of the project, and the project holds at least half of its parcels.

Parcels SHALL be compared by district, section name and full parcel number, with the section names of the use permits. The date that a portal states SHALL NOT take part: the licence is a
witness of that date. The system SHALL NOT compare a project with another project for this choice.

The result SHALL stand in `links.licences`, in the order of the days. Each entry SHALL hold the number (`no`), the day (`date`) and the way it was found (`by`: `permit` or `parcels`). A project
without a licence SHALL have no such field. The number of 建照核發日期 SHALL stay what the portal states.

#### Scenario: Through the use permit
- **WHEN** the use permit of 吉林811 names a building licence that stands in the licence files
- **THEN** `links.licences` holds that number and its day, with `by` = `permit`

#### Scenario: Under construction, no use permit yet
- **WHEN** 犁和段二小段261-4 has no use permit, and the 新建 licence 114建字第0212號 of 2025-12-23 stands on its parcels, after its first approval
- **THEN** `links.licences` holds that number with `by` = `parcels`

#### Scenario: Several buildings
- **WHEN** 吉林508 holds the parcels of 113建字第0123號 (2024-06-21) and of 114建字第0176號 (2025-10-15), and the two licences share no parcel
- **THEN** `links.licences` holds both, the older one first

#### Scenario: The city states the day of the second building
- **WHEN** the city's 建照核發日期 of 榮星53 is 2006-07-11, its use permit names 095建字第0313號 of 2006-07-05, and 095建字第0327號 of 2006-07-11 stands on its other parcels
- **THEN** both licences are given, and the date of the city stays

#### Scenario: The city has no date yet
- **WHEN** the city states no 建照核發日期 for 榮星347, and 115建字第0082號 of 2026-06-30 stands on both of its parcels
- **THEN** `links.licences` holds that number, and 建照核發日期 stays absent

#### Scenario: The licence of a neighbour
- **WHEN** a project holds a third of the parcels of a licence, and none of its use permits names it
- **THEN** the project does not get that licence

#### Scenario: A licence of the building that stood there before
- **WHEN** a licence on the parcels of a project is older than its first approval, or its kind is 增建, and no use permit of the project names it
- **THEN** the project does not get that licence

### Requirement: A replaced licence is no building

When two licences of one project stand on the same set of parcels, the later one is of a later day, and no use permit names the older one, the system SHALL read the older licence as replaced. It SHALL NOT
stand in the list. The later licence SHALL name it in `replaces`. Two licences of one day SHALL both stay.

#### Scenario: The construction did not start in time
- **WHEN** 107建字第0212號 (2018-10-30) and 108建字第0173號 (2019-09-20) stand on the same 25 parcels of 正義187, and a use permit names only the later one
- **THEN** `links.licences` holds 108建字第0173號 with `replaces` = [107建字第0212號], and no entry for 107建字第0212號

#### Scenario: Two buildings of one day
- **WHEN** two licences of one day stand on the same parcels
- **THEN** both stand in the list

#### Scenario: Both were built
- **WHEN** a use permit names the older one of two licences on the same parcels
- **THEN** both stand in the list

### Requirement: The lost letter of one section is read from the use permits of the same authority

In the licence files, the system SHALL read the section name `？和段` in 信義區 as `犁和段`. It SHALL read no other name with a lost letter, and such a parcel SHALL match nothing.

#### Scenario: 犁和段三小段89
- **WHEN** 109建字第0089號 of 2020-04-27 stands on 信義區？和段三小段, on 16 parcels that the project 犁和段三小段89 holds
- **THEN** the project gets that number

#### Scenario: Another lost letter
- **WHEN** a licence stands on `？和段` of another district, or on `？興段` of 信義區
- **THEN** no project gets it through that parcel

### Requirement: The licence files are read as they are held

An ingest or a rebuild SHALL read the held licence files and SHALL NOT ask data.taipei for one, also when it is absent. When both of them and the held use-permit files are read, the system SHALL assign or
remove `links.licences` for each project that it emits. When one of these files is absent or cannot be read, the run SHALL report it and SHALL NOT stop. A rebuild SHALL
then leave each emitted `links.licences` as it is. An ingest holds no emitted value; it SHALL emit no licence, and the next rebuild with readable files SHALL give them.

#### Scenario: A held value that is no longer true
- **WHEN** the payload holds a licence for a project, and the held files give it another one
- **THEN** the emission holds the new one only

#### Scenario: No file
- **WHEN** a rebuild runs and the folder of the licence files is empty
- **THEN** no request is sent, one warning names the file, and the payload keeps each licence that it holds

#### Scenario: The use permits cannot be read
- **WHEN** both licence files are read, and a use-permit file is damaged
- **THEN** one warning names it, and each emitted `links.licences` stays as it is
