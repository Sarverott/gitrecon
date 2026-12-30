# Proposal

## Why

`relations REPOSITORY` lists what a repository holds on to, firmest first. Stars were given their
place in that order - after every dependency - and never read. Issue #94.

## What Changes

- `relations REPOSITORY --stars [N]` adds what the repository's owner starred and who starred the repository.
- Without the option nothing changes, output shapes included.

Out of scope: overlap between people, profiles of stargazers, stars in the map dataset.

## Capabilities

### New Capabilities
- `outward-ties`: what one repository holds on to outside itself, in the order of how firmly it holds.

### Modified Capabilities

## Impact

`sources/github/stars.py`, `code/ties/relations.py`, the `relations` command. One to a few more GitHub requests, only when asked.
