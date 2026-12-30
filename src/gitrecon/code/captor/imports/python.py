"""Imports of Python files, read through ``ast``."""

from __future__ import annotations

import ast
import posixpath


def python_modules(files: set[str]) -> dict[str, str]:
    """Dotted module name -> file, for every Python file, from its source root and from the repository root."""
    folders_with_init = {
        posixpath.dirname(f) for f in files if posixpath.basename(f) == "__init__.py"
    }
    modules: dict[str, str] = {}
    for file in sorted(files):
        if not file.endswith((".py", ".pyi")):
            continue
        parts = file.rsplit(".", 1)[0].split("/")
        if parts[-1] == "__init__":
            parts = parts[:-1]
        root = len(parts) - 1  # the nearest ancestor that is not a package is the source root
        while root > 0 and "/".join(file.split("/")[:root]) in folders_with_init:
            root -= 1
        for start in {0, root}:
            if parts[start:]:
                modules.setdefault(".".join(parts[start:]), file)
    return modules


def python_targets(
    source: str, file: str, modules: dict[str, str], is_package: bool
) -> tuple[set[str], set[str]]:
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return set(), set()
    own = next((name for name, path in modules.items() if path == file), "")
    package = own.split(".") if is_package else own.split(".")[:-1]
    internal: set[str] = set()
    external: set[str] = set()

    def use(name: str) -> bool:
        # the longest prefix that is a module of the repository
        parts = name.split(".")
        for end in range(len(parts), 0, -1):
            if target := modules.get(".".join(parts[:end])):
                internal.add(target)
                return True
        return False

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if not use(alias.name):
                    external.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = (
                    package[: len(package) - (node.level - 1)]
                    if node.level - 1 <= len(package)
                    else []
                )
                prefix = ".".join([*base, *(node.module.split(".") if node.module else [])])
            else:
                prefix = node.module or ""
            found = [
                use(f"{prefix}.{alias.name}" if prefix else alias.name) for alias in node.names
            ]
            if not any(found) and not use(prefix) and not node.level and prefix:
                external.add(prefix.split(".")[0])
    internal.discard(file)
    return internal, external
