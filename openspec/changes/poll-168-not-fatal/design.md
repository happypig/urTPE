## Context

Actors: the maintainer, who reads the status page and diagnoses a stop; Windows Task Scheduler, which starts `urtpe-cycle` daily at 00:30; the city, which serves the gazette page (`uro.gov.taipei`) and the 168 list (`gis.uro.taipei`). Events: a gazette is archived; a poll fails; a cycle stops; a hash is marked as stopped.

Pipeline: PDF -> positional parse -> `raw.tsv` -> cleanse -> `clean.tsv` -> similarity merge -> `merged.tsv` -> `projects.json` and the viewer payload. The two polls come before it. Neither ingests, and neither writes under `data/`. The 168 list enters the pipeline after the emission: `post_ingest_check.py` copies the last good snapshot to `data/p168_all.json` for the coverage report.

Measured on 2026-12-24 from the live logs: three failed 168 polls in the cycle record (2026-12-04, 12-05, 12-06), no cause in any of them, and each of these runs ended after 6 to 8 seconds. The live state and its snapshot verify (476 rows).

## Goals / Non-Goals

**Goals:** a gazette never waits for the 168 list; the failure and its cause stay visible without another file; a failed poll cannot damage the last good snapshot; an ingest does not start on a night when the refresh after it cannot work.

**Non-Goals:** no retry of the poll or of the question to the city inside one run; no change to the poll of the gazette page; no change to `urtpe/links.py`; no limit on the age of the snapshot; the poll stays in the cycle until step 8g.

## Decisions

**D1. The run keeps its own outcome.** A quiet run with a failed 168 poll is `nothing_new` with exit 0, and a run that ingests is `ingested`. *Alternative:* a new outcome word such as `ingested_without_168`. The outcome says what happened to the gazette, and each outcome would need a twin.

**D2. The cause has a field of its own, `poll_causes`.** `polls` keeps one word for each source, so every reader of old records still works. `reason` belongs to the outcome: a run can end as `dirty_tree` and also have a failed poll. The field is a dictionary with the same keys as `polls`, and it is empty when nothing failed. *Alternative:* a dictionary in place of the word in `polls`. The page would then need two readings of one field.

**D3. Good is a closed list: `first_seen`, `changed` or `unchanged`, with exit 0.** Everything else is a failure: `failed` (the poller said so, or it could not start), `timeout`, and `malformed` (no JSON, no status word, or a word that the cycle does not know). A good word with another exit code is recorded as `failed`, never as `unchanged`. The rule is a pure function in `urtpe/cycle.py`, and the page uses the same list.

**D4. A poll that cannot start is a failed poll.** An exception from the runner would reach the handler for unexpected failures and be recorded as `stopped`. The call of the 168 poll catches it. The gazette poll keeps the old way.

**D5. The cause goes to stderr, never to stdout.** Under the task, stdout has the code page of Windows. A character that it does not hold raises `UnicodeEncodeError`, and the message about the failure would then stop the cycle. stderr escapes such a character. The cause is one line of at most 300 characters.

**D6. The poller replaces its files in one step.** Going on after a failed poll makes this path reachable: a state file that is cut by a kill or by a full disk, then an ingest, then `post_ingest_check` with "cannot read the archived 168 snapshot", then a stopped hash. A cut snapshot would even stay, because the poller does not write a snapshot that exists. A temporary file and `os.replace` close both. *Alternative:* `post_ingest_check.py` searches for an older snapshot when the state is damaged. It would then choose by the time of a file, which the rule of that function forbids.

**D7. "Since when" comes from the state of the poller.** `p168_state.json` is written by every good poll, also one that a person starts, and `post_ingest_check.py` reads the same file. Its time is UTC, so the page converts it to local time. When the file is missing or damaged, the page takes the newest run in the cycle record whose 168 poll was good. *Alternative:* the cycle record only. A good poll by hand would then not clear the warning.

**D8. The row keeps its style, and the mark is in the last cell.** A quiet day is not shown as a failure (an existing scenario of the page). The warning above the table is what a person sees first. It shows from the first failure on, because it also says that this failure does not stop the cycle. It counts only runs that polled the list: a resume and a run that stopped at the gazette page did not ask.

**D9. Before the ingest, the cycle asks the city host (amendment of 2026-12-24, the user's word).** The refresh step searches a parcel for each of 103 projects on `gis.uro.taipei`, and one failed search makes it exit 1. On a night when that host is down, the ingest would write `data/`, the refresh would fail, and the hash would wait for a person. The question is a precondition, like the dirty-tree check, and not a step: `STEP_ORDER`, the stages of a resume and the requirement about the fixed order stay as they are. It comes after the dirty-tree check and the lock probe, because it is the only one that leaves the machine. *Alternative:* a refresh that goes on after a failed search. It would let a gazette out with old case data for the projects that failed, and nothing would show it.

**D10. It asks the three questions of the refresh about a case with a known answer.** These are the parcel search, the case header and the case dates, through the strict adapters of `urtpe/links.py`. An error page with status 200 is a failure for them. An empty answer about a known case is a failure too: the refresh reads an empty header and empty dates as "the case is gone", writes 無 for it and exits 0, so a host in that state is worse than one that is down. Three cases of 2002 and 2005 in three districts are known, because the city gives a case a new number at times and empties the old one (11501041 to 11510008). One case with three good answers is enough. A failed request ends the question at once, so a host that hangs costs about two minutes. *Alternative:* one request to the start page of the site. A server can give its start page while its data service is down.

**D11. It asks only when this run would start an ingest.** A quiet night asks nothing, and so does a hash that goes on after the ingest: there the dataset has already moved, waiting would leave it unpublished, and the old rule for a failed step is right. It never asks for the 168 list and never uses the result of its poll. A night on which only that list is down must not hold a gazette, which is the reason for this change.

**D12. No answer is transient: `city_unavailable`, exit 7.** The data was not refused, only the moment, as with a held lock. A new hash gets no entry, a hash that a person resumes at the ingest stays in progress, the failed stage is empty, and the next run tries again. A check that raises counts as no answer, because the handler for unexpected failures would mark the hash as stopped. The reason can hold text of an error page, so the line is printed with the characters that the console does not hold escaped (the trap of D5, in the function that ends every run). A dry run asks too, says that the gazette would wait, and exits 0, as it does for a dirty tree.

## Risks / Trade-offs

- [**The host fails after the check**] -> not closed. The refresh step runs after the ingest and needs up to half an hour, and one failed search in it still marks the hash as stopped. The check removes the night on which the host is already down when the cycle comes to the ingest. A run that goes on at the refresh after a held lock is not checked either: its ingest is done, and D11 says why.
- [A gazette waits as long as the host is down] -> each run says so with its cause, the row is on the status page, and the first run after the host is back ingests without a person. Before this change the failed 168 poll had the same effect, but for a list that decides nothing. The logs of December say only that the list gave nothing usable, so nobody knows whether the check would have stopped these three nights.
- [The three known cases all change] -> then every gazette waits, and the reason names the three cases and the question that came back empty. The case that a person starts to doubt is replaced in `KNOWN_CASES`.
- [Two steps read the list live] -> an empty answer costs seconds and is no failure. A refused connection costs 7 seconds for each download, about 12 minutes for the 103 downloads of the refresh step. A download that hangs costs 127 seconds or more (four tries of 30 seconds, and it can be two requests), which passes the 30 minutes of that step after about 14 projects. The row recovery inside the ingest reads the list too, for the 核定公告 date, and `memo_date_source` asks again for each case while the answer is empty; about seven hanging downloads pass the 15 minutes of the ingest. A step that passes its limit marks the hash as stopped. Step 8b reads the list once in a run of the refresh. The recovery needs the same repair, in `urtpe/links.py`, which is out of scope here.
- [The coverage report can show an old list] -> it prints the time of the snapshot, and the page warns until a poll is good.
- [Nobody looks at the page, and the list is gone for weeks] -> no gazette suffers. Step 8g ends the poll.
- [An archive with no good snapshot at all] -> `post_ingest_check.py` still refuses. The live archive has had one since November 2026. A new archive root needs one good poll first.

## Migration Plan

1. Merge the code. The task needs no change, and the next cycle uses the new rule.
2. Observe the first failed 168 poll. It cannot be planned; the tests and a rehearsal on a temporary archive stand in for it.

Roll back: revert the commit. Records with `poll_causes` stay readable by the old code.

## Open Questions

None that changes what is built.
