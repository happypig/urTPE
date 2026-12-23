## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → `clean.tsv` → `merged.tsv` → `projects.json` and the
viewer payload. This change is in the last arrow: the emission assigns the cached city cases to the gazette rows.

**Actors and events.** *The emission* asks for each row which cases are its own. The date step decides first, and only
when exactly one case has the row's date. *The resolver* then compares the names. *The reader* sees the badges, the
callout boxes and the flags.

**What works already.** The third name tier finds all three cases of both rows: equal stage, equal unit, and the row's
plan type is a part of the case's. Only the last question fails: are these cases distinct parts of one approval?

**Boundary.** The rule is a pure function of a case name and is in `urtpe/links.py`. The viewer holds its own label
rule for display; it reads the same tail.

## Decisions

**D1. The label is the tail, not a list of spellings.** The label is the text after the last 案, without the notes, when
it starts with a dash or a bracket. All 136 tails in the caches were read: 31 forms, of which 4 are notes. *Alternative:*
add the new spellings to the pattern. Rejected: the city has changed its words three times, and each new word would
leave a current row without a case again.

**D2. The old pattern stays as the second reading.** Some rows print the part inside the name
(`47筆-A區(段)土地都市更新`). When the tail gives no label, the pattern is searched as before.

**D3. The date limits a split.** After the names decide that the cases are parts, and when at least one of them was
approved on the row's date, only the cases of that date bind. A later 變更(第二次) application for 乙區段 would else join
編號 10. Without an approval of that date nothing changes.

**D4. The viewer shows the label without 區域.** `(成功段區域住宅棟)` reads `[成功段住宅棟]`. The letters and 基地 labels
keep their form. The callout boxes take the label of the badge, so that one part has one name in the graph.

**D5. The callout comparison follows a part by its 基地.** 木柵623 wrote `-A區(A1基地)` in 2019 and `(甲區段)(A1基地)` in 2026.
The site areas agree (4,749.86 m² in both), so it is one part. The 基地 name is the comparison key when a name states it,
else the label. The comparison itself was dead since 2026-11-13; a separate commit repaired it on the same day.

## Risks / Trade-offs

- [A tail that is neither a part nor a known note separates two cases] → all cases of a tier must have distinct, non-empty
  labels, and D3 holds them to the row's date. Measured: two rows change, no other.
- [A split binds only a part of its cases, because one has no label] → as before, nothing binds and the flag stays.

## Migration Plan

Tests, code, one rebuild, a comparison with the two predicted rows, one commit. Rollback: `git revert`.
