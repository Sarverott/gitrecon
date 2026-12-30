# Proposal

## Why

BOS reads a project's craft loop from `.github/bos.json`. This project kept its own format in
`.github/bos.config.json`, so BOS answered with its default loop, which merges other steps by itself than the
loop here does. Issue #138.

## What Changes

- The settings move to `.github/bos.json`, in the format of the BOS core. The loop behaves as before.
- The `bos` command comes with the project (`task bos`).
- A check on every pull request compares BOS's reading with that of `flow.py`.
- `.bos/bos.json` describes the project as an element of a workshop.

Out of scope: `bos flow` instead of `flow.py`; the routines in `.husky/bos.config.json`, for which BOS has no
section; Dependabot, which the owner has yet to decide.

## Capabilities

### New Capabilities
- `craft-loop-settings`: where the loop is described, and that everything reading it agrees.

### Modified Capabilities

## Impact

`.github/bos.json`, `.github/bos/flow.py`, `scripts/check_bos.py`, `pr-checks.yml`, the npm manifest.
