"""``gitrecon posts``: drafts of an article and posts from a digest."""

from __future__ import annotations

import argparse
from pathlib import Path

from gitrecon.cli.content.stamp import stamp
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_posts(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.digest import XaiClient, write_posts

    client = XaiClient(model=args.model) if args.model else XaiClient()
    if args.list_models:
        out.listing(client.models(), text=str, data=str)
        return 0
    posts = write_posts(
        client, Path(args.summary).read_text(encoding="utf-8"), language=args.language
    )
    path = posts.save(config.data_dir / "posts" / f"{stamp()}-{posts.article.slug or 'post'}")

    def text() -> str:
        tweets = [
            f"[tweet {i}/{len(posts.tweets)} {len(t)}c] {t}"
            for i, t in enumerate(posts.tweets, start=1)
        ]
        return "\n".join([posts.article.to_markdown(), *tweets])

    out.result({"path": str(path), "posts": posts.to_dict()}, text=text)
    for warning in posts.warnings:
        out.note(f"warning: {warning}")
    out.note(f"-- drafts saved in {path} (nothing was published)")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "posts", help="write SEO article + tweets from a digest with xAI (drafts only)"
    )
    p.add_argument("summary", nargs="?", help="digest markdown file")
    p.add_argument("--model", help="xAI model (default: $XAI_MODEL or grok-4)")
    p.add_argument("--language", default="English")
    p.add_argument("--list-models", action="store_true")
    add_output_flags(p, urls=False)
    p.set_defaults(func=cmd_posts)
