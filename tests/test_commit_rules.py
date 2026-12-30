"""Which commit messages pass the check that every pull request of the loop goes through."""

import tomllib
from pathlib import Path

import pytest

PYPROJECT = Path(__file__).parents[1] / "pyproject.toml"


@pytest.fixture(scope="module")
def prefixes():
    # commitizen skips the check for a message starting with one of these; read here rather than
    # run, as the test job of CI installs no commitizen
    return tuple(
        tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["tool"]["commitizen"][
            "allowed_prefixes"
        ]
    )


@pytest.mark.parametrize(
    "message",
    [
        "Merge pull request #91 from Sarverott/master",
        "Update issue templates with standard proposed examples",  # GitHub's settings page
        "Update README.md",  # GitHub's web editor
    ],
)
def test_messages_worded_by_git_and_github_pass(prefixes, message):
    assert message.startswith(prefixes)


@pytest.mark.parametrize("message", ["Update file", "Update pyproject.toml", "Initial plan", "wip"])
def test_other_free_wording_is_still_checked(prefixes, message):
    assert not message.startswith(prefixes)
