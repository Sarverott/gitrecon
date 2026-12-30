"""The suite runs inside git hooks: it must not reach the repository the hook works for."""

import os
import subprocess
import sys
from pathlib import Path


def test_git_hook_variables_do_not_reach_the_tests(tmp_path):
    git = {
        "GIT_DIR": str(tmp_path / "real"),
        "GIT_INDEX_FILE": str(tmp_path / "real" / "index"),
        "GIT_PREFIX": "",
    }
    done = subprocess.run(
        [
            sys.executable,
            "-c",
            "import conftest, os; print([n for n in os.environ if n.startswith('GIT_')])",
        ],
        cwd=Path(__file__).parent,
        env=os.environ | git,
        capture_output=True,
        text=True,
        check=True,
    )
    assert done.stdout.strip() == "[]"
