## Why

Board step 42 part 2 (O32). The user's sketch of 2027-01-02 draws the 擬訂 node connected to the execution dates —
bullet to bullet, like before step 40 — with each building's round named. Part 1 (on `building-dates-edge-fix`)
restores the provenance wherever the city value backs the rule date, but a rule date that **moved** away names no
case: on the live payload 90 projects changed a date (開工 63, 建照 26, 使照 28), and 木柵623's 建照 row is the
user's own example (the city states 2024/11/08 for a licence of 2022-02-17). The pairing the pipeline already
computes for the zone knows which cases belong to each building: measured on 2027-01-02, 494 of the 569 buildings
pair with a 擬訂 case by area figure (463 of them base cases with no area name — today's 31 zone words are only the
visible tip), and 75 pair with none. The reader of the graph cannot see any of it: the record throws the case ids
away after the zone word is chosen.

## What Changes

- `urtpe/links.py` `_attach_buildings`: each record of `links.buildings` gains `cases` — the case ids of the
  project's city cases whose `Base_Area` states the licence's site figure, several rounds included. A figure that
  no case states leaves `cases` absent (evidence, not inference — the same gate the zone already applies). The
  zone rule itself does not change.
- `viewer/app.js`: the tooltip of a rule date that the city value does not back names the case of the building
  that supplies the row's date (「日期取自案…·編號N」), and the graph draws the edge from the node that anchors
  that case. A supplying building without `cases` names no case, and no edge draws (part 1's fallback stands).
- No scheduled job changes: the list derives inside `_attach_buildings`, which the nightly refresh scope
  `CITY_LINKS` already runs under `buildings`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `official-link-discovery`: the building record carries its paired case ids.
- `viewer-applications`: a moved rule date names the supplying building's case, and its edge draws from that
  building's node.
