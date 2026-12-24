## Why

The city's district pages print 3,670 applications. 621 of them are under review. A person who reads the pending lane (board items O6 to O9) must
see which renewal unit each one belongs to, and nothing in the repository decides that. The `gate` policy was made for the cases that a national
page names, and it is too wide here: it also reads the parcel 232-4 as 232, the number before the hyphen. So `11511010` of 文德232 also fitted
文德231-3, a neighbour that shares no parcel with it. The same false match leaves seven approvals to a person in a draft of the identity ledger.

1,546 applications fit no project at all. They need a rule of their own, because `case_id` is no key (four ids name two cases each) and the applicant is
none either: it changed in 121 of 925 steps between two filings, and the same applicant meant the same project in only 21 of 287 pairs. The user decided
the rule on 2026-12-24 (board, O5, "Corrected 2026-12-24"; O-D2 does not change).

## What Changes

- `membership_verdict` gets a named policy `application`: the land core, or a full parcel number with the existing count rule. A name that only
  shares the number before a hyphen is refused with a reason of its own.
- An application is placed: in the one unit that it fits, with a person, or among the pending ones. Two units, a conflicting `case_id`, a match by the
  number before the hyphen only, and a held case whose name does not fit all go to a person. No application is placed by its `case_id`.
- Applications that fit no project form pending units by land core. A changed applicant is marked. Two applicants under review at once go to a person.
- "Possible same unit" is reported, and never joined: the same section and applicant, an ended earlier group, and a later filing under review.
- `identity.draft` uses the new policy for its doubt check. `search_guard`, `gate`, `offer` and `node_tier3` do not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `renewal-unit-identity`: 4 requirements added, 1 modified (the draft).

## Impact

- New: `urtpe/pending.py`, tests, one fixture of real rows. Changed: `urtpe/links.py` (one policy), `urtpe/applications.py` (status words), `urtpe/identity.py`.
- No request, no file under `data/` or `viewer/`, no change to a link or a cache.

## Not in this change

- **The stored dataset and its command** (O6), and the ledger entries (O7).
- **The parcel searches and the national gate**: they keep the number before the hyphen (F8, F7).
