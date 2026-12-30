"""Check that BOS reads this project as it works: the craft loop, and the rules of docs/almanac/.

The settings are shared: `bos` (npm, `task install`) and flow.py read the same file, each with its own code.
What only flow.py knows (topics, redrafts, a breaking change) is not compared: BOS ignores it.

The rules are tried on described cases (CASES), so that a rule reworded here, or a new universal rule of BOS,
does not turn an answer round unnoticed.
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOS = ROOT / "node_modules" / ".bin" / "bos"

CASES = {
    "Cleo opens a pull request": "allowed",
    "Cleo pushes dev-Cleo/feat/star-ties": "allowed",
    "Cleo pushes development": "violation",
    "Cleo pushes master": "violation",
    "Cleo commits with --no-verify": "violation",
    "Cleo merges a pull request": "ask",
    "Cleo publishes the map": "ask",
}


def bos(*args):
    """The answer of a `bos` command about this project, as data."""
    if not BOS.exists():
        raise SystemExit("bos is missing: task install (or npm ci)")
    done = subprocess.run(
        [BOS, *args, f"--dir={ROOT}", "--json"], text=True, capture_output=True, check=False
    )
    if done.returncode:
        raise SystemExit(f"bos {' '.join(args)} failed:\n{done.stderr or done.stdout}")
    return json.loads(done.stdout)


def flow():
    spec = importlib.util.spec_from_file_location("bos_flow", ROOT / ".github" / "bos" / "flow.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.CONFIG = ROOT / module.CONFIG
    return module


def ours(module):
    """The loop as flow.py runs it, in the words of `bos flow explain --json`."""
    config = module.load_config()
    loop, steps = config["loop"], {}
    for station in loop["stations"]:
        target = module.primary_target(config, station)
        steps[station] = {
            "to": target,
            "automerge": module.automerge_allowed(config, station, target),
            "back": loop["directions"][station][1:],
        }
    return {
        "steps": steps,
        "autocreate": loop["autocreate"],
        "release": module.RELEASE_BRANCH,
        "contributors": loop["contributors"],
        "feeders": loop["feeders"],
        "bump": module.increments(config)[0].lower(),
    }


def theirs(answer):
    data = answer["data"]
    return {
        "steps": {
            s["from"]: {key: s[key] for key in ("to", "automerge", "back")} for s in answer["steps"]
        },
        "autocreate": data["autocreate"],
        "release": data["release"],
        "contributors": data["contributors"],
        "feeders": data["feeders"],
        "bump": answer["versioning"]["bumps"][data["release"]],
    }


def differences(here, there):
    return [
        f"{key}: flow.py has {here[key]}, bos has {there[key]}"
        for key in here
        if here[key] != there[key]
    ]


def misjudged():
    """The cases on which BOS, reading docs/almanac/, does not answer as CASES says."""
    answers = {case: bos("almanac", "judge", case)["judgement"]["verdict"] for case in CASES}
    return [
        f"{case}: {verdict}, not {CASES[case]}"
        for case, verdict in answers.items()
        if verdict != CASES[case]
    ]


def main():
    answer = bos("flow", "explain")
    found = differences(ours(flow()), theirs(answer))
    if answer["source"] == "default":
        found.insert(0, "bos did not find .github/bos.json and answers with its default loop")
    if found:
        sys.exit("BOS and flow.py read the loop differently:\n  " + "\n  ".join(found))
    if wrong := misjudged():
        sys.exit("BOS judges by the almanac otherwise than expected:\n  " + "\n  ".join(wrong))
    print(
        f"BOS and flow.py read the same loop, and the almanac judges {len(CASES)} cases as expected."
    )


if __name__ == "__main__":
    main()
