"""``gitrecon blog``: a blog article and its feeds."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config
from gitrecon.storage import RawBuffer


def cmd_blog(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.sources.web import blog

    index_html = blog.fetch_html(args.url)
    feeds = blog.discover_feeds(index_html, args.url)
    links = blog.article_links(index_html, args.url)[: args.limit]
    out.note(f"{len(links)} articles, feeds: {', '.join(feeds) or '-'}")
    articles = [blog.html_to_article(url, blog.fetch_html(url), args.url) for url in links]
    if args.save:
        RawBuffer(config.raw_dir).append(
            "blogs",
            (a.to_record() for a in articles),
            suffix=blog.article_name(args.url).lower().replace(" ", "-") or "blog",
        )
    if args.dump and not out.machine:
        print(f"# {args.url}\n\t-" + "\n\t-".join(links) + "\n\n---\n")
        print("\n\n---\n\n".join(a.to_markdown() for a in articles))
        return 0
    out.listing(articles, text=lambda a: f"{a.url_checksum:>10}  {len(a.markdown):>7}c  {a.name}")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("blog", help="harvest articles of a blog as markdown (default: Apokryf)")
    p.add_argument("url", nargs="?", default="https://blog.apokryf.pl")
    p.add_argument("--limit", type=int)
    p.add_argument(
        "--dump", action="store_true", help="print articles in the notebook's dump format"
    )
    p.add_argument("--save", action="store_true", help="store articles in the raw buffer")
    add_output_flags(p)
    p.set_defaults(func=cmd_blog)
