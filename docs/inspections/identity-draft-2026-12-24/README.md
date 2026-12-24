# The first entries of the identity ledger: nine units (O7)

Made on 2026-12-24 from the payload of commit `290d2aa` (gazette 2026-12-17) and the reading of the 12 district pages of
2026-12-24 07:33. OpenSpec change `draft-named-units`. **All 23 entries are in the live ledger since 2026-12-24**, signed `happypig`:
`1-rule.jsonl` as it is, and the five cases of `2-person.jsonl`, each with the reason that this page proposes. The user accepted all five recommendations.
Do not append these files again; the tool refuses an entry that is there already. `2-person.jsonl` stays as it was drafted, without the reasons. The ledger has them.

| File | What it holds | Who decided |
|---|---|---|
| `1-rule.jsonl` | 18 entries: the 18 approvals of the nine units (9 entries, 9 new uids), and 33 applications (9 entries) | the evidence rule: the land core fits this unit and no other |
| `2-person.jsonl` | 5 entries, one application each, **with an empty `why`** | the user |

The second file uses the uids of the first, so the order matters. A new draft makes other uids. Append these files, not a new draft.

## Append (done 2026-12-24; kept as the record of the procedure)

Run from the root of the repository (the worktree `D:\project\urTPE-pending`, or `main` after the merge).

1. Append the entries of the rule:
   `python scripts/identity_ledger.py append docs/inspections/identity-draft-2026-12-24/1-rule.jsonl --by "<name>"`
2. Look at the result: `python scripts/identity_ledger.py status`. It must say `projects with one uid: 9` and no conflict.
3. Decide the five cases below. In `2-person.jsonl`, write the reason between the quotes of `"why": ""`. Delete the line of a case that you do not accept.
4. Append them: `python scripts/identity_ledger.py append docs/inspections/identity-draft-2026-12-24/2-person.jsonl --by "<name>"`

A wrong entry is not deleted. A later entry withdraws it.

## The five cases for a person

An entry names an application by its number **and** its name. So an entry for a conflicting number says nothing about the other case with
that number. If the city corrects a number later, the pending dataset reports the old one as "not printed any more" and gives the new one.

### `11509011`: 敦化段二小段449-12 (松山區)

- Printed: 變更臺北市松山區敦化段二小段449-12地號28筆(原25筆)…變更(第二次)權利變換計畫案. Applicant 金朋建設股份有限公司.
- For: the land core fits this unit only. The applicant is the implementer of its latest approval. The unit holds the exact name under `11510011`, and the page does not print `11510011`.
- Against: the number is also printed for 大同區 大同段一小段393 (品陽建設股份有限公司).
- **Recommendation: assign it.** Reason to write: `the land core and the applicant fit 敦化449-12; the number is also printed for 大同393`

### `11509014`: 寶清段二小段353-2, A基地 (松山區)

- Printed: 變更(第三次)臺北市松山區寶清段二小段353-2地號等21筆…(A基地). Applicant 北碁建設股份有限公司.
- For: the land core fits this unit only. The applicant is the implementer of its latest approval. The unit holds `11510014` with nearly the same name, 「(A基地及道路用地)」, and the page does not print `11510014`.
- Against: the number is also printed for 大同區 圓環段一小段184 (柏合投資股份有限公司). The name under `11510014` is not exactly the same.
- **Recommendation: assign it.** Reason to write: `the land core and the applicant fit 寶清353-2; the number is also printed for 圓環184`

### `11509015`: 寶清段二小段353-2, B基地 (松山區)

- Printed: 變更(第三次)臺北市松山區寶清段二小段353-2地號等21筆…(B基地). Applicant 北碁建設股份有限公司.
- For: the land core fits this unit only. The applicant is the implementer of its latest approval. The unit holds the exact name under `11510015`, and the page does not print `11510015`.
- Against: the number is also printed for 中正區 臨沂段一小段357 (璞永建設股份有限公司).
- **Recommendation: assign it.** A基地 and B基地 are two applications of one unit. Reason to write: `the land core and the applicant fit 寶清353-2; the number is also printed for 臨沂357`

### `11510016`: 仁愛段五小段480 (大安區)

- Printed: 變更(第二次)臺北市大安區仁愛段五小段480地號等2筆(原1筆)…權利變換計畫案. Applicant 合作金庫資產管理股份有限公司.
- For: the land core fits this unit only. The applicant is the implementer of its latest approval. The unit holds this number with this exact name.
- Against: the number is also printed for 信義區 信義段二小段133 (友座建設股份有限公司). That case is pending and does not belong to this unit.
- **Recommendation: assign it.** Reason to write: `the land core and the applicant fit 仁愛五480, which holds this name under this number; the 信義 row is another case`

### `11505026`: 仁愛段一小段92 (大安區)

- Printed: 變更臺北市大安區仁愛段一小段92地號等11筆…權利變換計畫案. Applicant 「德運建設股份有限公司 嗎」, and no 區位.
- For: the land core fits this unit only. No other case has this number. Without the stray 「嗎」 the applicant is the implementer of the latest approval.
- Against: the page prints the exact name **also** under `11510009`, with a full 區位 and the clean applicant, and with the same status. The unit holds `11510009` and not `11505026`. So the two numbers can be one filing, and
  `11505026` can be the older row of it. The page does not say which.
- **Recommendation: assign it.** The unit is the same in both readings. The entry does not say that the two numbers are two filings. Reason to write: `the land core fits 仁愛一92; 11510009 has the same name and can be the same filing`

## Result on the live ledger (2026-12-24)

`identity_ledger.py status`: 9 projects with one uid, no project with two uids, no uid on two projects, no lost approval. The pending dataset, built again with the
ledger, takes all 38 applications of the nine units from it. The other cases that are printed under the four conflicting numbers have no uid.

## Proof on a temporary ledger (2026-12-24)

1. File 1 was appended: 9 projects with one uid, no project with two uids, no uid on two projects, no lost approval.
2. File 2 was refused as it is (`no why`). It was also refused before file 1 (`no entry made u-361d47da1a`). File 1 was refused a second time. The ledger did not change.
3. The pending dataset was built with the ledger: the same 33 applications in the same units as by the rule, and all 1,070 pending units unchanged.
4. A copy of file 2 with a reason was appended: 38 applications of the nine units come from the ledger. Applications for a person fell from 24 to 20 (`11505026` was in the unit by the rule already).
