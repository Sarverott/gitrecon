# gh cannot merge a stacked pull request

**Topic:** [Branches and pull requests](../solutions/branches.md) · **Chain:** `pull-request:stacked → merge:refused`

## What happened

`gh pr merge` refused #126.

## Cause

GitHub held it as part of a stack; those are merged asynchronously.

## Solution

gh pr merge cannot merge a pull request GitHub holds as part of a stack; its asynchronous merge can (PUT /repos/{owner}/{repo}/pulls/{number}/merge-async).

## Seen

- #126
