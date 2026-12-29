## Context

**Actors.** The operator is the only one who appends to the identity ledger. The pending lane runs each day at 03:00 and publishes the applications. The gazette cycle runs at 00:30 and can rename projects. A reader opens the page, searches, and keeps links.

**Events.** An append to the ledger; a new gazette with new or renamed projects; a merge of two uids; the daily publication; a reader who opens an old link.

**Boundaries.** The gazette path stays as it is: PDF -> positional parse -> raw.tsv -> cleanse -> clean.tsv -> similarity merge -> merged.tsv -> projects.json (+ viewer). This change reads the payload and the ledger after it and writes only the daily
file. The rule for the list is pure (`urtpe/application_records.py`); reading the ledger and writing the file stay in the adapters.

## Measured on 2026-12-29 (read-only, `main` = `6da40a6`)

| | |
|---|---|
| Projects of the payload, projects with a uid, different uids | 680, 680, 680 |
| Conflicts, uids on two projects, retired uids | 0, 0, 0 |
| The list, one project on each line | 44,085 bytes |
| Time to read the ledger and make the list | 0.25 s |
| A link `#project=…`, and what `&uid=…` adds | 132 characters, 17 more |

The live ledger was replayed over the last commit of each of the last seven gazettes (2026-10-15 to 2026-12-17):

| Between two gazettes | Number |
|---|---:|
| A `project_id` went away, and its uid stands on another one (renamed, or joined with it) | 9 (7, 1, 0, 0, 0, 1) |
| A `project_id` stayed and named another uid | 0 |
| An old `project_id` that later named another project | 0 |
| A uid on more than one project, by gazette | 6 (10-15), 1 (12-09), 0 in the other five |

*Limits.* Six changes are a small sample, and the ledger was made from the newest gazette, so a unit that no longer exists has no uid here.

## Goals / Non-Goals

**Goals:** a link that survives a renamed project; a uid that a reader can see and search; no publication lost because of one doubtful uid.

**Non-Goals:** a uid for the units under review (step 22, O13); a field in the payload (O-D17); a new entry or a repair of the ledger; the links of the dashboard; one form of the detail (step 29).

## Decisions

**D1. The publisher makes the list, not the build.** `build_reasons()` compares the digests of the inputs and not the code, so a field that `build()` makes would wait for the next change of an input. The publisher already checks that the digest of the ledger is
the one of the dataset. It now makes the list from the same bytes: `identity_store` gets a reader that takes a text, and `load_entries()` uses it. An append changes the digest, so the next run of 03:00 builds again and publishes the new uid.

**D2. The shape.** Two keys in the daily file, before `units`: `project_uids` = {`project_id`: uid}, sorted by `project_id`, one project on each line; `retired_uids` = {old uid: the uid that holds its unit now}. The order does not follow the payload, because a gazette
moves the rows. *Alternative:* a field on each application. Two projects have no application that could carry it, and a project with ten would repeat it. `application_records.SCHEMA_VERSION` stays 1: an older page passes over a key that it does not know. The number of `pending_dataset`
must not change, because a new one refuses every kept reading.

**D3. Which uid is in doubt.** `identity.compare()` decides. The list takes the *settled* and the *partial* projects. Partial must be in it: a project becomes partial when a new approval has no entry yet, and this is when its id can change. The list leaves out a project
whose approvals carry two uids, and every project that shares its uid with another one. A project without a uid is not in doubt: it is new, and the operator has not appended it yet.

**D4. A doubt does not stop the publication, and somebody sees it.** The applications are correct without the list, so refusing them would cost a day of data for nothing. The publisher writes the note to its error output as a line `[WARN] …`. Today
`_publish()` of the daily command keeps the text of the child only when the child failed, so the note would be lost. It now keeps the `[WARN]` lines of a good publication in `publish_reason`. After a failure the error stands first, because the field is cut at 600 characters. The status page already prints that field. The note names three projects at most and gives the number.

**D5. The link holds both names: `#project=<project_id>&uid=<uid>`.** The board asked for `#uid=` with a fallback to `#project=`. A link that holds only the uid gives the page nothing to fall back to. With both, the uid decides, then the `project_id`. A copy
of an older page, and the page without the application file, read `project` as they do today. `#uid=<uid>` alone also opens. It is the short permanent link, and the uid beside the title is that link.

**D6. The page trusts the list only for a project that it shows.** After a gazette the payload is newer than the list, until 03:00 or longer when the lane gives way to the cycle. A project that the list does not know has no uid on the page and keeps its old link.
A uid whose `project_id` is not in the payload opens the project of the link, or the page says that it found nothing. The page does not hide the whole list when the gazette dates differ: in six gazette changes no `project_id` came to name another unit.

**D7. A retired uid still opens.** The page follows `retired_uids` first, for a link and for the search. A split keeps the old uid on the part that stays. A withdrawn uid opens nothing, and the page says so.

**D8. Where it stands on the page.** In the detail, behind the title in the `h2`, small and muted. Not in the row of the list: 64 pixels hold three lines, and no mark may be cut off. The style stands behind `.with-applications`. Step 29 makes a new form of the head, and
its mock has the same place, the same style and the first sentence of the tooltip.

**D9. The search reads a uid only when the search text starts with `u-`.** A uid holds ten random hexadecimal digits, and many readers search a part of a case number or a parcel. In 680 uids a text of three digits stands about once by chance, and one of two digits about 24 times. The row does not show the uid, so nobody
could see why it was found.

## Functions that this change touches

| File | Function | What |
|---|---|---|
| `urtpe/application_records.py` | `uid_list()` new; `document()`, `data_file()` | the rule; one more argument with a default; the two keys |
| `urtpe/identity_store.py` | `load_entries()` | the part that reads a text becomes a function |
| `scripts/publish_applications.py` | `make_files()`, `publish()`, `main()` | the list from the checked bytes; the note |
| `scripts/pending_applications.py` | `_publish()` | keeps the note of a good publication |
| `viewer/applications.js` | `mergeRows()`, `rowHash()`, `detailHead()`; `uidText()`, `rowOfUid()` new | the uids of a row, its link, the title, the search, the project of a link |
| `viewer/app.js` | `matches()`, `openFromHash()` | the search; reads `uid`, and has words of its own for a uid that is not found |

`identity.State`, `identity.compare()`, `records()`, `_record()` and `problems()` stay as they are. Step 25 changed some of them.

## Risks / Trade-offs

- **A wrong uid in the ledger becomes public.** → Each of the 680 was drafted by the rule or decided by the operator. `identity_ledger.py status` shows a conflict before the append, and a corrected entry is public after the next run.
- **A reader takes the uid for a number of the city.** → The tooltip says that it is a number of this site.
- **The file of the day is missing.** → The page is the page of the approvals. `#project=…&uid=…` opens by the `project_id`; `#uid=…` alone opens nothing, as every unknown link there.
- **Step 25 and step 29 change the same files.** → The branch starts from the finished branch of step 25 (`089fd99`), and step 29 starts after this one. A merge of this branch before step 25 would put step 25 on `main` too, so step 25 goes first.

## Migration Plan

1. Merge by day, not on a Tuesday evening, after step 25 is on `main`, on the user's word. The page then shows no uid, because the file of that day has no list.
2. The run of 03:00 publishes the list. Or the operator publishes once by hand: `python scripts/publish_applications.py --dry-run`, then without the option.
3. Check: `scripts/check_deploy.py`, one link of each form, and the row of the run on the status page.

**Rollback:** revert the merge. The next file has no list, and each link still opens by its `project_id`.

## Open Questions

None that stops the work. The words on the page (the tooltip, and the text for a uid that is not found) go to the user with a picture before the merge. On 2026-12-29 the user changed 「這個編號不變」 of the tooltip to 「這個編號原則上不變」, because a merge of two units retires one number; the old link still opens.
