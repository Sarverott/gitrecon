"""Looking and concluding, a file per command."""

import argparse

from gitrecon.cli.analyze import (
    commits,
    contributors,
    gitgraph,
    imports,
    label,
    map,
    network,
    relations,
    repositories,
    score,
    status,
)

COMMANDS = (
    map,
    network,
    repositories,
    commits,
    imports,
    contributors,
    relations,
    score,
    gitgraph,
    label,
    status,
)  # in the order of --help


def register(sub: argparse._SubParsersAction) -> None:
    for command in COMMANDS:
        command.register(sub)
