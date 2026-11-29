# sweep-payload-publication Specification

## Purpose
Define how a productive nightly national-portal sweep publishes the payload it rebuilt, through the one existing emission publisher, so a night's links reach the served site and the coordinator never meets two uncommitted payload files. The sweep gains no publisher of its own.
## Requirements
### Requirement: The emission publisher has a sweep-triggered mode that skips only the record-count guard

The emission publisher SHALL accept a sweep-triggered mode. In that mode it SHALL NOT refuse a payload whose record count is lower than the committed payload's, because a sweep rebuild never changes the record count. In that mode it SHALL still refuse, with exit code 2 and nothing committed, when a tracked file under `urtpe/` or `scripts/` has an uncommitted change, when the payload's record count cannot be read, or when the number of projects that gained a national-portal link cannot be determined. It SHALL still commit only the paths it owns, in one path-limited commit, and SHALL still believe a push only after the remote reports it holds the commit. Without the mode its behaviour SHALL be unchanged, including the count guard.

#### Scenario: A sweep-triggered publication ignores the count guard

- **WHEN** the committed payload holds 1,450 records and the rebuilt payload holds 1,449
- **AND** the publisher runs in the sweep-triggered mode with the code clean
- **THEN** it commits and pushes the owned paths and exits 0

#### Scenario: The default mode still refuses a count drop

- **WHEN** the same payloads are published without the sweep-triggered mode
- **THEN** the publisher exits 2 and commits nothing

#### Scenario: Uncommitted code still stops a sweep-triggered publication

- **WHEN** a tracked file under `scripts/` or `urtpe/` has an uncommitted change
- **AND** the publisher runs in the sweep-triggered mode
- **THEN** it exits 2, commits nothing and pushes nothing

#### Scenario: An unreadable count still stops it

- **WHEN** the payload's record count cannot be read
- **AND** the publisher runs in the sweep-triggered mode
- **THEN** it exits 2 and commits nothing

#### Scenario: An uncountable link change stops it

- **WHEN** the number of projects that gained a link cannot be determined from the committed and working payloads
- **AND** the publisher runs in the sweep-triggered mode
- **THEN** it exits 2, commits nothing and pushes nothing

#### Scenario: Another session's staged file is neither committed nor discarded

- **WHEN** a file outside the owned paths is staged
- **AND** the publisher commits in the sweep-triggered mode
- **THEN** the commit holds only owned paths and the other file stays staged

#### Scenario: A payload already committed publishes nothing

- **WHEN** the owned paths equal the committed ones
- **AND** the publisher runs in the sweep-triggered mode
- **THEN** it makes no commit, does not push, and exits 0

#### Scenario: A failed push is retried by the next run

- **WHEN** the push fails after the commit was made
- **THEN** the publisher exits 1
- **AND** the next run pushes the commit that is already ahead without making a second one

### Requirement: A sweep-triggered commit says it came from a sweep

A commit made in the sweep-triggered mode SHALL carry a message that names the nightly sweep and the number of projects that gained a national-portal link in the commit. It SHALL NOT name a gazette or a gazette date, so the history never presents a sweep rebuild as an ingest.

#### Scenario: The message names the sweep and the count

- **WHEN** a sweep-triggered commit adds `twur` links to 23 projects
- **THEN** the commit message names the nightly sweep and 23
- **AND** it does not contain the word "gazette"

#### Scenario: A commit with no link change still names the sweep

- **WHEN** a sweep-triggered commit changes the payload but adds no link
- **THEN** the message names the nightly sweep and reports 0 links added

### Requirement: The sweep calls the publisher only when asked, and only after a rebuild that follows an update

The nightly sweep SHALL accept an option to publish. The option SHALL be off unless given. When it is given, the sweep SHALL run the publisher in the sweep-triggered mode as one child command if, and only if, the run updated at least one project and the viewer rebuild succeeded. In every other case the sweep SHALL NOT call the publisher. The sweep SHALL call no other publisher, SHALL write no payload path itself, and SHALL NOT commit or push on its own.

#### Scenario: Off by default

- **WHEN** the sweep updates projects and rebuilds the viewer without the publish option
- **THEN** it does not call the publisher
- **AND** its run record shows publication as skipped

#### Scenario: A productive run with the option publishes

- **WHEN** the sweep, given the publish option, updates 13 projects and the rebuild succeeds
- **THEN** it runs the publisher in the sweep-triggered mode once

#### Scenario: A run that updated nothing does not publish

- **WHEN** the sweep, given the publish option, updates no project
- **THEN** it does not call the publisher and the run record shows publication as skipped

#### Scenario: A failed rebuild does not publish

- **WHEN** the sweep, given the publish option, updates projects but the rebuild fails
- **THEN** it does not call the publisher
- **AND** the run keeps the existing rebuild-failed status and non-zero exit

#### Scenario: A held lock does not publish

- **WHEN** another writer holds the lock and the sweep exits 5
- **THEN** it does not call the publisher

### Requirement: A failed publication is recorded and never undoes the sweep's work

When the publisher exits non-zero, the sweep SHALL record the failure in its run record, SHALL exit with code 1, and SHALL leave the cache updates and the rebuilt payload as they are. The run record SHALL state the publication outcome as one of published, skipped or failed, and a failed outcome SHALL carry the publisher's exit code.

#### Scenario: A refusal is recorded, not hidden

- **WHEN** the publisher exits 2 because tracked code is uncommitted
- **THEN** the run record shows publication failed with exit code 2
- **AND** the sweep exits with code 1

#### Scenario: A failed push is recorded

- **WHEN** the publisher exits 1 because the push failed
- **THEN** the run record shows publication failed with exit code 1

#### Scenario: Cache updates survive a failed publication

- **WHEN** publication fails after 13 projects were updated
- **THEN** the 13 cache updates and the rebuilt payload files are unchanged on disk

#### Scenario: The run record states every outcome

- **WHEN** a sweep run ends in any state
- **THEN** its record has a publication field that reads published, skipped or failed

