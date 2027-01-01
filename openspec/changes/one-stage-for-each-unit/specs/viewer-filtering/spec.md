## MODIFIED Requirements

### Requirement: Filter the project list by construction stage

The left-list filter bar SHALL include a plan-and-execution dimension (labelled
計畫與執行， replacing 施工階段) with the fixed options 已完工 / 施工中 /
已領建照未開工 / 已失效 / 自行撤回 / 已駁回 / 事業概要 /
事業計畫 / 事業計畫、權利變換 / 權利變換. Every project matches AT MOST ONE
option (board D4d, user decision 2026-11-05), decided in this order: a project
matches its construction stage — the pipeline's `links.stage`, the same field the
list badge reads, so filter and badge never disagree (decision O-D28: one stage,
calculated once in the pipeline); otherwise a project whose current recno node's
case carries a dead-end schedule matches only that state (the same definition as
the list's dead-end badge — 已失效 / 自行撤回 / 已駁回 / 已撤銷, the revoked state
added 2026-11-10); otherwise it matches only its current node's exact track —
事業計畫、權利變換 matches only its own option, never 事業計畫 or 權利變換.
Selecting one or more options SHALL restrict the list to projects whose single
state is among them. The dimension SHALL combine with the existing
地區/年度/事業種類 dimensions under the same multi-select semantics. The three
decided construction options replace the date-word options 建照 / 開工 / 使照 of
the 2026-11-05 decision, because the two pages read one stage and a reader who
sees 已完工 on a badge must find it in the filter. **已核定未領建照 stays the
residual state** and has no option of its own: every project carries it, so an
option for it would displace the dead-end and planning words that exist today; a
project at that stage reaches the filter through those words as before. Step 33
(decision O-D35, no code yet) renames the dimension to 執行進度 and regroups it
afterwards.

#### Scenario: 已完工 filter selects completed projects

- **WHEN** the user selects only 已完工
- **THEN** the list shows exactly the projects whose `links.stage` is 已完工, and the count line reflects the restriction

#### Scenario: Combines with other dimensions

- **WHEN** 已完工 and 大安區 are both selected
- **THEN** the list shows only 大安區 projects whose stage is 已完工

#### Scenario: A construction project matches no 計畫 option

- **WHEN** a project's `links.stage` is 施工中 and its current node's track is 事業計畫
- **THEN** the project matches 施工中 and matches none of 事業概要/事業計畫/事業計畫、權利變換/權利變換

#### Scenario: A dead-end project matches no 計畫 option

- **WHEN** a project has no `links.stage` entry for a construction stage and its current node's case is 已失效 (龍泉段一小段-534)
- **THEN** the project matches 已失效 only

#### Scenario: Combined track matches only its own option

- **WHEN** a project's current node's track is 事業計畫、權利變換 and the project has no construction stage and no dead-end current case
- **THEN** the project matches only 事業計畫、權利變換 (not 事業計畫, not 權利變換)

#### Scenario: Projects without construction dates

- **WHEN** any option is selected
- **THEN** projects carrying none of the ten states are excluded from the list

#### Scenario: The residual stage has no option

- **WHEN** a project's `links.stage` is 已核定未領建照 and its current node's case
  carries no dead-end schedule
- **THEN** the project matches its current node's exact track (事業計畫， 權利變換,
  事業概要)， never a construction option, and the badge shows no stage

#### Scenario: Filter and badge agree

- **WHEN** a project passes the 已完工 filter
- **THEN** its list item badge shows 已完工 (the same `links.stage`, no divergence)

#### Scenario: A revoked project matches 已撤銷

- **WHEN** a project has no construction stage and its current node's case
  derives 已撤銷 (the header reads 業經本府撤銷核准)
- **THEN** the project matches 已撤銷 only
