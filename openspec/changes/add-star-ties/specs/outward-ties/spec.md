# Spec Delta

## ADDED Requirements

### Requirement: Stars as ties, when asked for
The system SHALL, when stars are asked for, list the repositories the owner starred and the users who starred the repository, after every kind of dependency. Without being asked it MUST NOT request them, and its output MUST stay as it is without this capability.

#### Scenario: Both directions after dependencies
- **WHEN** stars are asked for on a clone whose origin is on github.com
- **THEN** ties of kind `star`, then `starred-by`, follow all dependency ties, each with its date in `--json`

#### Scenario: Not asked for
- **WHEN** the command runs without the option
- **THEN** no star is requested, and neither the counts nor the JSON object mention stars

### Requirement: A cut list is said
The system SHALL read at most the given number of stars in each direction, 100 unless told otherwise, and MUST say how many of how many were read when the limit cut a list.

#### Scenario: More stars than the limit
- **WHEN** a repository has 3 stargazers and the limit is 2
- **THEN** two are listed and a note says 2 of 3 were read

### Requirement: Stars never fail the command
The system SHALL report the other ties when stars cannot be read, with a note giving the reason: offline, an origin outside github.com, or a refused request.

#### Scenario: Offline
- **WHEN** stars are asked for together with `--offline`
- **THEN** GitHub is not contacted and a note says stars were not read
