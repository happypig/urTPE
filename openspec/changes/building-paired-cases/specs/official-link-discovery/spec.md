## MODIFIED Requirements

### Requirement: A project holds a record per building

The payload SHALL carry `links.buildings` when the project holds building licences: one record per licence —
`no` (the licence number), `date` (its day), `zone` (the area of the city case that the site area pairs with,
when exactly one does), `cases` (the case ids of every city case whose `Base_Area` states the licence's site
figure, several approval rounds included; absent when no case states the figure), `start` (the 開工日期 of its
use permits, the earliest; else the 開工日期 of the case that its zone pairs with, when one holds), `permit_no`
and `permit_date` (the latest use permit that closes the licence; absent while none does). A building without a
use permit SHALL carry no permit and no start from the files. The records SHALL stand in the order of their
licence days and SHALL be derived and assigned on every run that reads the permit files, so a reloaded payload
never keeps an old list (rebuild-renews-cached-values).

The zone comes from the site area of the licence (其他基地面積 and 騎樓基地面積 of the files) against the
`Base_Area` of the project's city cases, compared to 0.03 m², **by area**: the licence pairs with an area
when every case that states its figure names that one area (`area_of_case` of the case name) — several
approval rounds of one area state the same figure legitimately (木柵623: 09907222 of 2019 and 11509004 of
2026 both state 2,425 for B基地). A figure that cases of two different areas state pairs with neither. The
pairing is evidence, not inference: no rounding, no nearest match, and a licence whose figure no case
states SHALL carry no zone (玉成166 110建字第0360號 13,079 m²; 萬隆463 095建字第0022號 2,276.5 against 2,286 —
9.5 m² apart). `cases` holds the evidence itself and SHALL NOT take the zone's one-area gate: it names every
case that states the figure, so the reader sees the rounds; the zone keeps its own rule. The records of the
licences, the permits and `milestones_taipei` SHALL NOT change because of
this list, and the dashboard and the disagreement flags keep reading them.

#### Scenario: Two zones, one record per licence
- **WHEN** 大龍265 holds the licences 110建字第0388號 (site 5,710 m²) and 111建字第0008號 (site 3,689 m²), and
  the cases 10908271 and 10908272 state those figures
- **THEN** `links.buildings` holds two records, the first with `zone` A區, `cases` `["10908271"]`, `start`
  2022-04-27, `permit_no` 115使字第0213號, the second with `zone` B區, `cases` `["10908272"]`, `start`
  2022-06-14, `permit_no` 115使字第0063號

#### Scenario: A licence with no use permit
- **WHEN** 木柵623 holds the licence 113建字第0225號 and no use permit closes it
- **THEN** its record carries no `permit_no` and no start from the files
- **AND** the record carries `zone` A2基地 through the site area

#### Scenario: Several permits of one licence
- **WHEN** 南港566 holds two use permits that name 105建字第0103號
- **THEN** the record takes the later permit day and the earlier 開工日期

#### Scenario: A licence whose site area no case states
- **WHEN** 玉成166 holds the licence 110建字第0360號 of 13,079 m², and no case states that figure
- **THEN** the record carries no `zone` and no `cases`

#### Scenario: Several rounds of one area state the figure
- **WHEN** 木柵623's licence 111建字第0057號 states 2,425 m², and the cases 09907222 (2019, B區(B基地)) and
  11509004 (2026, (甲區段)B基地) both state 2,425
- **THEN** the record carries `zone` B基地 and `cases` `["09907222", "11509004"]`

#### Scenario: A base case with no area name still pairs
- **WHEN** a project of one zone holds one licence, and its only case states the licence's site figure under a
  name that carries no area token (463 of the 569 buildings, measured 2027-01-02)
- **THEN** the record carries no `zone` word and `cases` names that case

#### Scenario: Cases of two areas state the same figure
- **WHEN** two cases of a project state the same 基地面積 as one licence, and their names name two
  different areas
- **THEN** the licence pairs with neither area and carries no `zone`, and `cases` names both cases

#### Scenario: A project without licences
- **WHEN** a project holds no building licences
- **THEN** `links.buildings` is absent

#### Scenario: The list renews itself on every run
- **WHEN** a reloaded payload carries a building list of an earlier run, and the files name a different list
- **THEN** the emission holds the new list
