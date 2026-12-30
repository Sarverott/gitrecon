"""``gitrecon save``: one commit of everything."""

from __future__ import annotations

import argparse
from pathlib import Path

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_save(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon import committing

    repo = Path(args.path).expanduser().resolve()
    message = committing.save_message(repo)
    if message is None:
        out.note("nothing changed: nothing to save")
        return 0
    if args.dry_run:
        out.result({"message": message, "committed": False}, text=message)
        out.note("-- one commit with this message; nothing was committed")
        return 0
    done = committing.save(repo)
    out.result(
        done,
        text=f"saved as {done['sha']}: {message.splitlines()[0]}"
        if done["committed"]
        else f"NOT saved - the commit was refused:\n{done['error']}",
    )
    return 0 if done["committed"] else 1


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "save", help="commit everything that changed as one commit; the message is written for you"
    )
    p.add_argument(
        "path", nargs="?", default=".", help="the repository (default: the current folder)"
    )
    p.add_argument("--dry-run", action="store_true", help="show the message, commit nothing")
    add_output_flags(p, urls=False)
    p.set_defaults(func=cmd_save)
