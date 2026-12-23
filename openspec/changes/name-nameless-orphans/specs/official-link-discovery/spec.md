## ADDED Requirements

### Requirement: A case that no parcel search returned takes its name from the case header

The emission SHALL know a case by the name that the parcel search returned (`candidate_names`, `search_rejected`). When neither holds a non-blank name for a case of the project's list, the emission SHALL use the city's own case name from the case header that the refresh recorded (`case_case_names`). Every use of a case name at emission SHALL see the same name: placing the case on a gazette node, deciding an orphan, finding the 擬訂 plan case, and the `links.candidate_names` entry that the viewer reads for its labels. The emission SHALL NOT write the name into a cache file.

#### Scenario: A zone case joins its sibling on the node of its approval

- **WHEN** 玉成段二小段166's case 11412011 was returned by no parcel search, its case header reads "變更(第二次)臺北市南港區玉成段二小段166地號等12筆土地都市更新事業計畫及變更權利變換計畫案-B區", and node 90 (2026-02-03) holds the A區 case 11412012
- **THEN** node 90 carries both cases in its `links.taipei`
- **AND** no orphan node is emitted for 11412011

#### Scenario: A plan case named only by its header supplies the construction date

- **WHEN** 萬隆段二小段463's case 09210151 has no name from a parcel search, its case header names "擬訂…463地號等5筆…都市更新事業計畫案-A區", and its implementation record holds 開工日期 2007/01/31
- **THEN** the project's `milestones_taipei` carries 開工日期 2007/01/31 with 09210151 as its `milestones_source`
- **AND** 09210151 is on node 1435 with its sibling zones

#### Scenario: The parcel search's name comes first

- **WHEN** a case has a name from the parcel search and a different one in its case header
- **THEN** the parcel search's name is used

#### Scenario: A blank name is no name

- **WHEN** a store holds an empty or blank text for a case
- **THEN** the next store is read, and a case that no store names has no entry in `links.candidate_names`

#### Scenario: The cache keeps the two kinds of name apart

- **WHEN** a payload is emitted from a cache that names a case only in its header
- **THEN** the cache file keeps its bytes and its file time
