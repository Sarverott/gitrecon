"""``gitrecon digest``: summarize any amount of text with a local model."""

from __future__ import annotations

import argparse
from pathlib import Path

from gitrecon.cli.content.stamp import stamp
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config
from gitrecon.storage import RawBuffer


def _digest_lines(spec: str, config: Config):
    from gitrecon.digest import inputs

    kind, _, target = spec.partition(":")
    match kind:
        case "stars":
            from gitrecon.sources.github import stars
            from gitrecon.sources.github.api import GitHubClient

            return inputs.star_lines(
                stars.starred(GitHubClient(config), target)
            ), f"stars of {target}"
        case "labels":
            from gitrecon.analysis import Labeler

            labeler = Labeler()
            labeler.ingest(RawBuffer(config.raw_dir).read(target or None))
            return inputs.label_lines(labeler.run()), "activity labels"
        case "links":
            from gitrecon.sources.web.links import load_catalog

            return inputs.link_lines(
                load_catalog(config.links_catalog)
            ), "harvested data source links"
        case "file":
            return inputs.file_lines(Path(target)), Path(target).name
    raise SystemExit(
        f"unknown digest input {spec!r}: stars:USER | labels[:SOURCE] | links | file:PATH"
    )


def cmd_digest(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.digest import OllamaClient, Summarizer

    lines, topic = _digest_lines(args.input, config)
    client = OllamaClient(model=args.model) if args.model else OllamaClient()
    summarizer = Summarizer(
        client, topic=args.topic or topic, max_chars=args.chunk_chars, progress=out.note
    )
    summary = summarizer.summarize(lines)
    path = (
        config.data_dir
        / "digests"
        / f"{stamp()}-{args.input.replace(':', '-').replace('/', '_')}.md"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<!-- {topic} | {client.model} -->\n\n{summary}\n", encoding="utf-8")
    out.result(
        {
            "input": args.input,
            "topic": args.topic or topic,
            "model": client.model,
            "path": str(path),
            "summary": summary,
        },
        text=summary,
    )
    out.note(f"-- saved {path}")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("digest", help="summarize big data with a local Ollama model (map-reduce)")
    p.add_argument("input", help="stars:USER | labels[:SOURCE] | links | file:PATH")
    p.add_argument("--model", help="Ollama model (default: $OLLAMA_MODEL or llama3)")
    p.add_argument("--topic")
    p.add_argument("--chunk-chars", type=int, default=16_000)
    add_output_flags(p, urls=False)
    p.set_defaults(func=cmd_digest)
