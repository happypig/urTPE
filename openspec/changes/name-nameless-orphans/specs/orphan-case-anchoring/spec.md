## MODIFIED Requirements

### Requirement: Attribution-provenance fallback when no case_name exists

When an orphan case_id has no case_name in any store — neither from the parcel search nor from the city's own case header — the pipeline SHALL treat stage-milestone attribution as equivalent proof of unit membership: if `links.milestones_source` attributes at least one milestone label to the orphan's case_id, the pipeline SHALL create the ghost node carrying exactly those attributed labels' dates. A case_id whose dates already anchor onto an existing node SHALL never be ghosted.

Attribution SHALL NOT override a name: an orphan whose name the similarity gate refuses gets no ghost node, whatever dates are credited to it, and the anchor record's review flag names it.

#### Scenario: Attributed orphan without case_name becomes ghost
- **WHEN** no store holds a name for case_id 09907221, `links.milestones_source` attributes milestone labels to it, and no node anchors it
- **THEN** the emitted graph contains a ghost node for 09907221 whose `milestones_taipei` covers exactly those attributed labels

#### Scenario: Node-anchored cases stay unghosted
- **WHEN** a case_id wins milestone attribution but some node's `links.taipei` already anchors it
- **THEN** no ghost node is created for that case_id

#### Scenario: A credited case whose header names another unit is refused and flagged
- **WHEN** 玉成段二小段253-1's list holds case 10203261, whose only name is the case header's "擬訂臺北市南港區玉成段二小段166地號等12筆(原5筆)土地都市更新事業計畫案-A區" (similarity below 0.7), the case is not portal-verified, and `links.milestones_source` credits dates to it
- **THEN** no ghost node is created for it on 253-1
- **AND** the anchor record carries a review flag with the case_id and the name
- **AND** the case_id stays in `links.taipei` and the project's merged dates do not change
