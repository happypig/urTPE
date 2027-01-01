## ADDED Requirements

### Requirement: A project holds a record per building

The payload SHALL carry `links.buildings` when the project holds building licences: one record per licence —
`no` (the licence number), `date` (its day), `zone` (the area of the city case that the site area pairs with,
when exactly one does), `start` (the 開工日期 of its use permits, the earliest; else the 開工日期 of the case
that its zone pairs with, when one holds), `permit_no` and `permit_date` (the latest use permit that closes the
licence; absent while none does). A building without a use permit SHALL carry no permit and no start from the
files. The records SHALL stand in the order of their licence days and SHALL be derived and assigned on every
run that reads the permit files, so a reloaded payload never keeps an old list (rebuild-renews-cached-values).

The zone comes from the site area of the licence (其他基地面積 and 騎樓基地面積 of the files) against the
`Base_Area` of the project's city cases, compared to 0.03 m²: a licence pairs with a case when the two figures
are equal and no other case states the same figure. The pairing is evidence, not inference: no rounding, no
nearest match, and a licence whose figure no case states SHALL carry no zone (玉成166 110建字第0360號 13,079 m²;
萬隆463 095建字第0022號 2,276.5 against 2,286 — 9.5 m² apart). The records of the licences, the permits and
`milestones_taipei` SHALL NOT change because of this list, and the dashboard and the disagreement flags keep
reading them.

#### Scenario: Two zones, one record per licence
- **WHEN** 大龍265 holds the licences 110建字第0388號 (site 5,710 m²) and 111建字第0008號 (site 3,689 m²), and
  the cases 10908271 and 10908272 state those figures
- **THEN** `links.buildings` holds two records, the first with `zone` A區, `start` 2022-04-27,
  `permit_no` 115使字第0213號, the second with `zone` B區, `start` 2022-06-14, `permit_no` 115使字第0063號

#### Scenario: A licence with no use permit
- **WHEN** 木柵623 holds the licence 113建字第0225號 and no use permit closes it
- **THEN** its record carries no `permit_no` and no start from the files
- **AND** the record carries `zone` A2基地 through the site area

#### Scenario: Several permits of one licence
- **WHEN** 南港566 holds two use permits that name 105建字第0103號
- **THEN** the record takes the later permit day and the earlier 開工日期

#### Scenario: A licence whose site area no case states
- **WHEN** 玉成166 holds the licence 110建字第0360號 of 13,079 m², and no case states that figure
- **THEN** the record carries no `zone`

#### Scenario: A licence whose site area two cases state
- **WHEN** two cases of a project state the same 基地面積 as one licence
- **THEN** the licence pairs with neither case and carries no `zone`

#### Scenario: A project without licences
- **WHEN** a project holds no building licences
- **THEN** `links.buildings` is absent

#### Scenario: The list renews itself on every run
- **WHEN** a reloaded payload carries a building list of an earlier run, and the files name a different list
- **THEN** the emission holds the new list
