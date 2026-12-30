"""Stars as the outward tie after every dependency: what the owner starred, who starred the repository."""

import json
import subprocess

import pytest
from conftest import FakeResponse, FakeSession, make_repo

from gitrecon.code.ties.relations import add_star_ties, outward_ties
from gitrecon.config import Config
from gitrecon.main import main
from gitrecon.sources.github.api import GitHubClient

API = "https://api.github.com"


@pytest.fixture
def clone(tmp_path):
    root = tmp_path / "tool"
    root.mkdir()
    (root / "package.json").write_text(json.dumps({"dependencies": {"vue": "^3"}}))
    subprocess.run(["git", "-C", str(root), "init", "--quiet"], check=True)
    subprocess.run(
        ["git", "-C", str(root), "remote", "add", "origin", "https://github.com/me/tool.git"],
        check=True,
    )
    return root


def github(stargazers=2, starred=("a/one", "b/two"), more=0):
    gazers = [
        {"starred_at": f"2026-01-0{i + 1}T00:00:00Z", "user": {"login": f"fan{i}"}}
        for i in range(stargazers)
    ]
    stars = [{"starred_at": "2026-02-01T00:00:00Z", "repo": make_repo(name)} for name in starred]
    pages = {"Link": "x"} if more else {}
    counted = FakeResponse([stars[0]] if stars else [], headers=pages)
    if more:
        counted.links = {"last": {"url": f"{API}/user/1/starred?per_page=1&page={more}"}}
    session = FakeSession(
        {
            f"{API}/repos/me/tool/stargazers": [FakeResponse(gazers)],
            f"{API}/repos/me/tool": [
                FakeResponse(make_repo("me/tool", stars=stargazers) | {"fork": False})
            ],
            f"{API}/users/me/starred": [FakeResponse(stars), counted],
        }
    )
    return GitHubClient(Config(github_token=None), session=session)


def test_stars_come_after_dependencies_in_both_directions(clone):
    client = github()
    found = outward_ties(clone, client)
    add_star_ties(found, client)
    assert [(t["kind"], t["name"]) for t in found["ties"]] == [
        ("registry", "vue"),
        ("star", "a/one"),
        ("star", "b/two"),
        ("starred-by", "fan0"),
        ("starred-by", "fan1"),
    ]
    assert found["counts"]["star"] == 2 and found["counts"]["starred-by"] == 2
    assert (
        found["stars"] == {"owner_starred": 2, "starred_by": 2, "limit": 100}
        and found["notes"] == []
    )


def test_a_reached_limit_is_said(clone):
    client = github(stargazers=3, more=40)
    found = outward_ties(clone, client)
    add_star_ties(found, client, limit=2)
    assert found["counts"]["star"] == 2 and found["counts"]["starred-by"] == 2
    assert found["notes"] == [
        "repositories starred by me: 2 of 40 read (--stars N reads more)",
        "stargazers: 2 of 3 read (--stars N reads more)",
    ]


def test_a_failure_is_a_note_not_an_error(clone):
    found = outward_ties(clone)
    refusing = GitHubClient(
        Config(github_token=None), session=FakeSession({API: [FakeResponse({}, status=500)]})
    )
    add_star_ties(found, refusing)
    assert found["counts"]["registry"] == 1 and found["notes"][-1].startswith(
        "stars not read: HTTP 500"
    )


def test_command(clone, capsys, monkeypatch):
    monkeypatch.setattr("gitrecon.sources.github.api.GitHubClient", lambda config: github())
    assert main(["relations", str(clone), "--stars"]) == 0
    out = capsys.readouterr().out
    assert (
        "2 star, 2 starred-by" in out
        and "  star       a/one, b/two" in out
        and "  starred-by fan0, fan1" in out
    )
    assert (
        main(["relations", str(clone), "--json"]) == 0
    )  # not asked for: the shape stays as it was
    data = json.loads(capsys.readouterr().out)
    assert "stars" not in data and "star" not in data["counts"]
    with pytest.raises(SystemExit):
        main(["relations", str(clone), "--stars", "0"])


def test_offline_never_asks_github(clone, capsys):  # conftest fails any real request
    assert main(["relations", str(clone), "--offline", "--stars"]) == 0
    assert "note: stars not read: --offline" in capsys.readouterr().out
