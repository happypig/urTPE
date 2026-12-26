## ADDED Requirements

### Requirement: The page shows the publication of the applications

The table of the pending lane SHALL show for each run if its applications were published, skipped, refused or failed, and the reason when they were not published. A refused or failed publication SHALL be visibly different from a good run, although its reading was good, and a skipped one SHALL be shown as waiting. The section SHALL state the time of the newest publication.
It SHALL show a warning of its own when publication is in use and no publication is newer than 36 hours. A record from before the publication existed, and a run that was not asked to publish, SHALL be shown without a word about it.

#### Scenario: A good reading that was not published

- **WHEN** the newest run read the pages well and its push failed
- **THEN** its row is marked, and it names the failed push

#### Scenario: Two gazette nights

- **WHEN** the lane was good but gave way to the cycle, and the newest publication is 40 hours old
- **THEN** the page warns that the public applications are old, and it does not say that the lane has stopped

#### Scenario: Publication is off

- **WHEN** no run was asked to publish
- **THEN** the section is the same as before this change
