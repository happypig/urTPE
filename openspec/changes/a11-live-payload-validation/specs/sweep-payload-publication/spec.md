## ADDED Requirements

### Requirement: A sweep-triggered publication refuses a change it cannot explain

The emission publisher, in the sweep-triggered mode, SHALL compare the working payload files with the committed ones. It SHALL refuse, with exit code 2 and nothing committed or pushed, unless the change is one a nightly sweep makes. A change is one a sweep makes only when all of these hold:

- No owned path other than the two payload files (`data/projects.json` and `viewer/projects.data.js`) differs from the committed one.
- In each payload file, the project ids and their order are unchanged, and every top-level field other than `generated_at` and `counts` is unchanged.
- Each project that differs has gained a national-portal link or has a changed one, and none has lost it.
- In each project that differs, only `links.twur`, `links.milestones_national`, `links.twur_name` and the node field `national_badges` differ. Its nodes are the same, in the same order, and no node `links` field differs.

The refusal SHALL name the first violation, with the project and the field. The check SHALL run only when a new commit is needed, after the checks that a payload already committed or a commit already ahead of the remote need no count. The default mode SHALL be unchanged.

#### Scenario: A night that only links projects is published

- **WHEN** 23 projects gain `links.twur`, `links.milestones_national`, `links.twur_name` and a node badge
- **AND** nothing else differs from the committed payloads
- **THEN** the publisher commits and pushes the two payload files and exits 0

#### Scenario: A changed project order is refused

- **WHEN** the rebuilt payload lists the same project ids in a different order
- **THEN** the publisher exits 2 and commits nothing

#### Scenario: A changed gazette date is refused

- **WHEN** the rebuilt payload carries a different `published_date`
- **THEN** the publisher exits 2 and commits nothing

#### Scenario: A project that differs without a link change is refused

- **WHEN** a project differs only in its node badges and its link is unchanged
- **THEN** the publisher exits 2 and names that project

#### Scenario: A lost link is refused

- **WHEN** a project that had a national-portal link has none in the rebuilt payload
- **THEN** the publisher exits 2 and names that project

#### Scenario: A field outside the list is refused

- **WHEN** a project that gained a link also differs in a field outside the four, for example `implementation`
- **THEN** the publisher exits 2 and names that project and that field

#### Scenario: A changed node list is refused

- **WHEN** a project that gained a link has its nodes in a different order, or a different number of nodes
- **THEN** the publisher exits 2 and names that project

#### Scenario: A changed node link field is refused

- **WHEN** a node of a project that gained a link differs in its `links` field
- **THEN** the publisher exits 2 and names that project

#### Scenario: Another owned path that changed is refused

- **WHEN** an owned path other than the two payload files differs from the committed one
- **THEN** the publisher exits 2, commits nothing, and names that path

#### Scenario: The same rules apply to the second payload file

- **WHEN** `viewer/projects.data.js` holds only a sweep's change
- **AND** `data/projects.json` holds a change outside the list
- **THEN** the publisher exits 2 and names `data/projects.json`

#### Scenario: A lower record count with an explained change is still published

- **WHEN** the rebuilt payload's `counts` differ from the committed ones
- **AND** the project change is one a sweep makes
- **THEN** the publisher commits and pushes and exits 0

#### Scenario: A dry run reports the refusal

- **WHEN** the publisher runs with the dry-run option on a change it cannot explain
- **THEN** it exits 2 and names the first violation

#### Scenario: A payload already committed needs no check

- **WHEN** the owned paths equal the committed ones, or a commit is already ahead of the remote
- **AND** a committed payload cannot be parsed
- **THEN** the publisher exits 0 and pushes the commit that is ahead, if there is one

#### Scenario: The default mode is unchanged

- **WHEN** the publisher runs without the sweep-triggered mode on a payload whose project order changed
- **THEN** the guard does not run and the publisher commits and pushes as before
