# pdf-cycle-coordinator Specification

## Purpose
Runs the existing acquisition, ingest, refresh, rebuild, verification and report-publication commands in one fixed order, stops at the first refusal, and records where each run stopped, so a new gazette reaches a checked emission without a person starting a chain of commands by hand.
## Requirements
### Requirement: The cycle runs the existing steps in a fixed order and commits only the report

The requirement's name predates this change: since it, the cycle commits and pushes the emission too. The name is kept as the stable identifier.

The system SHALL provide a coordinator that runs these steps in this order: poll the gazette page, poll the 168 list, detect a gazette to ingest, ingest it, refresh the caches whose cases await approval, look for new cases of every project, rebuild the payload from itself, run the post-ingest check, run the test suite and the viewer smoke run, and then, only after a finished ingest, publish the emission and publish the generated report pages: the release-diff report, the coverage report, the domain model and the ETL page. The emission publication SHALL run before the report publication, so the pages are committed and pushed after the data they describe. Each runs its own commit and push: between them the served site MAY show the new data with the old pages, and a lag that remains after a failed second push SHALL be visible to the deployment check and recorded as a failed publication. The coordinator SHALL add no polling, ingest, refresh, case-search or report-generation behavior of its own: each step is the existing command with its existing gates and exit codes.

The coordinator's own use of git SHALL stay read-only: one status. The commit and the push are made by two child commands the coordinator starts after the hash is recorded as finished, the emission publisher and then the report publisher; neither is a bypass of any refusal. The emission publisher SHALL stage and commit only the emission paths — the tracked files under `data/`, the viewer's payload and shell pages, and the emission's own count-and-date sentence in `openspec/config.yaml` — in one path-limited commit, and SHALL push `main` afterwards, verified by asking the remote whether it holds the commit. It SHALL commit nothing else: a file another session has staged is neither committed nor discarded by it, and stays staged for that session. Every git command it runs SHALL be unable to prompt for a credential, and a push or a remote check that exceeds its time limit SHALL be reported as a failed publication that names what did not land. A person SHALL be able to run it by hand, to retry a failed publication.

The emission publisher SHALL refuse, without committing, when a tracked file under `urtpe/` or `scripts/` — the code that produced the emission — has an uncommitted change, so an emission is never committed by a commit that does not explain the code that wrote it. It SHALL commit and push only when the new payload's record count is greater than or equal to the committed payload's record count; a lower count SHALL stop the publication before the commit and wait for a person, because the dataset's measured trajectory only grows and a drop names a defect. Every path the dirty-tree check owns, except the two code directories, SHALL be committed by the emission publisher or the report publisher, so a finished cycle leaves none of them modified and the next gazette is not refused on them; and every emission path SHALL be among the paths the dirty-tree check owns, so another session's uncommitted edit to one of them stops the cycle before the ingest and is never swept into an unattended commit.

#### Scenario: A new gazette passes through every step

- **WHEN** a gazette to ingest exists and every step succeeds
- **THEN** the steps ran in the order above, each once, with the emission publication and the report publication last, the emission publication first
- **AND** the run ends with a record that names the report publication as the last stage reached and the exit code as 0

#### Scenario: The coordinator's own use of git is read-only

- **WHEN** any cycle ends, whether it finished or stopped early
- **THEN** the coordinator itself made no stage, commit, push or checkout
- **AND** the only git command it ran was a read-only status
- **AND** every commit and push of the cycle was made by the emission publisher or the report publisher, run as child commands

#### Scenario: The emission is left for review

- **WHEN** a cycle finished but its emission publication did not run, or failed at its commit, its push or the count guard
- **THEN** the emitted files other than the four generated pages are still uncommitted, or committed but unpushed, in the working tree
- **AND** a person reviews them and publishes or repairs them by hand

#### Scenario: Nothing to ingest causes no write to the emitted dataset

- **WHEN** no archived gazette is newer than the emitted dataset
- **THEN** no ingest, refresh, search for new cases, rebuild, emission publication or report publication runs
- **AND** no file under the emitted output tree is written and nothing is committed or pushed
- **AND** the run is recorded with the poll outcomes

#### Scenario: The emission is published unattended

- **WHEN** an ingest finished, the tests and the viewer smoke run passed, the code directories are clean, and the new payload's record count is not lower than the committed payload's
- **THEN** the emission paths are committed in one path-limited commit and pushed, and the remote is asked afterwards whether it holds the commit
- **AND** a push that did not land is reported as a failed publication

#### Scenario: A record-count drop stops the emission publication

- **WHEN** the new payload's record count is lower than the committed payload's
- **THEN** nothing is committed or pushed
- **AND** the run is recorded as a failed publication that names the count guard
- **AND** the hash stays recorded as finished

#### Scenario: The emission publication refuses uncommitted code

- **WHEN** a tracked file under `urtpe/` or `scripts/` has an uncommitted change when the emission publication runs
- **THEN** the step exits non-zero and commits nothing
- **AND** the run is recorded as a failed publication and the hash stays recorded as finished

#### Scenario: The emission is not published on any other run

- **WHEN** a run found nothing new, found the hash already done, was refused, stopped at a step, found a lock held, found a dirty working tree, or found a hash awaiting diagnosis
- **THEN** the emission publisher does not run

#### Scenario: A failed emission publication does not undo the ingest

- **WHEN** the emission publication fails after a finished ingest
- **THEN** the hash stays recorded as finished and the ingest does not run again
- **AND** a person retries the publication by running the emission publication by hand

#### Scenario: A retry after a failed emission push lands

- **WHEN** the emission publication committed but its push failed, and it runs again
- **THEN** it pushes the commit that is ahead of the remote and exits 0 when the push lands

#### Scenario: A stalled city does not stop the gazette

- **WHEN** the search for new cases ends early because the city does not answer
- **THEN** that step exits 0, the rebuild and the later steps run, and the gazette is published
- **AND** the search's own record says what was not asked

### Requirement: Only an archived, verified gazette that the dataset does not yet reflect starts an ingest

The coordinator SHALL start an ingest only for an archived gazette that meets all of these: its publication date is later than the publication date of the emitted dataset; its archived file matches its archive entry; and the coordinator has not recorded its hash as finished or as stopped. The coordinator SHALL decide this from the archive and from its own record, and SHALL NOT decide it from a poller's status word alone, because any earlier poll, including one started by hand or by another scheduled task, consumes a `new_gazette` status. The coordinator SHALL ingest the archived, dated file and SHALL NOT ingest the publisher's live link.

An archived gazette that the dataset already reflects, a re-upload of such a gazette, a failed check and a dry-run answer SHALL NOT start an ingest.

The coordinator SHALL keep an operational record of the hashes it finished and of the hashes it stopped on. A hash that finished SHALL NOT be ingested again, however many later runs start. That record SHALL NOT key on 編號, `recno` or `project_id`.

#### Scenario: A gazette archived by an earlier poll is still ingested

- **WHEN** a poll started by hand or by another task archived a new gazette, and this run's poll then reports the page unchanged
- **THEN** the archived gazette is still found as newer than the dataset and is ingested once in this run

#### Scenario: A verified new gazette is ingested exactly once

- **WHEN** an archived gazette is newer than the dataset, verifies, and is recorded neither as finished nor as stopped
- **THEN** it is ingested once in this run
- **AND** the next run, seeing the same hash as finished, does not ingest it again

#### Scenario: A re-upload of a gazette the dataset reflects never starts an ingest

- **WHEN** the gazette poll reports `reuploaded` for a document whose gazette the dataset already reflects
- **THEN** no ingest runs

#### Scenario: A failed or dry-run poll never starts an ingest

- **WHEN** the gazette poll reports `failed` or `would_download` and no archived gazette is newer than the dataset
- **THEN** no ingest runs

#### Scenario: A gazette that does not verify is refused

- **WHEN** an archived gazette is newer than the dataset but its file does not match its archive entry
- **THEN** no ingest runs
- **AND** the run is recorded as stopped at the detection step with the mismatch as the reason

#### Scenario: A completed cycle is not repeated

- **WHEN** a cycle has finished for a hash and a later run sees the same archived gazette
- **THEN** the later run records that the hash is already done
- **AND** no ingest, refresh or rebuild runs for it

#### Scenario: Older archived gazettes are never ingested

- **WHEN** the record is empty and the archive holds gazettes that are all older than or equal to the dataset's publication date
- **THEN** none of them is treated as a gazette to ingest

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

### Requirement: The report is published only after a finished ingest, and a failed publication never undoes the ingest

After the test and smoke steps have succeeded, the coordinator SHALL record the gazette's hash as finished, and only then run the publication steps. The report publication step SHALL NOT run on a run that did not finish an ingest, and SHALL NOT run when the emission publication that precedes it failed, because the pages would describe an emission that did not land. A failure of a publication step, including its refusal when the report generator's source has uncommitted changes, SHALL be recorded as a failed publication with the step's own exit code, SHALL leave the hash finished, and SHALL NOT start the ingest again. A later run SHALL NOT publish again for a finished hash. A person SHALL retry a failed publication by running the publication step by hand.

#### Scenario: The report is published after a finished ingest

- **WHEN** an ingest finished, the test and smoke steps succeeded, and the emission publication succeeded
- **THEN** the hash is recorded as finished
- **AND** the report publication step runs as the last step

#### Scenario: The report is not published on any other run

- **WHEN** a run found nothing new, found the hash already done, was refused, stopped at a step, found a lock held, found a dirty working tree, found a hash awaiting diagnosis, or its emission publication failed
- **THEN** the report publication step does not run

#### Scenario: A failed publication does not undo the ingest

- **WHEN** the report publication step exits non-zero after a finished ingest
- **THEN** the run is recorded as a failed publication with that exit code
- **AND** the hash stays recorded as finished
- **AND** the ingest does not run again

#### Scenario: The publication step refuses because the generator is not committed

- **WHEN** the report publication step exits 2 because the report generator's source has uncommitted changes
- **THEN** the run is recorded as a failed publication with exit 2
- **AND** the hash stays recorded as finished

#### Scenario: A resumed cycle that finishes publishes the report

- **WHEN** a person resumes a stopped hash and every remaining step succeeds
- **THEN** the report publication step runs last

#### Scenario: A later run does not publish again

- **WHEN** a later run sees a hash that finished, whether its publication succeeded or failed
- **THEN** the report publication step does not run for it

### Requirement: The coordinator never holds the emitted tree's lock, and a held lock stops the cycle

The coordinator SHALL NOT hold the single-writer lock over the emitted output tree across the commands it starts: each command that writes takes its own lock. Before the first step that writes the emitted files or the cache, the coordinator SHALL check that no other writer holds that lock. If a writer holds it at the start, or any command exits 5 because it does, the coordinator SHALL stop, record the exit 5 and the step, and write nothing for that step.

The coordinator SHALL NOT assume the cache is unchanged between two steps, because another writer, such as the nightly sweep, may run between them.

Two cycles SHALL NOT run at once. The coordinator SHALL use a lock of its own, over a different location from the emitted output tree, so that a second cycle that starts while one is running stops and records that it did, and so that the commands a cycle starts are never blocked by it.

#### Scenario: A writer holds the lock when the cycle starts

- **WHEN** another run holds the single-writer lock over the emitted tree at the start of a cycle that has a gazette to ingest
- **THEN** the cycle stops before any write step with exit 5 recorded
- **AND** the emitted files and the cache are unchanged

#### Scenario: A writer takes the lock between two steps

- **WHEN** a step exits 5 because another writer took the lock after the previous step finished
- **THEN** the cycle stops at that step with exit 5 recorded
- **AND** the hash is not recorded as finished, so the next run resumes the cycle

#### Scenario: The coordinator leaves the emitted tree's lock free between steps

- **WHEN** the coordinator is between two steps
- **THEN** it holds no single-writer lock over the emitted tree
- **AND** the child command that follows can take it

#### Scenario: A second cycle starts while one runs

- **WHEN** a cycle is already running and a second one starts
- **THEN** the second stops without running any step
- **AND** it records that another cycle was running

### Requirement: The cycle refuses a dirty working tree

Before the first step that writes the emitted files or the cache, the coordinator SHALL check the working tree for uncommitted changes in the paths a cycle owns, which SHALL be a fixed, documented list. The list SHALL name the emitted files, the four generated pages, and the two code directories `urtpe/` and `scripts/`, so that an ingest never runs with uncommitted changes to the code it runs. Only tracked files that changed count: an untracked file SHALL NOT stop a cycle. If anything other than this cycle has changes there, including the output of an earlier cycle that no one has reviewed and committed, the coordinator SHALL stop, record the paths as the reason, write nothing, and leave the next run to try again. Uncommitted changes outside the owned paths SHALL NOT stop a cycle. A run that has nothing to ingest SHALL NOT be stopped by a dirty tree.

#### Scenario: An owned path has uncommitted changes

- **WHEN** a path the cycle owns carries an uncommitted change and a gazette is ready to ingest
- **THEN** the cycle stops before any write step
- **AND** the record lists the dirty paths as the reason
- **AND** nothing is written or discarded

#### Scenario: The previous cycle's output is not yet committed

- **WHEN** a cycle finished and a person has not yet committed its output, and a newer gazette is then ready
- **THEN** the new cycle stops with the dirty paths recorded as the reason
- **AND** the newer gazette waits, untouched, for the next run

#### Scenario: Uncommitted code stops a cycle

- **WHEN** a tracked file under `urtpe/` or `scripts/` has an uncommitted change and a gazette is ready to ingest
- **THEN** the cycle stops before any write step
- **AND** the record lists that file as the reason, and the next run tries again

#### Scenario: An untracked file does not stop a cycle

- **WHEN** the only difference under `urtpe/` or `scripts/` is a new untracked file
- **THEN** the cycle runs as normal

#### Scenario: An unrelated path is dirty

- **WHEN** only paths outside the owned list carry uncommitted changes
- **THEN** the cycle runs as normal

#### Scenario: A quiet day with a dirty tree

- **WHEN** the tree is dirty in an owned path and no gazette is ready to ingest
- **THEN** the run records that nothing was new and does not stop for the dirty tree

### Requirement: Every run is recorded, including the ones that find nothing

The coordinator SHALL append one structured record for every run it starts, whatever the outcome: the time, the poll outcomes, the gazette hash when one was involved, the last stage reached, the failed stage when there was one, the exit code, and the outcome as a word (nothing new, ingested, refused, stopped, already done, awaiting diagnosis, publication failed). A run that found nothing SHALL be recorded as such, so a period with no run is distinguishable from a period with nothing to do. A failed emission publication and a failed report publication are both publication failures; the record names which one by its failed stage.

A dry run SHALL run only read-only steps, SHALL report which steps it would take, including the emission publication and the report publication when a gazette is ready, and SHALL write no record, no archive file and nothing under the emitted output tree.

#### Scenario: A run with nothing new is recorded

- **WHEN** a cycle starts and the polls find nothing new
- **THEN** one record states that nothing was new, with the time

#### Scenario: A gap between runs is visible from the records alone

- **WHEN** no record exists for longer than the expected interval
- **THEN** the gap is detectable from the records without inspecting the publisher

#### Scenario: A dry run writes nothing

- **WHEN** the coordinator runs in dry-run mode
- **THEN** it reports the steps it would take
- **AND** no record, archive file or emitted file is written

#### Scenario: A dry run names the report publication

- **WHEN** the coordinator runs in dry-run mode and a gazette is ready to ingest
- **THEN** the steps it reports end with the emission publication and the report publication, the emission publication first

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

### Requirement: A cycle that stops at the gazette poll says how often the poll asked

When the poll of the gazette page fails and the cycle stops there, the record of the run SHALL name the cause that the poll gave and the number of tries that the poll made. The coordinator SHALL start the poll once in a run. The tries belong to the poll, and the coordinator SHALL NOT start it again after a failure.

When the poll did not end in time, gave an answer that the coordinator cannot read, or did not say how often it asked, the record SHALL NOT state a number of tries.

#### Scenario: The poll failed every try

- **WHEN** the poll of the gazette page exits non-zero and says that it made three tries
- **THEN** the cycle stops with that poll as the failed stage
- **AND** the reason in the record holds the number three and the cause
- **AND** the poll was started once

#### Scenario: A poll that was ended

- **WHEN** the coordinator ends the poll of the gazette page at its time limit
- **THEN** the reason says that the poll timed out, and it states no number of tries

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

### Requirement: The record names a ledger line that stopped the ingest

When the ingest refuses because a line of the correction ledger cannot be read, the coordinator SHALL record the run as refused at the ingest with that exit code, and the reason SHALL hold the message of the ingest with the numbers of the lines. It SHALL run no later step, and the hash SHALL wait for a person as after every other refusal of the ingest.

#### Scenario: The ingest names line 4

- **WHEN** the ingest ends with exit code 8 and its message names line 4 of the ledger
- **THEN** the run is recorded as refused, with the ingest as the failed stage, exit code 8 and a reason that names line 4
- **AND** no later step runs

#### Scenario: The line is repaired

- **WHEN** a person repairs the line and resumes the hash
- **THEN** the cycle starts again at the ingest

#### Scenario: The message is missing

- **WHEN** the ingest ends with exit code 8 and wrote no message
- **THEN** the reason names the step and the exit code, as for every other failed step

