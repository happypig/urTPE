## ADDED Requirements

### Requirement: The page shows and finds the uid of a project

When the application file names a uid for a project of the payload, the detail SHALL show it beside the title, as a link to `#uid=<uid>` and with a text that says that it is a permanent number of this site. A search text that starts with `u-` SHALL find the project by this uid and by each retired uid that leads to it. Another search text SHALL NOT find a project by a uid, because its random digits would match a part of a case number. The row of the list SHALL NOT show it. A project without a uid SHALL look as it
did before, and no text SHALL say that something is missing. A uid for a project that the payload does not hold SHALL show nowhere.

Without application data the page SHALL show no uid, as `The page without application data` asks.

#### Scenario: A project with a uid

- **WHEN** the file names `u-0123456789` for a project, and the reader opens that project
- **THEN** the uid stands beside the title and links to `#uid=u-0123456789`

#### Scenario: The search

- **WHEN** the reader searches `u-0123456789`
- **THEN** the list holds that project only

#### Scenario: A search for a number

- **WHEN** the reader searches a number that stands in the uid of a project and in no other text of it
- **THEN** the list does not hold that project

#### Scenario: A new project

- **WHEN** a gazette added a project and the file does not name it
- **THEN** its detail shows no uid, and every other part of it is there

#### Scenario: The file is older than the payload

- **WHEN** the file names a `project_id` that the new gazette has renamed
- **THEN** no row shows that uid until the next publication of the file, and no application is lost

#### Scenario: A unit without an approval

- **WHEN** the reader opens a unit that has applications only
- **THEN** its detail shows no uid

### Requirement: A link with a uid opens the project after its name changed

Selecting a project that has a uid SHALL write `#project=<project_id>&uid=<uid>`, in place of the rule of `history-graph` that writes `#project=<project_id>` alone; the write stays a `replaceState`. A project without a uid keeps `#project=<project_id>`, and the link of a unit does not change. When a link holds a uid, the page SHALL follow a retired uid to the one that holds the
unit now, and SHALL open the project of that uid. When the page knows no project for the uid, it SHALL open the project that the link names by its `project_id`. When both name a project and the two differ, the uid SHALL decide. When neither names one, the page SHALL say so and SHALL NOT open another project.

#### Scenario: A gazette renamed the project

- **WHEN** a reader kept `#project=<old id>&uid=<uid>`, and the file names the new `project_id` for this uid
- **THEN** the project opens under its new name

#### Scenario: Only the uid

- **WHEN** the link is `#uid=<uid>` and the file names a project of the payload for it
- **THEN** that project opens, and its row is in the list

#### Scenario: A retired uid

- **WHEN** the link holds a uid that was merged into another one
- **THEN** the project of the other uid opens

#### Scenario: The page does not know the uid

- **WHEN** the link holds a uid that the file does not name and a `project_id` of the payload
- **THEN** the project of the `project_id` opens

#### Scenario: Nothing is found

- **WHEN** neither the uid nor the `project_id` of the link names a project of the page
- **THEN** the detail says that the project was not found and names the uid, and no row is selected

#### Scenario: An old link

- **WHEN** the link is `#project=<project_id>` without a uid
- **THEN** the project opens as before

#### Scenario: The application file is missing

- **WHEN** the page has no application data and the link is `#project=<project_id>&uid=<uid>`
- **THEN** the project opens by its `project_id`, and the page is the page of the approvals
