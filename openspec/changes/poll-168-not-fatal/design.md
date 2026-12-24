## Context

Actors: the maintainer, who reads the status page and diagnoses a stop; Windows Task Scheduler, which starts `urtpe-cycle` daily at 00:30; the city, which serves the gazette page (`uro.gov.taipei`) and the 168 list (`gis.uro.taipei`). Events: a gazette is archived; a poll fails; a cycle stops; a hash is marked as stopped.

Pipeline: PDF -> positional parse -> `raw.tsv` -> cleanse -> `clean.tsv` -> similarity merge -> `merged.tsv` -> `projects.json` and the viewer payload. The two polls come before it. Neither ingests, and neither writes under `data/`. The 168 list enters the pipeline after the emission: `post_ingest_check.py` copies the last good snapshot to `data/p168_all.json` for the coverage report.

Measured on 2026-12-24 from the live logs: three failed 168 polls in the cycle record (2026-12-04, 12-05, 12-06), no cause in any of them, and each of these runs ended after 6 to 8 seconds. The live state and its snapshot verify (476 rows).

## Goals / Non-Goals

**Goals:** a gazette never waits for the 168 list; the failure and its cause stay visible without another file; a failed poll cannot damage the last good snapshot.

**Non-Goals:** no retry of the poll; no change to the poll of the gazette page; no change to `urtpe/links.py`; no limit on the age of the snapshot; the poll stays in the cycle until step 8g.

## Decisions

**D1. The run keeps its own outcome.** A quiet run with a failed 168 poll is `nothing_new` with exit 0, and a run that ingests is `ingested`. *Alternative:* a new outcome word such as `ingested_without_168`. The outcome says what happened to the gazette, and each outcome would need a twin.

**D2. The cause has a field of its own, `poll_causes`.** `polls` keeps one word for each source, so every reader of old records still works. `reason` belongs to the outcome: a run can end as `dirty_tree` and also have a failed poll. The field is a dictionary with the same keys as `polls`, and it is empty when nothing failed. *Alternative:* a dictionary in place of the word in `polls`. The page would then need two readings of one field.

**D3. Good is a closed list: `first_seen`, `changed` or `unchanged`, with exit 0.** Everything else is a failure: `failed` (the poller said so, or it could not start), `timeout`, and `malformed` (no JSON, no status word, or a word that the cycle does not know). A good word with another exit code is recorded as `failed`, never as `unchanged`. The rule is a pure function in `urtpe/cycle.py`, and the page uses the same list.

**D4. A poll that cannot start is a failed poll.** An exception from the runner would reach the handler for unexpected failures and be recorded as `stopped`. The call of the 168 poll catches it. The gazette poll keeps the old way.

**D5. The cause goes to stderr, never to stdout.** Under the task, stdout has the code page of Windows. A character that it does not hold raises `UnicodeEncodeError`, and the message about the failure would then stop the cycle. stderr escapes such a character. The cause is one line of at most 300 characters.

**D6. The poller replaces its files in one step.** Going on after a failed poll makes this path reachable: a state file that is cut by a kill or by a full disk, then an ingest, then `post_ingest_check` with "cannot read the archived 168 snapshot", then a stopped hash. A cut snapshot would even stay, because the poller does not write a snapshot that exists. A temporary file and `os.replace` close both. *Alternative:* `post_ingest_check.py` searches for an older snapshot when the state is damaged. It would then choose by the time of a file, which the rule of that function forbids.

**D7. "Since when" comes from the state of the poller.** `p168_state.json` is written by every good poll, also one that a person starts, and `post_ingest_check.py` reads the same file. Its time is UTC, so the page converts it to local time. When the file is missing or damaged, the page takes the newest run in the cycle record whose 168 poll was good. *Alternative:* the cycle record only. A good poll by hand would then not clear the warning.

**D8. The row keeps its style, and the mark is in the last cell.** A quiet day is not shown as a failure (an existing scenario of the page). The warning above the table is what a person sees first. It shows from the first failure on, because it also says that the cycle goes on. It counts only runs that polled the list: a resume and a run that stopped at the gazette page did not ask.

## Risks / Trade-offs

- [**The whole city host is down, not only the list**] -> a trade-off of this change, not closed here. The refresh step searches a parcel for each of 103 projects on the same host (`gis.uro.taipei`), and one failed search makes it exit 1. The night then reads: the 168 poll fails, the ingest writes `data/`, the refresh fails, the hash is marked as stopped and waits for a person (`--resume`). Before this change the failed poll stopped such a night before the ingest, and the next night healed it. That was luck and not a check: a host that fails after the poll has always had this end. The logs of December say only that the list gave nothing usable. They do not say whether the rest of the host answered, so nobody knows how these three nights would have ended. A check of the host before the ingest is a decision of its own.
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
