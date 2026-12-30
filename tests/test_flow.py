"""The craft loop: which branch goes where, what merges by itself, for whom a pull request is opened."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.fixture
def flow(monkeypatch):
    monkeypatch.chdir(ROOT)  # it reads .github/bos.config.json from the repository root
    spec = importlib.util.spec_from_file_location("bos_flow", ROOT / ".github" / "bos" / "flow.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("branch, kind, target", [
    ("dev-Cleo/feat/star-ties", "topics", "development"),
    ("dev/Cleo", "contributors", "development"),
    ("development", None, "revision"),
    ("releasing", None, "master"),
    ("master", None, "development"),
    ("feature/old-style", None, None),
])
def test_where_a_branch_goes(flow, branch, kind, target):
    config = flow.load_config()
    assert flow.work_kind(config, branch) == kind
    assert flow.primary_target(config, branch) == target


def test_people_merge_topics_stacks_and_the_start_of_a_release(flow):
    config = flow.load_config()
    merges = lambda source, target: flow.automerge_allowed(config, source, target)  # noqa: E731
    assert not merges("dev-Cleo/feat/star-ties", "development")
    assert not merges("dev/Cleo", "development")
    assert not merges("development", "revision")
    assert merges("revision", "testing") and merges("testing", "releasing") and merges("releasing", "master")
    assert not merges("master", "development")


def run_next_pr(flow, monkeypatch, branch):
    """The gh commands `next-pr BRANCH` would run, with GitHub answering that there is new work and no PR yet."""
    calls = []

    def fake_run(*args, capture=True):
        calls.append(args)
        if args[1] == "api":
            return json.dumps({"ahead_by": 1, "commits": [{"parents": [1], "commit": {"message": "feat: x"}}]})
        return "[]" if args[1:3] == ("pr", "list") else "https://github.com/o/r/pull/7"

    monkeypatch.setattr(flow, "run", fake_run)
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    flow.cmd_next_pr(branch)
    return calls


def test_a_stack_gets_its_cumulative_pull_request(flow, monkeypatch):
    calls = run_next_pr(flow, monkeypatch, "dev/Cleo")
    create = next(c for c in calls if c[1:3] == ("pr", "create"))
    assert create[create.index("--base") + 1] == "development" and "Cumulative" in create[-1]
    assert any(c[1:4] == ("workflow", "run", "pr-checks.yml") for c in calls)


def test_a_loop_step_says_whether_it_merges_by_itself(flow, monkeypatch):
    create = next(c for c in run_next_pr(flow, monkeypatch, "development") if c[1:3] == ("pr", "create"))
    assert "Loop step" in create[-1] and "**off**" in create[-1]


def test_a_topic_is_left_to_its_author(flow, monkeypatch):
    assert run_next_pr(flow, monkeypatch, "dev-Cleo/feat/star-ties") == []
