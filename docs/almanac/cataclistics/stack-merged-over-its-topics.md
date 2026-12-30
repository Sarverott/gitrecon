# The stack was merged and its topics became pointless

**Topic:** [Branches and pull requests](../solutions/branches.md) · **Chain:** `topics:open → stack:holds-every-topic → stack:merged → topics:pointless`

## What happened

A cumulative pull request held every topic from the start. Merging it left the topics' own pull requests empty.

## Cause

Two ways in were open at once: each topic alone, and all of them together.

## Solution

Topics are merged into dev/<name> one by one, oldest first. The cumulative pull request is a draft while any of them is open (flow.py stack).

## Seen

- first form of #126
