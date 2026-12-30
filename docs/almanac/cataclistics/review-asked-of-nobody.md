# A review was asked for, and nobody was asked

**Topic:** [Workflows and GitHub's API](../solutions/github-workflows.md) · **Chain:** `pull-request:open → review:requested → review:nobody-asked`

## What happened

`gh pr edit --add-reviewer @copilot` ended well; the pull request had no reviewer.

## Cause

The account has no Copilot licence with code review, and that command does not say so.

## Solution

Ask through POST /repos/{owner}/{repo}/pulls/{number}/copilot-code-review: it answers 422 and says why. After asking for something, look whether it is there.

## Seen

- #156
