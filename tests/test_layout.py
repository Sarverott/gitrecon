"""The source tree stays readable: a file per command, short modules, links that lead somewhere."""

import argparse
import re
from pathlib import Path

from gitrecon.cli import build_parser

ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "src" / "gitrecon"
LONGEST = 300


def commands():
    parser = build_parser()
    return next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction)).choices


def test_a_command_is_found_by_its_name():
    elsewhere = {"analyze": "gitrecon.cli.analyze.repositories", "menu": "gitrecon.cli"}
    for name, parser in commands().items():
        module = parser.get_default("func").__module__
        expected = elsewhere.get(name) or name.replace("-", "_")
        assert module == expected or module.endswith(f".{expected}"), f"{name} is in {module}"


def test_no_module_grows_too_long():
    lengths = {
        str(p.relative_to(SOURCE)): len(p.read_text().splitlines()) for p in SOURCE.rglob("*.py")
    }
    assert {name: n for name, n in lengths.items() if n > LONGEST and name != "tui/app.py"} == {}


def test_links_of_the_readme_into_the_source_exist():
    paths = re.findall(
        r"gitrecon/(?:blob|tree)/master/(src/[^\s\")]+)", (ROOT / "README.md").read_text()
    )
    assert paths and [p for p in paths if not (ROOT / p).exists()] == []
