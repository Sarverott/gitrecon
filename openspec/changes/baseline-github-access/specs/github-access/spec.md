# Spec Delta

## Purpose

Read GitHub within its limits, with the right credentials for each request, and go on where one of them is refused.

## ADDED Requirements

### Requirement: Limits are respected
The system SHALL wait for the reset when GitHub's rate limit is used up, and for the time GitHub names when it asks to slow down, instead of asking again at once.

#### Scenario: Asked to slow down
- **WHEN** GitHub refuses a request and names a time to wait
- **THEN** the request is repeated after that time, a limited number of times

### Requirement: An organization refusing the token is read as a stranger
The system SHALL repeat a request without the token when an organization refuses classic tokens, so that its public data is still read, and SHALL say so once per organization.

#### Scenario: Several pages
- **WHEN** a listing of such an organization has several pages
- **THEN** all are read and one warning is given

### Requirement: Private work only with its owner's token
The system MUST refuse to list a user's private repositories or secret gists with anybody else's token.

#### Scenario: Another account's token
- **WHEN** private repositories of a user are asked for with another user's token
- **THEN** the command fails with a message naming whose token is needed
