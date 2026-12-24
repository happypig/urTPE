## Context

The actors are the city, which prints 12 pages with one row for each application; the daily task `urtpe-pending`, which reads them; and the person who appends to the identity ledger. The events are a corrected case name, a corrected
number, and a number that the city uses for another case.

The flow is page → rows → applications → placement → `pending/projects.pending.json`, and beside it the identity ledger, which decides before the rule. The key of an application is made in one place (`urtpe/identity.py`) and used in all of
them. The PDF flow (`raw.tsv` → `clean.tsv` → `merged.tsv` → `projects.json`) does not use it.

**Measured on copies on 2026-12-25** (the reading of 2026-12-24 07:33, the payload of the gazette of 2026-12-17, the live ledger with 23 entries):

| | Result |
|---|---|
| Applications without the 3 meeting labels, and different keys of number and 行政區 | 3,667 and 3,667 |
| Numbers that are printed twice in one 行政區 | 0 |
| Numbers that are printed in two 行政區 | 4, the four known conflicts |
| Members of the ledger in the old form | 38. Each name holds exactly one 行政區, and it is the one of the page |
| Applications whose number a project of the same 行政區 holds under another name or other land | 0 |
| Case names that differ between a page and the payload under one key | 1 of 2,074 (`11506010`), and both state the same land |

Not measured: how often the city corrects a name. The first daily comparison (2026-12-25 03:00) found no change in 3,670 rows.

## Goals / Non-Goals

**Goals:** a corrected name makes no new application; a number that names another case never moves a uid without a word.

**Non-Goals:** no repair of a number, no new decision about a conflict (O-D3), no change of the placement rule.

## Decisions

**D1. The key is the case number, filled to eight digits, and the 行政區 of the page that prints the row.** The page and not the name, because two names hold no 行政區 (`08911041`, `08902251`). *The design of `application-identity` (D1) rejected
this key because it would fail on the first conflict inside one 行政區 without a word.* D4 answers that: it fails with a flag.

**D2. A member of the ledger is the key and the case name, and the name is not compared.** `("application", number, 行政區, name)`: the first three are the key. The name is required, so that a person can read an entry and D5 has something to
compare. An approval keeps its form. `identity.application()` takes three values now, so a call in the old form fails at once.

**D3. The reader translates an old member, and the file does not change.** A member without the field `district` gets the 行政區 that stands in its name. When the name holds none or two, the reader stops with the line number, as for any other line that it cannot
read. The writer knows the new form only, so an old draft that somebody appends is written in the new form. *Alternative:* supersede the old entries with new ones. That is a second append by the user for no gain, and the old lines stay in any case.

**D4. Two names under one number and one 行政區 are one flagged application that goes to a person.** It keeps both rows. No rule and no entry of the ledger places it, because nobody can say which of the two the entry means. *Alternative:* refuse the
reading. Only the city can correct the row, so the lane would stand still for all other cases until then, and the status page would warn each day. A flag is also what the project does with the four conflicts (O-D3).

**D5. The ledger keeps its application only while the printed name states the same land.** The printed name is compared with the name of the latest standing entry: equal apart from white space and width, or the same land by the land-core rule that groups the
pending applications. So a new stage or another count keeps the uid. Everything else goes to a person: another first parcel, another section, or a changed name without a land core. That is strict on purpose (232 and 232-4 go to a person), because a false
question costs one look and a false uid is for good. *Alternative:* compare with the project of the uid. It would pass a reused number inside a large unit, and it would mix with "the ledger and the name disagree", which is a decision that a person made.

**D6. The way out for a person.** The same case: `identity_ledger.py draft --project … --reading … --application …` drafts an entry for the same uid with the new name, and the latest name counts. Another case: an entry that supersedes the old one, as for
every wrong assignment. `draft` lists both kinds for a person and never drafts them by itself.

**D7. The daily comparison follows the key.** A renamed case is the same application with a changed field, so the pairing goes. The change is marked `other_land` when the names do not state the same land by D5: most applications are not in the ledger, and
there the log is the only place that can show a reused number. A gone and a new application name each other when they share the exact name (a corrected number) or the number (a case that moved to another 行政區). They are not joined.

**D8. `conflict` and `held_as` stay.** The four numbers still open one case only on the 審議平台, so an application whose number is also printed in another 行政區 stays flagged and goes to a person. The projects hold no 行政區 for a case, and
`Places.holders` keeps its stricter test (number, and name or land), which gives the same answer for each application today.

**D9. The version number of the dataset and of a reading does not change.** They share one constant. A new number would refuse the kept reading, and the daily run would stop.

## Risks / Trade-offs

- [The city corrects a number] → the application is lost for the ledger, and the report names the new number. This is as before.
- [An old worktree reads a ledger with new members] → its reader stops at the first one with the line number. It does not make a second uid.
- [The dataset holds the old ids until a build] → the daily run compares files and not code. A person runs `build` after the merge. Nothing reads the ids yet.
- [A correction of the first parcel asks a person] → see D5. 1 of 2,074 names differs between the two sources of the city today, and not in its land.

## Migration Plan

1. Merge. 2. A person runs `python scripts/pending_applications.py build` in the main folder. 3. Only then make and append the draft for the other projects.

Rollback: `git revert`, then `build` again. This works only until the first append in the new form. After it the old reader stops at that line.

## Open Questions

None.
