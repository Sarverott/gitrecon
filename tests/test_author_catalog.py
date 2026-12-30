"""The catalog of one author's public work - offline."""

import json

import pytest
from conftest import FakeResponse, FakeSession
from test_gists import node, page
from test_repos import repo

from gitrecon import cli
from gitrecon.config import Config
from gitrecon.main import main
from gitrecon.sources.github.api import GitHubClient

API = "https://api.github.com"
MIT = {"license": {"spdx_id": "MIT"}}
REPOS = [
    repo("Sarverott/tool") | MIT,
    repo("Sarverott/attic", archived=True) | {"license": {"spdx_id": "NOASSERTION"}},
    repo("Sarverott/a-fork", fork=True) | MIT,
    repo("Sarverott/bare"),
    repo("Sarverott/hidden", private=True),
]
GISTS = [
    node("b", [("b.py", 10)]),
    node("a", [("a.py", 5)]),
    node("old", [("o.php", 1)], created="2017-01-01T00:00:00Z"),
    node("quiet", [("s", 9)], public=False),
]


@pytest.fixture
def run(monkeypatch, capsys):
    """Run the command against a GitHub that lists things in the given order."""

    def run(*args, reverse=False):
        turn = (lambda items: items[::-1]) if reverse else list
        session = FakeSession(
            {
                f"{API}/graphql": [page(turn(GISTS))],
                f"{API}/users/sarverott/repos": [FakeResponse(turn(REPOS))],
            }
        )
        monkeypatch.setattr(
            "gitrecon.cli.collect._client",
            lambda config: GitHubClient(Config(github_token="t"), session=session),
        )
        assert main(["author-catalog", "sarverott", "--no-commits", *map(str, args)]) == 0
        return capsys.readouterr().out

    return run


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_public_work_only_oldest_first_with_licences(run, tmp_path):
    data = json.loads(run(tmp_path, "--json"))
    assert [g["gistID"] for g in rows(tmp_path / "gists.jsonl")] == ["old", "a", "b"]
    assert [(r["name"], r["license"]) for r in rows(tmp_path / "repos.jsonl")] == [
        ("attic", "NOASSERTION"),
        ("bare", None),
        ("tool", "MIT"),
    ]
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["gists"] == {"count": 3, "size_bytes": 16}
    assert manifest["repos"] == {"count": 3, "archived": 1, "forks": 0, "size_kib": 3072}
    assert (
        manifest["licenses"] == {"MIT": 1, "NOASSERTION": 1, "none": 1}
        and manifest["public_only"] is True
    )
    assert data == manifest | {
        "path": str(tmp_path),
        "written": [str(tmp_path / n) for n in ("gists.jsonl", "repos.jsonl", "manifest.json")],
    }


def test_written_again_the_files_are_the_same_apart_from_the_date(run, tmp_path):
    (tmp_path / "notes.md").write_text("mine")
    run(tmp_path)
    before = {name: (tmp_path / name).read_bytes() for name in ("gists.jsonl", "repos.jsonl")}
    first = json.loads((tmp_path / "manifest.json").read_text())
    run(tmp_path, reverse=True)  # GitHub answers in another order
    assert before == {name: (tmp_path / name).read_bytes() for name in before}
    assert json.loads((tmp_path / "manifest.json").read_text()) | {"generated_at": 0} == first | {
        "generated_at": 0
    }
    assert (tmp_path / "notes.md").read_text() == "mine"


def test_forks_when_asked_for(run, tmp_path):
    run(tmp_path, "--forks")
    assert [r["name"] for r in rows(tmp_path / "repos.jsonl")] == [
        "a-fork",
        "attic",
        "bare",
        "tool",
    ]


def test_a_folder_after_the_options_on_older_python():
    parser = cli.build_parser()
    args, _ = parser.parse_known_args(["author-catalog", "sarverott", "--forks"])
    cli._late_positionals(parser, args, ["folder"])
    assert args.path == "folder"
    with pytest.raises(SystemExit):  # one folder, not two
        cli._late_positionals(parser, args, ["another"])


def test_dry_run_writes_nothing_and_the_default_folder_is_in_datasets(run):
    out = run("--dry-run")
    folder = Config().datasets_dir / "repos-by-sarverott"
    assert f"would write to {folder}" in out and "3 gists" in out and not folder.exists()
    assert (
        run("--urls").splitlines()[0] == "https://gist.github.com/old"
        and (folder / "manifest.json").is_file()
    )
