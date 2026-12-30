"""The checks wait until GitHub's test merge of a pull request is the current one; `gh` is replaced."""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "scripts/delegated/workflow-gh/pr-checks/resolve-pr.sh"
GH = """#!/usr/bin/env bash
# answers `gh api .../pulls/N` with the next line of $ANSWERS (the last one again and again), `.../commits/SHA` with its parents
case "$2" in
  */pulls/*) n=$(cat "$ANSWERS.n" 2>/dev/null || echo 1); echo $((n + 1)) > "$ANSWERS.n"
             sed -n "${n}p" "$ANSWERS" | grep . || tail -n 1 "$ANSWERS" ;;
  */commits/old) echo "oldbase head" ;;
  */commits/new) echo "base head" ;;
esac
"""


@pytest.fixture
def resolve(tmp_path):
    (tmp_path / "gh").write_text(GH)
    (tmp_path / "gh").chmod(0o755)

    def resolve(*answers):
        (tmp_path / "answers").write_text("\n".join(answers) + "\n")
        env = os.environ | {
            "PATH": f"{tmp_path}:{os.environ['PATH']}",
            "ANSWERS": str(tmp_path / "answers"),
            "TRIES": "4",
            "PAUSE": "0",
            "GITHUB_OUTPUT": str(tmp_path / "output"),
        }
        result = subprocess.run(["bash", str(SCRIPT), "7"], env=env, capture_output=True, text=True)
        output = tmp_path / "output"
        return result, dict(
            line.split("=", 1) for line in output.read_text().splitlines()
        ) if output.exists() else {}

    return resolve


def test_waits_for_the_test_merge_of_the_current_base(resolve):
    result, output = resolve(
        "open null base head none a→b", "open true base head old a→b", "open true base head new a→b"
    )
    assert result.returncode == 0, result.stderr
    assert output == {"number": "7", "base_sha": "base", "head_sha": "head", "branches": "a→b"}


@pytest.mark.parametrize(
    "answer, message",
    [
        ("open true base head old a→b", "no current test merge"),
        ("open false base head old a→b", "conflicts with its base"),
    ],
)
def test_never_checks_an_old_test_merge(resolve, answer, message):
    result, output = resolve(answer)
    assert result.returncode == 1 and message in result.stdout and output == {}


def test_a_pull_request_merged_meanwhile_is_not_waited_for(resolve):
    result, output = resolve("closed null base head old a→b")
    assert result.returncode == 0 and output["head_sha"] == "head"
