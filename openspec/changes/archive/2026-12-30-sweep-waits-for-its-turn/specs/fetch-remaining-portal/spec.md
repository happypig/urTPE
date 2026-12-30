## ADDED Requirements

### Requirement: The sweep waits for its turn

The sweep SHALL accept a longest waiting time as a run option. With it, the sweep SHALL first leave one minute for a gazette cycle that starts at the same moment. Then it SHALL wait until no gazette cycle is running and no other writer holds the output tree, and SHALL take the lock of the output tree. It SHALL look for a running cycle again after it has the lock; when one is running, it SHALL give the lock back and wait on. It SHALL never take the lock that a cycle holds. The waiting SHALL end when its time is over or when the stop time of the run is reached, whichever is first. Then the sweep SHALL write nothing but its run record, record that it found a lock held, and exit 5. Without the option it SHALL not wait: a held lock or a running cycle ends the run at once with exit 5. The run record SHALL say how many seconds the sweep waited and, when it did not get its turn, whether a cycle or another writer was in the way.

#### Scenario: Both jobs start together after a late start

- **WHEN** the cycle and the sweep start within one minute and the cycle has a gazette to ingest
- **THEN** the cycle runs to its end without meeting a lock of the sweep
- **AND** the sweep starts its crawl after the cycle has ended

#### Scenario: The lock is free between two steps of a cycle

- **WHEN** a cycle is running and no step of it holds the lock of the output tree at that moment
- **THEN** the sweep does not start its crawl

#### Scenario: A cycle starts while the sweep takes the lock

- **WHEN** a cycle starts after the sweep looked for one and before the sweep has the lock
- **THEN** the sweep gives the lock back before it reads or writes anything, and waits

#### Scenario: The waiting time is over

- **WHEN** the lock is still held at the end of the waiting time
- **THEN** the sweep writes no cache file, records `lock_held` with the time it waited and what was in the way, and exits 5

#### Scenario: The stop time comes while the sweep waits

- **WHEN** the sweep starts at 23:50 with a stop time of 00:15 and the lock is held until 00:50
- **THEN** the sweep ends at 00:15 with `lock_held` and exit 5, and starts no crawl

#### Scenario: A hand run without the option

- **WHEN** a person starts the sweep without a waiting time and another writer holds the lock
- **THEN** the sweep exits 5 at once and writes nothing but its run record

### Requirement: The run record counts the searches that did not complete

The run record SHALL hold the number of projects whose search ended in an error, apart from the number of projects that were asked and the number whose cache could not be written. A run in which every search ended in an error SHALL therefore be distinguishable from a run that found nothing.

#### Scenario: The portal is down for the whole run

- **WHEN** the sweep asks 5 projects and every request to the portal fails
- **THEN** the run record says 5 projects processed and 5 errors

#### Scenario: A quiet run

- **WHEN** the sweep asks 5 projects and the portal answers that it has none of them
- **THEN** the run record says 5 projects processed and 0 errors

## MODIFIED Requirements

### Requirement: Time-bounded execution until 06:30

The system SHALL stop initiating new fetches at a configured limit, complete any in-progress fetch, then exit. The limit SHALL be supplied as a run option, as a local wall-clock time, as a duration, or as both. A duration SHALL be counted from the moment the run holds the lock of the output tree, so that the time spent waiting does not shorten the crawl. When both are supplied, the earlier of the two SHALL stop the crawl. When neither is supplied, the stop time SHALL default to the value below.

The default is **06:30**. The previous implementation hardcoded an hour with no option to change it, and its value differed from this requirement; the option removes the disagreement by making the window explicit at launch. A wall-clock time alone is no limit after a late start, because a time that is already past means the next day.

#### Scenario: Deadline respected

- **WHEN** the current time reaches or passes the configured stop time
- **THEN** the system completes the current project's fetch (if any), skips remaining projects, and proceeds to regeneration

#### Scenario: Stop time supplied at launch

- **WHEN** the run is started with an explicit stop time
- **THEN** that time governs the run instead of the default
- **AND** the resolved stop time is reported in the run summary, so the window is visible after the fact

#### Scenario: Stop time already past at launch

- **WHEN** the run starts after the configured stop time on the same day
- **THEN** the stop time resolves to the following day rather than stopping the run immediately

#### Scenario: Malformed stop time

- **WHEN** the supplied stop time cannot be parsed
- **THEN** the run refuses to start and reports the expected format, rather than falling back to a default that may not be what was intended

#### Scenario: A late start with a duration

- **WHEN** the run is started at 09:38 with a duration of 120 minutes and gets the lock at 10:05
- **THEN** no new fetch starts after 12:05
- **AND** the run record holds that stop time

#### Scenario: A duration and a stop time

- **WHEN** the run gets the lock at 23:30 with a duration of 120 minutes and a stop time of 00:15
- **THEN** no new fetch starts after 00:15

#### Scenario: A duration alone switches the default off

- **WHEN** the run gets the lock at 05:50 with a duration of 120 minutes and no stop time
- **THEN** the crawl may go on until 07:50

#### Scenario: A duration that is no positive number

- **WHEN** the supplied duration or waiting time is negative or no number, or the duration is zero
- **THEN** the run refuses to start with exit 2, before it reads the ledger or asks the portal
