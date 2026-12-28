## ADDED Requirements

### Requirement: The cycle renews the permit files directly before its rebuild

In a run that takes a gazette through its steps, the coordinator SHALL start the command that renews the permit files after the search for
new cases and directly before the rebuild. It SHALL start that command in no other run and at no other place, so the files change only
in a run whose payload is published or waits for a person. A run that is resumed at the rebuild or later SHALL NOT start it again.

The result SHALL NOT stop the cycle and SHALL NOT mark the hash as stopped, whether the command exits non-zero, does not end in time, gives
an answer that the coordinator cannot read, or cannot start. The rebuild then reads the held files. This step is an exception to the
requirement "The first refusal stops the cycle", beside the poll of the 168 list that the requirement names.

The record of the run SHALL hold the word of the command, its cause when the files were not renewed, how many permits are new, their
numbers as the command names them, and the day of the newest permit. The record of a run that did not reach the step SHALL hold no such result. The coordinator
SHALL NOT pass an accepted loss to the command. A dry run SHALL NOT start it.

#### Scenario: A gazette brings newer permits

- **WHEN** a gazette is ingested and the command reports `renewed` with 36 new permits
- **THEN** the rebuild runs after it and reads the new files
- **AND** the record of the run holds the word, the number 36 and the numbers of the permits

#### Scenario: The download fails on a gazette night

- **WHEN** the command exits non-zero, passes its time limit, gives an unreadable answer or cannot start
- **THEN** the rebuild and every later step run, and the gazette is published
- **AND** the record holds the failure with its cause, and its outcome is `ingested` with exit code 0

#### Scenario: The ingest refuses the gazette

- **WHEN** the ingest exits non-zero
- **THEN** the command does not start and the permit files stay

#### Scenario: A later step stops the cycle

- **WHEN** the files were renewed and the tests fail afterwards
- **THEN** the record names the tests as the failed stage and still holds the result of the renewal
- **AND** a resume at the tests does not start the command

#### Scenario: A quiet night

- **WHEN** no gazette is newer than the dataset
- **THEN** the command does not start and no request goes to data.taipei

#### Scenario: A cycle on another archive root

- **WHEN** a person starts the cycle with an archive root of their own
- **THEN** the command gets the same archive root and changes no file of the live one
