## Purpose

Defines how a job that asked a portal about named projects publishes the rebuilt payload through the one emission publisher: only those projects may differ, only in what the question can change, and none loses a case or a link.

## ADDED Requirements

### Requirement: The publisher accepts only changes of the projects that a job asked

The emission publisher SHALL have a mode that takes a list of projects with the scope of what was asked of each. In this mode it SHALL compare both payload files with the committed ones and SHALL refuse, with exit 2 and nothing committed or pushed, unless all of these hold:

- No owned path other than the two payload files differs.
- The project ids, their order and every top-level field are the same.
- Each project that differs is in the list.
- Each field that differs is one that the scope of its project allows. The scope `city` allows, of a project, its permit figures (`implementation`, and for a split unit `implementation_by_area` and `base_area`) and its `rewards`; of its links, the case list, the case dates and statuses, the merged city dates and their sources, the cases without a node, the successor of a case, the names that the headers of the city give for the cases, the building permit, and the case lists of the national page and its rejections; of a node, its links, its permit data, its national badge and its review flags. The scope `page` allows in addition the dates and the name of the national page.
- Each project that differs has the same nodes in the same order.

The refusal SHALL name the project and the field of the first violations. A missing, empty or unreadable list SHALL allow no change. The list SHALL be read and never written by the publisher.

#### Scenario: A night with three changed projects

- **WHEN** 29 projects are in the list with the scope `city`, and three of them have a new 使照, a new status and a new 核定日期
- **THEN** the publisher commits and pushes the two payload files and exits 0

#### Scenario: A project that nobody asked

- **WHEN** a fourth project differs and is not in the list
- **THEN** the publisher exits 2, commits nothing, and names that project

#### Scenario: A field of the PDF

- **WHEN** an asked project has another parcel list in one node
- **THEN** the publisher exits 2 and names the project, the node and the field

#### Scenario: National data in a question to the city

- **WHEN** a project with the scope `city` differs in the dates of the national page
- **THEN** the publisher exits 2 and names the project and the field

#### Scenario: A national page was asked again

- **WHEN** a project with the scopes `city` and `page` has a new date and a new badge of the national page
- **THEN** the publisher commits and pushes and exits 0

#### Scenario: The second payload file differs in another way

- **WHEN** `viewer/projects.data.js` holds only allowed changes and `data/projects.json` holds one that is not
- **THEN** the publisher exits 2 and names `data/projects.json`

#### Scenario: The list is empty

- **WHEN** the list holds no project and one project differs
- **THEN** the publisher exits 2 and commits nothing

### Requirement: No published project loses a case or a link

In the mode for asked projects the publisher SHALL refuse a project that lost something, also when the field may change. A project loses a case when a city case that its case list or its case dates held is gone, or when a case newly reads 無. A project loses its link when its national link is gone or names another page. A node that moves from one held case to another SHALL NOT count as a loss, and neither SHALL a date that the city withdrew.

#### Scenario: A case is gone

- **WHEN** an asked project held four city cases and holds three in the new payload
- **THEN** the publisher exits 2 and names the project and the case number

#### Scenario: A case newly reads 無

- **WHEN** a case of an asked project read 審議中 and reads 無 in the new payload
- **THEN** the publisher exits 2 and names the project and the case number

#### Scenario: The link names another page

- **WHEN** an asked project has another national link than before
- **THEN** the publisher exits 2 and names the project

#### Scenario: A node finds its right case

- **WHEN** a node of an asked project showed its first case for want of a better one, and shows the case of its own date now
- **THEN** the publisher accepts the change

#### Scenario: The city withdrew a date

- **WHEN** a date of a case is gone and the case is still there
- **THEN** the publisher accepts the change

### Requirement: The mode for asked projects opens no other mode

The mode of the sweep SHALL stay as it is: without a list it SHALL refuse a project that changed without a new national link, whatever a list on disk says. The default mode SHALL stay as it is. The publisher SHALL refuse a call that names the mode of the sweep and a list together, with exit 2.

#### Scenario: A sweep meets a change of a refresh

- **WHEN** a project that a refresh asked differs, and the publisher runs in the mode of the sweep
- **THEN** it exits 2 and names that project, also when the list of the refresh names it

#### Scenario: A refresh meets a new link

- **WHEN** a project in the list gained a national link that the committed payload does not have
- **THEN** the mode for asked projects exits 2 and names that project

#### Scenario: Both modes at once

- **WHEN** the publisher is called with the mode of the sweep and with a list
- **THEN** it exits 2 before it reads a payload

### Requirement: The mode keeps the refusals of the publisher and pushes no work of others

In the mode for asked projects the publisher SHALL keep its other rules: uncommitted code stops it, the record count must be readable, the commit holds only owned paths, and a push counts only when the remote holds the commit. It SHALL also refuse, with exit 2, when the branch is ahead of the remote with a commit that touches a path other than the two payload files. The commit message SHALL name the nightly refresh, the number of changed projects and the number of asked ones, and SHALL NOT name a gazette or a sweep. Its dry run SHALL report the same refusals and SHALL commit nothing.

#### Scenario: A merge waits for a word

- **WHEN** `main` holds a merge commit that was not pushed
- **THEN** the publisher exits 2, names the commit, and pushes nothing

#### Scenario: The last push failed

- **WHEN** the only commit ahead of the remote is a payload commit of the night before
- **THEN** the publisher pushes it, together with tonight's if there is one, and exits 0

#### Scenario: The message

- **WHEN** three of 29 asked projects changed
- **THEN** the commit message names the nightly refresh, 3 and 29
