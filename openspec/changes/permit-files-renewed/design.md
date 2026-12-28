## Context

Pipeline: PDF -> positional parse -> `raw.tsv` -> cleanse -> `clean.tsv` -> similarity merge -> `merged.tsv` -> `projects.json` and the
viewer payload. The link step reads two permit files from the folder `permits/` of the archive root and gives each project its use
permit. An ingest reads them, and so does every rebuild (`--from-js`).

Actors: the building authority, which publishes the files on data.taipei; the gazette cycle (daily, 00:30); the Wednesday sweep
(03:30); the nightly city refresh (board step 8, not live yet); a person; the reader of the project page and the dashboard.

| File | Dataset | Held (2026-11-04) | Served on 2026-12-26 |
|---|---|---|---|
| past years (歷年) | `0f3f9675…`, 68 MB | 8,762 permits, 2001-01-03 to 2025-12-31 | the same bytes |
| current year | `74a8b311…`, 2 MB | 184 permits, 2026-01-02 to 2026-09-30 | 220 permits, to 2026-11-25 |

No permit stands in both. **The change of the year is the danger.** When the current file starts again with 2027 and the file of the
past years does not hold 2026 yet, 184 held permits stand in no file, and the 23 projects with a permit of 2026 lose it.

The publisher also writes the same permit in another way: 11 held permits have another order of their parcels in the new file. So
other bytes are no proof of a new permit.

## Goals / Non-Goals

**Goals:** a new permit reaches its project with the next gazette; no held permit is lost; no gazette waits for data.taipei; a person
can see what happened.

**Non-Goals:** another rule for the choice of a permit; a second place that stores permits; a new banner.

## Decisions

**D1. The cycle renews the files directly before its rebuild, and no other job does.** The payload must change only in a run that
publishes it. Three places were compared:

| Place | What goes wrong |
|---|---|
| any rebuild that finds an old file | the guard of the sweep refuses the night, and step 8 ends as `foreign_change` |
| directly before the ingest (the proposal on the board) | an ingest that refuses (exit 2, 3, 4, 5 or 8) leaves new files beside an old payload. The next productive sweep then differs in a project that it did not touch. Its guard refuses, the tree stays dirty, and the next gazette stops with exit 6 |
| **directly before the rebuild** | nothing new: the ingest has written a payload already, and only this run, or a person's `--resume`, publishes it |

The ingest of that night still reads the old files. The rebuild chooses every permit again, so the result is the same.

**D2. A held permit is held with its fields.** The rule compares facts and not numbers: the number, and for each of day, licence,
parcels and start whether it is filled. Every fact of the held pair must stand in the new pair. When the publisher changes the form of
a field, the numbers all stay and the parcels read empty; with a rule on numbers alone the 332 projects that show a permit would lose it. A value that
changes is accepted, because the publisher may correct a permit. A damaged held file holds nothing, so a good one replaces it. A held file
that the computer does not give (another program has it open) is not a damaged one: the word is `failed` and nothing is asked. Read as
absent, its permits would lose their protection just when the current file starts again.

**D3. The file of the current year is asked first, and the one of the past years only when it is needed:** when the held pair with
the new current file would lose a fact, or when no readable file of the past years is held. That is the change of the year, and it
is one request more. On a normal night the 68 MB stay where they are. *Price:* a late correction in the file of the past years arrives
at the next change of the year. In 52 days it had none. *Alternative:* ask for both each time. Rejected: 97 % of the bytes for nothing.

**D4. The pair is judged as a whole and written in one order: past years first.** Both bodies are complete and checked before the first
write. Each goes to a file beside the old one and then takes its place in one move. A computer that stops between the two moves leaves
the new past years with the old current year. That pair holds more than before, and never less.

**D5. A refusal keeps both old files, and a person can accept a loss.** At the change of the year the refusal ends by itself, when the file
of the past years holds 2026. A permit that the authority withdrew never comes back, and one missing number would block every later renewal.
So the command takes `--accept-loss <number>`, by hand only, for the named permits only. The cycle never passes it. *Alternative:* keep
the old current file as a third file, so that new permits of 2027 arrive although 2026 stands in no new file. Not now: nobody knows if the
publisher leaves such a gap. The record will show it in January.

**D6. The step stands in the list of the cycle, and its result never stops the run.** It is a child command with a limit of 600 seconds,
because the timeout of a request limits one read and not the whole download. An exit other than 0, a timeout, an unreadable answer and a
command that cannot start all become a word and a cause in the record, as for the poll of the 168 list. A `--resume` at a later stage
does not ask again.

**D7. The lock of `data/`, for the two moves only.** A rebuild reads the files under that lock, so a move cannot fall between its two
reads. The download takes no lock. The command never looks at the lock of the archive root, because the cycle holds it while the command
runs. A held lock is one more cause for "not renewed".

**D8. `load_permit_index` asks for a file only when it is absent,** as today, so a new installation works. The answer passes the same check
before it becomes a file. A held file that cannot be read gives a warning and no permit, as today; the next gazette night repairs it.

**D9. The record names the permits.** `permit_files` of a run holds the word, the cause, the count of new permits, at most 100 of their
numbers, and the newest day. A run that did not reach the step holds nothing there. Older records have no such field, and the page shows them
as before.

**D10. Pure rules apart from the adapters.** What a body holds, what a pair loses and what the record says need no disk and no network.
`urtpe/permit_sources.py` holds them with the two file operations; the script adds the command line and the lock; `urtpe/cycle.py` reads the
answer of the child.

## Risks / Trade-offs

- [The current file starts again on 2027-01-01, and the file of the past years follows weeks later] → every gazette night of that time says
  `refused` with the number of missing permits, and no new permit arrives. The first live run may already be such a night. So a renewal
  by hand before the end of the year is worth its own word: it brings the permits of October to December 2026 while the current file
  still holds them.
- [A file is replaced and the run stops later, at the tests for example] → the payload in the tree is uncommitted and waits for a person, as
  today. The files belong to that payload.
- [A person renews by hand and does not rebuild] → the next productive sweep is refused. The runbook says: renew, rebuild and publish in one sitting.
- [data.taipei changes its address] → `failed` with the cause on each gazette night; the held files stay.

## Archive order

No open change modifies a requirement that this change modifies. Archive it after `find-new-cases` and `poll-168-not-fatal`, because the
added requirement of the coordinator names the search for new cases and stands beside the exception for the 168 poll. There is no order
between this change and `permit-of-another-project`: both touch `official-link-discovery`, in different requirements.

## Migration Plan

1. Merge. No payload changes, because the held files stay (proved on a copy).
2. The next gazette night asks for the files for the first time.

A renewal by hand on the day of the merge is a data step of its own and needs the user's word: backup of the folder `permits/`, the
command with `--apply`, a rebuild, the check that only permits differ, publication, all in one sitting.

Rollback: `git revert`, and the two files from the backup or from the folder of the last good run; then a rebuild.
