# Spec Delta

## Purpose

Show what one repository holds on to outside itself, in the order of how firmly it holds.

## ADDED Requirements

### Requirement: Ties in the order of their firmness
The system SHALL list what a repository holds on to outside itself in this order: the repository it was forked from, then its dependencies by where they come from - a local path, the ecosystem's public registry, a registry the repository names, straight from git, a file behind an address.

#### Scenario: Several kinds in one repository
- **WHEN** a repository depends on a package from a registry and on another taken straight from git
- **THEN** the one from the registry is listed before the one from git, each with its kind and ecosystem

### Requirement: The fork parent is an addition, never a condition
The system SHALL ask GitHub only for the fork parent, and MUST list the dependencies also when it cannot be asked. When asking fails, or the clone has no origin, a note SHALL say so.

#### Scenario: Offline
- **WHEN** the command runs with `--offline`
- **THEN** GitHub is not contacted and the dependencies are listed

### Requirement: A repository is not its own dependency
The system MUST NOT list the package a repository itself publishes.

#### Scenario: Extras naming the package
- **WHEN** a package's optional groups refer to the package itself
- **THEN** it does not appear among the ties
