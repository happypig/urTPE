## MODIFIED Requirements

### Requirement: The cycle runs daily and is the only scheduled publisher of the report pages

The coordinator SHALL run once a day at 00:30 local time from one scheduled task, with a limit of two hours. The national-portal sweep SHALL stay its own scheduled task, SHALL run once a week on Wednesday at 03:30, and SHALL stop no later than 05:30. The pending lane SHALL run daily at 03:00 with a limit of ten minutes. So each job starts at least 20 minutes after the limit of the job before it, and runs that start on time do not overlap. The release-diff report and the generated pages that go with it SHALL have one scheduled publisher only: the coordinator, after a finished ingest. No other scheduled task SHALL publish them.

#### Scenario: The daily run starts after the sweep window

- **WHEN** the scheduled time arrives
- **THEN** the cycle starts at 00:30, and the sweep of a Wednesday starts at 03:30, after the two-hour limit of the cycle

#### Scenario: The report has one scheduled publisher

- **WHEN** the schedule is in place
- **THEN** the coordinator is the only scheduled task that publishes the release-diff report and its pages
- **AND** the former weekly task that did so is not scheduled
