# The checks read files from before the merge

**Topic:** [Workflows and GitHub's API](../solutions/github-workflows.md) · **Chain:** `pull-request:open → base:moved → checks:started → checks:file-missing`

## What happened

Checks failed with "check-commits.sh: No such file or directory", although the file was there.

## Cause

GitHub remakes a pull request's test merge some seconds after its base moved. Until then the old one is served.

## Solution

GitHub makes refs/pull/N/merge again some seconds after the base moves. resolve-pr.sh waits for a test merge whose parents are the current base and head.

## Seen

- #112
- #106
- #107
- repaired in #131
