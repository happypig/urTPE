## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → `clean.tsv` → `merged.tsv` →
`projects.json` and the viewer payload. This change touches the per-project caches and the emission from them.

**Actors and events.** *First discovery* and *the refresh* ask the city by parcel and join what the search guard
accepts. *The refresh* also reads the fast-track list and the project's national page. *A person* runs a command.
*The emission* reads the caches and asks nothing.

**Why the guard cannot decide it.** The guard sees one project. "265地號等30筆" returned for 265-7 looks the same
as "265地號等8筆", the name that a split unit's own older case can have. That another project holds the case, and
fits it, is known only over all caches.

**Boundary.** The rule is pure: caches in, a list of removals out. Reading and writing files stays in one adapter
that the refresh and the command share.

## Decisions

**D1. Four conditions, all needed.** (1) Another payload project holds the case. (2) The name fails the gate rule
for this holder. (3) The name passes the gate rule for the other holder. (4) The holder's national page does not
name the case. Without (2) and (3), 4 of 13 removals by the older signal would be wrong (board M12). Without (4),
three cases of 萬隆623 that its page names would go. A holder with no parcel list, and a case that no store names,
are never decided: a missing name is no evidence.

**D2. A record, not only a removal.** `foreign_cases: {case_id: {name, owner, removed}}` in `result.json`. The join
sites treat a recorded id as known. *Alternative:* no record, and remove again after each refresh. Rejected: each
run would read and drop the same six cases and report them as added.

**D3. The record is lifted by the name.** When a search returns a recorded case and its name now passes the gate
rule for the unit, the case joins and the record goes. The same idea as the re-decision of a view-page rejection.

**D4. The pass runs at the end of the daily refresh, offline, over all payload projects.** A new case of 265地號等30筆
will be returned for 265-7 as well. *Alternative:* a check at the join. Rejected: the first project to ask would
still take the case, because no other project holds it yet.

**D5. A limit of ten in the refresh.** The nine cases took two years to collect. More than ten in one night means a
fault in the rule or in the parcel lists, so the refresh then removes none and says so. The command has no limit,
because a person reads its dry run.

**D6. The cache file keeps its time at a removal.** That time means "when the cases were last read"
(`cache_is_stale_for`, the status page), and a removal reads nothing.

**D7. A named case joins on its own header.** The same function joins a case of the parcel command, a named case
and (step 5m) a case of the city's table: header, dates, execution and rewards, or nothing.

**D8. Orphan flags follow the emission.** They are derived at each emission but survive a `--from-js` run inside the
payload. The emission now drops one that it did not derive again.

## Risks / Trade-offs

- [A right case is removed] → its data stays in the owner's cache, the record names it, and the command writes a
  backup. To take it back: delete the record and name the case with the admission command.
- [An owner loses its case later, so nobody holds it] → the record stays, and the case returns to the owner through
  the owner's own search.
- [The parcel list of a project shrinks by a misread cell] → (2) can fail for many cases at once; D5 stops that.
- [The coverage guard] → it watches the national link, the national dates and 使用核發日期. None of them changes.

## Migration Plan

1. Tests, then code.
2. `remove_foreign_cases.py --apply`, then the admission of the two cases, then one rebuild, in one sitting.
3. Compare with the committed payload: 大龍265-7 and 玉成253-1 only.

Rollback: `git revert` of the commit, and the backup directory over the two caches.
