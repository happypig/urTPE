# UIDs of the approved projects: the draft for the live identity ledger (O-D11)

Made on 2026-12-27 from the payload of commit `4030016` (gazette 2026-12-17, 680 projects) and from the reading of the 12 district pages of
2026-12-24 07:33, the newest that is kept. In that payload 萬隆519 and 萬隆623 are one project again (they were two since 2026-12-16), and this draft had to wait for that.

**Both files are in the live ledger since 2026-12-27 22:25**, signed `happypig`: all 1,328 entries of `1-rule.jsonl` and all 17 of `2-person.jsonl`. The ledger holds 1,368 entries with the 23 of 2026-12-24.
**Do not append these files again.** Only a person runs `append` (O-D1). A new draft of the same projects makes other uids, so do not append one either.

| File | What it holds | Who decides |
|---|---|---|
| `1-rule.jsonl` | 1,328 entries: 1,411 approvals and 2,003 applications of 673 projects. 664 of the projects get a new uid, and nine have theirs since 2026-12-24 | the evidence rule: the land core fits this unit and no other |
| `2-person.jsonl` | 17 entries, 26 approvals of 17 projects. Seven of the projects get a new uid, and ten get the uid that file 1 makes. Each entry has a proposed `why` | the user |

The second file uses the uids of the first, so the order matters.

## Append (done 2026-12-27; kept as the record of the procedure)

Run from the root of the repository.

1. Make a backup: `Copy-Item D:\project\urtpe-gazettes\identities.jsonl D:\project\urtpe-gazettes\identities.jsonl.pre-approved-uids-20261227`
2. Append the entries of the rule: `python scripts/identity_ledger.py append docs/inspections/identity-draft-2026-12-27/1-rule.jsonl --by "<name>"`
3. Read the 17 reasons below. Delete the line of a project that you do not accept from `2-person.jsonl`.
4. Append them: `python scripts/identity_ledger.py append docs/inspections/identity-draft-2026-12-27/2-person.jsonl --by "<name>"`
5. Look at the result: `python scripts/identity_ledger.py status`. After both files it must say `projects with one uid: 680` and 0 on every other line.

A wrong entry is not deleted. A later entry withdraws it. Append before the next ingest of a gazette: a new gazette can change a project, and then the draft must be made again.

## Proof on a copy of the ledger (2026-12-27)

| Ledger | one uid | one uid, approvals without one | no uid | conflicts, spread, lost |
|---|---|---|---|---|
| today (23 entries) | 9 | 0 | 671 | 0 |
| after file 1 | 663 | 10 | 7 | 0 |
| after file 2 | **680** | 0 | 0 | 0 |

- A second append of file 1 was refused, and the copy did not change.
- The pending dataset was built with each of the three ledgers. All 3,667 applications have the same place in each build, and the 1,072 pending units are the same. So the append moves no application on the public page.
- 萬隆519 and 萬隆623 are one unit with one uid, and it holds all four approvals after file 2.

## Result on the live ledger (2026-12-27)

`identity_ledger.py status`: 680 projects with one uid, and 0 on every other line. The pending dataset of 2026-12-28 03:00, built with this ledger, holds 3,667 applications and 1,072 pending units, as before the append.

## The 17 projects of `2-person.jsonl`

The rule reads the land core of the 案名 and nothing else, so it does not read the merges of the correction ledger, a former parcel or a misprint. The city's cases, the national page or the correction ledger show the same unit in each
of the 26 rows. **Recommendation: accept all 17.**

| Project | 編號 | uid | Reason in the entry |
|---|---|---|---|
| 信義區-犁和段一小段-102地號等3筆 | 1358 | of file 1: `u-b5d96f09c9` | the correction ledger joined 165 with 102 (confirm_merge, 2026-11-13); the city names 102 as the former 165 in case 09608221 |
| 北投區-振興段四小段-166-2地號等34筆 | 1030 | of file 1: `u-1ea6720737` | the 案名 prints 166-2(原168-3), which the rule cannot read; case 10211302 has the same name, and the later approvals name 166-2地號等34筆 |
| 士林區-陽明段二小段-291地號等5筆 | 635 | of file 1: `u-2b0aff313a` | the gazette prints 291號 for 291地號; case 10903311 names 291地號等5筆 |
| 大安區-懷生段二小段-16地號等6筆 | 1013 | of file 1: `u-8433ecd382` | the gazette prints 16號 for 16地號; cases 09503205 and 09503206 name 16地號等6筆 |
| 大安區-金華段四小段-455-3地號等12筆 | 1412 | of file 1: `u-3c0e2a5e36` | the approval of 2026-06-30 prints 455-3地號等12筆(原508地號等11筆), so 508 is the former name of this unit |
| 文山區-木柵段三小段-389地號等5筆 | 996 | of file 1: `u-2f1f99ce7c` | the gazette prints 385 for 389 in this row only; case 09908302 names 389地號等5筆 |
| 文山區-萬隆段二小段-461地號等1筆 | 1400 | of file 1: `u-97ad9cac79` | the correction ledger joined 468 with 461 (confirm_merge, 2026-11-13); the 案名 of 2010-10-22 prints 原468地號等58筆 |
| 文山區-萬隆段二小段-623地號等1筆 | 1221、983、423 | of file 1: `u-f0240e81a4` | the correction ledger joined 519 with 623 (confirm_merge, 2026-11-13 and 2026-12-23); the 案名 of 2023-06-15 prints 原519地號等23筆 |
| 萬華區-華江段三小段-274地號等1筆 | 1132 | of file 1: `u-a4018db2d5` | the correction ledger joined 215-2 with 274 (confirm_merge, 2026-11-13); the 案名 of 2018-11-29 prints 274地號(原215-2地號) |
| 萬華區-萬大段一小段-519-2地號等35筆 | 1006、496 | of file 1: `u-38c1285b4e` | the correction ledger joined these rows (confirm_merge, 2026-11-13); the gazette prints 萬華段 for 萬大段, and cases 10011301 and 10903061 name 萬大段一小段519-2地號等35筆 |
| 信義區-吳興段二小段-163-2地號等2筆 | 1446、1346、719 | new `u-2c145ba1f5` | the three approvals are the 吳興街二期整宅 unit; cases 09102220, 09102221 and 10405235 name 247地號等2筆, and the national page 11 names 163-2、247地號等2筆 |
| 北投區-大業段一小段-401地號等10筆 | 636 | new `u-53e73c1b1c` | the gazette prints 401號 for 401地號; case 10312101 names 401地號等10筆 |
| 文山區-實踐段二小段-641地號等1筆 | 1448 | new `u-501d29d947` | the 案名 names a place and no parcel; case 09009032 has the same name, and a person linked the unit to the national page 9 |
| 松山區-敦化段一小段-510地號等1筆 | 85 | new `u-f867948add` | the gazette prints 松化區 for 松山區; case 11501039 names 松山區敦化段一小段510地號1筆 |
| 松山區-美仁段二小段-831-3地號等14筆 | 639、293 | new `u-a9f0725251` | the gazette prints 831-3號 for 831-3地號; cases 10812201 and 10812202 name 831-3地號等14筆 |
| 萬華區-崇仁新村青年段一小段-711-3地號等2筆 | 1438、1390 | new `u-41f34dd994` | the 案名 names 崇仁新村 and no parcel; cases 09112120 and 09112121 name 崇仁新村, and the national page 18 names it too |
| 萬華區-華中段一小段-247地號等26筆 | 1144、1097、27 | new `u-55802d10d7` | the three approvals have one 案名, 201-2、352地號等26筆; their cases name it for A區 and B區, and the national page 207 names it too |

## Left out: 73 applications

The rule leaves them to a person, and no file here holds them. The approvals of their projects do not wait for them.

| Applications | Reason |
|---:|---|
| 33 | it fits the unit by one of its parcels only |
| 26 | the unit holds this exact name under another number |
| 6 | the unit has no single uid |
| 5 | the case name has no land core |
| 3 | a project holds this case, and its name does not fit the project |

After the append, `identity_ledger.py draft --reading <file>` lists them again with their names and applicants.
