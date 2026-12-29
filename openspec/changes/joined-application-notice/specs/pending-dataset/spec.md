## ADDED Requirements

### Requirement: Hold the strength of a case that a person joined

When the entry of the identity ledger that gives an application its unit states a strength, the entry of the dataset SHALL hold that strength beside the placement. An entry with other evidence SHALL add nothing. When the entry does not decide, because the reading prints two
names or other land, the dataset SHALL hold no strength for the application.

#### Scenario: A joined case

- **WHEN** the ledger assigns `09511191` to the uid of 振興166-2 with the strength `parcels_most`
- **THEN** its entry is in that project, with the identity ledger as the reason and with that strength

#### Scenario: The entries of today

- **WHEN** the ledger holds only entries with the evidence `land_core` or `manual`
- **THEN** the dataset is the same as before this change

#### Scenario: The city prints other land under the number

- **WHEN** a joined case is printed with a name of another section
- **THEN** it is one for a person, and it has no strength
