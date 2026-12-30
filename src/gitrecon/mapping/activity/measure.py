"""What the network around a user says when it is computed on: centrality, communities, paths, growth.

    graph = collect_network("sarverott")
    analyze_network(graph)
    connection(graph, "user:sarverott", "remy/mit-license")

All of it is about the drawn network - repositories, owners and the relations gitrecon collected -
not about GitHub as a whole. Relations count in both directions: a fork ties two repositories
whichever way it points. The same network gives the same answer on every run.
"""

from __future__ import annotations

from typing import Any

import networkx as nx

from gitrecon.mapping.activity.graph import ActivityGraph

SAMPLE = 400  # betweenness is exact up to this many nodes, estimated from as many beyond
SEED = 2017
TOP = 10


def undirected(graph: ActivityGraph) -> nx.Graph:
    """The network without directions, nodes and edges in a fixed order (the seed relies on it)."""
    plain = nx.Graph()
    plain.add_nodes_from(sorted(graph.nodes))
    plain.add_edges_from(
        sorted({tuple(sorted((e.source, e.target))) for e in graph.edges if e.source != e.target})
    )
    return plain


def centrality(plain: nx.Graph, top: int = TOP) -> dict[str, Any]:
    """Which owners and which repositories the connections pass through.

    ``between``: the share of shortest connections between others that lead through the node.
    """
    size = len(plain)
    between = nx.betweenness_centrality(plain, k=SAMPLE if size > SAMPLE else None, seed=SEED)
    ranked = [
        {"key": key, "between": round(between[key], 4), "ties": plain.degree(key)}
        for key in sorted(plain, key=lambda k: (-between[k], -plain.degree(k), k))
        if between[key] > 0
    ]
    return {
        "owners": [r for r in ranked if not r["key"].startswith("repo:")][:top],
        "repositories": [r for r in ranked if r["key"].startswith("repo:")][:top],
        "estimated": size > SAMPLE,
    }


def communities(plain: nx.Graph) -> list[dict[str, Any]]:
    """Groups that connect more among themselves than outwards (Louvain), largest first; loners left out.

    A group is named by its member with the most ties inside it.
    """
    groups = nx.community.louvain_communities(plain, seed=SEED)
    found = []
    for group in groups:
        if len(group) < 2:
            continue
        inside = plain.subgraph(group)
        hub = min(group, key=lambda key: (-inside.degree(key), key))
        found.append(
            {
                "hub": hub,
                "size": len(group),
                "owners": sorted(k for k in group if not k.startswith("repo:")),
                "members": sorted(group),
            }
        )
    return sorted(found, key=lambda g: (-g["size"], g["hub"]))


def growth(graph: ActivityGraph) -> list[dict[str, int]]:
    """Repositories created per year - own and forks - and how many there were by its end.

    From the creation dates of the repositories listed today: deleted ones are missing.
    """
    years: dict[int, dict[str, int]] = {}
    for node in graph.nodes.values():
        created = node.raw.get("created_at") if node.kind == "repo" and node.raw else None
        if created:
            year = years.setdefault(int(str(created)[:4]), {"own": 0, "forks": 0})
            year["forks" if node.fork else "own"] += 1
    total, rows = 0, []
    for year in range(min(years), max(years) + 1) if years else ():
        counts = years.get(year, {"own": 0, "forks": 0})
        total += sum(counts.values())
        rows.append({"year": year, **counts, "total": total})
    return rows


def analyze_network(graph: ActivityGraph, top: int = TOP) -> dict[str, Any]:
    plain = undirected(graph)
    return {
        "centrality": centrality(plain, top),
        "communities": communities(plain),
        "growth": growth(graph),
    }


def find_key(graph: ActivityGraph, name: str) -> str | None:
    """A node by its key, ``owner/repository`` or a login; letter case does not matter."""
    name = name.lower()
    candidates = (
        [name]
        if ":" in name
        else [f"repo:{name}"]
        if "/" in name
        else [f"user:{name}", f"org:{name}"]
    )
    return next((key for key in candidates if key in graph.nodes), None)


def connection(graph: ActivityGraph, start: str, name: str) -> list[dict[str, str]] | None:
    """The shortest connection from ``start`` to a node, one step per relation; ``None`` when there is none.

    A step is ``{"from", "relation", "to"}``; ``~fork_of`` is ``fork_of`` walked backwards.
    """
    target, plain = find_key(graph, name), undirected(graph)
    if target is None or start not in plain or not nx.has_path(plain, start, target):
        return None
    way = min(nx.all_shortest_paths(plain, start, target))
    relations: dict[tuple[str, str], str] = {}
    for edge in sorted(graph.edges, key=lambda e: e.relation, reverse=True):
        relations[(edge.source, edge.target)] = edge.relation
    return [
        {"from": a, "relation": relations.get((a, b)) or f"~{relations[(b, a)]}", "to": b}
        for a, b in zip(way, way[1:], strict=False)
    ]
