## Context

See `proposal.md` for the motivation. The flow PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` does not change. This is
the start of a second flow: district page → rows → applications → units. The actors are the city, which prints the rows; the later
pending lane, which reads them; and a person, who appends to the identity ledger. The events are a new application, a changed
status, a changed case name and an id that the city prints twice.

**The measurement (2026-12-23, the 12 district pages read once, 3,670 distinct rows).**

| Candidate key | Distinct values | Reading |
|---|---:|---|
| `case_id` | 3,666 | the four known ids name two cases each; no fifth one since 2026-11-19 |
| `case_id` + case name | 3,670 | one value for each row |
| case name | — | 316 names are printed under two or more ids: an application is filed again under a new id |

So neither part is a key alone. Of the eight conflicting rows, the payload holds the exact name of three: 敦化449-12 as `11510011`,
寶清353-2 (B基地) as `11510015` and 仁愛480 as `11510016`, its printed id. 寶清353-2 (A基地) is held as `11510014` under a name with the
suffix 及道路用地, so the exact comparison does not list it.

## Goals / Non-Goals

**Goals:** a key for one application; the conflict visible on both sides.

**Non-Goals:** no decision which side of a conflict is right, and no request to the case header.

## Decisions

**D1. The key is `case_id` plus the normalized case name.** Normalized is NFKC and no white space (臨沂357 has a space inside its name).
Punctuation and brackets stay, because `(A基地)` and `(B基地)` are two applications. *Alternative:* `case_id` plus district. It parts the four
conflicts too, and it fails on the first conflict inside one district, silently. The name fails visibly (D4).

**D2. `application_id` is computed from the key (`a-` and ten hex digits), not stored.** A district row is read again each time, so an id
that is made once would need a ledger of its own. The durable value is `project_uid`. The ledger holds `case_id` and the name in
clear, so that a person can read an entry.

**D3. A flag, never a repair (O-D3).** The flag holds the other names. The ids that the projects hold under the exact name are evidence beside it.
They are listed for flagged applications only: for the other 316 names a second id is a second application, not an error. The
A基地 pairing needs a person, and the code does not make it.

**D4. A changed name is a lost application, and the report shows the new name beside it.** The city can correct a name (`與` and `及` differ
between a page and its header). A person then supersedes the entry. Guessing that it is the same one is the grouping by `case_id` alone that O2 forbids.

**D5. The ledger refuses a member that is not in its normal form.** A name typed with a space would match nothing and look lost.

**D6. A new module, not `urtpe/new_cases.py`.** That module belongs to the open change `find-new-cases`. Its row has three of the six
columns, because it needs no more. O9 decides whether one parser serves both.

## Risks / Trade-offs

- [Two rows with the same id and name and another status or place] → one application that keeps both rows. None exists today.
- [Ten hex digits collide] → for 3,670 values the chance is about 6 in a million; the code refuses a collision instead of joining two applications.

## Migration Plan

Nothing to migrate: no ledger file exists yet, and the entries of O1 keep their form. Rollback: `git revert`.
