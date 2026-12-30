# Proposal

## Why

The network around a user is drawn but nothing is computed on it. The first network note asked for
four things: what everything hangs on, who belongs together, how two accounts are connected, how it
grew. Issue #97.

## What Changes

- `network USER --analyze`: centrality, communities, growth per year, in the summary and in `--json`.
- `network USER --path-to NAME`: the shortest connection to another account or repository.
- Without the options nothing changes, output shapes included.

Out of scope: ranking or profiling people; other relations than those collected today.

## Capabilities

### New Capabilities
- `network-analysis`: statements computed on the collected network of a user.

### Modified Capabilities

## Impact

New `mapping/activity/measure.py`; the `network` command. No additional requests; networkx is in the core already.
