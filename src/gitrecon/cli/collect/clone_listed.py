"""Clone the listed repositories and analyse the clones: the work behind both clone commands."""

from __future__ import annotations

import argparse
from pathlib import Path

from gitrecon.cli.collect.repository_options import repo_text
from gitrecon.cli.output import Output
from gitrecon.config import Config


def analyse_clones(
    results: list[dict], repos: list[dict], config: Config, out: Output, map_private: bool = False
) -> None:
    """Analyse what was cloned and keep it (raw buffer + map); a short ``analysis`` lands on each result."""
    from gitrecon.code import analyze_repo
    from gitrecon.code.store import save_analysis
    from gitrecon.hub.huggingface import default_local_dir

    analyses = []
    for result in results:
        if result["status"] == "failed":
            continue
        try:
            analysis = analyze_repo(result["path"])
        except Exception as error:
            out.note(f"analysis of {result['full_name']} failed: {error}")
            continue
        analyses.append(analysis)
        result["analysis"] = {
            "files": analysis["files"],
            "main_language": analysis["main_language"],
            "frameworks": analysis["frameworks"],
        }
    if analyses:
        private = (
            set() if map_private else {r["full_name"].lower() for r in repos if r.get("private")}
        )
        saved = save_analysis(analyses, config.raw_dir, default_local_dir(config), private=private)
        out.note(
            f"analysed {saved['buffered']} (raw buffer: {config.raw_dir / 'analysis'}; "
            f"{len(saved['mapped'])} new or changed in the map) - skip with --no-analysis"
        )


def clone_text(result: dict) -> str:
    line = f"{result['status']:<8} {result['full_name']}" + (
        f"  {result['error']}" if result["error"] else ""
    )
    if analysis := result.get("analysis"):
        tools = f"; {', '.join(analysis['frameworks'][:6])}" if analysis["frameworks"] else ""
        line += f"  [{analysis['main_language'] or '-'}, {analysis['files']} files{tools}]"
    return line


def clone_listed(
    repos: list[dict], args: argparse.Namespace, config: Config, out: Output, what: str
) -> int:
    from gitrecon.sources.github.cloning import default_clone_path
    from gitrecon.sources.github.repos import clone_repos

    path = Path(args.path).expanduser() if args.path else default_clone_path(what)

    chosen = repos[: args.limit] if args.limit else repos
    size = sum(r["size_kib"] for r in chosen) / 1024
    depth = f", depth {args.depth}" if args.depth else ""
    if args.dry_run:
        out.listing(
            chosen,
            text=lambda r: f"would clone {repo_text(r)}",
            data=lambda r: r,
            url=lambda r: r["url"],
            summary=f"-- {len(chosen)} of {len(repos)} repositories of {what}, about {size:,.1f} MiB on "
            f"GitHub{depth} -> {path}",
        )
        return 0
    out.note(
        f"cloning {len(chosen)} of {len(repos)} repositories of {what} (about {size:,.1f} MiB{depth}) "
        f"into {path}"
    )
    results = clone_repos(
        chosen,
        path,
        update=args.update,
        depth=args.depth,
        progress=out.note if not out.machine else None,
    )
    failed = [r for r in results if r["status"] == "failed"]
    if not args.no_analysis:
        analyse_clones(results, chosen, config, out, map_private=args.map_priv_repos)
    out.listing(
        results,
        text=clone_text,
        data=lambda r: r,
        url=lambda r: f"https://github.com/{r['full_name']}",
        summary=f"-- {len(results) - len(failed)} ok, {len(failed)} failed",
    )
    return 1 if failed else 0
