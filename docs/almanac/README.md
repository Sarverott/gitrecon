# Almanac

What was learnt here about working on this project, as data: people read it, and so does
[BOS](https://github.com/Sarverott/blacksmith-organization-system).

| Folder | Holds |
| --- | --- |
| [`rulesets/gitrecon.json`](rulesets/gitrecon.json) | who is who, and the rules of `AGENTS.md` that code can judge |
| [`patterning/craft-loop.json`](patterning/craft-loop.json) | incidents of the [[craft-loop]]: branches, pull requests, checks |
| [`patterning/tests-and-tools.json`](patterning/tests-and-tools.json) | incidents with tests, Python and tools |

## Asking it

```sh
task bos -- almanac judge "Cleo pushes development"           # allowed, ask first, violation - or unknown: ask
task bos -- almanac recall base:moved,checks:started          # met before? what came next, what solved it
task bos -- almanac rules                                     # every rule, ours first
```

The first rule that fits decides, and ours come before the universal ones. We differ from BOS in two places:

| Question | BOS | Here |
| --- | --- | --- |
| May an agent open a pull request? | no, a workflow does | yes, one per issue |
| May an agent push `development`? | yes | no, it moves by pull requests |

## Adding to it

**An incident** - once it is solved. A chain in `patterning/`: `events` in the order they happened (`thing:what-happened`),
the `cataclysm` it ended in, the `solution`, and `seen`: the issue, pull request or commit where it can be looked at.
Only what really happened; use an event's existing name when there is one, that is how chains are recognised.

**A rule** - when `AGENTS.md` gets one that code can judge. `scripts/check_bos.py` tries described cases against the
rules on every pull request; add yours to its `CASES`.
