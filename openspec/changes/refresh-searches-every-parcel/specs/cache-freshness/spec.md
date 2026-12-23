## ADDED Requirements

### Requirement: The refresh searches additional parcels without risk to the run

After the refresh repeats the project's first-parcel search, it SHALL also search
additional parcels of the unit, at most 2 per project in one run. This applies to
the targeted refresh and to the whole-corpus refresh. The rules for the first-parcel
search do not change: its failure is still a failure of that project.

A failed search of an **additional** parcel SHALL NOT be a failure of the project or
of the run: the project's other cases SHALL still be re-read, the parcel SHALL be
reported as not answered, and the exit code SHALL be the one the run would have had
without it.

After 3 failed additional searches, or after 5 minutes spent on additional searches, the
run SHALL ask for no more additional parcels, SHALL say so once and name the reason, and
SHALL continue with the rest of its work. The time SHALL count answered searches too: a
search that answers only at its last attempt takes more than a minute and is not a failure.
In the whole-corpus refresh both limits apply to one slice. The limits exist because the
refresh is a step of the daily cycle, which has a time limit and stops at the first non-zero
exit.

The run report SHALL state how many additional parcels were asked, how many were not
answered, and which cases were found under one, so an incomplete search never reads as a
complete one.

#### Scenario: The refresh finds a case listed under another parcel
- **WHEN** a selected project's first-parcel search returns no new case, and one of the 2 additional parcels returns a case of the unit that the cache does not hold
- **THEN** the case is appended after the existing ids, and its milestones and header are read
- **AND** the report names the case and the parcel that returned it

#### Scenario: A stalled additional parcel does not stop the cycle
- **WHEN** the search for an additional parcel times out for one project and everything else succeeds
- **THEN** that project's cases are refreshed, the parcel is reported as not answered
- **AND** the refresh exits 0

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
