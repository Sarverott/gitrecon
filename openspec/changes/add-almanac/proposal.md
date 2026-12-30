# Proposal

## Why

BOS judges a described case by an almanac of rules, and recalls incidents met before. Its universal rules say the
opposite of ours in two places, and our incidents are spread over scrapnotes and pull requests. Issue #139.

## What Changes

- `docs/almanac/rulesets/gitrecon.json`: the roles and rules of this project, before the universal ones.
- `docs/almanac/patterning/`: the incidents met here.
- The pull request check tries described cases against the rules.

Out of scope: moving old scrapnotes; the sections BOS does not read yet (roles, scenarios, simulations); hooks that
judge an action before it happens.

## Capabilities

### New Capabilities
- `project-almanac`: rules and incidents of the project as data, and the answers they give.

### Modified Capabilities

## Impact

`docs/almanac/`, `scripts/check_bos.py`, the documentation.
