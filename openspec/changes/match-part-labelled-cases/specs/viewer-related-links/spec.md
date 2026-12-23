## ADDED Requirements

### Requirement: A badge and a callout box name the part of their case

For a joined node the viewer SHALL label each 北 badge with the part that its case name states after the last 案. The
letter of an area (`[A區]`), the 基地 names (`[A1基地]`) and the 區段 (`[乙區段]`) keep their form. Any other part text
SHALL show without its brackets and without the word 區域 (`(成功段區域住宅棟)` → `[成功段住宅棟]`). A note (釐正圖冊,
`(原…)`) SHALL NOT show as a part. The callout box of a case SHALL have the label of its badge, and the badge row SHALL
be wide enough for all its labels.

#### Scenario: Three buildings of one approval
- **WHEN** a node holds 11505036 `(成功段區域住宅棟)`, 11505037 `(臨沂段區域)` and 11505038 `(成功段區域辦公棟)`
- **THEN** its badges read `[成功段住宅棟]`, `[臨沂段]` and `[成功段辦公棟]`, and none is cut off

#### Scenario: A callout box of a 基地
- **WHEN** a joined node holds cases that end in `(甲區段)(A1基地)` and `(甲區段)B基地`, each with an implementation payload
- **THEN** the boxes are headed `[A1基地]` and `[B基地]`
