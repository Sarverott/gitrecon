"""The board follows the plan: what is read from the devlog, and what an issue shows."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("board", ROOT / "scripts" / "board.py")
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)

TODO = """# TODO

## Phase 1: it moves

- [x] Two at once (#3, #4)

## Phase 2: it grows

- [ ] No issue yet
- [ ] One (#5)

## Later

- not an item
"""
ROADMAP = """## Season 0: foundations

| Phase | What | Released |
| --- | --- | --- |
| 1 | moves | v0.8.7 |

## Season 1

| Phase | What | Released |
| --- | --- | --- |
| 2 | grows | |
"""


def test_plan():
    first, second = board.read_plan(TODO, ROADMAP)
    assert (first["title"], first["season"], first["released"]) == (
        "Phase 1: it moves",
        "Season 0",
        "v0.8.7",
    )
    assert first["items"] == [{"title": "Two at once (#3, #4)", "issues": [3, 4], "done": True}]
    assert (second["season"], second["released"]) == ("Season 1", None)
    assert [i["issues"] for i in second["items"]] == [[], [5]]


def test_the_real_plan_is_readable_and_names_an_issue_once():
    plan = board.read_plan(
        *(board.DEVLOG.joinpath(f).read_text() for f in ("TODO.md", "ROADMAP.md"))
    )
    numbers = [n for p in plan for item in p["items"] for n in item["issues"]]
    assert len(plan) >= 3 and len(numbers) == len(set(numbers))


def test_values_of_an_issue():
    phase = {"title": "Phase 1: x", "season": "Season 0"}
    issue = {"state": "OPEN", "createdAt": "2026-12-30T01:00:00Z", "closedAt": None, "pulls": []}
    assert board.values_of(issue, phase)["Status"] == "Todo"
    issue["pulls"] = [{"state": "CLOSED", "commits": 9}, {"state": "OPEN", "commits": 2}]
    values = board.values_of(issue, phase)
    assert (values["Status"], values["Steps"], values["Finished"]) == ("In Progress", 2, None)
    issue |= {"state": "CLOSED", "closedAt": "2026-12-31T01:00:00Z"}
    values = board.values_of(issue, phase)
    assert (values["Status"], values["Started"], values["Finished"]) == (
        "Done",
        "2026-12-30",
        "2026-12-31",
    )


def test_only_differences_are_written_many_at_once(monkeypatch):
    fields = {
        "Status": {"id": "F1", "options": [{"id": "O1", "name": "Done"}]},
        "Steps": {"id": "F2", "dataType": "NUMBER"},
        "Finished": {"id": "F3", "dataType": "DATE"},
    }
    item = {"id": "I", "values": {"Steps": 2.0, "Finished": "2026-12-30"}}
    changes = board.changes_of("P", item, {"Status": "Done", "Steps": 2, "Finished": None}, fields)
    assert [name for name, _ in changes] == [
        "updateProjectV2ItemFieldValue",
        "clearProjectV2ItemFieldValue",
    ]
    assert changes[0][1]["value"] == {"singleSelectOptionId": "O1"}
    sent = []
    monkeypatch.setattr(board, "graphql", lambda query, **inputs: sent.append((query, inputs)))
    board.write(changes * 2, at_once=3)
    assert [len(inputs) for _, inputs in sent] == [3, 1]
    assert "$i1: ClearProjectV2ItemFieldValueInput!" in sent[0][0]
