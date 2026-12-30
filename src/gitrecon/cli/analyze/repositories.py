"""``gitrecon analyze``: what cloned repositories are made of."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_analyze(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.code import analyze_repo, find_repos

    if args.deep:
        from gitrecon.code.captor import structure

        if not structure.available():
            out.note(
                "--deep needs the code extra (uv sync --extra code); continuing with the quick reading only"
            )
    repos = [repo for path in args.path for repo in find_repos(path)]
    if not repos:
        out.note(
            f"no repository in {', '.join(args.path)} (a folder with .git, or a folder of such folders)"
        )
        return 2
    results = []
    for repo in repos:
        if len(repos) > 1:
            out.note(f"analysing {repo.name}")
        results.append(analyze_repo(repo, deep=args.deep))

    def text(r: dict) -> str:
        lines = [f"{r['name']}  ({r['files']} files, main language: {r['main_language'] or '-'})"]
        for name, e in list(r["languages"].items())[: args.limit]:
            detail = (
                f"code {e['code']:>6}  comments {e['comment']:>5}"
                if e.get("code")
                else f"lines {e['lines']:>6}"
            )
            lines.append(
                f"  {name:<18} {e['files']:>5} files {e['bytes'] / 1024:>9.1f} KiB  {detail}"
            )
        if r["frameworks"]:
            lines.append("  frameworks & tools: " + ", ".join(r["frameworks"]))
        if py := r.get("python"):
            lines.append(
                f"  python: {py['functions']} functions, {py['classes']} classes, docstrings "
                f"{py['docstring_ratio']:.0%}; imports: {', '.join(list(py['imports'])[:10])}"
            )
        for name, s in (r.get("structure") or {}).items():
            counts = ", ".join(f"{v} {k}" for k, v in s["defined_kinds"].items())
            lines.append(
                f"  structure {name}: {counts or 'nothing defined'}"
                + (f" ({s['unread']} of {s['files']} files unread)" if s["unread"] else "")
            )
        if r["names"]:
            lines.append("  names: " + ", ".join(list(r["names"])[:15]))
        if r["url_count"]:
            lines.append(f"  links in code: {r['url_count']}")
        return "\n".join(lines)

    from gitrecon.code.store import describe, save_analysis

    for result in results:
        describe(result)
    if args.format == "pie" and not out.machine:
        from gitrecon.mapping.history.contributors import pie

        shares: dict[str, float] = {}
        for r in results:
            for name, e in r["languages"].items():
                if e["kind"] in ("code", "markup"):
                    shares[name] = shares.get(name, 0) + round(e["bytes"] / 1024, 1)
        title = results[0]["name"] if len(results) == 1 else f"{len(results)} repositories"
        print(pie(shares, f"Languages of {title} (KiB of code)", top=args.limit), end="")
    else:
        out.listing(
            results,
            text=text,
            data=lambda r: r,
            url=lambda r: None,
            summary=f"-- {len(results)} repositories analysed" if len(results) > 1 else None,
        )
    if not args.no_save:
        from gitrecon.hub.huggingface import default_local_dir

        private: set[str] = set()
        if not args.map_priv_repos:
            from gitrecon.code.store import not_public
            from gitrecon.sources.github.api import GitHubClient

            private = not_public(results, GitHubClient(config))
        saved = save_analysis(results, config.raw_dir, default_local_dir(config), private=private)
        out.note(
            f"saved: {saved['buffered']} to the raw buffer ({config.raw_dir / 'analysis'}), "
            f"{len(saved['mapped'])} new or changed in the map"
            + (
                f"; kept out of the map (no origin, private or not shown public - --map-priv-repos "
                f"writes them too): {', '.join(saved['unmapped'])}"
                if saved["unmapped"]
                else ""
            )
        )
    if out.urls:
        for url in dict.fromkeys(u for r in results for u in r["urls"]):
            print(url)
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "analyze", help="what cloned repositories are made of: languages, structure, frameworks"
    )
    p.add_argument(
        "path",
        nargs="*",
        default=["."],
        help="repositories, or folders of repositories such as ~/__WORKSHOP/forge/rattish (default: .)",
    )
    p.add_argument(
        "--limit", type=int, default=8, help="languages listed per repository (pie: slices)"
    )
    p.add_argument(
        "--format",
        choices=["summary", "pie"],
        default="summary",
        help="summary (default) or a Mermaid pie of the languages, all given repositories together",
    )
    p.add_argument(
        "--deep",
        action="store_true",
        help="CaptorLex step 1: also functions, methods, classes per language (tree-sitter; code extra)",
    )
    p.add_argument(
        "--map-priv-repos",
        action="store_true",
        help="write private repositories to the map dataset too (by default only public ones; "
        "the map gets published)",
    )
    p.add_argument(
        "--no-save",
        action="store_true",
        help="only print: by default results go to the raw buffer and the map dataset",
    )
    add_output_flags(p)  # --json: the full analysis; --urls: links found in code and comments
    p.set_defaults(func=cmd_analyze, rest="path", rest_default=["."])
