## Why

A reader of a project's history graph does not see two approved city cases that belong to it, and a
reviewer gets no sign of two cases that do not. The emission knows a case's name from the parcel search
only. A case that no parcel search returned has its name in another store, which the refresh fills from the
city's own case header, and the emission never reads that store. Without a name, the case cannot be matched
to its gazette approval, and the viewer draws no node for it.

Measured 2026-12-23 on the payload of 681 projects: 571 orphan cases (in a project's list, on no gazette
node), 4 of them without a name. The header store names all four:

| Case | Project | What the header says | Whose case it is |
|---|---|---|---|
| `11412011` | 玉成段二小段 166 | 變更(第二次) 166地號等12筆, **B區**, approved 2026-02-03 | its own; the A區 case `11412012` is on 編號 90, same date |
| `09210151` | 萬隆段二小段 463 | 擬訂 463地號等5筆, **A區**, approved 2005-03-22 | its own; the B區 and C區 cases are on 編號 1435, same date |
| `10203261`, `10203262` | 玉成段二小段 253-1 | 擬訂 **166**地號等12筆, A區 and B區 | the neighbour's (玉成166) |

Three more cases are on a node already and also have a name in the header store only (復興3 `10111171` and
`10111173`, 懷生928 `10002141`). The cause was found on 2026-11-15 (optimization board, M3) and not applied.
It is step 5h of the board. M3 expected two new nodes. A simulation of 2026-12-23 shows a better result: with
their names, the two own cases join the gazette node of their approval, beside their sibling zones.

## What Changes

- When the parcel search has no name for a case, the emission takes the name from the city's own case header.
  The name is then used wherever the emission reads a case name: to put a case on a gazette node, to decide an
  orphan, to find the plan case that supplies the construction dates, and for the label in 相關連結.
- The two fallbacks for an orphan without a name (credited dates, shared dates) apply only when **no** store
  holds a name.
- Expected effect on the payload (in-memory emission, 2026-12-23), 5 projects and no other:
  - 玉成166: `11412011` joins 編號 90. 萬隆463: `09210151` joins 編號 1435, and the project gets its
    開工日期 2007/01/31, which that case holds and the card does not show today.
  - 玉成253-1: `10203261` and `10203262` leave the orphan entries, because their name fails the similarity
    rule, and 編號 522 gets one review flag for each. Nothing tells a reviewer today that they are the
    neighbour's.
  - 玉成253-1, 復興3 and 懷生928: notes that say "no 擬訂 plan case" change, because the plan case has a name now.
    No date or figure changes.

Not in scope:

- **The dates that `10203261` and `10203262` set on 玉成253-1's project card** (10 of 21). The cases stay in the
  project's list, so their dates stay. Removing them is F8-C of the board.
- **The choice S5** (which rule decides a named orphan). This change uses today's rule. The gate rule of S5-2
  gives the same answer for all four cases, so neither change has to wait for the other.
- The refresh, its gates and the caches. They keep the two kinds of name apart.

**Provisional.** The effect above is a prediction. The re-emit task checks the real diff against it. No
similarity threshold changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-link-discovery`: a new requirement states where a case's name comes from at emission.
- `orphan-case-anchoring`: "Attribution-provenance fallback when no case_name exists" changes its condition
  from "no name in `links.search_rejected`" to "no name in any store".

## Impact

- `urtpe/links.py`: `attach_links_to_projects`, one lookup before its readers.
- `data/projects.json` and `viewer/projects.data.js`: one re-emission, in the same sitting as the code. The
  explained-diff guard of the nightly sweep does not permit these changes, so code without its payload would
  stop the sweep's publication.
- The cache files and the viewer's code do not change. No request goes to the city.
- Board: step 5h. F8-C and S5 keep their state.
