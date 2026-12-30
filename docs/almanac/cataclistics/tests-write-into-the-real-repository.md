# A test commits into the real repository

**Topic:** [Tests and Python](../solutions/tests-and-python.md) · **Chain:** `worktree:linked → commit → hook:tests → git:environment-inherited → repository:foreign-commits`

## What happened

Run by a hook in a linked worktree, a test put its commit "feat: x" on top of the branch. It was reproduced in a throwaway clone.

## Cause

Git hands `GIT_DIR` and `GIT_INDEX_FILE` to its hooks, and everything they start inherits them.

## Solution

In a linked worktree git gives its hooks GIT_DIR and GIT_INDEX_FILE, and a test that runs git inherits them. tests/conftest.py removes them.

## Seen

- #103, reproduced in a throwaway clone
- repaired in #106
