## MODIFIED Requirements

### Requirement: Per-node milestone attribution

The system SHALL display per-node milestone badges in the history graph nodes and/or table rows, indicating which milestones belong to that approval stage. Each node's emitted `links.milestones_taipei` SHALL be the **anchored case's own per-case timeline** from `case_milestones[anchored_case_id]` — not the project-level merged dict, which holds the latest date of each label (the §5 chimera: 319 families carry multiple distinct 核定日期 across cases, so the merged value would show the newest case's date on every node). When the anchored case has no per-case timeline (legacy caches, or the case's `second.ashx` returned empty), the node SHALL fall back to the project-level merged dict; the merged dict itself remains at project level unchanged (the 階段辦理過程 card and `milestones_source` provenance are untouched).

#### Scenario: Node shows relevant milestone badge
- **WHEN** a node has `links.milestones_national` or `links.milestones_taipei` populated
- **THEN** the node shows a badge indicating the milestone source (e.g., "國", "北")
- **AND** hovering or clicking reveals the specific milestones for that node

#### Scenario: Different nodes show different milestones
- **WHEN** a project has both 事業計畫 and 權利變換 nodes with different case_ids
- **THEN** the 事業計畫 node shows its milestones, the 權利變換 node shows its own

#### Scenario: Node emits its anchored case's own 核定日期, not the merged chimera
- **WHEN** the family 中山區-中山段一小段-254地號等13筆 has case 09811141 (核定 2012/08/27, anchored to node 1219) and case 09811142 (核定 2016/08/23 — the later date, hence merged-dict winner)
- **THEN** node 1219's `links.milestones_taipei.核定日期` is `2012/08/27` (its own case), not `2016/08/23`

#### Scenario: Fallback to merged dict when the anchored case has no per-case timeline
- **WHEN** the family 中山區-中山段一小段-254地號等13筆 has case 09811141 (核定 2012/08/27, anchored to node 1219) and case 09811142 (核定 2016/08/23 — the later date, hence merged-dict winner)
- **THEN** node 1219's `links.milestones_taipei.核定日期` is `2012/08/27` (its own case), not `2016/08/23`

#### Scenario: Fallback to merged dict when the anchored case has no per-case timeline
- **WHEN** a node's anchored case has no `case_milestones` entry (legacy cache without per-case data)
- **THEN** the node's `links.milestones_taipei` falls back to the project-level merged `milestones_taipei` (current behavior preserved)

#### Scenario: Project-level merged dict is unchanged
- **WHEN** the per-node emission fix runs
- **THEN** the project-level `links.milestones_taipei` (chimera, with `milestones_source` provenance) is emitted as before — the 階段辦理過程 card and construction-chain provenance are unaffected
