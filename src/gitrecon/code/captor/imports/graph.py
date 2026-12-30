"""Which file uses which: the graph of a repository."""

from __future__ import annotations

import posixpath
from collections import Counter
from pathlib import Path
from typing import Any

import networkx as nx

from gitrecon.code.analyze import MAX_FILE_BYTES, _read, repo_files
from gitrecon.code.captor.imports.patterns import resolve, rules
from gitrecon.code.captor.imports.php import php_uses, psr4_folders
from gitrecon.code.captor.imports.python import python_modules, python_targets
from gitrecon.code.captor.modules import READERS
from gitrecon.code.peeker.languages import detect

TOP = 15


def import_graph(path: str | Path, untracked: bool = False) -> dict[str, Any]:
    """``{"files": [...], "edges": [[from, to]], "external": {name: files using it}, ...}`` with a summary.

    ``untracked=True`` reads new, not yet tracked files too (see ``repo_files``).
    """
    root = Path(path).expanduser().resolve()
    listed = {
        p.relative_to(root).as_posix(): p
        for p in dict.fromkeys(repo_files(root, untracked=untracked))
    }
    files = set(listed)
    by_suffix: dict[str, list[str]] = {}
    for file in files:
        by_suffix.setdefault(posixpath.basename(file), []).append(file)
    modules = python_modules(files)
    packages = {posixpath.dirname(f) for f in files if posixpath.basename(f) == "__init__.py"}
    psr4 = psr4_folders(root)
    table = rules()
    readers: dict[str, Any] = {}  # built when the first file of the language is met

    def text_of(file: str) -> str | None:
        real = listed[file]
        return _read(real) if real.stat().st_size <= MAX_FILE_BYTES else None

    graph = nx.DiGraph()
    external: Counter[str] = Counter()
    read: Counter[str] = Counter()
    for file, real in sorted(listed.items()):
        language = detect(real)
        if language is None or not (
            language.name == "Python" or language.name in table or language.name in READERS
        ):
            continue
        try:
            if real.stat().st_size > MAX_FILE_BYTES:
                continue
        except OSError:
            continue
        text = _read(real)
        if text is None:
            continue
        read[language.name] += 1
        graph.add_node(file, language=language.name)
        if language.name == "Python":
            inside, outside = python_targets(
                text,
                file,
                modules,
                posixpath.basename(file) == "__init__.py" and posixpath.dirname(file) in packages,
            )
        elif language.name in READERS:
            if language.name not in readers:
                readers[language.name] = READERS[language.name](files, text_of)
            inside, outside = readers[language.name].targets(file, text)
        else:
            spec = table[language.name]
            inside, outside = set(), set()
            for pattern in spec["patterns"]:
                for target in pattern.findall(text):
                    if (found := resolve(target, file, spec, files, by_suffix)) and found != file:
                        inside.add(found)
                    elif not target.startswith("."):
                        outside.add(
                            target.split("/")[0]
                            if not target.startswith("@")
                            else "/".join(target.split("/")[:2])
                        )
            for pattern in spec.get("external", []):
                outside.update(pattern.findall(text))
            if spec.get("psr4") and psr4:
                more_inside, more_outside = php_uses(text, psr4, files)
                inside |= more_inside - {file}
                outside |= more_outside
        for target in inside:
            graph.add_edge(file, target)
        external.update(outside)

    cycles = sorted(
        (sorted(group) for group in nx.strongly_connected_components(graph) if len(group) > 1),
        key=lambda group: (-len(group), group),
    )
    used = sorted(graph.in_degree, key=lambda kv: (-kv[1], kv[0]))
    using = sorted(graph.out_degree, key=lambda kv: (-kv[1], kv[0]))
    return {
        "path": str(root),
        "name": root.name,
        "languages": dict(read.most_common()),
        "files": sorted(graph.nodes),
        "edges": sorted([source, target] for source, target in graph.edges),
        "most_used": [{"file": f, "used_by": n} for f, n in used[:TOP] if n],
        "uses_most": [{"file": f, "uses": n} for f, n in using[:TOP] if n],
        "unconnected": sorted(f for f in graph.nodes if graph.degree(f) == 0),
        "cycles": cycles,
        "external": dict(external.most_common()),
    }


def folder_edges(graph: dict[str, Any], depth: int = 3) -> Counter[tuple[str, str]]:
    """The graph collapsed to folders ``depth`` levels deep: ``(from, to) -> imports``."""

    def folder(file: str) -> str:
        parts = file.split("/")[:-1]
        return "/".join(parts[:depth]) or "."

    edges: Counter[tuple[str, str]] = Counter()
    for source, target in graph["edges"]:
        if folder(source) != folder(target):
            edges[(folder(source), folder(target))] += 1
    return edges
