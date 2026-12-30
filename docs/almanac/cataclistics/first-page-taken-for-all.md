# Four alerts reported, eleven were open

**Topic:** [Workflows and GitHub's API](../solutions/github-workflows.md) · **Chain:** `api:list → api:first-page → report:wrong-number`

## What happened

A list from GitHub's API was counted and reported. It was the first page only, with closed alerts among the open ones.

## Cause

Lists come in pages of 30, unless all pages are asked for.

## Solution

Ask with `gh api --paginate` and with the filter in the address (`?state=open&per_page=100`), not afterwards.

## Seen

- 2026-12-30, corrected the same day
