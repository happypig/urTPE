## ADDED Requirements

### Requirement: The gazette cycle renews the licence files before its rebuild

After the renewal of the use-permit files and directly before the rebuild, the coordinator SHALL run the renewal of the licence files as a step of its own, with a time limit of its own. The renewal SHALL follow the rule of
the use-permit files for this pair: it asks for the current year first, and for the past years only when a held fact would be lost without them or when no readable file of them is held; it replaces nothing when a held licence, or a
filled field of one, would be lost.

No result of this step SHALL stop the run. The record of the run SHALL hold the result in `licence_files`, apart from the result for the use permits. For `renewed` and `unchanged` it SHALL hold the day of the
newest licence. The coordinator SHALL never accept a loss.

No other scheduled job SHALL replace a licence file, because a newer file changes the payload and only this run publishes it.

#### Scenario: New licences
- **WHEN** a gazette is ingested, and the current-year file holds nine new licences and every held one
- **THEN** the file is replaced before the rebuild, the record says `renewed` with 9, and the publication of that night holds their numbers

#### Scenario: The current year starts again
- **WHEN** the current-year file holds 2027 only, and the file of the past years ends in 2025
- **THEN** the record says `refused`, both held files stay, and the gazette is published

#### Scenario: One pair fails
- **WHEN** the renewal of the use-permit files says `refused` or `timeout`
- **THEN** the renewal of the licence files still runs, and its result stands beside it

#### Scenario: A quiet night
- **WHEN** a night has no new gazette
- **THEN** the step does not run
