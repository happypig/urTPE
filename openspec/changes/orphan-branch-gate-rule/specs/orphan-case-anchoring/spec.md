## MODIFIED Requirements

### Requirement: Ghost node for landcore-similar orphan case_ids

The pipeline SHALL examine each case_id in `links.taipei` that has no corresponding anchor record in the project's nodes. For each such orphan, it SHALL decide from the orphan's case_name with the unit rule of the view-page gate: the name passes when its landcore similarity to the project is ≥ 0.7, or when it declares the project's own district and section, one of the unit's own parcels, and a count that the unit declared at some approval. If the name passes, the pipeline SHALL create a ghost node in the project's graph with `orphan: true`, the orphan's case_id, its milestones, and provenance from `links.milestones_source` or `links.search_rejected`.

A case recorded in `superseded_by` — the city re-filed it under a new id — SHALL NOT become a ghost node: its undated node showed a process the city has replaced (measured: 10410012, 10806141, 11009142, 11211211 carried an empty-`node_date` node each). The case stays in `links.taipei` (the list is append-only and other readers key on it); only the node is withheld. The successor case carries the live history.

#### Scenario: Orphan with matching landcore becomes ghost node
- **WHEN** a project has `links.taipei` containing case_id 09907221, no node anchors 09907221, and the case_name "擬訂臺北市文山區木柵段三小段623地號等39筆土地都市更新事業計畫案" has landcore similarity ≥ 0.7 to the project anchor "文山區木柵段三小段623地號等39筆"
- **THEN** the emitted `projects.json` includes a ghost node with `orphan: true`, `case_id: "09907221"`, and its milestone dates (計畫公聽會日期 through 核定日期, 建照核發日期)

#### Scenario: Orphan with low landcore similarity is excluded
- **WHEN** a project has an orphan case_id whose case_name landcore similarity < 0.7 to the project anchor, the name does not declare one of the unit's own parcels with a declared count, and the case_id is NOT portal-verified (absent from `view_verified_case_ids`)
- **THEN** no ghost node is created, and the case_id remains only in `links.taipei` (current behavior)

#### Scenario: A superseded case's undated orphan is withheld
- **WHEN** a project's cache records 10806141 as superseded by 11510017, and 10806141 anchors no node (its undated orphan node carried no date — 虎林38)
- **THEN** no ghost node is created for 10806141
- **AND** 10806141 stays in `links.taipei`
- **AND** the successor 11510017 carries the live history

#### Scenario: A case whose name starts at another parcel of the unit becomes ghost
- **WHEN** 華中段一小段247 (26筆, own parcels 247, 201-2 and others) holds `09305080`, whose name is "擬訂臺北市萬華區華中段一小段201-2、352地號等26筆土地都市更新事業概要案" (similarity 0.45), and no node anchors it
- **THEN** the emitted graph includes a ghost node for `09305080` with its own dates
- **AND** the anchor record carries no flag for it

#### Scenario: An own parcel with a count of another unit is refused and flagged
- **WHEN** an orphan's name declares one of the unit's own parcels and a count that the unit never declared, and its landcore similarity is < 0.7
- **THEN** no ghost node is created
- **AND** the anchor record carries a review flag with the case_id and the name

### Requirement: Attribution-provenance fallback when no case_name exists

When an orphan case_id has no case_name in any store — neither from the parcel search nor from the city's own case header — the pipeline SHALL treat stage-milestone attribution as equivalent proof of unit membership: if `links.milestones_source` attributes at least one milestone label to the orphan's case_id, the pipeline SHALL create the ghost node carrying exactly those attributed labels' dates. A case_id whose dates already anchor onto an existing node SHALL never be ghosted.

Attribution SHALL NOT override a name: an orphan whose name the unit rule refuses gets no ghost node, whatever dates are credited to it, and the anchor record's review flag names it.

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
