## ADDED Requirements

### Requirement: A finished case reads 已完工 in the graph and has no badge in the link list

The history graph SHALL write `[已完工]` at a node or a virtual case whose status is 已完工 or 完成成果備查. The 相關連結 list
SHALL write no badge for these two words, as for 施工中: it names the state of the approval and not of the building.
A case that a newer one replaced SHALL keep the name of its successor as its only note.

#### Scenario: The filed result reads as complete in the graph

- **WHEN** the case of a node has the status 完成成果備查
- **THEN** the label of the node ends with `[已完工]`

#### Scenario: The complete building reads as complete in the graph

- **WHEN** the case of a node has the status 已完工
- **THEN** the label of the node ends with `[已完工]`

#### Scenario: The link list stays quiet

- **WHEN** a project holds a case with 施工中, one with 已完工 and one with 完成成果備查
- **THEN** none of the three entries in 相關連結 has a status badge

#### Scenario: Other words stay

- **WHEN** a case has the status 施工中, 審查中 or 自行撤回
- **THEN** the graph writes that word as before
