"""The craft loop: which branch goes where, what merges by itself, for whom a pull request is opened."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.fixture
def flow(monkeypatch):
    monkeypatch.chdir(ROOT)  # it reads .github/bos.json from the repository root
    spec = importlib.util.spec_from_file_location("bos_flow", ROOT / ".github" / "bos" / "flow.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "branch, kind, target",
    [
        ("dev-Cleo/feat/star-ties", "topics", "development"),
        ("dev/Cleo", "contributors", "development"),
        ("redrafts", "redrafts", "development"),
        ("development", None, "revision"),
        ("releasing", None, "master"),
        ("master", None, "development"),
        ("feature/old-style", None, None),
    ],
)
def test_where_a_branch_goes(flow, branch, kind, target):
    config = flow.load_config()
    assert flow.work_kind(config, branch) == kind
    assert flow.primary_target(config, branch) == target


def test_people_merge_topics_stacks_and_the_start_of_a_release(flow):
    config = flow.load_config()
    merges = lambda source, target: flow.automerge_allowed(config, source, target)
    assert not merges("dev-Cleo/feat/star-ties", "development")
    assert not merges("dev/Cleo", "development")
    assert not merges("redrafts", "development")
    assert not merges("development", "revision")
    assert (
        merges("revision", "testing")
        and merges("testing", "releasing")
        and merges("releasing", "master")
    )
    assert not merges("master", "development")


@pytest.mark.parametrize(
    "change, complaint",
    [
        (lambda loop: loop["directions"].update(master=["nowhere"]), "'nowhere' is not a station"),
        (lambda loop: loop["automerge"].update(revison=True), "'revison' is not a station"),
        (
            lambda loop: loop["contributors"].update(pattern="dev*"),
            "both a station and a work branch",
        ),
        (lambda loop: loop.update(release="releasing"), "releases are made on master"),
    ],
)
def test_wrong_settings_are_refused(flow, monkeypatch, tmp_path, change, complaint):
    config = json.loads(flow.CONFIG.read_text())
    change(config["loop"])
    (tmp_path / "bos.json").write_text(json.dumps(config))
    monkeypatch.setattr(flow, "CONFIG", tmp_path / "bos.json")
    with pytest.raises(SystemExit, match=complaint):
        flow.load_config()


def test_a_way_back_never_merges_by_itself(flow):
    assert not flow.automerge_allowed(flow.load_config(), "revision", "rejection")


@pytest.mark.parametrize(
    "message, increment",
    [("feat: x", "PATCH"), ("feat!: x", "MINOR"), ("fix: x\n\nBREAKING CHANGE: y", "MINOR")],
)
def test_how_far_a_release_moves_the_version(flow, monkeypatch, message, increment):
    calls = []
    monkeypatch.setattr(
        flow,
        "run",
        lambda *args, **kw: calls.append(args) or ("v0.1.0" if args[1] == "describe" else message),
    )
    flow.cmd_bump()
    assert calls[-1][calls[-1].index("--increment") + 1] == increment


def run_next_pr(flow, monkeypatch, branch):
    """The gh commands `next-pr BRANCH` would run, with GitHub answering that there is new work and no PR yet."""
    calls = []

    def fake_run(*args, capture=True):
        calls.append(args)
        if args[1] == "api":
            return json.dumps(
                {"ahead_by": 1, "commits": [{"parents": [1], "commit": {"message": "feat: x"}}]}
            )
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
    create = next(
        c for c in run_next_pr(flow, monkeypatch, "development") if c[1:3] == ("pr", "create")
    )
    assert "Loop step" in create[-1] and "**off**" in create[-1]


@pytest.mark.parametrize("branch", ["dev-Cleo/feat/star-ties", "redrafts"])
def test_a_topic_is_left_to_its_author(flow, monkeypatch, branch):
    assert run_next_pr(flow, monkeypatch, branch) == []


def answering(flow, monkeypatch, *answers):
    """Answer `gh` with these, in order, then with nothing; returns the calls."""
    calls, waiting = [], [json.dumps(a) for a in answers]

    def fake_run(*args, capture=True):
        calls.append(args)
        return waiting.pop(0) if waiting else ""

    monkeypatch.setattr(flow, "run", fake_run)
    return calls


@pytest.mark.parametrize(
    "topics, is_draft, change",
    [
        ([113, 114], False, ("gh", "pr", "ready", "126", "--undo")),
        ([], True, ("gh", "pr", "ready", "126")),
        ([113], True, None),
        ([], False, None),
    ],
)
def test_a_stack_is_a_draft_while_its_topics_are_open(flow, monkeypatch, topics, is_draft, change):
    calls = answering(
        flow, monkeypatch, [{"number": 126, "isDraft": is_draft}], [{"number": n} for n in topics]
    )
    flow.cmd_stack("dev/Cleo")
    assert calls[2:] == ([change] if change else [])


def test_only_a_contributors_stack_is_touched(flow, monkeypatch):
    calls = answering(flow, monkeypatch)
    flow.cmd_stack("development")
    assert calls == []


def test_a_pull_request_is_attached_to_the_issues_it_closes(flow, monkeypatch, capsys):
    body = "Closes #94, fixes #95. Part of #104, see #96. <!-- Closes #1 -->"
    calls = answering(
        flow,
        monkeypatch,
        {"id": "PR", "body": body, "closingIssuesReferences": [{"number": 95}]},
        {"id": "I94"},
    )
    flow.cmd_link("113")
    assert (
        calls[1][:4] == ("gh", "issue", "view", "94") and len(calls) == 3
    )  # 95 is attached already
    assert "issue=I94" in calls[2] and "prs[]=PR" in calls[2]
    answering(flow, monkeypatch, {"id": "PR", "body": None, "closingIssuesReferences": []})
    flow.cmd_link("113")
    assert "names no issue" in capsys.readouterr().out
