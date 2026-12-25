## Context

`links.select_best_payload` picks the payload with the most fields (rule D5: one payload, never a merge). Its result feeds
three things: the `implementation` object, the fallback of the construction dates, and the `rewards` object. The areas of
a unit are known only from the case names; the viewer already reads them (`casePartKey`, `nodeAreaLabel`).

## Decisions

**D1. The rule lives in the pipeline, the viewer only draws.** Two of the needed area records are on no node of the graph
(逸仙151 A區, 懷生931 西區), so the viewer cannot find them. `links.area_of_case` is the Python form of `casePartKey`; a test
compares both on the name endings of the corpus.

**D2. A record is the whole unit when the areas add up to it, not when its name says so.** 玉成166's whole figures stand
under `-A區` and `-B區`, those of 萬隆463 under all three areas. The sum takes one record for each of two or more *different*
areas, of any date: 雙園505 needs the A區 figure of 2015, because A區 became smaller in 2017.

**D3. Only the `implementation` object changes its case.** `select_best_payload` stays as it is, for the rewards and for
the fallback of the dates. So `milestones_taipei`, `milestones_source` and `rewards` cannot move.

**D4. Tie: newest approval, most fields, highest case number.** The approval first, because 木柵623's `10804122` states 9 old
doors and the newer `11502011` states 63 = 54 + 9. The fields second, or 敦化363-1 would change its record for no reason.
The number last, so the order of the cache decides nothing.

**D5. The card has no column for the whole unit** (the user, 2026-12-25). For three units it is an outline with 9 to 14
fields, and a reader would compare figures that do not add up. The `implementation` object still holds it: the list and
the dashboard read it.

**D6. A sum is a claim, so a record of the city must confirm it**: a 基地面積, or the land of the owners in one record. A plain
sum is wrong in 中正446-1 (22,547 against 13,578 m² of public land in every record) and in 蘭雅52 (8,016 against 4,008).
Where nothing
confirms a sum, the list names one area, with the figure of that area's current record, so the list and the table agree
(萬慶6: 2,595.6, not the 2,598 of 2017). An old record can hold the figure of the unit under the name of an area: 懷生931's
東區 stated 9,244.79 in 2010 and states 1,462.12 since 2015. A record without an area confirms the first figure, so the
list reads 整個單元. This rule sits in `base_area` only. The `implementation` object of 吉林508, 南港528 and 民生134-6 does not change, so
their dashboard figures do not change.

**D7. The flags stay out of the table.** `review_flags` names each field in which two cases differ. Between two areas that is
the normal state, and the table shows both values. The payload keeps the flags.

**D8. The dashboard reads one source more, and drops none** (step 8k). The project's own city milestones go into the starts and
into the city's use-permit dates. The rule that two portals with the same day outweigh a permit matched by land stays:
福和165 keeps its completion date.

## Risks

- A later record can end a proven sum: then the card shows the payload with the most fields again, and the list names the
  area. That is the state before this change, with a name on the figure.
- 榮星53's outline states no public land. The dashboard then counts 0 for it instead of 265 m². Known and accepted with the
  form that the user chose.
- The 獎勵資料 card of a split unit still shows one area. It is outside this change.
