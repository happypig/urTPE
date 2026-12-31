## Context

Pipeline: PDF -> positional parse -> cleanse -> similarity merge -> `projects.json` and the viewer payload. The link step runs in each ingest and in each rebuild (`--from-js`). It reads
the held use-permit files from `permits/` of the archive root and chooses a permit for each project by its parcels. A use permit names the building licence that it closes
(`原核發執照`).

Actors: the building authority; the gazette cycle (daily, 00:30); the Wednesday sweep; the nightly refresh (board step 8, not on `main` yet); a person; the reader of the project page.

All numbers below were measured offline on 2026-12-30: payload of the gazette of 2026-12-23 with the use permits of 2026-12-26, code of `permit-section-names`, licence files that the session of
O8 downloaded that day. The copies stand in `data/licences_20261230/` of the worktree `D:\project\urTPE-8v` (git-ignored).

**What a record holds:** number, day of issue, kind (新建 8,287, 增建 716, 修建 162, 改建 19), parcels, and long notes. Each of the 9,184 numbers stands once. **No field says that a licence was cancelled.** The
applicant is masked by the city.

## Goals / Non-Goals

**Goals:** each project names the licence of each of its buildings; a number is never of a neighbour; no gazette waits for data.taipei; the date of the city stays what it is.

**Non-Goals:**
- **The page** (step 29, part 2) and its form: O-D23 fixes it. The number stands in place of 「案…·編號…」, with the day in brackets only when it differs from the city's date.
- **The dashboard.** It counts 已領建照 from the city's date. Eight projects have a licence and no date there; they stay where they are.
- **The choice of the use permit.** A site with several buildings has several use permits, and `links.permit` holds the one with the most parcels (榮星53 has two). This change does not touch that rule.
- Other fields of the files (floors, households, architect).
- The image search of the building authority (`img2.gov.taipei`): its scans show private addresses.

## Decisions

**D1. Two ways to a licence, and no date of a portal takes part.** A project has a licence when

1. a use permit of the project (`links.permit`) names it as `原核發執照`; or
2. it is 新建, its day is not before the first approval, and the project holds at least half of its parcels.

| | Projects |
|---|---:|
| with 建照核發日期 at the city | 537 |
| … that get a number | 537 (535 without D4) |
| … where a number has the city's day | 523 |
| … where each number has another day (1 to 153 days) | 14 |
| without a date at the city, with a licence of 2026 | 8 |

*Why half:* the licences of a neighbour stand at 0.20, 0.31 and 0.33 of their parcels (敦化703, 福和165, 南港274). The licences between 0.03 and 0.38 that belong to their project come through way 1. With 0.34 and with 0.5 the
result is the same. No licence shows in two projects. Nothing compares two projects, so a refresh of one project never changes the licence of another, and a unit that a gazette splits
into two projects (萬隆519 with 萬隆623) keeps it in both halves.

*Alternative:* the licence with the city's day. Rejected as a rule: in six projects (榮星53, 懷生931, 木柵623, 萬慶6, 敦化363-1, 雙園505) that day is of the second building, and a licence found by the date can
never disagree with it. It would be no witness.

**D2. Several licences are several buildings, and each one is given.** 20 projects have more than one after D3, 圓環103-2 has four. No two of them share a parcel. So a second building is recognised by its own parcels,
and no list of buildings is needed. The page can show them in the order of their days.

**D3. A later licence on the same parcels replaces the older one.** Three licences in two projects:

| Project | Older licence | Later licence, same parcels | What the notes say |
|---|---|---|---|
| 正義187 | `107建字第0212號`, 2018-10-30 | `108建字第0173號`, 2019-09-20 | the later one names it: construction did not start in time |
| 正義187 | `107建字第0130號`, 2018-07-12 | `109建字第0175號`, 2020-08-10 | nothing; both have 12 floors and 35 households |
| 奇岩13 | `099建字第0341號`, 2010-09-09 | `101建字第0112號`, 2012-05-01 | the later one names it |

The rule: the same set of parcels, a later day, and no use permit names the older one. Two licences of one day are two buildings. The later licence keeps the number of the older one in `replaces`, so nothing disappears silently. With three licences on the same
parcels, the next one that was built names the older ones, or else the latest one (no case yet).
*Alternative:* read the notes. Rejected: their words are mostly standard text (註銷 stands in 3,076 records, mostly about door plates), and they miss one of the three.

*Limit:* a licence that lapsed with no later one on its parcels cannot be seen. The files do not say it. The city's date has the same limit today.

**D4. `？和段` in 信義區 reads as 犁和段, because the authority itself says so.** 20 licences of 2001 to 2020 lost the letter `犂` in the export. 14 of them have a use permit, and each of these 14 use permits writes `犂和段`. The licences write
祥和段, the other 和段 of the district, correctly, and since 2025 also `犂和段` (`114建字第0212號`). So the letter is read from another record of the same authority, and it is not guessed. The rule names this one text in this one
district. Any other `？` matches nothing. Effect: 犁和102 gets `108建字第0111號` (3 of its 4 parcels, 2019-06-25) and 犁和89 gets `109建字第0089號` (16 of 16, 2020-04-27). In both the day is the city's day, which the rule did not use.

**D5. One field, assigned at each emission.** `links.licences` is a list in the order of the days: `{"no", "date", "by", "replaces"}`. `by` is `permit` or `parcels`. `replaces` is absent when there is nothing. A project without a licence has no field.
The link step builds `project.links` anew on each run, so an old value goes by itself. When one of the two files is absent or cannot be read, there is no answer: one `[WARN]` line, and a rebuild writes the emitted value again. For that the loader of
`--from-js` keeps it beside the project (`project.licences`). **The same is true when the use-permit files cannot be read:** way 1 of D1 and the test "no use permit names the older one" of D3 need them, and without them a rebuild would remove correct
numbers. An ingest comes from the PDF and holds no earlier value, so it emits no number in that case. In a gazette night the renewal (D7) replaces a damaged file, and the rebuild after it gives the numbers.
*Found while building:* `links.permit` has no such protection. Without its files a rebuild loses every use permit, with one `[WARN]` line. This change does not touch that.

**D6. The files have a folder of their own, and only the renewal writes it.** `licences/` in the archive root. The use permits download an absent file in any run. The licences do not: 91 MB in the middle of an ingest, and a payload that changes in a job
that does not publish it, are both wrong. The first files are placed by hand (Migration Plan).

**D7. The same rule and the same command, but a pair of its own.** `renew_permit_files.py --files licences`. The pair is judged as in `permit-files-renewed`: the current year first, the past years only when a held fact would be lost, no held licence may
disappear with a filled field. The rule fits, because voided licences stay in the files: 251 licences that a later one calls void since 2001, and all 251 are there. The cycle runs it as a step of its own between the renewal of the
use permits and the rebuild. So neither pair can hold back or time out the other, and none of them stops a gazette.

**D8. The change of the year, and a file that stands still.** The past years were updated on 2026-02-23. So after New Year the current file starts again, and the pair is `refused` until the past years hold 2026, perhaps until the end of February. That is correct: the held files
stay, and no number is lost. The other danger is silent: the title of the current dataset names the year (臺北市115年度建造執照摘要). If the authority opens a new dataset for 116, the old one says `unchanged` for ever. The file is
updated each month up to the end of the month before, so its newest licence is at most about nine weeks old. **The status page warns when a run said `unchanged` or `renewed` and the newest licence was then more than 100 days old.** The day of that run counts, and not the
day of the page: the held files change on gazette nights only. A `refused` night causes no such warning, because the file did start again, and its row says the word. The record of a good renewal holds that day already (`newest`,
`permit-files-renewed`). The use permits may have the same danger (their dataset page was not read), so the warning covers both pairs.

**D9. The time and the memory in the gazette night.** Read record by record, both files need 1.2 s and 26 MB more memory, with the index. Read as a whole, as the use permits are today, they need 393 MB for a moment, on a computer that runs out of memory. So the licences are read as
a stream. Measured on copies: a rebuild takes 10.5 s and not 9.2 s, and its highest memory stays 403 MB (the use permits set it). A renewal needs 1.1 s and 145 MB beside the download. The download on a normal night is 2.6 MB. The 91 MB come on each gazette night of the
`refused` weeks (D8): ten gazettes came in the last twelve weeks, so about six or seven times a year. The step has a limit of 600 s; the time of that download was not measured.
When it does not fit, the word is `timeout`, the held files stay, and the next gazette asks again. The last gazette night took 51 minutes (2026-12-30, 00:30 to 01:21) of the two hours of its task, so the full 600 s fit, also together with the 600 s of the use permits.

**D10. The place of the field in the lists of allowed changes.**

| Guard | Place | Why |
|---|---|---|
| the sweep, `SWEEP_LINK_KEYS` in `scripts/publish_emission.py` | **not in the list** | a sweep changes links to the national portal. No such link takes part in D1. A licence that changes in that night comes from another writer, and the guard must refuse |
| the nightly refresh, `CITY_LINKS` in `urtpe/nightly.py` | **in the list, beside `permit`** | the dates of the city choose the use permit, and the use permit names the licence |

`urtpe/nightly.py` is not on `main` yet. Its own test (`test_each_field_of_the_payload_is_in_a_scope_or_refused_by_a_person`) reads the code of `graph.py` and `links.py`, so it turns red at the merge of the two
  until somebody sorts `licences` (tried 2026-12-31 with both branches). The change that arrives second puts it in `CITY_LINKS` and adds the test of task 3.3.

## Risks / Trade-offs

- Board steps 8q and 8r changed the parcel lists. → Measured again on 2026-12-31 with their code and payload (`main` of `1aa985f`): 39 projects have other parcels, 30 of them more, and **no project gets another licence**. All numbers
  of this design stay. The proof on copies counts once more (task 4.1).
- The authority changes the parcels of a licence. → A value may change, as with the use permits. The number stays.
- The page of today reads `links` and does not know the field. → `viewer_smoke` and the project pages before and after: no difference.
- The payload grows by 47 kB.
- The `?v=` of the payload in `index.html` comes from the date and the counts of the gazette only, so a rebuild by hand does not change it, and a browser can keep the old payload for the ten minutes of GitHub Pages. → It is so for each rebuild by hand today. No page reads the
  new field yet.

## Migration Plan

One sitting, on the user's word, finished before 23:30, not on a Tuesday evening:

1. `permit-files-renewed` and `permit-section-names` are on `main`. Merge.
2. Place the two files in `licences/`: the copies of 2026-12-30, or `python scripts/renew_permit_files.py --files licences --apply` (two requests, 94 MB, a word of its own). Without them the first gazette night asks for them itself.
3. Rebuild. Check that `links.licences` is the only difference. Publish.

Rollback: `git revert`, remove the folder `licences/`, rebuild.

Archive order: after `permit-files-renewed` and `permit-section-names`. This change only adds requirements.

## Proof on copies (2026-12-31, no connection possible)

Payload of `main` `276bbf5` (681 projects), the live link cache, the use permits of 2026-12-31, the licence files of 2026-12-30:

| Rebuild | Result |
|---|---|
| code of `main` | the published payload, byte for byte |
| this code, no licence files | the published payload, byte for byte; one warning |
| this code, with the files | `links.licences` in 545 projects, and no other difference in either payload file |
| the same once more | equal bytes |
| then with a damaged file | equal bytes; one warning |

The licences equal the measured rule in each project: 537 of 537 projects with 建照核發日期, and 8 without; 337 through the use permit and 232 through the parcels; 3 replaced ones in 2 projects. In the 335 projects whose use permit names a licence, the parcels alone find the same one in
329. The other six say why way 1 is needed: five hold less than half of the parcels, and one licence is a 改建. All 681 project pages, the dashboard and `viewer_smoke` show no difference.

## Decided by the user (2026-12-30)

1. **The lost letter (D4):** `？和段` in 信義區 reads as 犁和段. So 犁和102 gets `108建字第0111號` and 犁和89 gets `109建字第0089號`.
2. **Several licences (D2):** a project with several licences gets all of them, and not only the one with the city's day.
3. **A replaced licence (D3):** it stays out of the list, and the later licence names it in `replaces`.

## Open Questions

None.
