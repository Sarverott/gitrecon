# Proposal

## Why

How gitrecon behaves towards GitHub - waiting, refusals, reading without a token - is a promise to GitHub as much as to the user, and is written nowhere.

## What Changes

- Nothing in behaviour. `github-access` gets a specification of what holds today, so that the change on top of it (#98) has something to change.

Out of scope: improving what is described. Weak spots are named as they are.

## Capabilities

### New Capabilities
- `github-access`: which credentials go with which request to GitHub, and what happens when they are refused.

### Modified Capabilities

## Impact

Specification only.
