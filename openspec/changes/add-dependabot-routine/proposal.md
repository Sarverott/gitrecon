# Proposal

## Why

Updates and security alerts were handled in rounds by hand. The owner asked for a routine: a daily look at `master`,
gathered in `dev/dependabot`, one weekly pull request to `development` reviewed by Jarvis (GitHub Copilot). Issue #148.

## What Changes

- Dependabot looks daily and targets `dev/dependabot`; security updates against `master` are turned there.
- They merge there once checked. The branch follows `master` daily.
- Weekly pull request to `development`, a review requested, alerts in numbers.
- Instructions and two skills for Jarvis.

Out of scope: Copilot's coding agent opening pull requests of its own; merging the weekly one by itself.

## Capabilities

### New Capabilities
- `bot-updates`: how updates proposed by bots reach the project, and who looks at them.

### Modified Capabilities

## Impact

`.github/`: `dependabot.yml`, `bos.json`, `bos/feeders.py`, `bos/security.py`, `workflows/bots.yml`, Copilot's files.
