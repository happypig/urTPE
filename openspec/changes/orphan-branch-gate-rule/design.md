## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → `clean.tsv` → `merged.tsv` → `projects.json` and
the viewer payload. This change is in the last arrow: the emission reads the caches and draws a node for each held
case that no gazette row carries.

**Actors and events.** *The emission* decides for each orphan case whether its name belongs to the unit. *The reader*
sees a node or, on the anchor row, a flag. No request is made.

**Two rules for one question.** `membership_verdict` has a policy for each place. The `orphan_name` policy compares
the land core of the name with the anchor's at 0.7. The `gate` policy accepts that too, and also a name with one of
the unit's own parcels and a declared count. Since `former-parcels-are-own` the own parcels include the former ones.

**Boundary.** The rule is pure and exists. Only the call changes.

## Decisions

**D1. The place calls the `gate` policy.** With the anchor record's land core, as before, and the own parcels and
declared counts from the project's cache. The core stored in the cache is not used: when it is out of date it would hide
a case that the old rule drew, and D3 would be false. *Alternative:* add the own-parcel form to `orphan_name`. Rejected:
two policies with one meaning would drift again.

**D2. The `orphan_name` policy is removed.** No caller is left. The golden table keeps its column for the record of
what the place decided before; the test no longer reads it.

**D3. Nothing that is drawn today goes.** The gate accepts each land core at 0.7, so it accepts what the old rule
accepted, because the core is the same one (D1). Measured: 0 of the drawn cases would go.

**D4. S3-1 is recorded where it is tested.** The two strict expected failures of the offer step name the decision and
its date. They still fail the run on the day the offer step starts to accept these cases.

## Risks / Trade-offs

- [A neighbour's case is drawn] → it must name one of the unit's own parcels and a count that the unit declared. Each
  of the 15 is checked by name before the commit; a case that its own project holds has left since `remove-foreign-cases`.
- [A dead case is drawn] → as before: a withdrawn or rejected case is drawn with its state.

## Migration Plan

Tests, code, one rebuild, a comparison with the predicted list, one commit. Rollback: `git revert`.
