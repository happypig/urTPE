## Context

Actors: Windows Task Scheduler, which starts `urtpe-cycle` daily at 00:30; the city, which serves the gazette page and its PDF; the maintainer, who reads the status page. Events: a check starts; a try fails; a check ends good or failed; the cycle goes on or stops.

Pipeline: PDF -> positional parse -> `raw.tsv` -> cleanse -> `clean.tsv` -> similarity merge -> `merged.tsv` -> `projects.json` and the viewer payload. This change stands before it: the poll archives a PDF and never ingests one.

Measured on 2026-12-25 from the live logs (read only): 34 polls since 2026-11-23, two failed. `getaddrinfo failed` at 2026-12-17 09:38, `WinError 10054` at 2026-12-25 00:30. Both failed at the page: the first after 0.3 seconds, the second after 14.5 seconds at most (from the start of the check to the record of the cycle). A quiet cycle, both polls together, takes 3 to 8 seconds.

## Goals / Non-Goals

**Goals:** a short failure of the city's site does not cost a day; the poll ends by itself before the cycle ends it, because a poll that is killed writes no row; the records say what happened.

**Non-Goals:** no retry in `run_cycle.py`; no retry of another step; no longer limit in the cycle; no change to how a new gazette is detected.

## Decisions

**D1. The poller asks again, not the coordinator.** The requirement "The first refusal stops the cycle" says that the coordinator never retries, and `poll-168-not-fatal` modifies that requirement. The check is one step for the coordinator, with one result. *Alternative:* start the poller again. Each start would write a `failed` row, and one check would read as three.

**D2. One try is the page, the link and the PDF.** The publisher repoints its one link on every publication, so a try that failed at the PDF reads the page again. The page costs 86 KB. *Alternative:* ask only the failed request again. It can ask for a link that the city has just taken away.

**D3. No answer and an unusable answer are the same failure.** A maintenance page with status 200 has no PDF link, or stands where the PDF should be. Both are asked again. A PDF is known by `%PDF-` in its first 1,024 bytes, where the format puts it. Until now such a page raised an error of the PDF library, and that also was a failed check.

**D4. What is decided after the answer is never done twice.** The digest, the gazette id, the archive entry and the state are written once, after the loop. A PDF whose date cannot be read would be the same PDF after a second download. An error that no request caused, such as a full disk, is recorded as before and is not asked again.

**D5. Three tries, with pauses of 15 and 45 seconds.** That is one minute for a host that closes connections or for a network that is not up yet. A pause of one or two seconds would meet the same fault. The number is a choice: the logs hold two failures, and nothing shows how long either of them lasted. The new field `tries` in the rows of good checks will show it.

**D6. The whole poll has 240 seconds.** `urlopen(timeout=60)` limits one wait on the socket and not the request: the search for the name, a second address of the host and an answer that comes in small pieces can each take longer. So each request runs in a thread of its own, and the poll waits for it only until the 240 seconds are over. The thread is a daemon, so it does not keep the program open. The 60 seconds stay as the limit of one silent wait. In the worst case, three silent waits, the sum is 60 + 15 + 60 + 45 + 60 = 240. A slow PDF that still moves may use the whole time in one try, as today. A new try needs at least 10 seconds after its pause; otherwise the check ends there, with fewer tries. *Alternative:* read the answer in pieces and look at the clock. A read with a size does not report an answer that was cut, and a cut PDF would be archived as a new gazette.

60 seconds stay for the start of Python, the reading of the PDF and the archive entry. A test compares the 240 with the limit in `build_steps`, so that neither moves alone.

**D7. One check is one row.** The row keeps `detail` and `error` as they are, the last cause. `tries` is a number, and `failed_tries` holds the cause of each failed try. A good check after a failed try has both too: it is the only sign that this change did something.

**D8. The cycle record gets the number in `reason`.** `poll_gazette: failed after 3 tries: <cause>`. `polls.gazette` stays one word, and `poll_causes` stays what it is, the causes of polls that did not stop the run. When the cycle had to end the poll, or could not read its answer, the number is not known and the text gives none.

## Risks / Trade-offs

- [The city's site is down for longer than a minute] → the cycle stops as today, and the next run asks again. Its record now says that it asked three times.
- [A second try hides that the site fails more often] → `failed_tries` stays in the row of the good check.
- [The thread of the last try still runs when the poll writes its row] → no try follows it, its answer goes nowhere, and the program ends. It holds no file.
