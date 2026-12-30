# The interface document is behind the commands

**Topic:** [Tests and Python](../solutions/tests-and-python.md) · **Chain:** `command:changed → tests:openapi-failed`

## What happened

`tests/test_openapi.py` fails after a command, an option or a task changed, or after two topics that did so were merged.

## Cause

The document is generated from the commands and the Taskfile, and has to be made again.

## Solution

`task openapi` makes the document again. A merge conflict in it is solved the same way, never by hand.

## Seen

- the topics of #126, each after the one before it was merged
