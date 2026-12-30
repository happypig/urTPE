## Why

A reader of the page sees the status of an open case of an approved project, and that status can be weeks old. The pending lane asks the case platform (審議平台) each night, but it leaves out each case that the link cache holds, because "the gazette night
reads those again". So the answer for such a case gets as old as the last refresh of its project. On 2026-12-23 the platform stated an approval of `10304127` (振興128); the city's list still said 申請報府核定中 days later, and the page knew it only because a person had refreshed the project by hand
(optimization board, step 26, item O16).

Three more facts came from the design of step 29, which shows one section for each open case:

- A refresh reads the header and the dates of an open case, and not its plan or its rewards. So 18 sections would have no 執行階段 and no 獎勵資料. Nobody has asked the city about 16 of them. For the two others (`11510011` 敦化449-12 and `11510015` 寶清353-2)
  the list prints the number of another case, so the lane asks about that other case.
- `11506010` (延吉85) is open at the platform and reads 其他 in the city's list. The lane reads only the word of the list, so it does not see this case as open.
- The page takes the link cache whenever the cache holds the case, also when the lane has a newer answer.

The user decided way A on 2026-12-29 (O-D19): the daily lane alone asks, about 14 more questions a day.

## What Changes

- The lane asks about the newest open case of an approved project too, also when the link cache holds it. Each one has its turn once in seven days, like the cases of the pending units.
- The first round is spread: at most 20 of these cases a night, first the ones whose plan or rewards nobody has read. So no night needs more than its 300 seconds.
- For each part of a record (header, dates, plan, rewards) the newer reading counts: the link cache or the answer of the lane. An answer counts only when it names the same case.
- When the list prints a case under a number that is another case at the platform, the lane also asks about the number that the project holds.
- A case is open when the city's list **or** the platform says so. The list keeps its own word: the group and the counts do not change.

Not in this change: the page (step 29 shows the new data), the payload, the link cache, a question about a closed case, and the refresh of whole projects (step 8).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `applications-publication`: which cases the platform is asked about, how the questions are spread, and which reading a record uses

## Impact

- `urtpe/platform_answers.py`: the open cases, the order of the questions, the limit of the first round.
- `urtpe/application_records.py`: the newer reading of each part; one function that names the open cases for the lane and for the publication.
- `scripts/pending_applications.py`: it reads the link cache of all projects (read-only, 0.3 s; about 25 s on a cold disk, and the publisher reads the same files after it).
- `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html`: "about 68 questions a day" becomes about 83.
- It writes only under `pending/`, as before. No field of a published record is new, so no page and no schema number changes.
- **Order:** the branch starts from `main` with step 28. Its merge comes before the one of step 29, which shows its data.
