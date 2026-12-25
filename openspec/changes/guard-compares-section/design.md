## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → `clean.tsv` → `merged.tsv` → `projects.json` and
the viewer payload. This change touches the per-project caches and the emission from them.

**Actors and events.** *First discovery* and *the refresh* ask the city by section and parcel, and join what the search
guard accepts. *The refresh* and *the search for new cases* end with the removal of foreign cases. *A person* runs the
removal by hand. *The emission* reads the caches and asks nothing.

**The wrong belief.** The gate compares the section since `section8-gate-anchor-parcel-drift`. Its docstring says that
the search needs no such test, because "the search gets it from its query". The query names the section, but the answer
does not keep to it: the answer for 文林段四小段176 held 14 cases of 振興段 and 文林段.

**Boundary.** The rules are pure: a name, a unit and its section forms in, a verdict out. Only the callers read files.

## Decisions

**D1. The test stands in front of the three parcel forms.** `search_guard` finds the parcel form as before. When it
finds one and the name stands in another section, the verdict is `other_section`. The corroborated form is not touched:
it is for names that declare no parcel, and such a name states no land section. *Alternative:* the unit rule in place of
the guard. Rejected: it refuses a unit's own cases with another count, which the searched-parcel form keeps on purpose.

**D2. What a land section is.** A 段 name directly before a parcel number **with 地號**. The first form of the
measurement took each 段 before a digit, and read 木新路三段95巷 as a section of 實踐641's `09009032`. Of the
3,606 names, 23 state no land section, and none of the 23 states a parcel with 地號. When a name states two sections, one match is
enough: a unit can lie in both.

**D3. The unit's sections are the forms that the search asks for.** The list was built inside the search. It becomes one
function, and both rules use it: the printed section, the section without a leading place name, the 地號 cell's section,
and the form with 段. Twelve projects have a cell section that differs from the 案名's (玉成733: 二小段 and 一小段;
永新293: 永春段). With the land core's section only, the guard would refuse, and the removal would take out, a case that
is filed under the cell's section. Two forms are compared with `landcore_sections_match`, so 吳興一小段 and 吳興段一小段 are
one. Without forms the guard uses the section of the land core; without a land core it makes no section test.

**D4. No test of the district.** 雅祥段一小段 is the only section name in two districts (松山區, 信義區), and it is one
section on the border. The search asks for no district either.

**D5. The second proof is not weaker than the first.** The first proof says who the owner is. The second says that the
case is on other land, by the case's own name. Both need the name to fail the unit rule and the national page to be
silent. *Alternative:* a removal by hand only. Rejected: the guard and the removal must give one answer. If only the
guard had the rule, a held case would stay for ever, because no refresh takes a held case out.
*Alternative:* the pending unit of 振興段176 as the owner. Rejected: the pending lane is a tree of its own (O-D4), and
this lane must not wait for it.

**D6. A caller that gives no sections switches the second proof off for that project, not the first.** The cache does not
hold the cell's section, so the rule cannot find it alone. A missing form is no evidence. The risk is a caller that
forgets them, so a test runs each of the three callers.

**D7. An empty owner.** The record keeps its three fields; `owner` is "" when nobody fits. The reports then say "stands in
another section". When another holder fits as well, the record names it, as before.

## Risks / Trade-offs

- [A land survey renames a section, and a unit's own case keeps the old name] → the name fails the unit rule already, so
  the view gate refuses it today. No held case has this form (0 of 2,079). The national page protects a case that it
  names, the record names what left, and the limit of ten stops a wave.
- [A right case is refused by a search] → it stands in `search_rejected` with its name, which the payload shows.
- [The city answers with another area only] → the walk goes on to the next section form, because a refused case is not an
  answer. That can cost one or two more requests for a project.
- [The pending lane loses two application dates] → rehearsed on 2026-12-25: the two cases move from "for a person" to a
  pending unit of their own (振興段四小段176). The lane takes the date from the payload, which no longer holds it.

## Migration Plan

1. Tests, then code. The merge does not wait for step 8c; the data step does, until 8c has published.
2. The two cases leave by themselves at the end of the next refresh after a new gazette. Or by hand in one sitting: the dry
   run on the caches after 8c, `remove_foreign_cases.py --apply`, one rebuild, one publication. A cache change without the
   publication would stop the explained-diff guard of the weekly sweep.
3. Compare with the committed payload: 文林176 only.

Rollback: `git revert` of the commit, and the backup directory over the one cache.
