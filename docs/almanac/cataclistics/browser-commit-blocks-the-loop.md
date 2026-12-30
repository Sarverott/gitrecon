# A commit made in the browser stops the loop

**Topic:** [Workflows and GitHub's API](../solutions/github-workflows.md) · **Chain:** `commit:in-browser → commit:on-master → pull-request:open → checks:commit-message-failed → loop:stopped-unnoticed`

## What happened

A README edited on GitHub's page landed on `master` as "Update README.md". Every later pull request that carried it failed the message check, and the loop stood still for eleven weeks without anybody being told.

## Cause

The check covered every commit of a pull request, also those that were on `master` already and cannot be reworded.

## Solution

A commit that is on master cannot be reworded, so check-commits.sh no longer checks it. On other branches, write a Conventional Commit in the browser too.

## Seen

- #93
- #118
- repaired in #120
