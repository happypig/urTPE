## Why

The two cards of a project (執行情形 and 容積獎勵) read one case: the one with the most fields. The city fills
in a new application early, so an application that nobody has approved can replace the approved figures. 文德段二小段
232 shows F 1,104.19 of `11511010` (審查中); the approved `10311011` says 4,965.93. The step 5f search round
joined that application on 2026-12-23, and the card changed with it. A withdrawn case does the same: 文林段四小段
176 shows 16,839.20 of a withdrawn application, and its live case says 4,819.16.

Measured 2026-12-23 over all 681 projects, on the caches after `remove-foreign-cases`:

| Card | Reads a case that is not approved | Another case has figures: the card changes | Nothing else has figures |
|---|---|---|---|
| 容積獎勵 | 26 | 21 | 5 |
| 執行情形 | 21 | 19 | 2 |

The user decided the order on 2026-12-23 (board step 5k).

## What Changes

- A case with the status 審查中, 自行撤回, 已駁回, 已失效 or 已撤銷 supplies a card only when no other case of the
  project has figures for that card. Among the cases that remain, the payload with the most fields still wins.
- The same holds for the construction dates that come with the 執行情形 card. No date of today's payload comes
  from such a case.
- A case with no status keeps its place, and the rule for a 無 case does not change.
- A flag that names a disagreement between two cases stays, whichever case supplies the card.

A card can get shorter. In five projects the approved case has only one field (基地面積), so the 執行情形 card
of 信義38, 福和472-1, 市府426, 復興65 and 懷生475 drops the figures of the application under review. That is the
decision as written: the figures of an application are not the project's figures. The same principle already
holds for a 無 case ("a near-empty live payload is the live answer").

**Provisional.** The counts are of 2026-12-23 and are compared with the real difference at the re-emission.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taipei-implementation-data`: one new requirement about the order of the cases for the two cards.

## Impact

- `urtpe/links.py`: one pure function, and the two calls of the pickers in `attach_links_to_projects`.
- One re-emission. No cache changes and no payload key changes.
