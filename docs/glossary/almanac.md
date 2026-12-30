# Almanac

> The project's rules and the incidents it met, as data that people and BOS both read.

## What it is

An element of BOS. A *ruleset* holds rules, each with a sentence for people and a condition for code; a described case is `allowed`, `ask first`, a `violation`, or unknown. A *chain* holds the events of an incident in their order, what it ended in and what solved it; from the first events, BOS recalls the rest. For people the same incident has a page, and the pages of one topic an article. The project's own rules decide before the universal ones that come with BOS.

## Where

`docs/almanac/`: [how to ask it and add to it](../almanac/README.md). `scripts/check_bos.py` tries the rules on every pull request.

## Relations

Holds the rules of the [[craft-loop]] and what went wrong in it.
