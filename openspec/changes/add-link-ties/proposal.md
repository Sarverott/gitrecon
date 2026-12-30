# Proposal

## Why

The weakest outward tie was named but not built: a repository that only mentions another, in code
first, then in text. Issue #95.

## What Changes

- `relations REPOSITORY --links` adds the repositories mentioned in code, then those mentioned only in text.
- Without the option nothing changes, output shapes included.

Out of scope: links to anything but repositories, places other than GitHub, whether a link is alive.

## Capabilities

### New Capabilities
- `outward-ties`: what one repository holds on to outside itself, in the order of how firmly it holds.

### Modified Capabilities

## Impact

New `code/ties/mentions.py`; `code/ties/relations.py`, the `relations` command. No network requests.
