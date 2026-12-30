# Committing and releasing

gitrecon follows the BOS [[craft-loop]].

## Committing

The shortest way, with nothing to write:

```sh
task save          # one commit of everything that changed; the message is written for you
```

The message is made from the list of changed files (`chore: save 12 files (src 5, docs 4,
tests 3)`, the files in the body). Hooks run as for any commit, and autopush pushes it.
`gitrecon save . --dry-run` shows the message without committing.

To word a commit yourself:

```sh
task commit        # commitizen asks, writes a Conventional Commit
```

On every commit the hooks:

- stage everything ([[routine]] `auto_gitaddall_before_commit`),
- sync `metadata.json` into the manifests and lockfiles ([[metadata-sync]]), check them,
  run the tests,
- reject messages that are not Conventional Commits,
- push the branch ([[routine]] `auto_push_after_commit`; never `master`).

Work on a topic branch, never on `development` itself.

## One topic, one pull request

```sh
git switch development && git pull
git switch -c dev-Ann/feat/star-ties        # dev-<name>/<type>/<label>
# work, commit (the hook pushes the branch)
gh pr create --base development              # what changes, how it was checked, Closes #N
```

An issue describes the topic, the pull request solves it. Nothing merges a topic by itself.
`Closes #N` attaches the pull request to its issue (`topics.yml`). Close the issue by hand once the
change is on `master`: the loop merges as a bot, and GitHub left #93 and #118 open although their
commits said `Closes` and had arrived.

Several topics at once can be gathered in an optional stack, `dev/<name>`:

```sh
git push origin development:refs/heads/dev/Ann          # once: the stack starts at development
gh pr create --base dev/Ann                             # each topic goes into it...
gh pr merge 113 --merge                                 # ...and is merged there, oldest first
git merge origin/dev/Ann                                # in the next topic, when it now conflicts
```

The loop opens the cumulative pull request `dev/Ann` → `development` and keeps it a draft while
topics into `dev/Ann` are open. A generated file in conflict
(`resources/openapi/gitrecon.openapi.yaml`) is made again with `task openapi`, never merged by hand.

What was refused - by a check, an alert or a review - is explained in a comment on that pull
request, with a link to where it shows, and corrected through the branch `redrafts`.

## What commitizen is, in short

A commit message here is a small form, and commitizen (`cz`) is the tool that asks it,
checks it and later reads it back:

```
<type>(<scope>): <subject>          feat(cli): add the score command

<body>                              why, in a sentence or two

<footer>                            BREAKING CHANGE: ... / Refs #12
```

| Part | Meaning | Rule |
| --- | --- | --- |
| type | what kind of change | one of `feat fix docs style refactor perf test build ci` (`chore`, `bump`, `revert` also pass the check) |
| scope | which part of the project | optional, one word - **no spaces**, which is why long scopes here are written-with-dashes |
| subject | what changed | imperative, lower case, no full stop |
| body, footer | why; issues; `BREAKING CHANGE: ...` | optional |

What it is for: the *type* decides the next version when a release is cut - `fix`, `refactor`,
`perf` raise the patch, `feat` the minor, a breaking change the major (this project's loop has
its own, calmer policy in `.github/bos.json`) - and the changelog is built from the
subjects.

| Command | Does |
| --- | --- |
| `task commit` (`cz commit`) | asks the form, writes the commit |
| `cz check --message "feat: x"` | says whether a message passes (the `commit-msg` hook does this) |
| `cz commit --dry-run --write-message-to-file FILE` | asks the form and only writes the message to a file |
| `cz bump` | next version, changelog, tag - the loop does this, not you |
| `cz info`, `cz example`, `cz schema` | the explanations you found |

The form is also reachable from code:

```python
from commitizen import factory
from commitizen.config import read_cfg

cz = factory.committer_factory(read_cfg())
cz.questions()            # the form: prefix, scope, subject, body, is_breaking_change, footer
cz.message({"prefix": "feat", "scope": "cli", "subject": "add x", "body": "", "is_breaking_change": False, "footer": ""})
cz.schema_pattern()       # the regular expression `cz check` uses
```

## When the push is refused: merging the remote in

Every release ends with `master` merged back into `development` on GitHub (the version bump
and the changelog). A commit made here before pulling that makes the two versions of
`development` diverge, and the push after the commit is refused.

```sh
task merge:check      # look only: how far apart, would it conflict, in which files
task merge:remote     # do it: fast-forward, or a merge commit when both sides have commits
task test && git push
```

`merge:remote` fetches, tries the merge in memory first, refuses to work over uncommitted
changes, and never pushes or rewrites commits. What it prints at the end is the way back:
`git reset --hard <commit>` (only before pushing).

If both sides changed the same lines it stops with the files listed. Open each, keep what is
right between the `<<<<<<<`, `=======`, `>>>>>>>` marks, then:

```sh
git add <files> && git merge --continue && uv lock && task test
git merge --abort        # or give up: back to exactly where you were
```

Conflicts in `uv.lock` and `package-lock.json` are settled for you (remote side, then
re-locked). The usual real conflict is the `version` line of `pyproject.toml`,
`metadata.json`, `package.json` or `src/gitrecon/__init__.py`: keep the remote (higher) one.

> **Remember!** To avoid it: `task merge:remote` before starting work after a release went
> through the loop.

## Commits made on GitHub's pages

A commit made in the browser carries GitHub's wording, not a Conventional Commit, and then
fails the message check of every pull request it travels in. Saving issue templates from
the repository settings does that ("Update issue templates"); that one wording is allowed
(`allowed_prefixes` in `pyproject.toml`). For anything else edited in the browser, write the
message yourself: `docs: ...`, `ci: ...`.

## The loop

```
dev-<name>/<type>/<label>  ─────────────┐
            └→  dev/<name> (optional)  →  development  →  revision  →  testing  →  releasing  →  master
                                               ↑                                                    │
                                               └────────────────── back-merge ──────────────────────┘
       any stage  →  rejection  →  development
```

Pull requests to the next stage open automatically; `task gh:loop` shows which steps merge
on their own. `development → revision` waits for a person: with many topics merged one after
another, that merge says "this batch is a release" (`automerge.development` in
`.github/bos.json`). Checks: commit messages, metadata sync, the loop as BOS reads it, tests; apart from them GitGuardian scans
every push for secrets (`.github/workflows/gitguardian.yaml`, secret `GITGUARDIAN_API_KEY`).

A loop pull request shows two runs of the checks: the one the loop starts itself (the one
that counts and merges), and one GitHub creates for the pull request event. The second
belongs to the bot, waits for approval ("action required") or ends without jobs - it can be
ignored.

## Updates from bots

```
Dependabot, daily  →  dependabot/...  →  dev/dependabot  →  (Mondays, Jarvis reviews, a person merges)  →  development
                                              ↑ master, daily
```

`loop.feeders` in `.github/bos.json` names the branch, `.github/bos/feeders.py` does the steps, `.github/workflows/bots.yml`
starts them. The weekly pull request says how many alerts the Security tab holds, by severity; what they are about
stays there, because this repository is public.

## The settings, shared with BOS

`.github/bos.json` is written in the format of the [BOS core](https://github.com/Sarverott/blacksmith-organization-system),
so its command reads this project like any other of the workshop:

```sh
task bos -- flow explain             # the loop as BOS sees it
task bos -- flow next development    # where a branch goes
task gh:loop:check                   # compares it with .github/bos/flow.py (also on every pull request)
```

Three keys are known only to `flow.py`, and BOS passes over them: `loop.topics`, `loop.redrafts` and
`versioning.breaking`. `flow.py` still moves the pull requests: `bos flow next-pr` and `automerge` do not start the checks of what they open,
and know nothing of draft stacks and attached issues. Commands of `bos` that write
(`flow next-pr`, `flow bump`, `project seal` ...) are therefore not used here.

`.bos/bos.json` says what this folder is in a workshop: a project, and of which scope.

## Releases

Every pass through `master`: version bump (patch, minor on a breaking change), changelog,
`vX.Y.Z` tag, wheel and sdist attached to a GitHub Release, back-merge PR into
`development`. Don't bump or tag by hand.

`AUTHORS` is refreshed in the middle of a release: after `testing` was merged into
`releasing` and before the pull request to `master` is opened, the loop runs
`gitrecon contributors --ignorelist --format authors`, and commits the file to `releasing`
when it changed (`scripts/delegated/workflow-gh/release/authors.sh`). Who is left out is in
`resources/ignorelist.txt`.
