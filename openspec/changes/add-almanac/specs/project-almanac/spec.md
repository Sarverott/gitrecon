# Spec Delta

## Purpose

What the project allows, and what went wrong in it before, can be asked by people and by programs.

## ADDED Requirements

### Requirement: The project's rules decide first
A case described to BOS inside the project SHALL be judged by the project's rules before the universal ones.

#### Scenario: Where the two differ
- **WHEN** `bos almanac judge "Cleo opens a pull request"` runs in the project
- **THEN** the answer is allowed, although the universal rule says violation

### Requirement: Answers do not change unnoticed
Pull request checks MUST fail when a described case gets another verdict than the expected one.

#### Scenario: A rule is loosened by mistake
- **WHEN** the rule about `development` is removed
- **THEN** the check fails and names the case "Cleo pushes development"

### Requirement: Incidents can be looked up
Every incident SHALL hold its events in order, the one it ended in, what solved it, and where it was seen.

#### Scenario: A situation met again
- **WHEN** `bos almanac recall base:moved,checks:started` runs in the project
- **THEN** it names the incident of the stale test merge and its solution
