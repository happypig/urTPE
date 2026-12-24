## MODIFIED Requirements

### Requirement: The first refusal stops the cycle

The coordinator SHALL stop at the first step that exits non-zero, up to and including the test and smoke steps. It SHALL NOT retry past a refusal, SHALL NOT start a later step, and SHALL NOT pass `--allow-reconcile-block` or `--no-archive` to any command. A refusal by the ingest (exit 2, 3 or 4) SHALL leave the emitted files as that command left them: the coordinator SHALL NOT repair, restore or overwrite them.

The poll of the 168 list is the one exception. A failed poll of that list SHALL NOT stop the cycle and SHALL NOT mark a hash as stopped, because the list decides nothing about a gazette. A failed poll of the gazette page SHALL stop the cycle, whether it exits non-zero, does not end in time or gives an answer that the coordinator cannot read.

A cycle that stopped at a step SHALL be recorded with that step as the failed stage. A later gazette, or a later successful step in another run, SHALL NOT make the failed stage read as successful. The hash of a cycle that did not finish SHALL NOT be recorded as finished.

A stop caused by a refusal or a failed step SHALL wait for a person: later scheduled runs SHALL record that the hash awaits diagnosis and SHALL NOT run it again. A person SHALL restart it with an explicit request naming the hash, which restarts at the failed stage. A stop caused only by a held lock, a dirty working tree or a city host that gives no answer before the ingest is transient: the next scheduled run SHALL try again.

#### Scenario: An ingest refusal stops everything after it

- **WHEN** the ingest exits 2, 3 or 4
- **THEN** no refresh, rebuild, check, test or publication step runs
- **AND** the record names the ingest as the failed stage with that exit code
- **AND** the hash is not recorded as finished

#### Scenario: A failed refresh is not hidden by a rebuild

- **WHEN** the refresh step exits non-zero
- **THEN** the rebuild does not run
- **AND** the record names the refresh as the failed stage

#### Scenario: No bypass flag is ever passed

- **WHEN** the coordinator starts any command
- **THEN** the command line holds neither `--allow-reconcile-block` nor `--no-archive`

#### Scenario: A later gazette does not mask an earlier failure

- **WHEN** a cycle stopped at a step, and a newer gazette is later acquired
- **THEN** the record of the earlier cycle still names its failed stage
- **AND** the earlier hash is still not recorded as finished

#### Scenario: A stopped gazette is not retried on its own

- **WHEN** a hash is recorded as stopped at a refusal and a later scheduled run starts
- **THEN** the run records that the hash awaits diagnosis
- **AND** it runs none of that hash's steps again

#### Scenario: A person resumes a stopped cycle by name

- **WHEN** a person asks the coordinator to resume a stopped hash
- **THEN** the cycle restarts at the failed stage and not at the first step

#### Scenario: A transient stop is retried by the next run

- **WHEN** a cycle stopped only because a lock was held or the working tree was dirty
- **THEN** the next scheduled run tries the same gazette again without a person's request

#### Scenario: A failed poll of the gazette page stops the cycle

- **WHEN** the poll of the gazette page fails, does not end in time, or gives an unreadable answer
- **THEN** the 168 list is not polled and no later step runs
- **AND** the record names the poll of the gazette page as the failed stage
- **AND** no hash is marked as stopped

#### Scenario: A failed poll of the 168 list does not stop the cycle

- **WHEN** the poll of the gazette page archives a new gazette and the poll of the 168 list fails in the same run
- **THEN** that gazette is ingested in this run, and every later step runs
- **AND** the hash is recorded as finished

## ADDED Requirements

### Requirement: A failed poll of the 168 list is recorded with its cause

The coordinator SHALL treat the poll of the 168 list as failed when it exits non-zero, does not end in time, cannot be started, or gives an answer that the coordinator cannot read. An answer whose status word the coordinator does not know is unreadable. After a failed poll the coordinator SHALL go on with the detection.

The record of the run SHALL hold the outcome of the poll as a word that is not the word of a good poll, and the cause in a field of its own, whatever the outcome of the run. The outcome, the failed stage, the reason and the exit code of the run SHALL describe the rest of the run, as they would after a good poll.

A poll of the 168 list that fails or is ended SHALL leave the last good snapshot and its state readable, so that the post-ingest check can use them.

A dry run SHALL say that the poll failed and why, SHALL go on to say what a real run would do, and SHALL NOT report a failure by its exit code for that reason alone.

#### Scenario: A quiet day with a failed 168 poll

- **WHEN** the poll of the 168 list fails and no archived gazette is newer than the dataset
- **THEN** the run is recorded as nothing new with exit code 0
- **AND** the record holds the outcome of the 168 poll and its cause

#### Scenario: A 168 poll that does not end in time

- **WHEN** the poll of the 168 list is ended at its time limit
- **THEN** the cycle goes on
- **AND** the record says that the poll timed out and names the limit

#### Scenario: A 168 answer that cannot be read

- **WHEN** the poll of the 168 list prints no status word, or a word that the coordinator does not know
- **THEN** the cycle goes on
- **AND** the record holds the outcome as unreadable, with the exit code and the last line of the error output when there is one

#### Scenario: The cause survives another outcome

- **WHEN** the poll of the 168 list fails and the run then ends for a reason of its own, such as a dirty working tree, a held lock or an ingest refusal
- **THEN** the outcome, the failed stage and the reason are those of that event
- **AND** the record still holds the outcome and the cause of the 168 poll

#### Scenario: A failed poll does not damage the last good snapshot

- **WHEN** a poll of the 168 list fails while it writes its state or its snapshot
- **THEN** the state and the snapshot of the last good poll are unchanged
- **AND** the post-ingest check reads that snapshot

#### Scenario: A dry run with a failed 168 poll

- **WHEN** the coordinator runs in dry-run mode, the gazette poll is good and the poll of the 168 list fails
- **THEN** it names the failure and its cause, and says what a real run would do
- **AND** it exits 0 and writes nothing

### Requirement: An ingest starts only when the city host answers

Before the coordinator starts an ingest, it SHALL ask the city host that the refresh step reads. It SHALL ask what the refresh asks, about a case that the city certainly holds: the parcel search, the case header and the case dates. A request that fails, an error page, whatever its status code, and an empty answer about every known case SHALL each count as no answer. One known case with three good answers SHALL be enough.

When there is no answer, the coordinator SHALL NOT start the ingest or any later step, SHALL write nothing under the emitted output tree, and SHALL NOT mark the hash as stopped. It SHALL record the run with an outcome word and an exit code of their own and with the question that had no answer, and the next scheduled run SHALL try the same gazette again without a person's request. A question that cannot be asked SHALL count as no answer.

The coordinator SHALL NOT ask when the run would start no ingest, and SHALL ask only after it found the working tree clean. A real run SHALL also find the lock of the emitted tree free first; a dry run does not test that lock, because the test writes a file. It SHALL NOT ask for the 168 list and SHALL NOT use the result of its poll, because a failure of that list alone SHALL NOT hold a gazette.

#### Scenario: The city host is down and a gazette is ready

- **WHEN** a verified gazette is newer than the dataset and the city host gives no answer
- **THEN** no ingest and no later step runs, and nothing under the emitted output tree changes
- **AND** the record names the question that had no answer, with an empty failed stage
- **AND** the hash is not marked as stopped

#### Scenario: The city host is back

- **WHEN** a gazette waited for the city host and the next scheduled run gets an answer
- **THEN** that run ingests the gazette without a person's request

#### Scenario: Only the 168 list is down

- **WHEN** the poll of the 168 list fails and the city host answers the questions about a known case
- **THEN** the gazette is ingested in this run

#### Scenario: The host answers with an error page or with nothing

- **WHEN** the city host answers with a page that is not data, or with an empty answer about every known case
- **THEN** that counts as no answer

#### Scenario: The city moved one of the known cases

- **WHEN** the answer about one known case is empty and another known case has three good answers
- **THEN** the ingest starts

#### Scenario: A run that would start no ingest does not ask

- **WHEN** no gazette is ready, or the hash goes on at a step after the ingest, or the working tree is dirty, or a real run finds the lock held
- **THEN** the coordinator sends no question to the city host

#### Scenario: A dry run with a city host that is down

- **WHEN** the coordinator runs in dry-run mode, a gazette is ready and the city host gives no answer
- **THEN** it says that the gazette would wait, and why
- **AND** it exits 0 and writes nothing
