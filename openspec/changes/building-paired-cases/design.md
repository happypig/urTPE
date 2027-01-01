## Context

Board step 42 part 2 (O32). Part 1 (branch `building-dates-edge-fix`) restores the case provenance of the three
construction rows wherever the city value backs the rule date. This change covers the rest: a rule date that
**moved** away from the city value (90 projects on the live payload, 2027-01-02: 開工 63, 建照 26, 使照 28) names
no case today. The pairing that `_attach_buildings` already computes for the zone knows the cases; the record
throws the ids away after the zone word is chosen.

Measured on the live payload, 2027-01-02 (probe in the session scratchpad):

- 545 projects hold 569 buildings.
- 494 buildings pair with ≥1 city case by area figure: 31 of them give a zone word (one area name), 463 pair
  with base cases whose names carry no area token (a usable `cases` list without a zone word), 0 are ambiguous.
- 75 buildings pair with no case — no `cases`, and part 1's fallback (no case, no edge) stands for them.

## Design

**D1. `cases` is the evidence list; the zone keeps its own gate.** `cases` SHALL name every case id whose
`Base_Area` equals the licence's site figure (0.03 m², the same comparison the zone uses) — several rounds
included. The zone's one-area rule stays as step 40 decided it: a figure that cases of two different areas
state pairs with no area. Measured corpus: 0 ambiguous pairings, so the two rules never diverge today; if one
appears, the reader sees both cases in the tooltip and no zone word — evidence, not inference. `cases` is
absent (not empty) when no case states the figure, like `zone`.

**D2. The supplying building decides.** A row's provenance is the building the row already leads with:
`withLicence` finds it (`lead` — the building whose own day, start or permit equals the row's date, else the
last one with a day). The row's tooltip gains 「日期取自案…·編號N」 from `lead.cases`; the event carries
`case`/`anchored`/`ownerRecno` from the first case of that list, so the existing edge renderer draws the line
from that node with no new rendering rule. Several paired cases are all named in the tooltip; the edge goes to
the node of the first one. The list is **sorted by case id**, so the edge's node cannot move when a cache
re-order shuffles the discovery's map; 木柵623's B基地 sorts 09907222 (2019) first, which is the node the
user's sketch connects. (Aligned 2027-01-02 with step 43, `zone-colour-tie-step43`, which had drafted the
same pairing as a zone-gated `zone_cases`: one field, `cases`, written whenever the pairing is non-empty —
when `zone` exists its value is exactly the drafted `zone_cases`; step 43's viewer reads `cases`.)

**D3. Part 1's rule is untouched and wins where both apply.** When the rule date equals the city value, the
city's `milestones_source` names the case and part 1's provenance stands; `cases` is not consulted. The
`cases` provenance applies only to a moved rule date. A moved date whose supplying building has no `cases`
names no case and draws no edge — 玉成166's 110建字第0360號 is the live example (13,079 m², no case states it).

**D4. No scheduled job changes.** `cases` derives inside `_attach_buildings`, which `nightly.CITY_LINKS`
already runs under `buildings` (board step 40 added it). No new scope, no new ask of any portal.

**D5. The dateless 使照 row keeps its position and gains no date.** While one building is open, the 使照 row
shows with no date at the latest permit day; its provenance is the supplying building of that latest permit —
the same `lead` rule — and its tooltip names the paired cases with no date attached.

## Risks

- **Archive order.** This change MODIFIES the requirement that `building-dates-on-the-graph` ADDS/MODIFIES; its
  delta is written against the post-part-1 text (carrying part 1's two scenarios). The archive of
  `building-dates-on-the-graph` MUST land first, then this change's. The strict validator passes today only
  because the delta form is checked, not the main spec; the archive rehearsal on a copy decides.
- **Case order inside `cases`.** The first case decides the edge's node. The order is the discovery's
  implementation map order (the city's case order), stable per cache; a re-ordered cache could move the edge to
  another round's node. The tooltip names every case, so no information is lost.
- 75 buildings gain nothing; their rows stay as part 1 left them. The user's sketch is fully drawn only where
  the pairing reaches (87%).
