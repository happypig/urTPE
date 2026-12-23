## MODIFIED Requirements

### Requirement: Search city cases by land parcel via the Taipei JSON API

The system SHALL discover city-platform case_ids by POSTing to the Taipei
platform's `ashx/Get_updcase_list.ashx` endpoint with the project's 地段小段
(section) and first parcel (split into 母號/子號), and SHALL extract numeric
detail ids from each result's `details` URL query string rather than the
entry's `case_id` field, which holds internal codes.

The first parcel is asked in every run. The unit's other parcels are asked within a limit per
run, and a case found only under one of them is admitted, as the parcel-search requirement of
`taipei-case-discovery` states.

Where the searched parcel carries a 子號 and the search returns nothing, the system
SHALL retry the 母號 alone. The gazette prints the post-subdivision parcel while the
platform's index is keyed on the pre-subdivision stem, so a single-form search silently
finds nothing and the omission is indistinguishable from a project that has no cases.
The retry SHALL fire only after an empty result and results SHALL be merged by numeric
detail id.

#### Scenario: Parcel search returns r_progress cases
- **WHEN** the system searches 玉泉段二小段 with 母號 40
- **THEN** entries whose `details` URL matches `r_progress_detail.aspx?case_id=<digits>`
  yield numeric case_ids (e.g. 09708181, 10104121, 10110181, 11502013)

#### Scenario: Internal codes are not used as detail ids
- **WHEN** a search entry's `case_id` field is an internal code (e.g. `R091306-02`)
  while its `details` URL carries a numeric id
- **THEN** the numeric id from the URL is used and the internal code is ignored

#### Scenario: Non-progress cases are filtered out
- **WHEN** a search entry's `details` URL does not point at `r_progress_detail.aspx`
  (e.g. 劃定 or 更新地區 entries)
- **THEN** that entry is excluded from the discovered case_ids

#### Scenario: An empty result retries the pre-subdivision stem
- **WHEN** the gazette parcel is 711-3 and a search on 711-3 returns no entries
- **THEN** the system searches 母號 711 and uses those results
- **AND** cases declared under 711 are not lost merely because the gazette prints the
  post-subdivision form

#### Scenario: No retry when the searched parcel matched
- **WHEN** a search on a hyphenated parcel returns at least one entry
- **THEN** no stem retry is issued, keeping the ordinary case to a single request

#### Scenario: First discovery asks beyond the first parcel
- **WHEN** a project without a cache has parcels 16, 17-1, 17-5, 44, 45 and 45-2 and is discovered for the first time
- **THEN** the search asks for 16, and then for at most 2 of the other parcels
- **AND** a failed search of one of the other parcels does not mark the discovery as failed
