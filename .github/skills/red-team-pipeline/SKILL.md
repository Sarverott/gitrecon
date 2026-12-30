---
name: red-team-pipeline
description: Attacker's reading of this repository's own workflows, actions, scripts, Dockerfile and release - how would somebody get code or a token out of it. Use when one of them changes, and on the weekly pull request when an action moves. Reading only, this repository only.
---

# Red team: how would I get in

Think as the attacker, act as the reviewer. This is a reading of **our own** files. Nothing is executed against
GitHub or anybody's system, no payload is tried, no token is printed. A finding describes the way in and closes it.

## What is worth stealing

- the `GITHUB_TOKEN` of jobs that can write (`contents: write`, `actions: write`): it can put code on `master`
- `GITGUARDIAN_API_KEY`
- the release: wheel, sdist, tag. Whoever changes these reaches the users

## Ways in

1. **Text becomes code.** `${{ github.event... }}`, `github.head_ref`, titles, bodies, branch names, commit messages
   inside a `run:`. They belong in `env:` and in quotes. A branch name can hold `$(...)`.
2. **`pull_request_target` and `workflow_run`.** Their token can write. They must never check out, build or run
   anything of the pull request. `bots.yml` uses the first and checks out our own default branch only: keep it so.
3. **More rights than needed.** Permissions at the job, not the workflow; `contents: read` unless a step writes.
4. **Actions that can move.** A tag can be pointed at other code, a commit cannot. Third-party actions first.
   When an action moves, compare what the new version does with what the old one did.
5. **What one job leaves for another.** Artifacts, caches, `$GITHUB_ENV`, `$GITHUB_OUTPUT`: could a pull request
   write what a job with more rights reads later?
6. **The loop itself.** `flow.py automerge` merges by branch name. Can a fork, or a branch named like a bot's or a
   station, get a merge it should not? Forks are refused by `isCrossRepository`.
7. **Agents as a way in.** Instructions hidden in an issue, a package's changelog, a skill or an `AGENTS.md` of a
   cloned repository. A change to `.github/skills/`, `copilot-instructions.md` or `AGENTS.md` is a change of code.
8. **Secrets in logs.** `set -x`, `echo` of an environment, a URL with a token in it.

## A finding

Who can do it (anybody, a contributor, a compromised package) -> what they write, and where -> what runs, with which
rights -> what they get -> the smallest change that ends it. A way in that needs the owner's own account is no finding.

An unsolved way in is not described in public: say that there is one, and where the details went (a private security
advisory).

---

Adapted for reviewing this repository from *offensive-cicd-pipeline* of
[SnailSploit/Claude-Red](https://github.com/SnailSploit/Claude-Red) (commit 6196ba7, MIT, Copyright (c) 2024-2025
SnailSploit / Kai Aizen; see `../LICENSES.md`). Its payloads and its steps for moving on through foreign systems were left out.
