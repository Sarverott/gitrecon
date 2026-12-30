"""``gitrecon network``: relations around a user."""

from __future__ import annotations

import argparse

from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_network(args: argparse.Namespace, config: Config, out: Output) -> int:
    from gitrecon.mapping.activity import render
    from gitrecon.mapping.activity.network import collect_network, owner_network
    from gitrecon.sources.github.api import GitHubClient

    graph = collect_network(
        args.user,
        GitHubClient(config),
        include_orgs=not args.no_orgs,
        privacy=args.privacy,
        progress=out.note if args.verbose_progress else None,
    )
    net = owner_network(graph)
    name = lambda key: render._name(key, graph)  # noqa: E731
    computed: dict = {}
    if args.analyze:
        from gitrecon.mapping.activity.measure import analyze_network

        computed["analysis"] = analyze_network(graph, top=args.limit)
    if args.path_to:
        from gitrecon.mapping.activity.measure import connection

        computed["path"] = connection(graph, f"user:{args.user.lower()}", args.path_to)
        if computed["path"] is None:
            out.note(f"no connection from {args.user} to {args.path_to} in this network")

    def computed_text() -> list[str]:
        lines = []
        if analysis := computed.get("analysis"):
            central = analysis["centrality"]
            for what in ("owners", "repositories"):
                lines += [
                    "",
                    f"most connections pass through ({what}{', estimated' if central['estimated'] else ''}):",
                ]
                lines += [
                    f"  {c['between']:>7.1%}  {name(c['key']):<40} {c['ties']} ties"
                    for c in central[what]
                ] or ["  -"]
            groups = analysis["communities"]
            lines += ["", f"communities: {len(groups)}"]
            lines += [
                f"  {g['size']:>5}  around {name(g['hub']):<32} owners: {', '.join(map(name, g['owners'][:6])) or '-'}"
                + (" ..." if len(g["owners"]) > 6 else "")
                for g in groups[: args.limit]
            ]
            lines += ["", "growth, by creation date of the repositories listed today:"]
            lines += [
                f"  {y['year']}  +{y['own']:<4} own  +{y['forks']:<4} forks  {y['total']:>5} in all"
                for y in analysis["growth"]
            ]
        if path := computed.get("path"):
            lines += ["", f"from {args.user} to {args.path_to}, {len(path)} steps:"]
            lines += [f"  {name(s['from'])} -[{s['relation']}]-> {name(s['to'])}" for s in path]
        return lines

    def diagram() -> str:
        if args.format == "mindmap":
            user_key = next(
                (
                    k
                    for k, node in graph.nodes.items()
                    if node.kind == "user" and k.split(":", 1)[1] == args.user.lower()
                ),
                f"user:{args.user.lower()}",
            )
            return render.owner_mindmap(graph, user_key, max_repos=args.max_repos)
        if args.level == "repos":
            return render.repos_mermaid(graph, max_nodes=args.max_nodes, forks_only=args.forks_only)
        return render.owners_mermaid(graph, min_forks=args.min_forks)

    def summary() -> str:
        listed = sorted(
            (k for k, s in net["owners"].items() if s["repos"]),
            key=lambda k: -net["owners"][k]["repos"],
        )
        lines = [
            f"{len(graph.nodes)} nodes, {len(graph.edges)} relations around {args.user}",
            "",
            "owners:",
        ]
        for key in listed:
            s = net["owners"][key]
            lines.append(
                f"  {s['kind']:<5} {name(key):<26} {s['repos']:>4} repos {s['forks']:>4} forks  ★{s['stars']}"
            )
        lines += ["", "forks from (owner -> upstream owner):"]
        flows = sorted(
            ((n, s, t) for (s, t), n in net["forks"].items() if s != t), key=lambda f: -f[0]
        )
        lines += [f"  {n:>3}  {name(s):<26} -> {name(t)}" for n, s, t in flows[: args.limit]]
        if len(flows) > args.limit:
            lines.append(f"  ... {len(flows) - args.limit} more (--limit)")
        if graph.notes:
            lines += ["", "not seen:"] + [f"  {note}" for note in graph.notes]
        lines += computed_text()
        return "\n".join(lines)

    text = {
        "summary": summary,
        "mermaid": diagram,
        "mindmap": diagram,
        "dot": lambda: render.to_dot(graph),
    }[args.format]
    if args.save:
        folder = config.data_dir / "networks"
        folder.mkdir(parents=True, exist_ok=True)
        what = "mindmap" if args.format == "mindmap" else args.level
        legend = (
            "\nShapes: a circle is the user, a square an organization, a rounded box a repository, "
            "a hexagon the repository a fork comes from.\n"
            if what == "mindmap"
            else ""
        )
        path = folder / f"{args.user}-{what}.md"
        path.write_text(
            f"# Network of {args.user} ({what})\n{legend}\n```mermaid\n{diagram().rstrip()}\n```\n",
            encoding="utf-8",
        )
        out.note(f"saved {path}")
    if graph.notes and args.format != "summary":
        for note in graph.notes:
            out.note(f"note: {note}")
    out.result(
        render.to_json(graph) | {"notes": graph.notes} | computed,
        text=text,
        urls=(node.html_url for node in graph.nodes.values() if node.html_url),
    )
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "network",
        help="relations around a user: repositories, organizations, where forks come from",
    )
    p.add_argument("user", help="GitHub nickname, e.g. sarverott")
    p.add_argument(
        "--format",
        choices=["summary", "mermaid", "mindmap", "dot"],
        default="summary",
        help="summary (default), a Mermaid flowchart, a Mermaid mindmap of the owner, or Graphviz DOT",
    )
    p.add_argument(
        "--max-repos",
        type=int,
        default=10,
        help="mindmap: repositories shown per owner (most starred)",
    )
    p.add_argument(
        "--level",
        choices=["owners", "repos"],
        default="owners",
        help="diagram zoom: owners (who forks from whom) or repositories grouped by owner",
    )
    p.add_argument(
        "--min-forks", type=int, default=1, help="owners level: draw fork flows of at least N"
    )
    p.add_argument(
        "--max-nodes", type=int, default=150, help="repos level: most connected N repositories"
    )
    p.add_argument(
        "--forks-only",
        action="store_true",
        help="repos level: only repositories in a fork relation",
    )
    p.add_argument(
        "--analyze",
        action="store_true",
        help="summary, --json: also what most connections pass through, communities, growth per year",
    )
    p.add_argument(
        "--path-to",
        metavar="NAME",
        help="summary, --json: also the shortest connection to a login or owner/repository in the network",
    )
    p.add_argument("--no-orgs", action="store_true", help="only the user's own repositories")
    p.add_argument(
        "--privacy",
        choices=["public", "all"],
        default="public",
        help="all: private too (own token)",
    )
    p.add_argument(
        "--limit",
        type=int,
        default=25,
        help="summary: how many fork flows (and rows of --analyze) to list",
    )
    p.add_argument(
        "--save", action="store_true", help="write the diagram to data/networks/<user>-<level>.md"
    )
    p.add_argument(
        "--progress",
        dest="verbose_progress",
        action="store_true",
        help="say what is being collected",
    )
    add_output_flags(p)  # --json: nodes, edges and the owner overview; --urls: every node's page
    p.set_defaults(func=cmd_network)
