## Why

The city's district pages print an application (案件編號, 案名, 區位, 實施者, status) before it is approved. The pending lane of the
optimization board (O5 to O9) must attach these applications to renewal units. `case_id` looks like the key, and it is not one: four
printed ids (`11509011`, `11509014`, `11509015`, `11510016`) name two cases each, in two districts. A reader that groups by
`case_id` would put 大同393 of 品陽建設 and 敦化449-12 of 金朋建設 in one unit. The case header answers for one side only.

Board item O2 asks that each application keeps its own id and its `case_id`, and that the conflicts stay flagged. The user ratified
on 2026-11-22 that none of the four gets a correction (O-D3): the evidence is recorded and the city corrects its own id. The
identity ledger of O1 holds approvals only, so an application has no place in it yet.

## What Changes

- Each application gets an `application_id` from its `case_id` and its case name. `case_id` stays a field of its own.
- A `case_id` that is printed with two different case names is flagged on every application that prints it. The rule is general; no
  id is written in the code.
- For a flagged application, the ids under which the projects hold the exact same case name are listed as evidence. The printed
  `case_id` does not change.
- The identity ledger accepts an application as a member of a unit, beside approvals. Several applications can point to one unit,
  and two applications with one `case_id` can point to two units.
- An application of the ledger that no row prints any more is reported with the names now printed under its `case_id`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `renewal-unit-identity`: 4 requirements added (the application, the flag, the ledger member, the lost application).

## Impact

- New: `urtpe/applications.py`, tests, one fixture of real rows. Changed: `urtpe/identity.py` (one more kind of member).
- No request from the code. No change to the payload, the viewer, the cycle or `links.taipei`.

## Not in this change

- **A stored pending dataset and its crawl** (O6, O9). This change gives them the record form and the rule.
- **Which unit an application belongs to** (O5) and the first entries (O7).
- **The three meeting labels** (O3).
