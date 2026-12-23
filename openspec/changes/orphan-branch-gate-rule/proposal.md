## Why

A case that belongs to a project is missing from the project's graph, and a review flag calls it a stranger. The
city's name of the case starts at another parcel of the same unit than the gazette's cell does:

| Project | Case | Its name starts at | Score | Shown today |
|---|---|---|---|---|
| 華中段一小段 247 (26筆) | `09305080`, the 概要 of 2004 | 201-2 | 0.45 | a flag, no node |
| 吳興段二小段 163-2 (2筆) | `09102222`, `10103231`, `11510019` | 247 | 0.45 | three flags, no node |
| 雙連段一小段 197 (72筆) | `09410261`, `09611191`, the two 概要 | 198 | 0.45 | two flags, no node |

The rule at this place compares the first parcel and the count only. Everywhere else a case enters or leaves a
project by the unit rule: the same land core, **or** the same section, one of the unit's own parcels, and a count
that the unit declared. So the same case is good enough to be held and not good enough to be drawn.

Measured on 2026-12-23 over all orphan cases with a name: the unit rule draws 15 more cases in 12 projects, removes
none, and still refuses 5. The user chose it on 2026-12-23 (S5-2).

The offer step has the same narrow rule. The user chose to keep it (S3-1): the two cases that a new rule would have
offered have since joined through the parcel search.

## What Changes

- An orphan case is drawn when its name passes the unit rule. A refused one keeps its flag.
- The separate policy of this place goes away; the place uses the policy of the view-page gate.
- The two expected test failures of the offer step stay, now recorded as a decided exception and not as an open
  question. The two of the orphan place become normal tests.

Not in scope: the offer step, the search guard, and the flag's text (it still prints the score).

**Provisional.** The list of 15 is of 2026-12-23. The re-emit task measures it again after the new-case search of the
same day. `LINK_THRESHOLD` does not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `orphan-case-anchoring`: the name test for an orphan case is the unit rule.

## Impact

- `urtpe/links.py` (one call, one policy less); `tests/test_membership_verdict.py`.
- One re-emission: new orphan nodes and fewer flags in 12 projects. No date, card or gazette node changes.
- `AGENTS.md`: two expected failures instead of four.
