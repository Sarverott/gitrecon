# Spec Delta

## ADDED Requirements

### Requirement: Mentioned repositories as the weakest tie, when asked for
The system SHALL, when links are asked for, list the GitHub repositories whose address appears in the repository's files: those named in code first, then those named only in text, after every other kind of tie. Each SHALL carry the first place it was found and how many more there are. Without being asked, the output MUST stay as it is without this capability.

#### Scenario: Named in both
- **WHEN** a repository is linked from a source file and from the README, in different letter case
- **THEN** it is listed once, as a link in code

#### Scenario: Files written by tools
- **WHEN** a repository's address appears only in a lockfile or a data file
- **THEN** it is not listed

### Requirement: Only repositories, and only new ones
The system MUST NOT list site pages whose address looks like a repository, the repository itself, its fork parent, or a dependency already listed by its git address.

#### Scenario: A page of the site
- **WHEN** a file links to `https://github.com/features/actions`
- **THEN** no tie comes from it

#### Scenario: A git dependency also linked in the README
- **WHEN** a dependency is taken straight from git and its repository is linked in the README
- **THEN** it is listed as a git dependency only
