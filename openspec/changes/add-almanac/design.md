# Design

- **`AGENTS.md` stays the source.** The ruleset repeats only what code can judge, each rule naming where it comes from.
- **Cases, not a comparison of texts.** Whether a rule still says what `AGENTS.md` says cannot be compared by code; the
  answer to "Cleo pushes development" can. It also notices when an update of `bos` changes a universal rule.
- **Chains instead of a page per incident.** BOS reads chains and recalls them by events. A page can still be
  added for an incident that needs one.
- **Only what happened.** Every chain names the issue, pull request or commit where it was seen.
