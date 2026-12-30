# Spec Delta

## Purpose

Show which file of a repository uses which, where imports run in circles, and what comes from outside.

## ADDED Requirements

### Requirement: Imports inside a repository
The system SHALL tie each file to the files of the same repository it imports, and count what it imports from outside by name. Python SHALL be read by its own grammar, other languages by the patterns kept as data.

#### Scenario: A relative import
- **WHEN** a Python file imports a module by a relative name
- **THEN** it is tied to the file of that module

#### Scenario: A package from outside
- **WHEN** a file imports a package that is not part of the repository
- **THEN** the package is counted as external and no tie is made

### Requirement: Cycles are found
The system SHALL report groups of files that import each other in a circle.

#### Scenario: Two files
- **WHEN** two files import each other
- **THEN** they are reported as one cycle

### Requirement: Unreadable files do not stop the reading
The system SHALL go on when a file is too large, cannot be read, or does not parse.

#### Scenario: A syntax error
- **WHEN** a Python file does not parse
- **THEN** the other files are read and the command succeeds
