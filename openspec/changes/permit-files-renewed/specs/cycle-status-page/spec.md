## ADDED Requirements

### Requirement: The page shows the renewal of the permit files on the row of its run

The page SHALL show the result of the renewal on the row of each cycle that has one. For renewed files it SHALL state how many permits are new
and the day of the newest one, and SHALL say so when none is new. For files that were not renewed it SHALL state the word and the cause, marked
as a failure. The row SHALL keep the style of the outcome of its run, because the renewal decides nothing about a gazette. A record without a
result SHALL show nothing about the permit files.

#### Scenario: New permits

- **WHEN** a run ended as `ingested` and its record says `renewed` with 36 new permits up to 2026-11-25
- **THEN** its row shows the number and the day, and reads as finished

#### Scenario: The files were refused

- **WHEN** a run ended as `ingested` and its record says `refused` with a cause
- **THEN** its row shows the word and the cause, marked as a failure, and still reads as finished

#### Scenario: A record from before this change

- **WHEN** a record holds no result of a renewal
- **THEN** its row shows nothing about the permit files, and the page is written
