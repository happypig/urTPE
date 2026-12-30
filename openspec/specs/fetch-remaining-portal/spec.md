# fetch-remaining-portal Specification

## Purpose

Fetches missing national portal data for projects lacking twur links by performing targeted searches on the national portal, parsing 推導歷程 milestones, and writing results to per-project caches - all within a time-bounded, sequential, polite fetch loop that logs failures and continues.
## Requirements
### Requirement: Targeted portal search by land core

The system SHALL search the national portal list endpoint for each project lacking a twur link, using the project's section and its anchor record's **named first parcel** — the parcel immediately preceding 地號 in the anchor case name — as keywords in a `?title=` query parameter. The parcel keyword SHALL NOT be derived positionally from an enumerated land string. The system SHALL read the list pages of that search in order until a page adds no result it has not already seen, bounded by a fixed page cap, so that a section with more results than one list page holds is searched in full. A search that could not read every page it set out to read SHALL NOT be reported as a negative.

#### Scenario: Single unique view_id found
- **WHEN** the search for "中山段一小段254" returns exactly one `/view/` link
- **THEN** the system records that view_id and proceeds to fetch the view page

#### Scenario: Multiple view_ids found
- **WHEN** the search returns multiple `/view/` links
- **THEN** the system probes them in screened order under the probe-breadth rule and takes the first strict identity match

#### Scenario: No view_ids found
- **WHEN** the search returns zero `/view/` links
- **THEN** the system logs "no match" and skips to the next project

#### Scenario: Enumerated land string resolves to named first parcel
- **WHEN** the anchor record's land string enumerates parcels before 地號 (e.g., "寶清段四小段599、599-1、601、…、623地號等27筆土地")
- **THEN** the parcel keyword is the named first parcel (599), never the last enumerated parcel (623)

#### Scenario: Anchor parcel used verbatim across runs
- **WHEN** two projects share a section but are named after different parcels
- **THEN** each candidate carries its own anchor parcel and neither can satisfy the other's strict match

#### Scenario: Results span several list pages
- **WHEN** the search for a section returns 10 results on its first list page and 8 on its second
- **THEN** all 18 results are candidates for the probe-breadth rule, not only the first 10

#### Scenario: A page that adds no new result ends the reading
- **WHEN** a list page holds no `/view/` link that earlier pages did not already hold, or the page cap is reached
- **THEN** the system requests no further list page for that search

#### Scenario: A later list page fails after earlier pages answered
- **WHEN** the first list page answers and a later list page fails, or the stop time passes between list pages, and no probed page satisfies the strict identity match
- **THEN** the search is reported as an error, never as a negative, and no no-match entry is recorded for the project

#### Scenario: A later list page fails but a probed page matches
- **WHEN** a later list page fails and one of the results already read satisfies the strict identity match
- **THEN** the match is used, as for any partial failure that still matched

### Requirement: View page fetch and 推導歷程 parsing

The system SHALL fetch each resolved view page and extract the 推導歷程 milestone table (visible `type4_table` with 項目/日期 headers) into a milestone dictionary.

#### Scenario: Milestones successfully extracted
- **WHEN** the view page contains a visible `type4_table` with 項目/日期 headers and rows
- **THEN** the system extracts all label/date pairs matching the ROC date pattern and stores them in the project's national_milestones

#### Scenario: Empty or missing milestone table
- **WHEN** the view page has no type4_table or the table has no dated rows
- **THEN** the system records an empty national_milestones dict and does not error

### Requirement: Cache update with twur and milestones

The system SHALL write the discovered `twur_view_id`, `twur_url`, and `national_milestones` into the project's per-project cache file (`data/.link_cache/<project>/result.json`), preserving any existing fields.

#### Scenario: Cache updated successfully
- **WHEN** milestones (possibly empty) and view_id are available
- **THEN** the cache file is written with `twur_view_id`, `twur_url`, and `national_milestones` merged into existing data

### Requirement: Sequential polite fetch with 3-5 min intervals

The system SHALL process projects sequentially, waiting a random interval of 180-300 seconds between each project's fetch attempt.

#### Scenario: Interval enforced
- **WHEN** one project's fetch completes (success or failure)
- **THEN** the system waits a random duration between 180 and 300 seconds before starting the next project

### Requirement: Retry on transient failures

The system SHALL retry failed fetches up to 3 times with exponential backoff (2s, 4s, 8s) on connection errors, timeouts, or HTTP 5xx responses before logging failure and continuing.

#### Scenario: Retry succeeds
- **WHEN** a fetch fails with a transient error and succeeds on a subsequent retry
- **THEN** the system proceeds normally with the successful response

#### Scenario: All retries exhausted
- **WHEN** all 3 retries fail
- **THEN** the system logs the failure with error details and proceeds to the next project

### Requirement: Prioritization by recent 現況 date

The system SHALL build the candidate list from projects lacking twur links, excluding any project recorded in the no-match ledger whose last probe is newer than the re-probe TTL, and SHALL process remaining projects in descending order of their anchor 現況 date (most recent first) to maximize 使用核發日期 discoveries.

#### Scenario: Ordering applied
- **WHEN** the candidate list is built from `viewer/projects.data.js`
- **THEN** projects without twur, and not excluded by the no-match ledger, are sorted by their 現況 node date descending before processing begins

#### Scenario: Recently probed no-match skipped
- **WHEN** a project missing twur has a no-match ledger entry probed within the re-probe TTL
- **THEN** the project is excluded from this run's candidate list and counted in the run summary as skipped

#### Scenario: Stale entry re-enters queue
- **WHEN** a project's only no-match ledger entry is older than the re-probe TTL
- **THEN** the project is included in the candidate list again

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

### Requirement: Auto-regenerate viewer on completion

The system SHALL invoke the CLI to regenerate `viewer/projects.data.js` from the updated caches after the fetch loop ends (whether by completion or 06:30 timeout).

#### Scenario: Viewer regenerated
- **WHEN** the fetch loop ends
- **THEN** the system runs `python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer --links` and waits for completion

### Requirement: Failure logging without blocking

The system SHALL log every fetch failure (project_id, view_id, error, timestamp) to stderr and a JSON log file, then immediately continue to the next project.

#### Scenario: Failure logged and queue continues
- **WHEN** a project's all retries are exhausted
- **THEN** the failure is appended to `data/.link_cache/fetch_failures.json` and the next project begins after the polite interval

### Requirement: No-match ledger persistence

The system SHALL record every candidate that **completes** targeted search without a match into a persistent ledger (`data/.link_cache/no_match_ledger.json`) keyed by project_id with the probe timestamp and the view_ids checked, and SHALL remove a project's entry when that project later gains a twur link.

A candidate whose search or view-page fetches **failed** has not completed targeted search and SHALL NOT be recorded as a no-match. Such an outcome SHALL be recorded as a distinct class, carrying the same entry shape but no re-probe exclusion, so the project is eligible again on the next run. A transport failure and a genuine negative must be distinguishable from the ledger alone, because the two are the same observation to a reader who did not watch the run.

This covers the whole search, not only the probes taken after it. A search that could not be performed at all is an error, exactly as a run of failed probes is: neither establishes that the portal lacks the case.

#### Scenario: No-match recorded

- **WHEN** targeted search finishes for a candidate, every fetch succeeds, and no view page satisfies the strict matcher
- **THEN** the ledger gains or updates the project's entry with the current timestamp before processing continues

#### Scenario: Ledger cleared on later match

- **WHEN** a candidate with an existing ledger entry matches a view page and its cache is updated
- **THEN** the project's entry is removed from the ledger

#### Scenario: Ledger survives restarts

- **WHEN** the fetch script exits and a later run starts
- **THEN** previously recorded no-match entries are still honored by candidate selection

#### Scenario: A failed fetch is not a negative

- **WHEN** every view-page fetch for a candidate raised a transport error
- **THEN** the candidate is not recorded as a no-match
- **AND** the ledger gains or updates an entry identifying the outcome as an error rather than a miss
- **AND** the project is eligible for probing on the next run rather than excluded until its timestamp expires

#### Scenario: A partial failure that still matched is a match

- **WHEN** some probes raise and a later probe returns a page satisfying the strict matcher
- **THEN** the candidate is treated as matched
- **AND** no error class is recorded, because the outcome was determined

#### Scenario: A search that could not be run is not a negative

- **WHEN** the portal search request for a candidate raised a transport error, so no candidate view pages were ever obtained
- **THEN** the candidate is not recorded as a no-match
- **AND** an error entry is recorded, with no view ids checked, because nothing was learned about the portal's contents
- **AND** the project is eligible for probing on the next run

#### Scenario: A search that ran and found nothing is a negative

- **WHEN** the portal search request succeeded and returned no candidate view pages
- **THEN** the candidate is recorded as a miss
- **AND** the exclusion applies, because the portal answered and held nothing for that section

#### Scenario: A failed search is distinguishable from an empty one

- **WHEN** one ledger entry records an empty search that failed and another records an empty search that ran
- **THEN** the two are told apart by their recorded outcome rather than by the absence of checked view ids
- **AND** both carry an empty `view_ids_checked` list, so that list alone does not distinguish them

### Requirement: Re-probe TTL

The system SHALL treat no-match ledger entries as expired after a configurable time-to-live (default 14 days), after which the project becomes eligible for probing again. An entry recording an **error** rather than a no-match SHALL NOT carry this exclusion: it was never a negative, so it must not suppress re-probing for any interval.

#### Scenario: Expired entry allows re-probe

- **WHEN** candidate selection runs and a ledger entry's probe timestamp is older than the TTL
- **THEN** the project is treated as having no valid exclusion and joins the candidate list

#### Scenario: TTL is configurable

- **WHEN** the script is started with an explicit TTL override
- **THEN** the override replaces the default 14-day window for that run

#### Scenario: An error entry does not suppress re-probing

- **WHEN** a ledger entry records an error outcome
- **THEN** the project is eligible regardless of how recently the error was recorded
- **AND** the re-probe interval is governed by the crawl's own politeness policy, not by this entry

### Requirement: Run summary reports ledger activity

The system SHALL report per-run counts of candidates processed, matched (updated), and skipped-as-recently-probed when the run ends.

#### Scenario: Summary printed at exit
- **WHEN** the fetch loop ends (completion or deadline)
- **THEN** the printed summary includes processed, updated, and skipped counts derived from ledger filtering

### Requirement: Strict view-page identity match

The system SHALL accept a searched view page as a candidate project's national page only when the page `<title>` parses to the same section, the same named first parcel, and — where both candidate and title carry a land count — an equal land count. All parcel and count comparisons SHALL be type-safe and SHALL tolerate notation drift (`之` ↔ `-` for sub-parcel suffixes, full-width ↔ ASCII digits). A page failing any applicable comparison SHALL be rejected and the next candidate probed. A title that carries no land count in any form, and therefore does not parse, SHALL be accepted when it names the candidate's section followed by the candidate's **whole** named first parcel and 地號, with no count after 地號, and the page text outside its `<title>` and its meta tags also names the parcel. A parcel is whole when no digit or hyphen directly precedes it and 地號 directly follows it, so `51-13` is not found inside `1-13`, `13` or `51-130`, and `51-1` is not found in `51-13`.

#### Scenario: Counted candidate matches its own page
- **WHEN** the candidate carries the text count `'27'` and the view title parses to the numeric count `27`
- **THEN** the count comparison passes and the page is accepted when section and parcel also agree

#### Scenario: Differing counts rejected
- **WHEN** both counts are present and differ after normalization (e.g., 等7筆 vs 等17筆)
- **THEN** the page is rejected

#### Scenario: Absent count skips the count check
- **WHEN** either the candidate or the parsed title carries no land count
- **THEN** acceptance is decided by section and parcel alone

#### Scenario: Sub-parcel notation drift tolerated
- **WHEN** the candidate parcel is written `263-19` and the title writes `263之19` (or digits differ only in full-width/ASCII form)
- **THEN** the parcels compare equal

#### Scenario: Wrong parcel or section rejected
- **WHEN** the parsed title's section or parcel differs from the candidate's keywords after normalization
- **THEN** the page is rejected even if the parcel string appears elsewhere in the page body

#### Scenario: Countless title matches by section and whole parcel
- **WHEN** the candidate is 寶清段一小段 `51-13` and the view title reads "…松山區寶清段一小段51-13地號土地都市更新事業計畫案…", with no 等N筆 and no N筆
- **THEN** the page is accepted, because the title names the section and the whole parcel before 地號 and the page text outside the title and meta tags names the parcel

#### Scenario: A countless title needs the parcel in the page text
- **WHEN** the title is countless and names the candidate's section and whole parcel, but the page text outside its title and meta tags does not name the parcel
- **THEN** the page is rejected

#### Scenario: A sibling parcel is not a countless match
- **WHEN** the candidate is `51-13` and the view title names `51-3` or `51-17` or `51-1`, or the candidate is `1-13` or `13` and the title names `51-13`
- **THEN** the page is rejected, whether or not the title carries a count

#### Scenario: A countless title for another section is rejected
- **WHEN** the title is countless and names the candidate's parcel under a different section
- **THEN** the page is rejected

#### Scenario: A title that parses keeps the strict rule
- **WHEN** the title carries a count in any form and parses to a different parcel or section than the candidate's
- **THEN** the countless rule does not apply and the page is rejected

### Requirement: Configurable view-probe breadth

The system SHALL probe a project's search-result view pages until one satisfies the strict identity match or the probe limit is reached. It SHALL probe first the results whose list title names the candidate's section followed by the candidate's whole named first parcel and 地號, and then the remaining results, each group in returned order. A list title SHALL only choose the order of probes: it SHALL NOT accept a page, reject a page, or remove a result from the candidates, and it SHALL NOT be parsed for a land count, because list titles can be cut short. The probe limit SHALL default to 8 and be overridable per run. When the limit truncates unprobed results without a match, the system SHALL note the truncation in run output while recording the no-match as usual.

#### Scenario: Match within limit
- **WHEN** one of the probed pages satisfies the strict identity match
- **THEN** probing stops there and the matched view_id is used

#### Scenario: Limit reached without match
- **WHEN** the probe limit is exhausted with no strict match and unprobed results remain
- **THEN** the project is recorded as a no-match and the run output notes how many results were left unprobed

#### Scenario: Probe limit overridden
- **WHEN** the script is started with an explicit probe-limit override
- **THEN** the override replaces the default of 8 for that run

#### Scenario: A title hit beyond the limit is probed first
- **WHEN** a search returns 18 results, the only result whose list title names the candidate's section and whole parcel is the 15th, and its page satisfies the strict identity match
- **THEN** that result is probed first and matched, and no other result is probed

#### Scenario: No title hit keeps the returned order
- **WHEN** no list title names the candidate's section and whole parcel, or the list carries no titles
- **THEN** the results are probed in returned order, up to the probe limit, as before

#### Scenario: A title hit that fails the strict match does not end the probing
- **WHEN** a result whose list title names the parcel is probed and its page fails the strict identity match
- **THEN** probing continues through the remaining results in order until the probe limit

#### Scenario: A cut-short list title only orders the probes
- **WHEN** a list title is cut off before its land count, or its count differs from the view page's
- **THEN** acceptance is still decided by the view page's own title under the strict identity match

### Requirement: Classify ledger negatives by case outcome (never-approved vs recoverable)

A ledger negative (a project the strict title matcher could not match) SHALL be classified by the outcome of its own Taipei cases via `get_project168_top.ashx` (`phase`/`NAME`): a project whose every case is 本府駁回 / 實施者自行撤回 / 業已失效 SHALL be marked **never-approved** — the national portal will never list it — and excluded from future re-probe waves (liveness policy). Projects with at least one 業經本府核定 case SHALL be marked **recoverable** (the portal page should exist; the identity connection failed) and re-enter the targeted queue.

Classification applies to **negatives only**. An entry recording a fetch error has no case outcome to classify, because no case was ever retrieved, and SHALL be left unclassified rather than being forced into `recoverable` or `never-approved`.

#### Scenario: Lapsed-概要 units are marked never-approved

- **WHEN** a twur-less project's only case is phase-A `事業概要階段─事業概要業已失效`
- **THEN** the ledger entry is annotated `never-approved` and excluded from TTL re-probes

#### Scenario: Approved-case units re-enter the queue

- **WHEN** a twur-less project carries a case with `業經本府核定` (e.g. 梨和段二小段261-4, 11409012)
- **THEN** the ledger entry is annotated `recoverable` and re-enters the targeted queue with the case's own 案名 fragments as search keys

#### Scenario: Corpus classification is measurable

- **WHEN** the classification runs over the twur-less population (2026-08-29 baseline: 71 = 15 never-approved · 17 has-approved · 33 mixed/other · 6 no-cases)
- **THEN** the counts are reportable per class so the remaining twur-less tail is explained, not just counted

#### Scenario: An error outcome is not classified

- **WHEN** an entry records a fetch error
- **THEN** no case outcome is assigned
- **AND** the entry is not treated as `recoverable`, because nothing indicates the portal should hold a page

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

