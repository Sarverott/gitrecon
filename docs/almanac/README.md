# Almanac

What was learnt here about working on this project, as data: people read it, and so does
[BOS](https://github.com/Sarverott/blacksmith-organization-system).

| Part | Holds | Read by |
| --- | --- | --- |
| `cataclistics/` | a page per incident: what happened, cause, solution, where it was seen | people |
| `solutions/` | an article per topic: what to know before touching it, and its incidents | people |
| `patterning/` | each incident as a chain of events up to the one where it broke | people, BOS |
| `rulesets/` | who is who, and the rules of `AGENTS.md` that code can judge | people, BOS |

Start with a topic: [workflows and GitHub's API](solutions/github-workflows.md) ·
[branches and pull requests](solutions/branches.md) · [tests and Python](solutions/tests-and-python.md)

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

**An incident** - once it is solved. Its page in `cataclistics/<id>.md`, a line in the article of its topic, and a chain in `patterning/`: `events` in the order they happened (`thing:what-happened`),
the `cataclysm` it ended in, the `solution`, and `seen`: the issue, pull request or commit where it can be looked at.
Only what really happened; use an event's existing name when there is one, that is how chains are recognised. `tests/test_almanac.py` checks that the three point at each other.

**A rule** - when `AGENTS.md` gets one that code can judge. `scripts/check_bos.py` tries described cases against the
rules on every pull request; add yours to its `CASES`.
