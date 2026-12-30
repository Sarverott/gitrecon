"""The commit check of pull requests, on a real repository; commitizen itself is replaced (CI has none here)."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).parents[1] / "scripts/delegated/workflow-gh"
CZ = """#!/usr/bin/env bash
# stands for `uv run --no-sync cz check --message MESSAGE`: a message needs "type: "
[[ "${@: -1}" == *": "* ]]
"""


@pytest.fixture
def repository(tmp_path):
    root, tools = tmp_path / "repository", tmp_path / "bin"
    shutil.copytree(SCRIPTS, root / "scripts/delegated/workflow-gh")
    tools.mkdir()
    (tools / "uv").write_text(CZ)
    (tools / "uv").chmod(0o755)
    clean = {
        k: v for k, v in os.environ.items() if not k.startswith("GIT_")
    }  # inside a hook they point elsewhere
    env = clean | {
        "PATH": f"{tools}:{os.environ['PATH']}",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        **{
            f"GIT_{who}_{what}": "t@example.org"
            for who in ("AUTHOR", "COMMITTER")
            for what in ("NAME", "EMAIL")
        },
    }

    def run(*args):
        return subprocess.run(args, cwd=root, env=env, capture_output=True, text=True)

    def commit(message):
        assert run("git", "commit", "--quiet", "--allow-empty", "-m", message).returncode == 0
        return run("git", "rev-parse", "HEAD").stdout.strip()

    run("git", "init", "--quiet", "--initial-branch", "development")
    check = lambda base, head: run(
        "bash", "scripts/delegated/workflow-gh/pr-checks/check-commits.sh", base, head
    )
    return run, commit, check


def test_commits_already_on_master_are_not_checked_again(repository):
    run, commit, check = repository
    base = commit("feat: start")
    browser = commit("Add advanced CodeQL workflow for analysis")
    run("git", "update-ref", "refs/remotes/origin/master", browser)
    back_merge = check(base, browser)
    assert back_merge.returncode == 0 and "0 commit(s) checked" in back_merge.stdout
    later = check(base, commit("fix: next"))  # development -> revision, after the back-merge
    assert later.returncode == 0 and "1 commit(s) checked, 0 refused" in later.stdout


def test_everything_else_is_checked_and_named(repository):
    run, commit, check = repository
    base = commit("feat: start")
    run("git", "update-ref", "refs/remotes/origin/master", base)
    commit("free wording")
    result = check(base, commit("fix: last one is fine"))
    assert result.returncode != 0
    assert "free wording" in result.stdout and "2 commit(s) checked, 1 refused" in result.stdout


def test_an_unknown_range_is_a_failure(repository):
    run, commit, check = repository
    run("git", "update-ref", "refs/remotes/origin/master", commit("feat: start"))
    assert check("0" * 40, "HEAD").returncode != 0
