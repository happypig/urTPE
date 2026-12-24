## Context

The flow PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` does not change. This change belongs to the second flow: district page → rows →
applications → units. The actors are the city, which prints the rows, the later pending lane, and a person, who decides what the rule leaves. The events
are a new application, a refiling under a new number, a new applicant and an approval.

**Measured 2026-12-24** (one reading of the 12 pages; payload at `290d2aa`).

| | Applications | Under review |
|---|---:|---:|
| Fits one project | 2,101 | 133 |
| Fits two projects | 6 | 0 |
| Fits none; a project holds this case | 5 | 1 |
| Fits none, held by none | 1,546 | 487 |
| No land core (three of them meeting labels) | 12 | 3 |

The 1,546 form 1,071 groups by land core, and 472 have a case under review. The board says 1,545 and 486 cases under review: it left out the 信義 row of
`11510016`, because a project holds that *number* for its other case. That row joins the two earlier filings of 信義133, so the groups are the same. This change compares the case (D3).

A draft of all projects leaves 28 approvals to a person and not 35. The seven are 文德232 (編號 667, 610) and 南港531 (five records). None is newly in doubt.

## Goals / Non-Goals

**Goals:** one decision per application, with its evidence; no second membership rule beside `membership_verdict`.

**Non-Goals:** no decision for a person's cases, no request, no stored file.

## Decisions

**D1. A policy, not a new function.** Batch F found seven rules for one question (F1). `application` returns `land_core`, `full_parcel`, or a refusal with
`short_parcel` or `refused`. `gate` keeps the short number: the city searches depend on it, and the user limited this change.

**D2. The full parcel must stand in the unit's own section of the name.** Names carry a second section (`…信義段二小段133地號等12筆及信義段三小段4地號1筆…`), and a parcel 4 there is
not parcel 4 of 信義段二小段. The test is `_parcel_rule(...) == "exact"` on the parts of the name that follow the own section.

**D3. A project holds an application when it holds the number for the same case**: the same name, or the same land core. The number alone would hide the 信義 row.
Five applications are held by a project that their name does not fit (`11501007` among them). They go to a person and are not pending.

**D4. A second fit always goes to a person**, also when one is by land core and one by parcel. "The land core wins" gives no doubt at all and puts 編號 983 and 423 on 萬隆519, while
萬隆623 holds them. A match by the short number is no fit, so it makes no doubt beside a real one.

**D5. The short number keeps the direction and the count rule of `gate`.** It lists what `gate` accepts and this policy does not. Without the count rule 90 of the pending
applications share a stem with some unit; the number says nothing there. No application of this reading is left with the short number only.

**D6. Pending units use the same policy**, with a unit that has a land core and no parcels. The count is not compared: a refiling changes it.

**D7. `case_id` gives the order of the filings, and nothing else.** Its first five digits are the year and month, and the district page prints no date. "Later" means later than every
case of the earlier group.

**D8. The applicant is compared after NFKC, without white space, with 臺 as 台 and without the company form.** `未載明預定實施者` and a value without a letter count as blank. `德運建設股份有限公司 嗎` stays
as printed and reads as another applicant: the mark is for a person.

**D9. "Ended" is withdrawn, rejected, expired or revoked.** 24 pairs result. The board says 25; with 無 as ended there is a 25th (北投振興23 / 15), and 無 states nothing.

**D10. An exact name that a project holds under another number is shown, and does not stop the placement.** 29 applications have one. The unit is the same in each of them; which number is the
right one matters only for the ledger (O7).

## Risks / Trade-offs

- [Two units on one first parcel at different times] → one pending unit with the counts and dates of each case visible; no case is known.
- [A conflicting number has a wrong place in the order] → the four conflicts are named; a pair is only a report.

## Migration Plan

Nothing to migrate. Rollback: `git revert`.
