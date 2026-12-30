"""A token per owner: used for that owner's requests, and for nothing else."""

import json

import pytest
from conftest import FakeResponse, FakeSession

from gitrecon.config import Config, owner_key
from gitrecon.main import main
from gitrecon.mapping.activity.network import fork_parents
from gitrecon.sources.github.api import GitHubClient

API = "https://api.github.com"


class Recording(FakeSession):
    """Keeps the headers as they were when sent; the client goes on changing its own."""

    def _serve(self, method, url, **kwargs):
        return super()._serve(method, url, **kwargs | {"headers": dict(kwargs["headers"])})


def client_for(routes, general="general"):
    config = Config(github_token=general, owner_tokens={"THE_APOKRYF": "theirs"})
    return GitHubClient(config, session=Recording(routes))


def sent(client):
    """(path, token that went with it); requests without their own header carry the session's."""
    general = client.session.headers.get("Authorization")
    return [
        (url.removeprefix(API), kwargs["headers"].get("Authorization", general))
        for _, url, kwargs in client.session.calls
    ]


def test_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN__THE_APOKRYF", " theirs ")
    monkeypatch.setenv("GITHUB_TOKEN__EMPTY", "")
    config = Config(github_token="general")
    assert (
        config.owner_tokens == {"THE_APOKRYF": "theirs"}
        and owner_key("The-Apokryf") == "THE_APOKRYF"
    )
    assert config.token_for("the-apokryf") == "theirs" and config.token_for("rattish") is None
    assert "theirs" not in repr(config)


@pytest.mark.parametrize(
    "path, token",
    [
        ("/orgs/The-Apokryf/repos", "Bearer theirs"),
        ("/repos/the-apokryf/csharpest", "Bearer theirs"),
        ("/users/The-Apokryf", "Bearer theirs"),
        ("/repos/The-Apokryf-fan/x", "Bearer general"),
        ("/repos/Sarverott/The-Apokryf", "Bearer general"),
        ("/user/orgs", "Bearer general"),
    ],
)
def test_only_requests_about_the_owner_carry_its_token(path, token):
    client = client_for({API: [FakeResponse([])]})
    client.get(path)
    assert sent(client) == [(path, token)]


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org/repos/The-Apokryf/x",
        "http://api.github.com/repos/The-Apokryf/x",
        "https://api.github.com.evil.example/repos/The-Apokryf/x",
    ],
)
def test_no_other_host_gets_it(url):
    client = client_for({"http": [FakeResponse([])]})
    client.get(url)
    assert "theirs" not in str(client.session.calls)


def test_later_pages_addressed_by_number_keep_it():
    client = client_for(
        {
            f"{API}/orgs/The-Apokryf/repos": [
                FakeResponse([1], next_url=f"{API}/organizations/9/repos?page=2")
            ],
            f"{API}/organizations/9/repos": [FakeResponse([2])],
        }
    )
    assert list(client.paginate("/orgs/The-Apokryf/repos")) == [1, 2]
    assert [token for _, token in sent(client)] == ["Bearer theirs", "Bearer theirs"]


def test_refused_it_steps_aside_for_the_general_one(caplog):
    client = client_for(
        {
            API: [
                FakeResponse({"message": "Bad credentials"}, status=401),
                FakeResponse([]),
                FakeResponse([]),
            ]
        }
    )
    client.get("/orgs/The-Apokryf/repos")
    client.get("/repos/The-Apokryf/x")
    assert [token for _, token in sent(client)] == [
        "Bearer theirs",
        "Bearer general",
        "Bearer general",
    ]
    assert len(caplog.records) == 1 and "theirs" not in caplog.text


def test_refused_both_ways_public_data_is_read_without_a_token():
    classic = {
        "message": "`The-Apokryf` forbids access via a personal access token (classic). Please use ..."
    }
    client = client_for(
        {API: [FakeResponse({}, status=403), FakeResponse(classic, status=403), FakeResponse([])]}
    )
    client.get("/orgs/The-Apokryf/repos")
    assert [token for _, token in sent(client)] == ["Bearer theirs", "Bearer general", None]


def graphql_forks():
    return FakeResponse(
        {
            "data": {
                "repositoryOwner": {
                    "repositories": {
                        "pageInfo": {"hasNextPage": False},
                        "nodes": [
                            {
                                "nameWithOwner": "The-Apokryf/x",
                                "parent": {
                                    "nameWithOwner": "up/x",
                                    "owner": {"__typename": "User", "login": "up"},
                                },
                            }
                        ],
                    }
                }
            }
        }
    )


def test_fork_parents_of_the_owner_use_it():
    client = client_for({f"{API}/graphql": [graphql_forks()]})
    assert fork_parents("The-Apokryf", client)["the-apokryf/x"]["parent"] == "up/x"
    assert sent(client) == [("/graphql", "Bearer theirs")]
    client = client_for({f"{API}/graphql": [FakeResponse({}, status=401), graphql_forks()]})
    assert fork_parents("The-Apokryf", client) and [t for _, t in sent(client)] == [
        "Bearer theirs",
        "Bearer general",
    ]
    alone = client_for(
        {f"{API}/graphql": [graphql_forks()]}, general=None
    )  # it is enough by itself
    assert fork_parents("The-Apokryf", alone) and fork_parents("rattish", alone) == {}


def test_status_names_owners_never_tokens(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_TOKEN", "general")
    monkeypatch.setenv("GITHUB_TOKEN__THE_APOKRYF", "theirs")
    assert main(["status", "--json"]) == 0
    out = capsys.readouterr().out
    assert json.loads(out)["owner_tokens"] == ["THE_APOKRYF"] and "theirs" not in out
    assert main(["status"]) == 0
    assert "tokens of owners: THE_APOKRYF" in capsys.readouterr().out
