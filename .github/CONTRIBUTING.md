# Contributing to gitrecon

gitrecon explores, maps and labels GitHub activity of users, organizations,
repositories and projects. By taking part you agree to follow our
[Code of Conduct](CODE_OF_CONDUCT.md).

## Setting up

You need:

- [uv](https://docs.astral.sh/uv/) (Python ≥ 3.12, tests, commitizen, metadata sync)
- [Task](https://taskfile.dev)
- Node.js (22.18 or newer) and npm, for the git hooks (husky) and the `bos` command
- optional: [Ollama](https://ollama.com) for `gitrecon digest`, an `XAI_API_KEY` for `gitrecon posts`,
  and a Hugging Face login (`uv run hf auth login`) to push the map dataset

```sh
git clone https://github.com/Sarverott/gitrecon.git
cd gitrecon && task install
```

`task --list` shows every task. The most used:

| Task | What it does |
| --- | --- |
| `task test` | Offline test suite + metadata sync check |
| `task lint` | Lints workflows (actionlint) and delegated shell scripts (shellcheck) |
| `task recon -- …` | Runs the CLI, e.g. `task recon -- stars sarverott` |
| `task map:refresh` | Pulls the map dataset, harvests gist links, writes findings into it |
| `task gh:loop` | Shows how the craft loop in `.github/bos.json` resolves |
| `task bos -- flow explain` | The same settings as [BOS](https://github.com/Sarverott/blacksmith-organization-system) reads them; `task gh:loop:check` compares the two |
| `task commit` | Commits with commitizen |

## Making a change

1. **One topic, one issue, one branch, one pull request.** Find or open the issue, then
   branch from `development` as `dev-<your-name>/<type>/<label>`, for example
   `dev-Ann/feat/star-ties`. The type is that of Conventional Commits (below).
2. **Write in English**: code, comments and documentation. In issues and
   discussions, Polish and English are both welcome.
3. **Keep tests offline.** `tests/conftest.py` fails any test that makes a real
   HTTP request; use `FakeSession` / `FakeResponse` instead.
4. **Commit with `task commit`.** It writes a
   [Conventional Commits](https://www.conventionalcommits.org) message, such as
   `feat(stars): list starred repositories` or `fix: keep etag between polls`.
   These messages build the changelog and decide the next version.
5. **Push, and open a pull request into `development`.** Say what changes, how you
   checked it, and which issue it solves: `Closes #N` attaches the two to each other
   (`topics.yml` does it; look for the pull request under *Development* in the issue). Close the
   issue by hand once the change is on `master`: the loop merges as a bot, and GitHub did not
   close issues then.

### When one topic needs another, or many go together

- **A topic on top of a topic**: branch from it, and make it the base of your pull
  request. When the lower one is merged, change the base to `development`.
- **A stack** (optional): `dev/<your-name>` gathers several of your topics. Their pull requests
  then go into that branch instead of `development`, and are **merged one by one, oldest first**.
  When a merge brings a conflict to the next one, merge `dev/<your-name>` into that topic and
  solve it there. The loop opens one cumulative pull request for the stack: a formality, kept a
  **draft while any topic into it is open**, and ready after the last.
- Choose one way per topic: into `development` alone, or through a stack. Merging a stack that
  holds topics still open elsewhere makes their pull requests pointless.

### When something is refused

A failed check, a security alert or a review that asks for more than a small correction:

1. **Say why**, as a comment on the pull request that was refused, with a link to where it can be
   seen: the failed run, the alert, the line.
2. **Correct it on the branch `redrafts`**, started from `development` (or moved forward to it),
   and open a pull request into `development` that refers to the refused one.
3. After the merge the branch is removed, or moved forward for the next time.

A correction that belongs to one open topic stays in that topic. What was new about the failure goes to the
[almanac](../docs/almanac/README.md), so that the next one is recognised.

### Updates from bots

Dependabot looks every day. Its pull requests are gathered in `dev/dependabot`, where each merges once its checks pass.
On Mondays one pull request brings them to `development`: Jarvis (GitHub Copilot) reviews it, a person merges it. To
have it sooner: *Actions > Bots' Updates > Run workflow > adopt*. When `dev/dependabot` no longer merges with `master`
or `development`, the run fails and says so; that conflict is for a person.

### What the hooks do

On every commit, husky runs:

- **pre-commit**: copies the shared project info (name, version, description,
  authors, tags) from `metadata.json` into `package.json`, `pyproject.toml` and
  the lockfiles, checks they match, and runs the tests. Edit that info **only in
  `metadata.json`**, and never change the version by hand.
  It also formats the staged Python files with `ruff` (`task format` does it for all).
- **commit-msg**: rejects messages that don't follow Conventional Commits.
- **post-commit**: the push routine (below).

**Routines** are switched in `.husky/bos.config.json`; `task hooks:routines` shows them.

- **`auto_gitaddall_before_commit`**: stage everything before committing.
- **`auto_push_after_commit`**: push the branch after each commit (never
  `master`, a detached HEAD, or mid-rebase/merge/cherry-pick commits).

## The craft loop

```
dev-<name>/<type>/<label>  ─────────────┐
            └→  dev/<name> (optional)  →  development  →  revision  →  testing  →  releasing  →  master
                                               ↑                                                    │
                                               └────────────────── back-merge ──────────────────────┘
       any stage  →  rejection  →  development
       refused, with the reason written down  →  redrafts  →  development
```

- `master` is the canon, `development` the sum of merged topics. Nobody commits to either directly.
- `development → revision` is merged by a person, when a batch is ready to be released. The
  steps after it merge by themselves when their checks pass.
- `.github/bos.json` defines the loop, in the format of BOS: branches, directions, which PRs
  open automatically and which steps merge on their own
  (`python3 .github/bos/flow.py explain`).
- The checks are: commit messages, metadata sync, the loop as BOS reads it, and the unit tests.
- **The workflows stay short.** Every step calls a task, `task ci:<name>`; the tasks and their scripts live in
  `scripts/delegated/workflow-gh/`, are shared by all workflows and run locally too.

## Releases

Every pass through `master` is a release, made by CI:

1. The version is bumped once per loop: patch normally, minor on a breaking
   change (`feat!: …` or a `BREAKING CHANGE:` footer).
2. `metadata.json`, the manifests, `src/gitrecon/__init__.py` and `CHANGELOG.md`
   are updated, then a `bump: …` commit and a `vX.Y.Z` tag go to `master`.
3. The wheel and sdist are built and attached to a GitHub Release.
4. The back-merge PR `master → development` opens.

Don't run `task bump` yourself, and don't push version tags; CI does both.

## Data and responsibility

gitrecon reads public data only. Respect GitHub's rate limits and Acceptable
Use Policies; focus on organizations, repositories and ecosystem patterns, not
on profiling private individuals. Generated posts are drafts: a person reviews
them before anything is published.

Security problems should go privately to **sett@sarverott.com**, not to a public issue.

## License

gitrecon is licensed under [MIT](../LICENSE).
