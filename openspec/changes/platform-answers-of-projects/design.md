## Context

**Actors.** The pending lane (`scripts/pending_applications.py daily`, 03:00, ten minutes at most) reads the city's list, asks the case platform and publishes the daily file. The gazette cycle (00:30) and a person refresh the link cache. A reader opens the page.

**Events.** An answer of the platform; a refresh of a project; a changed row of the list; a new gazette, which moves an application to a project; the first night with this change.

**Boundaries.** The gazette path stays as it is: PDF -> positional parse -> raw.tsv -> cleanse -> clean.tsv -> similarity merge -> merged.tsv -> projects.json (+ viewer). This change reads the payload and the link cache and writes neither. What to ask and which reading counts are pure rules
(`urtpe/platform_answers.py`, `urtpe/application_records.py`); the clock, the requests and the files stay in the script.

## Measured on 2026-12-30 (read-only or on copies; no request)

The unchanged code gives the published file of that morning again, record by record (3,672).

| | |
|---|---:|
| Newest open cases: all, of approved projects | 577, 104 |
| Numbers that the lane asks about today | 477 |
| Cases of projects that the link cache holds, so nobody asks | 99 |
| of these: with an answer in the store already (`11509021`, `11510016`) | 2 |
| of these: no plan and no rewards in the cache | 18 |
| Open cases of projects without a plan and without rewards in the published record | 18 |
| of these: nobody asked | 16 |
| of these: the list prints the number of another case (`11510011`, `11510015`) | 2 |
| Cases that only the platform calls open | 1 (`11506010`) |
| Time of one question, with its pause | 1.07 to 1.21 s |
| The first question starts after | 39 to 53 s |

So one night has room for about 200 questions. A case without an answer needs four. The first round has 100 cases (97 of the 99, the two with another number, and `11506010`), which is 400 questions. A normal night of 580 numbers needs 83 more.

## Goals / Non-Goals

**Goals:** a status that is at most seven days old for each open case; the plan and the rewards of an open case of a project; no night that is longer than today's limit; one rule for "open" in the lane and in the publication.

**Non-Goals:** a newer list of links or newer cards of the approval (they come from the payload, step 8); a change of `group`, `under_review` or the counts; a new field for the page.

## Decisions

**D1. The lane asks about each newest open case, held or not.** `wanted()` loses its filter on the cache. After the first round a case of a project is asked like every other case: one seventh of all each night, the oldest answer first. The turn counts from the lane's own last answer, and not from the cache. A gazette
night refreshes each project with an open case, so with the time of the cache such a case would always look new, and the lane would never ask for its plan again.

**D2. The first round has a limit of 20 cases a night.** They stand behind the new cases and before the changed ones, and a case whose plan or rewards the cache lacks comes first. Twenty cases are 80 questions; with the 83 of the normal turn a night has about 163, which is about three minutes. The round takes five nights.
The limit is a constant and no state: what is due comes from the store, so a night that ends early loses nothing. Simulated with the real command, on copies and with a stub of the city:

| Seconds for one answer | Questions in a night of the round | The last question starts at | Nights | Questions after the round |
|---|---:|---:|---:|---:|
| 0.15 (as today) | 163 | 234 s | 5 | 83 (142 s) |
| 2 | 85, of which 80 for the round | 299 s | 5 | 83 (293 s) |

With the slow city only five other cases have their turn in a night of the round. They come first by their age after it.
 *Alternative:* the cases take their first turn in the normal seventh, with the time of the cache as their age. Measured: 95 of the 99 have one time (the gazette night of 2026-12-30), so 83 of them would
come on one night, with 332 questions. *Alternative:* ask only the first question when the cache holds the dates and the plan. See D4: nobody knows how old such a plan is.

**D3. The newer reading counts, part by part.** A record has four parts, and each has a time of its own.

| Part | Time of the cache | The lane's answer |
|---|---|---|
| header (目前辦理情形) | `headers` of `last_answered.json` | the first one |
| dates | `dates` | the second one; the application dates also from the first one |
| plan | `permits`, only when a refresh reads this case again (D4) | the third one |
| rewards | never known | the fourth one |

An unknown time is older than every known one. The times are compared as times and not as text. An answer counts only when `same_case()` says yes. "The platform does not know this number" names no case, so it never takes away what the cache holds; for a case that nobody holds it stays an answer, as before.
When the answer names the case with other words (a corrected parcel count), the record keeps both names, as it does for a pending unit.

**D4. The time `permits` says nothing about the plan of an open case.** `refresh_project_cases` passes over a case that is not approved, and it still notes the time for the project. So the plan of an open case is from the day on which the project was first read. With the plain rule "the newer time wins" that old plan would win against
every answer. The time counts only when `answers.permit_can_change()` says that a refresh reads the case again. The rewards have no time in the cache at all. The published time of 81 plans was not true for this reason; the record now leaves it out until the lane has asked.

**D5. Open is what one of the two pages calls open.** A case of the platform is open when its newest word is neither empty nor 無 nor the word of an end (撤回, 駁回, 失效, 撤銷, an approval, the execution stage). A list of the open words would be wrong: the platform has steps that the city's list does not have (業已函請實施者第二次補正).
The list wins in one direction: a case that it calls approved or in execution is not open. A case on a gazette row is not open either. This is the rule of the page in step 29 (`isOpen`), with one more line: the short words of the cache (已核定, 已核准, 施工中, 已完工, 完成成果備查) end a case too. Step 29 must take them over.

The rule holds for a pending unit and for a case that waits for a person too. When the list closes a case and the last answer still calls it open, the case is asked again within seven days, and the new answer ends it. Without this it would stay open for ever.

**D6. The number of the project is the second question.** The city's list prints some cases of 松山區 under a number that is a case of another 行政區 (O2): 敦化449-12 stands under `11509011`, and the platform and the project have it under `11510011`. The answer for the printed number names the other case, so it never counts, and the
plan would stay unread for ever. When the newest answer for the printed number does not name the case, and the project holds the case under another number, the lane asks about that number too. The printed number goes first when both name the case, because the city empties an old number (無).

**D7. One function names the open cases.** `application_records.to_ask()` gives the lane its numbers, and `records()` uses the same leads. The lane needs the cache and the store for it, so it reads the cache of all projects with the reader of the publisher.

## Risks / Trade-offs

- **The first nights are longer.** The end of a night is still 300 seconds for the last question. A slow city makes the round longer and not the night: at 2 seconds for each answer a night has 80 questions, and the round has them first.
- **An answer can be emptier than the cache.** When the newest answer holds no plan, the record says so. This is the newer fact. The real answers for the 100 cases are not known before the first live night, so its commit needs a look.
- **Two jobs read the same cases** after step 8. The newer one counts, so they do not disagree. After four weeks of step 8, compare the two ages and drop this part if it adds nothing (O16).

## Migration Plan

Merge by day. The first night is the next run of 03:00. Nothing is to be built by hand: the questions follow the code, and the dataset does not change. Observe five nights. A revert of the merge gives the old behaviour; the new lines of `pending/platform_answers.jsonl` stay and do no harm.

## Open Questions

None. The user decided the way (O-D19), the first cases, the interval and the rule for the newer reading.
