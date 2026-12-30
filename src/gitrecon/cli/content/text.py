"""``gitrecon text``: convert and count text."""

from __future__ import annotations

import argparse
from pathlib import Path

from gitrecon.cli.output import Output, add_output_flags, dumps
from gitrecon.config import Config


def cmd_text(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.text import markdown, tokenizer
    from gitrecon.text.rat import build_rat

    local = Path(args.url).expanduser()
    md_text = (
        local.read_text(encoding="utf-8") if local.is_file() else markdown.fetch_text(args.url)
    )
    match args.action:
        case "toc":
            html = markdown.render_toc(md_text)
            out.result({"url": args.url, "toc_html": html}, text=html)
        case "tokens":
            sentences = tokenizer.text_to_tokenchain_sentences(markdown.md_to_text(md_text))
            out.result(sentences, text=lambda: dumps(sentences))  # data either way
        case "requirements":
            from gitrecon.humanish.requirements import find_requirements, summarize_requirements

            found = find_requirements(md_text if args.raw else markdown.md_to_text(md_text))
            out.listing(
                found,
                text=lambda r: f"{r.level:<14} line {r.line:<5} {r.sentence}",
                data=lambda r: r.to_json(),
                url=lambda r: None,
                summary="-- "
                + (
                    ", ".join(f"{n} {level}" for level, n in summarize_requirements(found).items())
                    or "no requirement keywords (MUST, SHOULD, MAY ... in capitals)"
                ),
            )
        case "rat":
            build = build_rat(markdown.md_to_text(md_text))
            out.result(
                {
                    "url": args.url,
                    "size": len(build.script),
                    "lines": build.lines,
                    "glossary": dict(build.glossary),
                    "script": build.script,
                },
                text=build.script,
            )
            out.note(f"-- RAT size {len(build.script)}, lines {build.lines}")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "text", help="markdown/tokenizer/RAT experiments and requirement sentences of a URL or file"
    )
    p.add_argument("action", choices=["toc", "tokens", "rat", "requirements"])
    p.add_argument(
        "url", nargs="?", default="https://taskfile.dev/llms.txt", help="a URL or a local file"
    )
    p.add_argument(
        "--raw",
        action="store_true",
        help="requirements: the text is plain (an RFC .txt), not markdown",
    )
    add_output_flags(p, urls=False)
    p.set_defaults(func=cmd_text)
