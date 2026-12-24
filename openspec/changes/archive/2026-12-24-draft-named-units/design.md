## Context

The flow PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` does not change. The actors are the person who appends and the city, which prints a case under a wrong or an old number. The events are the
draft, the append, and a later reading that prints another number.

**Measured 2026-12-24** (payload `290d2aa`, reading of 07:33). The nine units have 18 approvals, and the rule decides all of them, 文德232 (編號 667 and 610) included. The pages print 38 applications that fit them. The rule
decides 33, and five go to a person: `11509011`, `11509014`, `11509015`, `11510016` and `11505026`. The pages print `11505026` **and** `11510009` with one name now.

## Goals / Non-Goals

**Goals:** a draft that the user can read and append with one command; each doubtful application as a decision of its own.

**Non-Goals:** no choice for the person, no write to the live ledger.

## Decisions

**D1. `--only` filters the output, not the comparison.** An approval of a named unit that also fits an unnamed project must still go to a person.

**D2. Approvals and applications are two entries per unit.** The approvals make the unit. The user can drop or withdraw the applications without the unit.

**D3. All applications of the unit are drafted, the ended ones too.** They are the history of the unit, and the dataset (O6) shows them.

**D4. The ledger is stricter than the dataset.** An application is drafted only when the land core fits. One that fits by a parcel only goes to a person, as an approval does. So does one whose exact name a project holds under
another number while its own number is not held: it can be an old number of the same case.

**D5. An application needs the uid of its unit first.** The draft uses the uid in the ledger, or the one that the same draft makes. When there is none, or when the uid is on two projects, the application goes to a person.

**D6. A person's application is one entry with an empty reason.** This is the rule of the by-hand draft for approvals. The recommendation is in the document beside it, not in the entry.

## Risks / Trade-offs

- [A uid is random, so a second draft has other uids] → the files in the repository are the ones that were proved. The second file uses the uids of the first, so the order of the two appends matters.
- [A new gazette comes before the append] → the key is the land core and the date, so the entries hold. `status` shows any approval that is new.

## Migration Plan

The user appends. Rollback: a `withdraw` entry for each; the code by `git revert`.
