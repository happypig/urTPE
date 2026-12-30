## MODIFIED Requirements

### Requirement: The cycle runs the existing steps in a fixed order and commits only the report

The requirement's name predates this change: since it, the cycle commits and pushes the emission too. The name is kept as the stable identifier.

The system SHALL provide a coordinator that runs these steps in this order: poll the gazette page, poll the 168 list, detect a gazette to ingest, ingest it, refresh the caches whose cases await approval, look for new cases of every project, rebuild the payload from itself, run the post-ingest check, run the test suite and the viewer smoke run, and then, only after a finished ingest, publish the emission and publish the generated report pages: the release-diff report, the coverage report, the domain model and the ETL page. The emission publication SHALL run before the report publication, so the pages are committed and pushed after the data they describe. Each runs its own commit and push: between them the served site MAY show the new data with the old pages, and a lag that remains after a failed second push SHALL be visible to the deployment check and recorded as a failed publication. The coordinator SHALL add no polling, ingest, refresh, case-search or report-generation behavior of its own: each step is the existing command with its existing gates and exit codes.

The coordinator's own use of git SHALL stay read-only: one status. The commit and the push are made by two child commands the coordinator starts after the hash is recorded as finished, the emission publisher and then the report publisher; neither is a bypass of any refusal. The emission publisher SHALL stage and commit only the emission paths — the tracked files under `data/`, the viewer's payload, its file of patched values and its shell pages, and the emission's own count-and-date sentence in `openspec/config.yaml` — in one path-limited commit, and SHALL push `main` afterwards, verified by asking the remote whether it holds the commit. It SHALL commit nothing else: a file another session has staged is neither committed nor discarded by it, and stays staged for that session. Every git command it runs SHALL be unable to prompt for a credential, and a push or a remote check that exceeds its time limit SHALL be reported as a failed publication that names what did not land. A person SHALL be able to run it by hand, to retry a failed publication.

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
