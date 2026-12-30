# The push after a commit is refused

**Topic:** [Branches and pull requests](../solutions/branches.md) · **Chain:** `branch:from-origin-development → commit → hook:push → push:refused`

## What happened

The hook reported "push of dev-Cleo/feat/bos-settings failed"; the commit was there, the branch on GitHub was not.

## Cause

`git switch -c NAME origin/development` makes the new branch track `development`, and a plain `git push` refuses when the names differ.

## Solution

A branch cut from origin/development tracks it, and a plain git push then refuses because the names differ. Cut it with `git switch --no-track -c NAME origin/development`, or push once with `git push -u origin HEAD`.

## Seen

- #140
