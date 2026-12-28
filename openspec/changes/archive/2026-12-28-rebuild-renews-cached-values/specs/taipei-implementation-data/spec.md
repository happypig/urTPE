## MODIFIED Requirements

### Requirement: Attach per-record implementation snapshots

Each approval record SHALL carry an optional `implementation` snapshot of its
anchored case's third.ashx payload (including `case_id` provenance) when that
case has a non-empty payload. Records whose anchored cases have empty or no
payloads SHALL carry none. A rebuild from the emitted payload SHALL take the
snapshot from the cache, as an ingest does, so the snapshot that the payload
held never stays beside a newer one. A project without a discovery result, or
whose result names a failed request, keeps what the payload holds. The field is additive and optional: existing
emitted objects and consumers are unaffected, and `schema_version` is
unchanged.

#### Scenario: Anchored case with payload rides on its record
- **WHEN** a record anchors to a case whose implementation payload is non-empty
- **THEN** that record carries an `implementation` snapshot of that payload
  naming the case_id

#### Scenario: Sibling case without payload
- **WHEN** a record anchors to a case whose implementation payload is empty
- **THEN** that record carries no implementation snapshot

#### Scenario: A rebuild after a refresh
- **WHEN** the payload holds a snapshot of a case, a refresh has stored a newer payload of that case, and the emitted
  payload is rebuilt
- **THEN** the record carries the newer snapshot

#### Scenario: The case has no payload any more
- **WHEN** the payload holds a snapshot on a record, and the cache holds no payload for a case of that record
- **THEN** the rebuilt record carries no implementation snapshot

#### Scenario: The cache is missing and the city does not answer
- **WHEN** a payload is rebuilt, no cache exists for one of its projects, and the live search for it fails
- **THEN** the records and the cards of that project keep what the payload holds

#### Scenario: A rebuild on an unchanged cache
- **WHEN** a payload is rebuilt from the same caches that its ingest used
- **THEN** the emitted payload files are byte for byte the same

### Requirement: Emit implementation milestones and objects at project level

Emission SHALL attach implementation outcomes at PROJECT level (the built outcome
belongs to the project, with the carrying case recorded as provenance), bumping
`schema_version` to 2:

- `milestones_taipei` SHALL additionally carry 開工日期 (`Eng_Start_Date`) and
  使照核發日期 (`Ulic_Date`) — and 成果報備日期 (`Report_Date`) when non-empty —
  sourced from the case whose payload contains them.
- An optional `implementation` object SHALL carry the non-date third.ashx fields
  (實施方式, 基地面積, 土地使用分區, 產權/安置/停車/費用 statistics) plus the
  provenance case_id.
- An optional `rewards` object SHALL carry the fourth.ashx 容積獎勵 fields.
- Both objects SHALL come from the cache on every emission that reads it, also on a
  rebuild from the emitted payload: when no case has the data and no request failed, the
  project SHALL carry no object, whatever the reloaded payload held.
- Consumers of the version-1 schema SHALL keep working: all new fields are optional
  and no existing field changes meaning.

#### Scenario: Project with a completed case emits milestones
- **WHEN** a project's discovered cases include one whose implementation payload has
  `Eng_Start_Date` 2013/09/10 and `Ulic_Date` 2016/08/29
- **THEN** the emitted project carries `milestones_taipei` entries
  開工日期 = 2013/09/10 and 使照核發日期 = 2016/08/29, and `schema_version` = 2

#### Scenario: Provenance recorded
- **WHEN** implementation values are emitted for a project
- **THEN** the emitted `implementation` object identifies which case_id supplied them

#### Scenario: Project with no implementation data
- **WHEN** every discovered case returns empty third/fourth payloads (e.g. projects
  still under review)
- **THEN** the emitted project has no `implementation`/`rewards` objects (or empty
  ones), no new milestone labels, and remains valid under the version-1 consumer
  contract

#### Scenario: A rebuild without data in the cache
- **WHEN** the emitted payload holds an `implementation` and a `rewards` object for a project, no case in its cache has
  either payload, and the payload is rebuilt
- **THEN** the project carries neither object
