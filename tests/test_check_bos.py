"""BOS and flow.py read one settings file: the comparison between the two, and what it says when they part."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("check_bos", ROOT / "scripts" / "check_bos.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def bos_answer():
    """What `bos flow explain --json` says about this project."""
    settings = json.loads((ROOT / ".github" / "bos.json").read_text())
    loop = settings["loop"]
    steps = [
        {"from": s, "to": to[0], "automerge": loop["automerge"][s], "back": to[1:]}
        for s, to in loop["directions"].items()
    ]
    return {
        "source": ".github/bos.json",
        "steps": steps,
        "data": loop,
        "versioning": settings["versioning"],
    }


def test_the_same_loop_is_no_difference(monkeypatch, capsys):
    monkeypatch.setattr(check, "bos", lambda *args: bos_answer())
    monkeypatch.setattr(check, "misjudged", list)
    check.main()
    assert "the same loop" in capsys.readouterr().out


@pytest.mark.parametrize(
    "change, named",
    [
        (lambda a: a["steps"][1].update(automerge=True), "steps"),
        (lambda a: a["versioning"]["bumps"].update(master="minor"), "bump"),
        (lambda a: a.update(source="default"), "default loop"),
    ],
)
def test_a_difference_fails_and_is_named(monkeypatch, change, named):
    answer = copy.deepcopy(bos_answer())
    change(answer)
    monkeypatch.setattr(check, "bos", lambda *args: answer)
    with pytest.raises(SystemExit, match=named):
        check.main()


@pytest.mark.skipif(not check.BOS.exists(), reason="bos is not installed (npm ci)")
def test_the_real_command_agrees():
    assert (
        check.differences(check.ours(check.flow()), check.theirs(check.bos("flow", "explain")))
        == []
    )
    assert check.misjudged() == []


def test_a_verdict_turned_round_is_named(monkeypatch):
    monkeypatch.setattr(
        check, "bos", lambda model, tool, case: {"judgement": {"verdict": "allowed"}}
    )
    assert "Cleo pushes development: allowed, not violation" in check.misjudged()


def test_the_project_is_a_bos_element():
    element = json.loads((ROOT / ".bos" / "bos.json").read_text())
    assert element["type"] == "project" and element["scope"] and isinstance(element["created"], int)
