# Spec Delta

## Purpose

Turn the collected network of a user into statements: what its connections pass through, which parts belong together, how two accounts are connected, how it grew.

## ADDED Requirements

### Requirement: What the network says, when asked
The system SHALL, when analysis is asked for, report which owners and which repositories most shortest connections pass through, the groups that connect more among themselves than outwards, and the repositories created per year. It SHALL say when the first of these is an estimate.

#### Scenario: A large network
- **WHEN** a network of more than 400 nodes is analysed
- **THEN** the centrality is marked as estimated in the text and in `--json`

#### Scenario: Years without a new repository
- **WHEN** repositories were created in 2017 and 2019
- **THEN** 2018 is listed with none, and the running total stays

### Requirement: The same network gives the same answer
The system MUST return the same analysis for the same network on every run.

#### Scenario: Two runs
- **WHEN** the same network is analysed by two separate runs
- **THEN** both report the same order, groups and numbers

### Requirement: The connection between two accounts
The system SHALL show the shortest connection from the user to a given login or repository, one step per relation, marking a relation walked backwards. When there is none in the collected network it SHALL say so and still print the rest.

#### Scenario: Through a fork
- **WHEN** the user owns a fork of another account's repository and the connection to that account is asked for
- **THEN** the steps lead from the user to the fork, to its upstream, to the upstream's owner

#### Scenario: No connection
- **WHEN** the name is not in the network
- **THEN** a note says there is no connection, `--json` holds `null` for it, and the command succeeds
