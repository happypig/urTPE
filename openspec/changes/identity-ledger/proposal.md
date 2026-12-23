## Why

No value in the repository names one renewal unit (更新單元) for good. `project_id` is the slug of the latest approval's land
core, and it moves: 7 of the project ids of the 2026-10-15 gazette are gone today. `case_id` names an application, and four
printed ids name two cases each (O2). 編號 is a position in one PDF. So the pending lane of the optimization board (O5 to O9) has
nothing to attach an application to, and a person who decides "these two rows are one unit" has no place that keeps the answer
when the slug moves.

Board item O1 asks for that place. The user ratified its two decisions on 2026-11-22: a separate append-only file under the rules of
the correction ledger (O-D1), and the land-core rule of `membership_verdict`, the same district, and a person for every
ambiguous match (O-D2).

## What Changes

- A new append-only **identity ledger** assigns gazette approvals to a `project_uid`. The uid is opaque. It is made once and never
  derived from a slug, an id or a position.
- An approval is named by the land core of its 案名 and its approval date, never by 編號, `project_id` or `case_id`.
- An entry can assign approvals, merge two units, split a unit, or withdraw an earlier entry. A mistake is corrected by a new entry
  that supersedes the wrong one. Nothing is rewritten.
- A read-only report compares the ledger with the emitted projects. It names the projects with one uid, with none and with two, a uid
  that is on two projects, and entries that match nothing.
- A draft command proposes entries where the evidence rule is met, and lists every other record for a person. It writes nothing to
  the ledger. Only a person's explicit append does.

## Capabilities

### New Capabilities

- `renewal-unit-identity`: the durable identity of a renewal unit, its ledger, its evidence rule and its report.

### Modified Capabilities

None.

## Impact

- New: `urtpe/identity.py`, `urtpe/identity_store.py`, `scripts/identity_ledger.py`, tests. `tests/conftest.py` points the new ledger at the session folder.
- No change to the payload, the viewer, the CLI, the cycle, the sweep or any cache. No request.
- The live file does not exist after this change. A person makes it with the first append.

## Not in this change

- **The first entries.** They are board item O7 and wait for a person.
- **`project_uid` in `projects.json`.** Nothing reads it yet (O6, O8), and a new project field would make the sweep's
  explained-diff guard refuse the next night.
- **Applications (O2), meeting labels (O3) and amendments (O5).**
- The POC of the measurement is done (see `design.md`). The link threshold (0.7) is used as it is and is not calibrated here.
