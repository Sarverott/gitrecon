"""``gitrecon translate``: offline translation."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_translate(args: argparse.Namespace, config: Config, out: Output) -> int:
    import sys

    from gitrecon.translate import argos

    try:
        match args.action:
            case "languages":
                if args.available:
                    out.listing(
                        argos.available_packages(),
                        data=lambda p: p,
                        url=lambda p: None,
                        text=lambda p: (
                            f"{p['from']:<4} -> {p['to']:<4} {p['from_name']} -> {p['to_name']}"
                        ),
                        summary=lambda found: (
                            f"-- {len(found)} directions in the Argos index; "
                            "install one: gitrecon translate install FROM TO"
                        ),
                    )
                else:
                    out.listing(
                        argos.installed_languages(),
                        data=lambda entry: entry,
                        url=lambda entry: None,
                        text=lambda e: (
                            f"{e['code']:<4} {e['name']:<22} -> {', '.join(e['to']) or '-'}"
                        ),
                        summary=lambda found: (
                            f"-- {len(found)} languages installed"
                            + ("" if found else "; see: gitrecon translate languages --available")
                        ),
                    )
            case "install":
                if len(args.words) != 2:
                    out.note(
                        "usage: gitrecon translate install FROM TO   (language codes, e.g. en pl)"
                    )
                    return 2
                out.note(
                    f"installing {args.words[0]} -> {args.words[1]} (a download of about 100 MB the first time)"
                )
                done = argos.install(*args.words)
                out.result(done, text=f"{done['status']}: {done['from_name']} -> {done['to_name']}")
            case "text":
                if not (args.source and args.to):
                    out.note(
                        "usage: gitrecon translate text --from CODE --to CODE [WORDS... | - for stdin]"
                    )
                    return 2
                text = sys.stdin.read() if args.words in ([], ["-"]) else " ".join(args.words)
                translated = argos.translate(text, args.source, args.to)
                out.result(
                    {"from": args.source, "to": args.to, "text": text, "translation": translated},
                    text=translated,
                )
    except (RuntimeError, LookupError) as error:
        out.note(str(error))
        return 1
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "translate", help="offline translation with Argos Translate: text, languages, install"
    )
    p.add_argument("action", choices=["text", "languages", "install"])
    p.add_argument(
        "words", nargs="*", help="text: the words (or - for stdin); install: FROM TO language codes"
    )
    p.add_argument("--from", dest="source", help="text: source language code, e.g. en")
    p.add_argument("--to", help="text: target language code, e.g. pl")
    p.add_argument(
        "--available",
        action="store_true",
        help="languages: what the Argos index offers, not what is installed",
    )
    add_output_flags(p, urls=False)
    p.set_defaults(func=cmd_translate, rest="words")
