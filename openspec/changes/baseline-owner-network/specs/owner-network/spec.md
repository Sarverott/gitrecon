# Spec Delta

## Purpose

Collect the repositories, organizations and fork origins around a user, and say which part GitHub did not show.

## ADDED Requirements

### Requirement: The network around a user
The system SHALL collect the repositories of a user and, unless told otherwise, of the organizations they belong to, with three relations: membership, ownership, and the repository a fork comes from. The owner of such an upstream SHALL be part of the network.

#### Scenario: A fork
- **WHEN** a user owns a fork of another account's repository
- **THEN** the network holds the fork, its upstream, and the account that owns the upstream

#### Scenario: Only the user
- **WHEN** the command runs with `--no-orgs`
- **THEN** no organization is asked for

### Requirement: What could not be seen is said
The system SHALL list, in the summary and as `notes` in `--json`, the owners whose fork origins GitHub refused to show, and MUST still return the rest.

#### Scenario: An organization refuses the token
- **WHEN** GitHub refuses the query about an organization's forks
- **THEN** its repositories are in the network without their upstreams, and a note names the organization
