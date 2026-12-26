# viewer-filtering Specification

## Purpose

Lets an analyst narrow the project list to the districts, approval years, and plan types they care about, and keeps the project-history graph legible at any panel width.
## Requirements
### Requirement: Filter the project list by district, year, and plan type

The system SHALL provide multi-select filters above the project list for 地區 (12 districts), 年度 (approval years), and 事業種類 (`事業計畫`, `權利變換`, `事業計畫、權利變換`, `事業概要`), combined with the existing search box. The options 其他 and 都市更新計畫 are removed — no node carries either track (board D4d, measured).

#### Scenario: Selecting districts narrows the list
- **WHEN** the user checks 中山區 and 大安區 in the 地區 filter
- **THEN** the list shows only projects whose district is 中山區 or 大安區
- **AND** the live count label updates to the number of matching projects

#### Scenario: Filters combine with AND across dimensions
- **WHEN** the user checks 地區=大安區, 年度=2023, and 事業種類=事業計畫
- **THEN** the list shows only projects matching all three active filters at once

#### Scenario: Year and plan type use any-member semantics
- **WHEN** a project family spans approvals in 2019, 2021, and 2025 (擬訂, 變更, 變更(第二次))
- **THEN** the project appears when 年度 includes any of 2019/2021/2025
- **AND** it appears when 事業種類 includes any track present among its members

#### Scenario: District is a single value per project
- **WHEN** a project's district is 南港區
- **THEN** the 地區 filter selects it only when 南港區 is checked, regardless of member counts

#### Scenario: An unchecked filter is inactive
- **WHEN** the 年度 filter has no value checked
- **THEN** it does not restrict the list, and only the other active filters apply

#### Scenario: Search combines with the selectors
- **WHEN** the user types a search term while selectors are active
- **THEN** the list shows only projects matching the active selectors AND the search term

#### Scenario: Result count and empty state
- **WHEN** a filter combination matches 42 projects
- **THEN** the viewer shows "顯示 42 / 718"
- **AND** when no project matches, it shows an empty state instead of a blank list

### Requirement: Filter the project list by construction stage

The left-list filter bar SHALL include a plan-and-execution dimension (labelled 計畫與執行， replacing 施工階段) with the fixed options 建照 / 開工 / 使照 / 已失效 / 自行撤回 / 已駁回 / 事業概要 / 事業計畫 / 事業計畫、權利變換 / 權利變換. Every project matches AT MOST ONE option (board D4d, user decision 2026-11-05), decided in this order: a project with construction dates matches only its 建照/開工/使照 stage (the same `constructionStage` derivation the list badge uses, so filter and badge never disagree); otherwise a project whose current recno node's case carries a dead-end schedule matches only that state (the same definition as the list's dead-end badge — 已失效 / 自行撤回 / 已駁回 / 已撤銷, the revoked state added 2026-11-10); otherwise it matches only its current node's exact track — 事業計畫、權利變換 matches only its own option, never 事業計畫 or 權利變換. Selecting one or more options SHALL restrict the list to projects whose single state is among them. The dimension SHALL combine with the existing 地區/年度/事業種類 dimensions under the same multi-select semantics.

#### Scenario: 使照 filter selects completed projects
- **WHEN** the user selects only 使照
- **THEN** the list shows exactly the projects whose latest construction event is 使照核發日期 (including national-fallback values), and the count line reflects the restriction

#### Scenario: Combines with other dimensions
- **WHEN** 使照 and 大安區 are both selected
- **THEN** the list shows only 大安區 projects whose state is 使照

#### Scenario: A construction project matches no 計畫 option
- **WHEN** a project has any of 建照/開工/使照 and its current node's track is 事業計畫
- **THEN** the project matches 開工 (say) and matches none of 事業概要/事業計畫/事業計畫、權利變換/權利變換

#### Scenario: A dead-end project matches no 計畫 option
- **WHEN** a project has no construction date and its current node's case is 已失效 (龍泉段一小段-534)
- **THEN** the project matches 已失效 only

#### Scenario: Combined track matches only its own option
- **WHEN** a project's current node's track is 事業計畫、權利變換 and the project has no construction date and no dead-end current case
- **THEN** the project matches only 事業計畫、權利變換 (not 事業計畫, not 權利變換)

#### Scenario: Projects without construction dates
- **WHEN** any option is selected
- **THEN** projects carrying none of the ten states are excluded from the list

#### Scenario: Filter and badge agree
- **WHEN** a project passes the 使照 filter
- **THEN** its list item badge shows 使照 (same derivation, no divergence)

#### Scenario: A revoked project matches 已撤銷

- **WHEN** a project has no construction date and its current node's case
  derives 已撤銷 (the header reads 業經本府撤銷核准)
- **THEN** the project matches 已撤銷 only

### Requirement: Surface the district dimension in the detail header

The system SHALL echo the project's district chip in the detail header so the list and detail stay visually connected.

#### Scenario: Detail header shows the district chip
- **WHEN** a project's detail is rendered
- **THEN** the header shows the same district color chip as its list item

### Requirement: Detail table shows full original row data with expand toggle

The system SHALL render the record table under the graph with all original CleanRecord fields (案名, 地號, 區段, 實施者, 更新規劃單位, review_flags, auto_fixes) as additional columns after 現況, defaulting to analyst essentials with an "展開全部" toggle for the full set.

#### Scenario: Default table shows analyst essentials
- **WHEN** a project detail is rendered
- **THEN** the table shows 編號, 核定日期, 階段, 事業種類, 現況, 案名, 地號, 區段, 實施者, 更新規劃單位, review_flags/auto_fixes
- **AND** an "展開全部" button is visible

#### Scenario: Expand toggle reveals all fields
- **WHEN** the user clicks "展開全部"
- **THEN** the table shows all available original row fields including parcels, aliases, land_count, orig_count, named_anchor, area_section

#### Scenario: Mobile table scrolls horizontally
- **WHEN** the viewport is narrow and the table has many columns
- **THEN** the table container shows a horizontal scrollbar
- **AND** the user can scroll to see all columns without page-level horizontal scroll

### Requirement: 基本面積 displays with conditional color and style based on value thresholds

The left-list project card SHALL render the 基本面積 value with conditional color and font weight based on its numeric value (in square meters, parsed from `p.base_area.value` where the project has that object, otherwise from `p.implementation.Base_Area`):

- **< 500 m²**: purple color (`#8b5cf6`), normal font weight
- **≥ 500 and < 1,000 m²**: default label text color (inherit), normal font weight
- **≥ 1,000 and < 2,000 m²**: orange color (`#f59e0b`), normal font weight
- **≥ 2,000 and < 3,000 m²**: orange color (`#f59e0b`), bold font weight
- **≥ 3,000 m²**: red color (`#ef4444`), bold font weight

The style SHALL apply only to the 基本面積 numeric value and its unit label, not to the 實施者 name or the "基本面積" prefix.

A project with a `base_area` object SHALL show, after the value and without the style, what the value belongs to: the names of `base_area.of` in parentheses, joined with "+". A project without that object SHALL show the value alone, as before.

#### Scenario: Small project (<500 m²) shows purple
- **WHEN** a project has `implementation.Base_Area = "350"`
- **THEN** the left-list card renders "基本面積 350" in purple (`#8b5cf6`), normal weight

#### Scenario: Medium-small project (500–999 m²) shows default style
- **WHEN** a project has `implementation.Base_Area = "750"`
- **THEN** the left-list card renders "基本面積 750" with default label color, normal weight

#### Scenario: Medium project (1,000–1,999 m²) shows orange (not bold)
- **WHEN** a project has `implementation.Base_Area = "1500"`
- **THEN** the left-list card renders "基本面積 1500" in orange (`#f59e0b`), normal weight

#### Scenario: Large project (2,000–2,999 m²) shows orange bold
- **WHEN** a project has `implementation.Base_Area = "2425"`
- **THEN** the left-list card renders "基本面積 2425" in orange (`#f59e0b`), bold

#### Scenario: Very large project (≥3,000 m²) shows red bold
- **WHEN** a project has `implementation.Base_Area = "5751"`
- **THEN** the left-list card renders "基本面積 5751" in red (`#ef4444`), bold

#### Scenario: Missing or invalid Base_Area shows no style
- **WHEN** a project has no `implementation` or `Base_Area` is empty/non-numeric
- **THEN** the left-list card shows only 實施者 without 基本面積 (no style applied)

#### Scenario: The value of a split unit names its areas
- **WHEN** a project has `base_area` with the value "5041.0" of A區 and B區, and `implementation.Base_Area` = "5041.0"
- **THEN** the left-list card renders "基地面積 5041.0 (A區+B區)", with the value in red bold and the parentheses without that style

#### Scenario: The value of one area names that area
- **WHEN** a project has `base_area` with the value "5710.0" of A區
- **THEN** the left-list card renders "基地面積 5710.0 (A區)"

### Requirement: The record table renders human-readable cells and ISO dates

The detail record table SHALL render values for human reading: a parcel list
SHALL render as `、`-joined prose (not a JSON array literal); an empty list or
dict SHALL render as an em dash (—); an absent value (`null`/`undefined`) SHALL
render as an em dash; and every date SHALL render in ISO form (`YYYY-MM-DD`) at
display time, converting ROC (`100.12.20`) and Taipei-slash (`2011/11/27`)
source spellings. The underlying data SHALL keep its source spellings verbatim —
these are display-time rules.

#### Scenario: A parcel list renders as prose

- **WHEN** the 地號清單 cell holds the parsed parcel list `["336","336-1","339"]`
- **THEN** the table renders `336、336-1、339`

#### Scenario: An empty or absent value renders as an em dash

- **WHEN** the 地號別名 cell holds an empty dict, or the 原地號數 cell holds
  `null`
- **THEN** the table renders — in both cells

#### Scenario: All three date forms render ISO in one pane

- **WHEN** a node date is `2026-10-15`, a Taipei milestone is `2011/11/27`, and
  a national milestone is `100.12.20`
- **THEN** all three render as ISO dates (`2026-10-15`, `2011-11-27`,
  `2026-12-20`) in the detail pane
- **AND** the data file still holds the original strings

