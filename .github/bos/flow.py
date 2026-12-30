"""BOS craft loop: pull requests, auto-merge and version bumps driven by .github/bos.json.

Commands (run from the repository root, inside GitHub Actions with GH_TOKEN set):
  explain              print how the config resolves (safe to run locally)
  next-pr BRANCH       open the PR from BRANCH to its next stage, then start its checks
  automerge PR         merge PR if its direction allows it, then start the next step
  bump                 bump version, changelog and tag for a release on master
  stack BRANCH         the cumulative PR of dev/<name>: a draft while topics into it are open, ready after the last
  link PR              attach PR to the issues its text closes ("Closes #N"), which GitHub does for master only

Events made with the default GITHUB_TOKEN don't start other workflows, except
workflow_dispatch. So every step starts the next one explicitly with `gh workflow run`.

The settings are in the format of the BOS core, which reads the same file (`task bos -- flow explain`);
scripts/check_bos.py compares the two readings. Three keys are known only here: loop.topics,
loop.redrafts and versioning.breaking.
"""

import json
import os
import re
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path

CONFIG = Path(".github/bos.json")
CHECKS_WORKFLOW = "pr-checks.yml"
FLOW_WORKFLOW = "bos-flow.yml"
RELEASE_WORKFLOW = "release.yml"
RELEASE_BRANCH = "master"

# Work branches live outside the canonical loop and are never auto-merged ("loop" in the config):
#   topics        dev-<name>/<type>/<label>  one issue, one pull request - opened by its author, who describes it
#   contributors  dev/<name>                 optional: a contributor's topics stacked - the loop opens its one PR
#   redrafts      redrafts                   corrections of what was refused - opened by whoever explains the refusal
TOPICS, CONTRIBUTORS, REDRAFTS = "topics", "contributors", "redrafts"
WORK_KINDS = (TOPICS, CONTRIBUTORS, REDRAFTS)

CLOSES = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+#(\d+)", re.IGNORECASE)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
BREAKING = re.compile(r"^\w+(\([^)]*\))?!:|^BREAKING[ -]CHANGE:", re.MULTILINE)


def load_config():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    loop = config["loop"]
    named = [
        *loop["directions"],
        *(n for targets in loop["directions"].values() for n in targets),
        *loop["automerge"],
    ]
    for name in named:
        if name not in loop["stations"]:
            raise SystemExit(f"{CONFIG}: '{name}' is not a station")
    for station in loop["stations"]:
        if work_kind(config, station):
            raise SystemExit(f"{CONFIG}: '{station}' is both a station and a work branch")
    if loop["release"] != RELEASE_BRANCH:
        raise SystemExit(
            f"{CONFIG}: releases are made on {RELEASE_BRANCH} (release.yml), not on '{loop['release']}'"
        )
    return config


def work_kind(config, branch):
    """``topics``, ``contributors``, ``redrafts``, or None for a branch of the loop itself (or an unknown one)."""
    for kind in WORK_KINDS:
        if fnmatchcase(branch, config["loop"].get(kind, {}).get("pattern", "")):
            return kind
    return None


def feeder(config, branch):
    """The entry of "feeders" for a branch that a bot opened (dependabot/...), or None."""
    return next((f for f in config["loop"]["feeders"] if fnmatchcase(branch, f["pattern"])), None)


def gathers(config, branch):
    """Whether bots' updates are gathered in this branch: it goes on once a week (feeders.py), not on every push."""
    return any(f["into"] == branch for f in config["loop"]["feeders"])


def primary_target(config, branch):
    """The forward stage of a branch: the first of its directions."""
    if bot := feeder(config, branch):
        return bot["into"]
    if kind := work_kind(config, branch):
        return config["loop"][kind]["into"]
    targets = config["loop"]["directions"].get(branch, [])
    return targets[0] if targets else None


def automerge_allowed(config, source, target):
    """Only the forward step of a station or of a bot's branch merges by itself, and only where "automerge" says so."""
    if bot := feeder(config, source):
        return bot["automerge"] and target == bot["into"]
    if work_kind(config, source) or target != primary_target(config, source):
        return False
    return config["loop"]["automerge"].get(source, False)


def run(*args, capture=True):
    result = subprocess.run(args, check=True, text=True, capture_output=capture)
    return result.stdout.strip() if capture else ""


def gh_json(*args):
    return json.loads(run("gh", *args))


def dispatch(workflow, ref, **inputs):
    fields = [f"--field={k}={v}" for k, v in inputs.items()]
    run("gh", "workflow", "run", workflow, f"--ref={ref}", *fields)
    print(f"started {workflow} on {ref} {inputs}")


def output(name, value):
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"{name}={value}\n")


def worth_proposing(repo, source, target):
    """Skip PRs that would only carry merge commits and version bumps back and forth.

    The way back from master is the exception: it carries the release bump to development.
    """
    compare = gh_json("api", f"repos/{repo}/compare/{target}...{source}")
    if compare["ahead_by"] == 0:
        return False
    if source == RELEASE_BRANCH:
        return True
    return any(
        len(c["parents"]) == 1 and not c["commit"]["message"].startswith("bump:")
        for c in compare["commits"]
    )


def cmd_next_pr(branch):
    config = load_config()
    repo = os.environ["GITHUB_REPOSITORY"]
    if not config["loop"]["autocreate"]:
        print("autocreate is off, nothing to do.")
        return
    if gathers(config, branch):
        print(
            f"{branch} gathers bots' updates: its pull request is opened once a week, nothing to do."
        )
        return
    kind = work_kind(config, branch)
    if kind in (TOPICS, REDRAFTS):
        print(
            f"{branch} ({kind}): its author opens the pull request and names the issue, nothing to do."
        )
        return
    target = primary_target(config, branch)
    if target is None:
        print(f"{branch} is not part of the loop, nothing to do.")
        return
    if not worth_proposing(repo, branch, target):
        print(f"{branch} has nothing new for {target} (only merges and version bumps), no PR.")
        return

    existing = gh_json(
        "pr", "list", "--head", branch, "--base", target, "--state", "open", "--json", "number"
    )
    if existing:
        number = existing[0]["number"]
        print(f"PR #{number} {branch} → {target} is already open.")
    else:
        url = run(
            "gh",
            "pr",
            "create",
            "--base",
            target,
            "--head",
            branch,
            "--title",
            f"Merge {branch} into {target}",
            "--body",
            f"### Cumulative pull request: `{branch}` → `{target}`\n\n"
            f"The topics of one contributor, merged into `{branch}` one by one through their own pull requests. "
            f"A draft while any of those is open; ready after the last. A person merges it.\n"
            if kind == CONTRIBUTORS
            else f"### Loop step: `{branch}` → `{target}`\n\n"
            f"Opened by the BOS craft loop (`{CONFIG}`).\n"
            f"Auto-merge for this step: **{'on' if automerge_allowed(config, branch, target) else 'off'}**.",
        )
        number = int(url.rstrip("/").rsplit("/", 1)[-1])
        print(f"opened PR #{number} {branch} → {target}")
    output("pr", number)
    if kind == CONTRIBUTORS:
        cmd_stack(branch)
    # a PR opened or updated by the GITHUB_TOKEN gets no pull_request event, start its checks directly
    dispatch(CHECKS_WORKFLOW, branch, pr=number)


def cmd_stack(branch):
    config = load_config()
    if work_kind(config, branch) != CONTRIBUTORS:
        print(f"{branch} is not a contributor's stack, nothing to do.")
        return
    target = primary_target(config, branch)
    stack = gh_json(
        "pr",
        "list",
        "--head",
        branch,
        "--base",
        target,
        "--state",
        "open",
        "--json",
        "number,isDraft",
    )
    if not stack:
        print(f"{branch} has no cumulative pull request yet, nothing to do.")
        return
    topics = [
        t["number"]
        for t in gh_json(
            "pr", "list", "--base", branch, "--state", "open", "--limit", "100", "--json", "number"
        )
    ]
    number, draft = stack[0]["number"], bool(topics)
    waits = (
        f"waits for {', '.join(f'#{n}' for n in sorted(topics))}"
        if topics
        else "has every topic, ready for review"
    )
    print(f"PR #{number} {branch} → {target} {waits}.")
    if draft != stack[0]["isDraft"]:
        run("gh", "pr", "ready", str(number), *(["--undo"] if draft else []))


def cmd_link(number):
    pr = gh_json("pr", "view", str(number), "--json", "id,body,closingIssuesReferences")
    linked = {issue["number"] for issue in pr["closingIssuesReferences"]}
    named = {int(n) for n in CLOSES.findall(COMMENT.sub("", pr["body"] or ""))}
    for issue in sorted(named - linked):
        issue_id = gh_json("issue", "view", str(issue), "--json", "id")["id"]
        run(
            "gh",
            "api",
            "graphql",
            "-f",
            "query=mutation($issue: ID!, $prs: [ID!]!) { addCloseIssueReferences("
            "input: {issueId: $issue, pullRequestIds: $prs}) { clientMutationId } }",
            "-f",
            f"issue={issue_id}",
            "-f",
            f"prs[]={pr['id']}",
        )
        print(f"PR #{number} is attached to issue #{issue}")
    if not named:
        print(f"PR #{number} names no issue (Closes #N), nothing to attach.")


def cmd_automerge(number):
    config = load_config()
    pr = gh_json(
        "pr", "view", str(number), "--json", "state,baseRefName,headRefName,isCrossRepository"
    )
    source, target = pr["headRefName"], pr["baseRefName"]
    if pr["state"] != "OPEN":
        print(f"PR #{number} is {pr['state'].lower()}, nothing to merge.")
        return
    if pr["isCrossRepository"] or not automerge_allowed(config, source, target):
        print(f"Auto-merge is off for {source} → {target}, PR #{number} waits for a human.")
        return
    run("gh", "pr", "merge", str(number), "--merge", capture=False)
    print(f"merged PR #{number} {source} → {target}")
    # the merge push made with the GITHUB_TOKEN starts nothing by itself
    if target == RELEASE_BRANCH:
        dispatch(RELEASE_WORKFLOW, RELEASE_BRANCH)
    else:
        dispatch(FLOW_WORKFLOW, target, branch=target)


def increments(config):
    """How far the version moves on release: normally, and when something breaks (cz writes them in capitals)."""
    versioning = config["versioning"]
    return versioning["bumps"][RELEASE_BRANCH].upper(), versioning["breaking"].upper()


def cmd_bump():
    loop, breaking = increments(load_config())
    try:
        last_tag = run("git", "describe", "--tags", "--abbrev=0")
        log_range = f"{last_tag}..HEAD"
    except subprocess.CalledProcessError:
        last_tag, log_range = None, "HEAD"
    messages = run("git", "log", log_range, "--format=%B%x00")
    increment = breaking if BREAKING.search(messages) else loop
    print(f"last release: {last_tag or 'none'}, increment: {increment}")
    run(
        "uv",
        "run",
        "cz",
        "bump",
        "--yes",
        "--increment",
        increment,
        "--allow-no-commit",
        "--git-output-to-stderr",
        capture=False,
    )


def cmd_explain():
    config = load_config()
    loop = config["loop"]
    print(f"autocreate: {loop['autocreate']}")
    for source in loop["stations"]:
        target = primary_target(config, source)
        if target:
            others = loop["directions"][source][1:]
            merge = "auto-merge" if automerge_allowed(config, source, target) else "human merge"
            print(
                f"  {source:12} → {target:12} {merge:12} other directions: {', '.join(others) or '-'}"
            )
    for kind in WORK_KINDS:
        if work := loop.get(kind):
            print(f"  {work['pattern']:12} → {work['into']:12} {'human merge':12} {kind}")
    for bot in loop["feeders"]:
        print(
            f"  {bot['pattern']:12} → {bot['into']:12} {'auto-merge' if bot['automerge'] else 'human merge':12} feeders"
        )
    normal, breaking = increments(config)
    print(f"release on {RELEASE_BRANCH}: {normal} per loop, {breaking} on breaking change")


def main():
    commands = {
        "explain": cmd_explain,
        "next-pr": cmd_next_pr,
        "automerge": cmd_automerge,
        "bump": cmd_bump,
        "stack": cmd_stack,
        "link": cmd_link,
    }
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]](*sys.argv[2:])


if __name__ == "__main__":
    main()
