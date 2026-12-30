# Spec Delta

## Purpose

Updates proposed by bots come in steadily, are checked and looked at, and never reach `development` unseen.

## ADDED Requirements

### Requirement: Updates are gathered
Every pull request of Dependabot SHALL go to `dev/dependabot` and merge there only after its checks passed.

#### Scenario: A security update
- **WHEN** Dependabot opens a security update against `master`
- **THEN** it is turned to `dev/dependabot` and its checks are started

### Requirement: A person brings them on
The gathered updates SHALL reach `development` by one weekly pull request that a person merges and for which a review by Jarvis is requested.

#### Scenario: Jarvis cannot be asked
- **WHEN** GitHub refuses the request for a review
- **THEN** the pull request is opened all the same, and the run warns

#### Scenario: Nothing new
- **WHEN** the branch changes nothing in `development`
- **THEN** no pull request is opened

### Requirement: Alerts stay private
A pull request MUST NOT say more about open alerts than their number and severity.

#### Scenario: Open alerts
- **WHEN** the weekly pull request is opened while two high alerts are open
- **THEN** it says "2 high" and links to the Security tab
