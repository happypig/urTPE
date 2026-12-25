## Why

Four cases of 福和10-1 wait for a person in the pending lane without need: `09908111`, `09908113`, `10212171` and `10212172` (board step 24). Their names state 福和段一小段10-1地號等26筆, which is the land core of 福和10-1. The lane also sees 福和165 as an owner of 10-1, because 福和165 held that parcel in its approvals of 2007 to 2015 and once had 26 parcels. Its latest approval, of 2016, does not hold it.

`identity.unit_of` gives a unit the parcels of **all** its approvals. Every other rule reads `links.own_parcels_of_node` since `former-approval-parcels` (step 7h): the parcels of the latest approval, the former parcels that its name states, and the first parcel of each earlier approval. That change left the pending lane out, although its requirement says that every rule uses the one list.

## What Changes

- `identity.unit_of` takes the parcels of a unit from `links.own_parcels_of_node`. The counts stay as they are: the count of any approval.
- With it, the placement of the applications (`pending.Places`) and the draft of the identity ledger (`identity.draft`) follow the list of the other rules.
- **Changed rule.** Two scenarios of 2026-12-24 say that 福和10-1 and 福和165 go to a person. They get the pair that still has two owners, 萬隆519 with 萬隆623: the latest name of 萬隆623 states `(原519地號等23筆)`.

Measured on copies, on the reading of 2026-12-24, with the real `build` and the identity ledger: for a person 18, then 14. The four cases go to 福和10-1, and no other application, pending unit or report changes. In `identity.draft`, three approvals of 福和10-1 lose their doubt (28 approvals for a person, then 25), and no other approval changes.

The board row said "22 to 18". That was the rule alone, without the identity ledger. The ledger decides four more, the numbers that the city prints for two cases: `11509011`, `11509014`, `11509015` and `11510016`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `renewal-unit-identity`: the parcels of a unit are the ones of `taipei-case-discovery`, and two scenarios name another pair.

## Impact

- Code: `urtpe/identity.py` (one function). `urtpe/pending.py` and `urtpe/pending_dataset.py` do not change.
- Data: the published payload does not change. The pending dataset changes at the next `build`, which a person runs after the merge: the daily run builds only when its inputs differ, not when the code does.
- **Order of the archive: after `application-key`.** That open change modifies "Place an application by its land". The delta here starts from its text.
- Tests: the fixture `application_units.json` gets four fields of the payload that the list reads.
- Out of scope: the gate, the searches, the caches, and the identity ledger itself. Nothing is appended.
