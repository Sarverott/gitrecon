# Proposal

## Why

A dataset of one author's work since 2017 is wanted. Cloning exists; nothing says what such a dataset
holds, how large it is and under which licences. Issue #99.

## What Changes

- `author-catalog USER [PATH]` writes a catalog per kind and a manifest.
- Listings of repositories carry `license`.

Out of scope: cloning into the dataset, publishing it, secret gists and private repositories.

## Capabilities

### New Capabilities
- `author-catalog`: what a dataset of one author's public work holds.

### Modified Capabilities

## Impact

New `sources/github/author.py`; `sources/github/repos.py`; a new command. Writes only into the datasets folder or the given one.
