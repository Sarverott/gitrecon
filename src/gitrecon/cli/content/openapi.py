"""``gitrecon openapi``: the interface as an OpenAPI document."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, dumps
from gitrecon.config import Config


def cmd_openapi(args: argparse.Namespace, config: Config, out: Output) -> int:
    import yaml

    from gitrecon.openapi import build

    document = build()
    print(
        dumps(document)
        if args.format == "json"
        else yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=110),
        end="",
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "openapi", help="gitrecon's commands and tasks as one OpenAPI document (generated)"
    )
    p.add_argument("--format", choices=["yaml", "json"], default="yaml")
    p.set_defaults(func=cmd_openapi)
