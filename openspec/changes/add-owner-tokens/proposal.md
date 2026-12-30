# Proposal

## Why

One token serves every request. An organization that refuses classic tokens is read anonymously, and
what only a token shows - the upstreams of its forks - stays unknown. A fine-grained token covers a
single owner, so it can only stand beside the general one. Issue #98.

## What Changes

- `GITHUB_TOKEN__<OWNER>` holds a token used only for requests about that owner.
- `status` names the owners that have one.
- Without such a variable nothing changes.

Out of scope: creating tokens, GitHub App tokens, moving secrets out of the forge `.env`.

## Capabilities

### New Capabilities
- `github-access`: which credentials go with which request to GitHub, and what happens when they are refused.

### Modified Capabilities

## Impact

`config.py`, `sources/github/api.py`, `mapping/activity/network.py`, the `status` command.
