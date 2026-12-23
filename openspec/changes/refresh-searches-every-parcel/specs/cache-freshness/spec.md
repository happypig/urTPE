## ADDED Requirements

### Requirement: The refresh searches additional parcels without risk to the run

After the refresh repeats the project's first-parcel search, it SHALL also search
additional parcels of the unit, up to a number per project that is a setting of the run.
The whole-corpus refresh, which a person starts, SHALL use 2. The targeted refresh SHALL
take the number from its operator, and its default SHALL be 0, because the daily cycle runs
it with the default and publishes the result with no person looking, and because it selects
few of the projects that miss a case (1 of the 8 found on 2026-12-23): the command that
searches every project's parcels reaches the others, with a person looking. The rules for the first-parcel search do not change: its
failure is still a failure of that project.

A failed search of an **additional** parcel SHALL NOT be a failure of the project or
of the run: the project's other cases SHALL still be re-read, the parcel SHALL be
reported as not answered, and the exit code SHALL be the one the run would have had
without it. The same SHALL hold for a failed read of a case found under an additional
parcel, and for such a case whose header names no case: the case SHALL leave no trace in
the cache, and its parcel SHALL be asked again later.

After 3 failed additional searches, or after 5 minutes spent on additional searches, the
run SHALL ask for no more additional parcels, SHALL say so once and name the reason, and
SHALL continue with the rest of its work. The time SHALL count answered searches too: a
search that answers only at its last attempt takes more than a minute and is not a failure.
In the whole-corpus refresh both limits apply to one slice. The limits exist because the
refresh is a step of the daily cycle, which has a time limit and stops at the first non-zero
exit.

The run report SHALL state how many additional parcels were asked, how many were not
answered, and which cases were found under one, so an incomplete search never reads as a
complete one. When the number is 0 it SHALL say that the additional searches are off.

#### Scenario: The unattended refresh asks for the first parcel only
- **WHEN** the daily cycle runs the targeted refresh with no number given
- **THEN** each selected project is searched under its first parcel only, and no search record is written
- **AND** the report says that the additional searches are off

#### Scenario: The refresh finds a case listed under another parcel
- **WHEN** the refresh runs with 2 additional parcels per project, a selected project's first-parcel search returns no new case, and one of the additional parcels returns a case of the unit that the cache does not hold
- **THEN** the case is appended after the existing ids, and its milestones and header are read
- **AND** the report names the case and the parcel that returned it

#### Scenario: A stalled additional parcel does not stop the cycle
- **WHEN** the search for an additional parcel times out for one project and everything else succeeds
- **THEN** that project's cases are refreshed, the parcel is reported as not answered
- **AND** the refresh exits 0

#### Scenario: A found case that cannot be read does not stop the cycle
- **WHEN** an additional parcel returns a new case of the unit, and the read of that case's milestones, header, implementation or rewards times out
- **THEN** the case is not in the cache, the project's held cases are refreshed, and the refresh exits 0
- **AND** the parcel is reported as not answered and is asked again by a later run

#### Scenario: A held case that cannot be read is still a failure
- **WHEN** the read of a case the cache already held times out
- **THEN** the project is reported as failed and its cache is unchanged

#### Scenario: A failed first-parcel search is still a failure
- **WHEN** the search for the unit's first parcel raises
- **THEN** the project is reported as failed, its cache is unchanged, and no additional parcel is asked

#### Scenario: The third failure ends the additional searches
- **WHEN** 3 additional searches have failed in one run and more projects remain
- **THEN** the remaining projects are refreshed with their first parcel only
- **AND** the report says that additional searches stopped, and how many projects had none

#### Scenario: Slow answers end the additional searches
- **WHEN** no additional search has failed, 5 minutes have been spent on additional searches, and more projects remain
- **THEN** the remaining projects are refreshed with their first parcel only, and the refresh exits 0
- **AND** the report names the time limit as the reason

#### Scenario: A unit with one parcel costs nothing more
- **WHEN** a selected project's unit has one parcel
- **THEN** the refresh issues the same requests as before
