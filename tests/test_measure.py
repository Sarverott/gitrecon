"""What is computed on the network: centrality, communities, connections, growth."""

import json
import os
import subprocess
import sys

import pytest
from test_network import client  # noqa: F401 - the fixture

from gitrecon.main import main
from gitrecon.mapping.activity.graph import ActivityGraph
from gitrecon.mapping.activity.measure import (
    analyze_network,
    communities,
    connection,
    find_key,
    growth,
    undirected,
)
from gitrecon.mapping.activity.network import FORK_OF, MEMBER_OF, OWNED_BY
from gitrecon.models import Organization, Repository, User


def repo(name, created=None, fork=False):
    return Repository(full_name=name, fork=fork, raw={"created_at": created} if created else {})


@pytest.fixture
def graph():
    """me - an organization; a fork leading to up/stream; two strangers tied only to each other."""
    graph = ActivityGraph()
    me, org = User(login="Me"), Organization(login="Org")
    graph.link(me, MEMBER_OF, org, "x")
    for name, created in (
        ("Me/a", "2017-05-01T00:00:00Z"),
        ("Me/b", "2017-06-01T00:00:00Z"),
        ("Me/c", "2019-01-01T00:00:00Z"),
    ):
        graph.link(repo(name, created), OWNED_BY, me, "x")
    fork = repo("Org/stream", "2020-01-01T00:00:00Z", fork=True)
    graph.link(fork, OWNED_BY, org, "x")
    graph.link(fork, FORK_OF, repo("up/stream"), "x")
    graph.link(repo("up/stream"), OWNED_BY, User(login="up"), "x")
    graph.link(repo("far/away"), OWNED_BY, User(login="far"), "x")
    return graph


def test_centrality_names_what_connections_pass_through(graph):
    central = analyze_network(graph)["centrality"]
    assert [c["key"] for c in central["owners"]] == ["user:me", "org:org"]
    assert [c["key"] for c in central["repositories"]] == ["repo:org/stream", "repo:up/stream"]
    assert central["owners"][0]["ties"] == 4 and central["estimated"] is False


def test_communities_and_loners(graph):
    graph.add_node(User(login="alone"))
    groups = communities(undirected(graph))
    mine = next(g for g in groups if "user:me" in g["members"])
    assert mine["hub"] == "user:me" and {"repo:me/a", "repo:me/b", "repo:me/c"} <= set(
        mine["members"]
    )
    assert [g["size"] for g in groups] == sorted((g["size"] for g in groups), reverse=True)
    assert {"repo:far/away", "user:far"} in [set(g["members"]) for g in groups]
    assert not any("user:alone" in g["members"] for g in groups)


def test_growth_fills_empty_years(graph):
    assert growth(graph) == [
        {"year": 2017, "own": 2, "forks": 0, "total": 2},
        {"year": 2018, "own": 0, "forks": 0, "total": 2},
        {"year": 2019, "own": 1, "forks": 0, "total": 3},
        {"year": 2020, "own": 0, "forks": 1, "total": 4},
    ]
    assert growth(ActivityGraph()) == []


def test_connection_step_by_step(graph):
    assert connection(graph, "user:me", "Up") == [
        {"from": "user:me", "relation": "member_of", "to": "org:org"},
        {"from": "org:org", "relation": "~owned_by", "to": "repo:org/stream"},
        {"from": "repo:org/stream", "relation": "fork_of", "to": "repo:up/stream"},
        {"from": "repo:up/stream", "relation": "owned_by", "to": "user:up"},
    ]
    assert (
        connection(graph, "user:me", "far") is None
        and connection(graph, "user:me", "nobody") is None
    )
    assert connection(graph, "user:me", "me") == []
    assert (
        find_key(graph, "ORG/Stream") == "repo:org/stream"
        and find_key(graph, "org:Org") == "org:org"
    )


def test_an_empty_network():
    assert analyze_network(ActivityGraph()) == {
        "centrality": {"owners": [], "repositories": [], "estimated": False},
        "communities": [],
        "growth": [],
    }


REPEAT = """
import json
from gitrecon.mapping.activity.graph import ActivityGraph
from gitrecon.mapping.activity.measure import analyze_network
from gitrecon.mapping.activity.network import FORK_OF, OWNED_BY
from gitrecon.models import Repository, User
graph = ActivityGraph()
for i in range(450):
    repo = Repository(full_name=f"u{i % 23}/r{i}")
    graph.link(repo, OWNED_BY, User(login=f"u{i % 23}"), "x")
    graph.link(repo, FORK_OF, Repository(full_name=f"u{(i * 7) % 23}/r{(i * 31) % 450}"), "x")
print(json.dumps(analyze_network(graph)))
"""


def test_same_network_same_answer_in_another_process():
    """Above the sampling limit, with string hashing seeded differently, as two runs of the command are."""
    answers = {
        subprocess.run(
            [sys.executable, "-c", REPEAT],
            env=os.environ | {"PYTHONHASHSEED": seed},
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        for seed in ("1", "2", "3")
    }
    assert len(answers) == 1 and json.loads(answers.pop())["centrality"]["estimated"] is True


def test_command(monkeypatch, client, capsys):  # noqa: F811
    monkeypatch.setattr("gitrecon.sources.github.api.GitHubClient", lambda config: client)
    assert main(["network", "sarverott", "--analyze", "--path-to", "remy"]) == 0
    out = capsys.readouterr().out
    assert "most connections pass through (owners):" in out and "communities:" in out
    assert "from sarverott to remy, 3 steps:" in out and "-[fork_of]->" in out


def test_command_json(monkeypatch, client, capsys):  # noqa: F811
    monkeypatch.setattr("gitrecon.sources.github.api.GitHubClient", lambda config: client)
    assert main(["network", "sarverott", "--json", "--path-to", "nobody", "--analyze"]) == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["path"] is None and set(data["analysis"]) == {"centrality", "communities", "growth"}
    assert "no connection from sarverott to nobody" in captured.err
