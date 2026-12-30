# Proposal

## Why

`imports` resolves languages that name files. Go, Rust and Java name modules, crates and packages, and
were counted as not read at all. Issue #96.

## What Changes

- `imports` reads Go, Rust and Java; `analyze` and the output shapes stay as they are.

Out of scope: build tags, macros, conditional compilation, Kotlin.

## Capabilities

### New Capabilities
- `file-imports`: which file of a repository uses which, and what comes from outside.

### Modified Capabilities

## Impact

New `code/captor/modules.py`; `code/captor/imports.py`. Repositories in these languages get more files and edges.
