## MODIFIED Requirements

### Requirement: The cycle runs daily and is the only scheduled publisher of the report pages

The coordinator SHALL run once a day at 00:30 local time from one scheduled task, with a limit of two hours. The national-portal sweep SHALL stay its own scheduled task and SHALL run once a week on Wednesday at 03:30. Its crawl SHALL stop no later than two hours after it got the lock of the output tree, and no later than 00:15, so that a late run does not meet the next cycle. It SHALL wait for a running cycle and SHALL never make a cycle wait on purpose. The pending lane SHALL run daily at 03:00 with a limit of ten minutes. So each job starts at least 20 minutes after the limit of the job before it, and runs that start on time do not overlap. The release-diff report and the generated pages that go with it SHALL have one scheduled publisher only: the coordinator, after a finished ingest. No other scheduled task SHALL publish them.

#### Scenario: The daily run starts after the sweep window

- **WHEN** the scheduled time arrives
- **THEN** the cycle starts at 00:30, and the sweep of a Wednesday starts at 03:30, after the two-hour limit of the cycle

#### Scenario: The report has one scheduled publisher

- **WHEN** the schedule is in place
- **THEN** the coordinator is the only scheduled task that publishes the release-diff report and its pages
- **AND** the former weekly task that did so is not scheduled

#### Scenario: The computer was off at the start times

- **WHEN** Windows starts the cycle and the sweep together at a later time
- **THEN** the cycle runs first and the sweep crawls after it
- **AND** neither run ends with a held lock because of the other
