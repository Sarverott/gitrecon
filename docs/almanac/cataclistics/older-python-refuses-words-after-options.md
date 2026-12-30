# Tests pass here and fail on GitHub

**Topic:** [Tests and Python](../solutions/tests-and-python.md) · **Chain:** `command:optional-positional → tests:pass-locally → checks:tests-failed`

## What happened

A command that takes an optional folder after its options worked locally and failed in the checks.

## Cause

The checks run Python 3.12.3; argparse before 3.12.7 refuses such words after options.

## Solution

argparse before Python 3.12.7 refuses such words after options: the command sets rest= in its parser defaults. Try with `uv run --python 3.12.3 --isolated --no-default-groups --group test pytest`.

## Seen

- AGENTS.md, CI facts
- b84b64e
