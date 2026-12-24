## ADDED Requirements

### Requirement: The last answer of each source is recorded for each project

The system SHALL keep, for each project cache, the time when a portal last answered,
separately for the parcel search, the review dates, the headers, the permit data, the
national page and the national title search. Every job that asks a portal for a whole
project SHALL write it: the refresh, first discovery, the search for new cases and the
national sweep, and the repair tools that ask one of these questions.

A time SHALL be written only when the portal answered every request of that source for
that project in that run. A stored copy of a page, a failed request, and a reply that is
not an answer of the service (a block page) SHALL NOT write one. An answer that says
"nothing" is an answer. The time SHALL NOT be later than the answer.

The record SHALL be a file of its own. Writing it SHALL NOT change `result.json` or its
last-write time, and SHALL NOT create a cache directory. A missing or damaged record
SHALL read as "no record". No time SHALL be derived from the time of a file.

#### Scenario: A refresh records what answered

- **WHEN** a refresh asked the parcel search, the dates and the headers of all three cases of a project, and every request was answered
- **THEN** the record holds the time of this run for the search, the dates and the headers
- **AND** the other sources keep their earlier times

#### Scenario: Two of three cases answered

- **WHEN** the request for the header of the third case fails
- **THEN** the times of the dates and the headers stay as they were

#### Scenario: A block page is not an answer

- **WHEN** the city answers a request for review dates with a page that is not data
- **THEN** the time of the dates stays as it was

#### Scenario: A stored page is not an answer

- **WHEN** a refresh reads the national page from its stored copy
- **THEN** the time of the national page stays as it was

#### Scenario: The city says that there is nothing

- **WHEN** the parcel search answers that it has no case
- **THEN** the time of the search is the time of this run

#### Scenario: A sweep that found no page

- **WHEN** the sweep reads every result list for a project and no page matches
- **THEN** the time of the national search is recorded
- **AND** a search that ended in an error records none

#### Scenario: A look writes nothing

- **WHEN** the search for new cases runs without `--apply`
- **THEN** no record is written

### Requirement: The 168 list is read once in a run

The refresh of the gazette cycle and the whole-corpus refresh SHALL download the 168 list
once in a run and use it for every project. An empty list is the known failure of the service, so it SHALL NOT be
kept as the answer; the run SHALL ask again for it, three times at most.

#### Scenario: The refresh of a gazette night

- **WHEN** the cycle refreshes 103 projects
- **THEN** the 168 list is downloaded once

#### Scenario: The service answers with an empty list

- **WHEN** the first download returns no row and the second one returns the list
- **THEN** the second one is used for every later project

## MODIFIED Requirements

### Requirement: The refresh re-fetches the implementation layer per case

The refresh SHALL re-fetch the implementation payload (the 執行階段 endpoint) and
the rewards payload (the 獎勵資料 endpoint) for every **live** case that
carries an approval date and has no implementation entry, and SHALL store the
replies per case. The refresh previously fetched only the milestones endpoint
and the case header, so a project whose implementation payload was empty stayed
empty: `文山區-實踐段二小段-641地號等1筆` had no 開工 and no 使照 while the live
implementation endpoint for its case `09009032` holds `2004/09/24` and
`2007/10/31`.

The selection SHALL be per case, not per project: a project whose payload
holds entries for other cases still needs the missing one (`萬華區-青年段一小段-130地號等3筆`
holds payload entries for two of its three cases, and the missing one is the one
that carries the dates).

The refresh SHALL also read the implementation payload again for a live case that
has an entry, while the case can still change: it carries an approval date, its
status is not closed and not 無, its entry has no 使照 date, and its status is not
已完工 or 完成成果備查. On 2026-12-24, 334 cases were under construction with no 使照
date, and no job asked for them again. The rewards payload SHALL NOT be read again.
A reply with data SHALL replace the entry, and the report SHALL name every date
that came, changed or went.

A second reading SHALL NOT put the refresh at risk. When it fails, or when its reply
is empty or no answer, the entry SHALL stay, the report SHALL name the case, and the
project SHALL NOT fail for it. The second readings of one run, or of one slice of the
whole-corpus refresh, SHALL share a limit on failures, and in the gazette cycle also on
time; what the limit left out SHALL be counted.

An empty reply for a case without an entry SHALL leave it without one, and SHALL
NOT be stored as an empty entry.

#### Scenario: A case with no implementation entry gains one

- **WHEN** a live case carries `核定日期` and the cache holds no implementation entry for it, and the endpoint returns `{"Eng_Start_Date": "2004/09/24"}`
- **THEN** the refreshed cache holds that entry for the case
- **AND** the project's merged projection is unchanged by the fetch

#### Scenario: A case that already has an implementation entry is not re-fetched

- **WHEN** a live case carries `核定日期` and the cache already holds an implementation entry for it that can no longer change: the entry has a 使照 date, or the status is 已完工 or 完成成果備查
- **THEN** the refresh issues no implementation request for that case

#### Scenario: An empty reply stores nothing

- **WHEN** the implementation endpoint returns no fields for a selected case
- **THEN** a case without an implementation entry still has none
- **AND** a case with an entry keeps it as it was

#### Scenario: The use permit of a building under construction arrives

- **WHEN** a live case holds `Eng_Start_Date = 2023/05/02` and no 使照 date, and the endpoint now returns `Ulic_Date = 2026/12/01` too
- **THEN** the refreshed cache holds both dates, and the report names the new one
- **AND** the next refresh issues no implementation request for that case

#### Scenario: A stalled second reading does not stop the cycle

- **WHEN** the endpoint fails for a case whose entry the cache holds
- **THEN** the entry stays, the other cases and projects are refreshed, and the refresh step of the cycle ends with exit 0

#### Scenario: The limit of the second readings is reached

- **WHEN** three second readings of a run failed
- **THEN** the run asks for no more held permits, goes on with everything else, and says how many it left out

### Requirement: The whole-corpus refresh runs in resumable slices

The system SHALL provide a whole-corpus refresh that brings every project
cache to the current state — new-case discovery (B1), status re-derivation
(B5), a cleared status kept as a value (B6), the view-page absorb (C2), and
the per-case headers (§7 4.1) — running in slices of about 100 projects
(user decision 2026-11-04). Each slice SHALL take the single-writer lock,
write into `data/.link_cache/` only, record a checkpoint naming its
finished projects, and release the lock. A project SHALL count as finished only
when no source that was asked for it failed; a project that failed SHALL be named,
SHALL be asked again by a re-run, and SHALL make the run end with a non-zero exit. The tracked datasets
(`projects.json`, `viewer/projects.data.js`) SHALL be emitted once, after
the last slice, through the standing emission path. A re-run SHALL skip the
projects the checkpoint records as finished.

A new pass SHALL be possible: on request the tool SHALL put the old checkpoint aside
under a dated name, under the lock, and start with every project. A dry run SHALL
change nothing. The given delay SHALL separate any two requests of the run, a
retry included. The 168 list SHALL be read once in a run.

The refresh SHALL ask the parcel search, and the dates and the header of every
case, for every project. A finished case (已完工 / 完成成果備查, or a 使照 date)
SHALL skip its permit data only. The national page is asked on request, or when no
copy of it is stored. It is one request for a project, so the tool SHALL compare the content of the page and
not its 資料更新日期: on 2026-12-13 the date had moved on 27 of 30 pages and the
data on one. A reply that is not such a page SHALL change no copy and no date.
Every skip SHALL be counted in the run report per source, so "not asked" never
reads as "asked and empty". The refresh SHALL reuse the standing `refresh_project`
per project. Each slice SHALL run under the coverage guard; when the guard finds a
loss, the run SHALL stop with a non-zero exit and SHALL record no checkpoint for
that slice.

#### Scenario: A slice is resumable

- **WHEN** the whole-corpus refresh is interrupted during slice 4 of 7
- **THEN** a re-run skips the projects slices 1–3 finished
- **AND** it resumes from slice 4's first unfinished project

#### Scenario: Each slice takes the lock

- **WHEN** a slice refreshes its projects
- **THEN** the single-writer lock is held for the slice's writes and released after
- **AND** the tracked datasets are not touched by the slice

#### Scenario: The emission happens once, after the last slice

- **WHEN** the checkpoint records every payload project as finished
- **THEN** the standing `--from-js` emission path produces the tracked datasets once
- **AND** the emission-fault check and the coverage guard run over the final state

#### Scenario: A finished case skips its header fetch

- **WHEN** a case's status is 已完工 or 完成成果備查, or its permit data carries a 使照 date
- **THEN** the refresh sends no request for its permit data, and the report counts it as skipped
- **AND** its header is read, because its status can still change

#### Scenario: A moved page re-absorbs

- **WHEN** the tool is asked to read national pages again and the live page of a project names another date or another case than the cache
- **THEN** the cache holds the dates of the live page, both copies of the page are the live one, and any case id the page newly names is fetched
- **AND** the report names each difference

#### Scenario: The report counts every skip

- **WHEN** the refresh completes
- **THEN** the report prints fetched / skipped-unchanged / failed per source
- **AND** a failure names the project, never silently dropped

#### Scenario: A new pass after a finished one

- **WHEN** the checkpoint names every project and the tool is started with a reset
- **THEN** the old checkpoint is kept under a dated name and every project is refreshed

#### Scenario: A project that failed is not finished

- **WHEN** the city stalls while the tool reads a header of one project of a slice
- **THEN** the checkpoint does not name that project, the report does, and the run ends with a non-zero exit
- **AND** a re-run asks for that project again

#### Scenario: A slice that loses coverage stops the run

- **WHEN** a project of the slice loses its national dates
- **THEN** the run stops with a non-zero exit, records no checkpoint for that slice, and starts no other slice

#### Scenario: A block page in place of a national page

- **WHEN** the national portal answers a page request with a page that has no project title
- **THEN** both stored copies and the dates in the cache stay as they were, and the project is named as failed
