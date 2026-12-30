"""Bots' updates: gathered in dev/dependabot, brought to development once a week, nothing secret written down."""

import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.fixture
def feeders(monkeypatch):
    monkeypatch.chdir(ROOT)
    monkeypatch.syspath_prepend(str(ROOT / ".github" / "bos"))
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    for name in ("flow", "security", "feeders"):
        sys.modules.pop(name, None)
    yield importlib.import_module("feeders")
    for name in ("flow", "security", "feeders"):
        sys.modules.pop(name, None)


@pytest.fixture
def github(feeders, monkeypatch):
    """GitHub with a script: answers by the start of the command, and the list of what was asked."""
    answers, calls = {}, []

    def answer(*args):
        calls.append(args)
        text = " ".join(args)
        return next((a for start, a in answers.items() if text.startswith(start)), "")

    monkeypatch.setattr(feeders.flow, "run", lambda *args, capture=True: answer(*args[1:]))
    monkeypatch.setattr(feeders, "attempt", lambda *args: (answer(*args) != "refused", "said"))
    monkeypatch.setattr(feeders.security, "alerts", lambda repo, path: [])
    return answers, calls


def pull_request(**over):
    return json.dumps(
        {
            "state": "OPEN",
            "baseRefName": "dev/dependabot",
            "headRefName": "dependabot/uv/x",
            "isCrossRepository": False,
        }
        | over
    )


def test_a_bots_branch_merges_by_itself_only_into_the_gathering_branch(feeders):
    config = feeders.flow.load_config()
    allowed = feeders.flow.automerge_allowed
    assert allowed(config, "dependabot/uv/x", "dev/dependabot")
    assert not allowed(config, "dependabot/uv/x", "master") and not allowed(
        config, "dependabot/uv/x", "development"
    )
    assert not allowed(config, "dev/dependabot", "development")


def test_a_security_update_against_master_is_turned_round_and_checked(feeders, github):
    answers, calls = github
    answers["pr view"] = pull_request(baseRefName="master")
    feeders.cmd_take("7")
    assert ("pr", "edit", "7", "--base", "dev/dependabot") in calls
    assert (
        calls[-1][:3] == ("workflow", "run", "pr-checks.yml")
        and "--ref=dev/dependabot" in calls[-1]
    )


@pytest.mark.parametrize(
    "over", [{"headRefName": "dev-Cleo/feat/x"}, {"isCrossRepository": True}, {"state": "CLOSED"}]
)
def test_other_pull_requests_are_left_alone(feeders, github, over):
    answers, calls = github
    answers["pr view"] = pull_request(**over)
    feeders.cmd_take("7")
    assert len(calls) == 1


def test_a_push_to_the_gathering_branch_opens_nothing(feeders, github):
    feeders.flow.cmd_next_pr("dev/dependabot")
    assert github[1] == []


def test_the_branch_is_made_when_missing_and_followed_when_there(feeders, github):
    answers, calls = github
    answers["api repos/o/r/branches/dev/dependabot"] = "refused"
    answers["api repos/o/r/commits/master"] = json.dumps({"sha": "abc"})
    feeders.cmd_follow("dev/dependabot")
    assert "sha=abc" in calls[-1]
    answers.clear()
    feeders.cmd_follow("dev/dependabot")
    assert calls[-1][1] == "repos/o/r/merges" and "head=master" in calls[-1]


def test_a_conflict_is_loud(feeders, github):
    github[0]["api repos/o/r/merges"] = "refused"
    with pytest.raises(SystemExit, match="a person has to do it"):
        feeders.cmd_follow("dev/dependabot")


def comparison(files):
    commit = lambda text, parents: {"parents": parents, "commit": {"message": text}}
    return json.dumps(
        {
            "files": files,
            "commits": [commit("build(deps): bump x\n\nmore", [1]), commit("Merge", [1, 2])],
        }
    )


def test_the_week_becomes_one_reviewed_pull_request(feeders, github):
    answers, calls = github
    answers |= {
        "api repos/o/r/compare": comparison([1]),
        "pr list": "[]",
        "pr create": "https://github.com/o/r/pull/9",
    }
    feeders.cmd_adopt("dev/dependabot")
    create = next(c for c in calls if c[:2] == ("pr", "create"))
    assert create[create.index("--base") + 1] == "development"
    assert "- build(deps): bump x\n" in create[-1] and "Merge\n" not in create[-1]
    assert ("api", "-X", "POST", "repos/o/r/pulls/9/copilot-code-review") in calls
    assert calls[-1][:2] == ("workflow", "run")


def test_no_updates_no_pull_request(feeders, github):
    github[0]["api repos/o/r/compare"] = comparison([])
    feeders.cmd_adopt("dev/dependabot")
    assert not any(c[0] == "pr" for c in github[1])


def test_the_review_refused_is_said_and_the_checks_run_anyway(feeders, github, capsys):
    answers, calls = github
    answers |= {
        "api repos/o/r/compare": comparison([1]),
        "pr list": '[{"number": 9}]',
        "api -X POST repos/o/r/pulls/9/copilot": "refused",
    }
    feeders.cmd_adopt("dev/dependabot")
    assert "::warning::Jarvis could not be asked" in capsys.readouterr().out and calls[-1][:2] == (
        "workflow",
        "run",
    )


def test_alerts_are_counted_and_never_told(feeders):
    severity = feeders.security.SOURCES["Dependencies"][1]
    alert = {"security_advisory": {"severity": "high", "summary": "how to break it"}}
    assert (
        feeders.security.line("Dependencies", [alert, alert], severity) == "- Dependencies: 2 high"
    )
    assert "may not read" in feeders.security.line("Dependencies", None, severity)
    assert "none open" in feeders.security.line("Dependencies", [], severity)
