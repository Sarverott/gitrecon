# Spec Delta

## Purpose

Say what a dataset of one author's public work holds, how large it is and under which licences, before anything is cloned or shared.

## ADDED Requirements

### Requirement: A catalog of public work
The system SHALL write one JSON Lines file per kind, gists and repositories, and a manifest with counts, sizes, licences and the date. It MUST NOT include secret gists or private repositories, even when the token can see them, and SHALL include forks only when asked.

#### Scenario: A token that sees private work
- **WHEN** GitHub's answer contains a private repository or a secret gist
- **THEN** neither the catalogs nor the counts mention it

### Requirement: The same work gives the same files
The system SHALL write the rows in a fixed order, so that writing the catalog of unchanged work again changes nothing but the date in the manifest. Other files in the folder MUST stay as they are.

#### Scenario: GitHub answers in another order
- **WHEN** the catalog is written twice and the lists arrive in different order
- **THEN** both catalogs are identical byte for byte

### Requirement: Licences are stated
The system SHALL give every repository the licence GitHub reports, telling apart one it does not recognise from none at all.

#### Scenario: No licence
- **WHEN** GitHub finds no licence in a repository
- **THEN** its `license` is `null` and the manifest counts it under `none`

### Requirement: Trying without writing
The system SHALL, with `--dry-run`, report the same counts and write nothing.

#### Scenario: Dry run
- **WHEN** the command runs with `--dry-run`
- **THEN** no file or folder is created, and `--json` holds an empty list of written files
