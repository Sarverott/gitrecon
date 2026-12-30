"""Links as the weakest outward tie: repositories only mentioned, in code and then in text."""

import json
import subprocess

import pytest

from gitrecon.code.ties.mentions import repository_in, repository_mentions
from gitrecon.main import main


@pytest.mark.parametrize(
    "url, name",
    [
        ("https://github.com/lark-parser/lark", "lark-parser/lark"),
        ("https://github.com/lark-parser/lark.git", "lark-parser/lark"),
        ("https://github.com/o/r/blob/main/a.py#L3", "o/r"),
        ("https://www.github.com/o/r.", "o/r"),
        ("https://raw.githubusercontent.com/o/r/main/x", "o/r"),
        ("https://github.com/features/actions", None),
        ("https://github.com/advisories/GHSA-xmhj-hj4f-c924", None),
        ("https://github.com/orgs/rattish/repositories", None),
        ("https://github.com/sarverott", None),
        ("https://github.com/{USER}/{REPO}", None),
        ("https://gist.github.com/o/abc", None),
        ("https://notgithub.com/o/r", None),
    ],
)
def test_which_addresses_are_repositories(url, name):
    assert repository_in(url) == name


@pytest.fixture
def clone(tmp_path):
    root = tmp_path / "tool"
    files = {
        "src/app.py": "# after https://github.com/both/Named/issues/3\nURL = 'https://github.com/code/only'\n",
        "Taskfile.yml": "# https://github.com/code/only\n",
        "README.md": "See [x](https://github.com/both/named) and https://github.com/text/only.\n"
        "This is https://github.com/me/tool, made with https://github.com/dep/git\n",
        "package.json": json.dumps(
            {
                "dependencies": {"g": "github:dep/git#main", "s": "dep/short"},
                "homepage": "https://github.com/data/file",
            }
        ),
        "docs/short.md": "https://github.com/dep/short\n",
        "uv.lock": "https://github.com/locked/one\n",
        "pnpm-lock.yaml": "https://github.com/locked/two\n",
    }
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    run = lambda *a: subprocess.run(["git", "-C", str(root), *a], check=True)
    run("init", "--quiet")
    run("add", "-f", ".")
    run("remote", "add", "origin", "https://github.com/me/tool.git")
    return root


def test_code_before_text_and_the_firmer_kind_wins(clone):
    found = {m["name"].lower(): (m["kind"], m["places"]) for m in repository_mentions(clone)}
    assert found["code/only"] == ("link-code", ["Taskfile.yml:1", "src/app.py:2"])
    assert found["both/named"] == (
        "link-code",
        ["src/app.py:1", "README.md:1"],
    )  # one repository, letter case aside
    assert found["text/only"] == ("link-text", ["README.md:1"])
    assert not {"locked/one", "locked/two", "data/file"} & set(found)  # written by tools, or data


def test_command_does_not_repeat_firmer_ties(clone, capsys):
    assert main(["relations", str(clone), "--offline", "--links", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [
        (t["kind"], t["name"], t["detail"]) for t in data["ties"] if t["kind"].startswith("link")
    ] == [
        ("link-code", "both/Named", "src/app.py:1 (+1 more)"),
        ("link-code", "code/only", "Taskfile.yml:1 (+1 more)"),
        ("link-text", "text/only", "README.md:1"),
    ]  # not me/tool, dep/git, dep/short
    assert data["counts"]["link-code"] == 2 and data["counts"]["link-text"] == 1
    assert main(["relations", str(clone), "--offline", "--links"]) == 0
    out = capsys.readouterr().out
    assert (
        "2 link-code, 1 link-text" in out and "link-text  github: text/only  <- README.md:1" in out
    )
    assert main(["relations", str(clone), "--offline", "--json"]) == 0  # not asked for: as before
    assert not any(
        kind.startswith("link") for kind in json.loads(capsys.readouterr().out)["counts"]
    )
