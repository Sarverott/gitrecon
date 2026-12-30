"""Content commands, a file each: digests, posts, text, translation."""

import argparse

from gitrecon.cli.content import digest, openapi, posts, save, text, translate

COMMANDS = (digest, posts, text, translate, save, openapi)  # in the order of --help


def register(sub: argparse._SubParsersAction) -> None:
    for command in COMMANDS:
        command.register(sub)
