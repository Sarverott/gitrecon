"""Workflows say when and with which rights; what is done is a shared task, which gets its values safely."""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parents[1]
CI = ROOT / "scripts" / "delegated" / "workflow-gh"
TASKS = yaml.safe_load((CI / "Taskfile.yml").read_text())["tasks"]
GENERATED = {"copilot-setup-steps.yml"}  # made by OpenSpec
WORKFLOWS = [
    p for p in sorted((ROOT / ".github" / "workflows").glob("*.y*ml")) if p.name not in GENERATED
]


def steps(path):
    workflow = yaml.safe_load(path.read_text())
    for job in workflow["jobs"].values():
        for step in job["steps"]:
            yield workflow.get("env", {}) | job.get("env", {}) | step.get("env", {}), step


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_a_step_only_calls_a_task_and_gives_it_what_it_needs(path):
    for env, step in steps(path):
        if "run" in step:
            called = re.fullmatch(r"task ci:([\w:]+)", step["run"].strip())
            assert called, f"{path.name}: {step['run']!r} belongs into a task"
            needed = set(TASKS[called[1]].get("requires", {}).get("vars", [])) - {
                "TAG_NAME"
            }  # set by release:bump
            assert needed <= set(env), f"{path.name}: {called[1]} needs {needed - set(env)}"


def test_no_task_pastes_arguments_into_the_shell():
    assert not any("CLI_ARGS" in command for task in TASKS.values() for command in task["cmds"])


def test_every_script_belongs_to_a_task():
    commands = " ".join(command for task in TASKS.values() for command in task["cmds"])
    assert [s.name for s in CI.glob("*/*.sh") if f"/{s.parent.name}/{s.name}" not in commands] == []
