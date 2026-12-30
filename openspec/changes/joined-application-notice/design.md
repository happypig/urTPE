## Context

**Actors.** The city prints 3,667 applications on 12 district pages. The pending lane (daily, 03:00) reads them, places each one by its land and publishes the records. The user is the only one who appends to the identity ledger. A reader sees the result in the viewer.

**Flow.** District pages -> reading -> `pending_dataset.build` (the ledger first, then the rule) -> `application_records.records` -> `viewer/applications.data.js` -> the page. The gazette path (PDF -> `projects.json`) is not touched.

**What is measured** (2026-12-29, offline, reading of 2026-12-24, gazette 2026-12-17; the numbers are in the board, O15):

- 60 applications of 43 projects name a parcel of an approval and declare a count that the project never had. The rule gives `pending` for each of the 60, and none is under review.
- The live ledger has 1,368 entries with two kinds of evidence only: 1,346 `land_core` and 22 `manual`.
- The list prints no applicant for 21 of the 60. Compared with the implementers of all approvals of the project: 14 same, 25 different, 21 unknown. Compared with the latest approval only, two of the 14 (`09308111`, `09508171`, 康寧430-48) read as different, although their applicant had the first approval.

## Goals / Non-Goals

**Goals:** a person can join such a case; the page says so wherever a closed case is visible; today's published file does not change by one byte.

**Non-Goals:** a wider placement rule, a request to the city, a new form of the detail (step 29), a UID of a pending unit (step 22), the 60 entries themselves.

## Decisions

**D1. The strength is the `evidence` of the entry.** No build can compute it, because it came from the parcel search of the city and a person judged it. The field exists, every entry has it, and `replay` accepts any text there. So the format of the ledger does not change, and an old reader still reads a new entry.
*Not chosen:* a new key of the entry. Every reader before this change would stop at it (`Entry.from_json` refuses an unknown key), and the ledger is read by every worktree.

**D2. `State.evidence` holds the evidence of each member, beside `assigned`.** It is written for approvals and applications, from the entry that gives the member its unit, so a split replaces it and a merge keeps it. `replay` does not check the word: a reader that refuses an old line stops the lane. Step 22 can read the same field.

**D3. The dataset gets the strength only where the ledger decides.** `placement.joined` is set in the last branch of `_placed`, after the return for a name of other land. Only the three codes count; `land_core` and `manual` add nothing. `SCHEMA_VERSION` stays, because a new number refuses every kept reading.

**D4. The record says facts, and the page says the words.** `joined = {strength, applicant, declared?, counts, later?}`. One function makes it, in `application_records`, so no second program reads a count out of a case name. It is not `why`: that field prints 待人工確認 and sets its filter, and here a person has decided.

- `applicant` is compared with the implementers of **all** approvals. "same" wins over "different", and "unknown" only stands when nothing can be compared. The board has the groups 38 and 22 from a reading by hand, which also used the company names behind a rename (大陞建設 and 大陞開發, 遠雄建設 and 遠雄建設事業) and the
  applicants that only the platform names. A build cannot repeat that, so the words claim no more than the comparison: 「更新處列表的申請人與本專案實施者的名稱不同」, and for a blank one 「更新處列表沒有可比對的申請人」. No name stands in the field.
- `counts` are the counts that the rule compared (`unit_of(project).own_counts`), so the note shows why the rule refused.
- `later` compares the first seven digits of the numbers. It is no date. The cases of one unit often share these seven, and the last digit does not follow the order: 09608222 is the outline of 2007 and 09608220 the plan of 2008. So a number with the same seven digits is not called later.

**D5. The tool uses the parcel part of the land rule, without the count and with the parcels of every approval.** `links._names_a_full_own_parcel` is the part that the policy `application` reads, and it gets the own parcels of the unit and those of all approvals in its section. So there is one rule for a full parcel, a section and a former parcel, and no second one.
All approvals, and not the own parcels: the two cases of 學府516 name 546, and the reader dropped 546 from the latest approval (step 8q). The district must be that of the page, because a number can stand in two districts.
It refuses a case that the rule takes by itself, for this project or for another one, because a strength there would be a false notice. It refuses a case that declares a count of the project for the same reason: the rule can leave such a case to a person because its name has no land core (`142-1(原157-1)地號等38筆` of 永昌142-1). It prints the other projects that hold the parcel: 159 was one of 福和10-1 and of 福和165.
*Not chosen:* a file with many cases. The 60 entries are made once, by a script on a copy that calls this function.

**D6. A renamed joined case keeps its strength.** Without this, the by-hand draft would write `manual` over it, and the notice would disappear without a word. When the new name fits the project by the land rule, the entry is `manual`: the old strength would say 筆數不同 about a name with a count of the unit.

**D7. The notice stands in four places, and none is the block of the newest open case.** Step 29 will limit the cards to newer open cases, and none of the 60 is open. At the circle it is a word of the second line (`人工併入`), written by `nodeText`, so that the canvas measures it. The full note is also the tooltip of the circle and of the mark in the table.
A row that is no project (the project is gone since the last gazette) shows no notice, because it would compare the case with a 本專案 that is not there. The next publication places the case again.

**D8. No rule of its own for the lines.** A joined case is a case of the project, so the graph treats it as every other one: no line starts at a closed case, and an approved outline can have the dotted line to its approval. `10202232` is such a case, and its line is right.

**D9. How the strength is chosen** (for a person; written before the answers of the second search were read, from the 17 cases that were judged on 2026-12-29):

| Strength | The city lists the case, under its own number, on | and the counts |
|---|---|---|
| `parcels_most` | at least 3 of 4 asked parcels | the smaller is at least 0.8 of the larger |
| `parcels_part` | at least 2 asked parcels | any |
| `parcel_named` | fewer, or only a row of a renewal area (`R…`) answers | any |

The lowest pair of `parcels_most` is 42 beside 34 (0.81) with 11 of 12, and the highest one of `parcels_part` is 19 beside 13 (0.68).

## Risks / Trade-offs

- [An append before this code is on `main` shows joins without a notice] -> The order is in the tasks: merge, one night, then the append by the user.
- [A person writes a code with a typing error into the file by hand] -> The reader accepts it, and the case has no notice. The tool offers only the three codes. The proof after the append counts the notices.
- [A later gazette declares the count of a joined case, so the rule would place it too] -> The notice stays, because a person did join it. A superseding entry removes it.
- [The page shows 60 more dashed circles in 43 projects] -> That is the purpose. Each one names its status.

## Migration Plan

1. Merge on the user's word, after the first weekly sweep was read. With today's ledger the published file is the same, so only the scripts of the viewer change.
2. After one good night the user appends the entries, one for each case.
3. The next run at 03:00 builds again, because the digest of the ledger differs, and publishes. Check: 60 records with `joined`, `problems()` empty.
4. Back: an entry that withdraws a join, or a revert of the viewer commit. The ledger stays readable for the code before this change (D1).
5. Archive this change after `applications-publication` and `applications-in-the-viewer`. Two of its deltas add to specifications that those two create; before them the archive would create both files with one requirement and no purpose.
