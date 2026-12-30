# An issue stays open after "Closes #N"

**Topic:** [Branches and pull requests](../solutions/branches.md) · **Chain:** `pull-request:closes-issue → pull-request:merged-by-bot → master:released → issue:still-open`

## What happened

Issues #94 to #103 were still open after their release.

## Cause

The loop's bot made the merge into `master`, and GitHub closed nothing then.

## Solution

The loop merges as a bot and GitHub closed nothing then: issues are closed by hand after the release.

## Seen

- #94 to #103, v0.8.7
