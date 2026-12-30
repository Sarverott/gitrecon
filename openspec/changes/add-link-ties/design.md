# Design

## Decisions

- **Code is code, markup and configuration; text is prose**, by the kinds of `resources/languages.yml`.
  Comments count as code: they sit beside what they explain.
- **Data files and lockfiles are not read.** A lockfile names thousands of repositories nobody chose to
  mention. Alternative: a kind of its own for them. Rejected: they are the dependencies already listed.
- **One entry per repository, letter case aside**, under the firmer kind, spelled as code spells it.
- **No repetition of firmer ties** where they carry an address (fork, git). A registry package cannot be
  matched to its repository without asking the registry, so such a repository may appear twice.

## Risks

Tests full of made-up addresses count as code. gitrecon itself is the worst case; the place
(`file:line`) given with every tie lets a reader judge.
