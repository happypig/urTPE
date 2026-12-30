## MODIFIED Requirements

### Requirement: Surface fragment families as merge candidates

After discovery, the system SHALL detect fragment families: families whose discovered Taipei cases ALL anchor (per the per-node case linkage) inside a single different family. Each detected fragment SHALL be review-flagged on its anchor record (臨界對-style review output — listing the main family it anchors into and the overlapping case count) — detection only; no automatic merge is performed. Families whose discovered cases anchor across multiple main families, or nowhere, SHALL NOT be flagged by this rule. A person answers a flag by appending a merge confirmation to the correction ledger; after the next ingestion the confirmed fragment is part of the main family and is no longer flagged.

The flag SHALL be derived again on each emission that reads the discovery results. A flag that the reloaded payload held and that the present results do not give, or that names another number of cases, SHALL NOT stay. The evidence is the discovery result of every family, so when a family of the payload has none, or one that names a failed request, a held flag that names another family stays.

#### Scenario: Single-case fragment inside a main family
- **WHEN** family 南港段一小段-101地號等41筆 (1 record) has its only discovered case 10809251 anchored inside 南港段一小段-19-1地號等34筆
- **THEN** the fragment family is review-flagged as a merge candidate of 南港段一小段-19-1地號等34筆

#### Scenario: Mixed anchoring is not flagged
- **WHEN** a family's discovered cases anchor into two or more different families (or partly nowhere)
- **THEN** no merge-candidate flag is raised (ambiguous evidence)

#### Scenario: Flags are review output only
- **WHEN** fragment families are detected
- **THEN** the flag lands in review output (review_flags / report) without mutating family membership or records

#### Scenario: A confirmed fragment is no longer flagged
- **WHEN** the ledger confirms 編號 1303 with 編號 1347 and the gazette is ingested again
- **THEN** no record carries the `片段家族合併候選` flag naming `中山區-吉林段四小段-676地號等1筆` or `中山區-吉林段四小段-676地號等18筆`

#### Scenario: The evidence of a held flag is gone
- **WHEN** the payload holds the flag of 大同區-大龍段一小段-265地號等30筆 that names 大同區-大龍段一小段-265-7地號等2筆, the search of 265-7 does not return those cases any more, and the payload is rebuilt
- **THEN** no record carries that flag, and every other review flag of the record stays

#### Scenario: The number of cases changed
- **WHEN** the payload holds the flag of 北投區-振興段四小段-166-2地號等34筆 with 5 cases, and all 6 cases that it holds now stand inside 北投區-振興段四小段-166地號等7筆
- **THEN** its anchor record carries one such flag, with 6 cases

#### Scenario: A family has no discovery result
- **WHEN** a payload is rebuilt and one of its families has no discovery result, or the search for it failed
- **THEN** a held flag that the other results do not give stays
