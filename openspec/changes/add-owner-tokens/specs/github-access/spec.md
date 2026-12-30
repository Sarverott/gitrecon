# Spec Delta

## ADDED Requirements

### Requirement: A token per owner
The system SHALL send the token given for an owner with every request about that owner, later pages and GraphQL queries included, and MUST send the general token with all others.

#### Scenario: A listing of several pages
- **WHEN** an organization with its own token is listed and the second page is addressed by the organization's number
- **THEN** both requests carry the organization's token

#### Scenario: A repository of the same name elsewhere
- **WHEN** a repository named like the owner, but belonging to somebody else, is requested
- **THEN** the general token is sent

### Requirement: An owner's token stays where it belongs
The system MUST NOT send an owner's token to any address but the GitHub API's own scheme and host, and MUST NOT print it in any output, log or JSON.

#### Scenario: A look-alike host
- **WHEN** a request about the owner goes to a host that only begins like the API's
- **THEN** the owner's token is not sent

#### Scenario: Status
- **WHEN** `status` runs, as text or `--json`
- **THEN** it names the owners that have a token and shows no token

### Requirement: A refused token steps aside
The system SHALL, when GitHub refuses an owner's token, warn once, not use it again in that run, and continue as if it had not been given.

#### Scenario: Expired token
- **WHEN** GitHub answers a request about the owner with 401
- **THEN** the request is repeated with the general token, and later ones use it from the start
