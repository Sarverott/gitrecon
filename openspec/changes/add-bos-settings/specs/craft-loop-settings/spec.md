# Spec Delta

## Purpose

The craft loop is described once, in a form that both this project's automation and BOS read, and both understand
it the same way.

## ADDED Requirements

### Requirement: One description of the loop
The stations, directions, merges and version steps of the craft loop SHALL be read from `.github/bos.json`, in the format of the BOS core.

#### Scenario: BOS explains the loop
- **WHEN** `bos flow explain` runs in the project
- **THEN** it names `.github/bos.json` as its source, and says that a person merges `development` into `revision`

### Requirement: Both readings agree
Pull request checks MUST fail when BOS and `flow.py` read the loop differently.

#### Scenario: A step differs
- **WHEN** BOS says that a step merges by itself and `flow.py` says that a person merges it
- **THEN** the check fails and names what differs

#### Scenario: BOS does not find the settings
- **WHEN** BOS answers with its default loop
- **THEN** the check fails and says so

### Requirement: Unknown names are refused
`flow.py` MUST stop when the settings name a branch that is not a station.

#### Scenario: A misspelt station
- **WHEN** `automerge` holds `revison`
- **THEN** every `flow.py` command that reads the settings ends with an error naming it
