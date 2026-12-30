"""Bots' updates on their way in ("feeders" in .github/bos.json): gathered in one branch, brought on once a week.

Commands (run from the repository root, inside GitHub Actions with GH_TOKEN set):
  take PR          turn a bot's pull request to its gathering branch, and start its checks (they merge it)
  follow BRANCH    bring master into the gathering branch; make the branch if it is missing
  adopt BRANCH     open the weekly pull request into development, ask Jarvis for a review, start its checks

Everything goes through GitHub's API: nothing of a bot's branch is checked out or run here.
"""

import os
import subprocess
import sys

import flow
import security


def attempt(*args):
    """A gh command that may be refused: whether it worked, and what it said."""
    done = subprocess.run(["gh", *args], text=True, capture_output=True, check=False)
    return done.returncode == 0, (done.stdout + done.stderr).strip()


def merge(repo, base, head):
    """Merge one branch into another on GitHub; nothing happens when there is nothing new."""
    worked, said = attempt(
        "api",
        f"repos/{repo}/merges",
        "-f",
        f"base={base}",
        "-f",
        f"head={head}",
        "-f",
        f"commit_message=Merge branch '{head}' into {base}",
    )
    if not worked:
        raise SystemExit(
            f"::error::{head} does not merge into {base}, a person has to do it: {said}"
        )
    print(f"{base} holds {head}")


def cmd_take(number):
    config = flow.load_config()
    pr = flow.gh_json(
        "pr", "view", str(number), "--json", "state,baseRefName,headRefName,isCrossRepository"
    )
    bot = flow.feeder(config, pr["headRefName"])
    if not bot or pr["isCrossRepository"] or pr["state"] != "OPEN":
        print(f"PR #{number} is not an open pull request of a bot of ours, nothing to do.")
        return
    if pr["baseRefName"] != bot["into"]:
        flow.run("gh", "pr", "edit", str(number), "--base", bot["into"])
        print(f"PR #{number} turned from {pr['baseRefName']} to {bot['into']}")
    # the token of a run started by Dependabot can only read: the checks that may merge are started here
    flow.dispatch(flow.CHECKS_WORKFLOW, bot["into"], pr=number)


def cmd_follow(branch):
    repo = os.environ["GITHUB_REPOSITORY"]
    exists, _ = attempt("api", f"repos/{repo}/branches/{branch}")
    if exists:
        merge(repo, branch, flow.RELEASE_BRANCH)
        return
    sha = flow.gh_json("api", f"repos/{repo}/commits/{flow.RELEASE_BRANCH}")["sha"]
    flow.run(
        "gh", "api", f"repos/{repo}/git/refs", "-f", f"ref=refs/heads/{branch}", "-f", f"sha={sha}"
    )
    print(f"{branch} made from {flow.RELEASE_BRANCH}")


def description(repo, updates):
    return "\n".join(
        [
            "### The week's updates",
            "",
            "Gathered by Dependabot, each merged into `dev/dependabot` after its checks. A person merges this.",
            "",
            *[f"- {title}" for title in updates],
            "",
            "### Security tab",
            "",
            *security.summary(repo),
            "",
            "Jarvis (GitHub Copilot) is asked for a review, with the skills `blue-team-dependencies` and `red-team-pipeline`.",
        ]
    )


def cmd_adopt(branch):
    config, repo = flow.load_config(), os.environ["GITHUB_REPOSITORY"]
    target = flow.primary_target(config, branch)
    merge(repo, branch, target)
    if not flow.gh_json("api", f"repos/{repo}/compare/{target}...{branch}")["files"]:
        print(f"{branch} changes nothing in {target}: no pull request this week.")
        return
    commits = flow.gh_json("api", f"repos/{repo}/compare/{target}...{branch}")["commits"]
    updates = [c["commit"]["message"].splitlines()[0] for c in commits if len(c["parents"]) == 1]
    body = description(repo, updates)
    waiting = flow.gh_json(
        "pr", "list", "--head", branch, "--base", target, "--state", "open", "--json", "number"
    )
    if waiting:
        number = waiting[0]["number"]
        flow.run("gh", "pr", "edit", str(number), "--body", body)
    else:
        url = flow.run(
            "gh",
            "pr",
            "create",
            "--base",
            target,
            "--head",
            branch,
            "--title",
            "build(deps): the week's updates from Dependabot",
            "--body",
            body,
        )
        number = int(url.rstrip("/").rsplit("/", 1)[-1])
    print(f"PR #{number} {branch} → {target}")
    # `gh pr edit --add-reviewer @copilot` says yes even when nobody was asked; this endpoint tells the truth
    asked, said = attempt("api", "-X", "POST", f"repos/{repo}/pulls/{number}/copilot-code-review")
    print(
        "Jarvis is asked for a review"
        if asked
        else f"::warning::Jarvis could not be asked for a review: {said}"
    )
    flow.dispatch(flow.CHECKS_WORKFLOW, branch, pr=number)


def main():
    commands = {"take": cmd_take, "follow": cmd_follow, "adopt": cmd_adopt}
    if len(sys.argv) != 3 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]](sys.argv[2])


if __name__ == "__main__":
    main()
