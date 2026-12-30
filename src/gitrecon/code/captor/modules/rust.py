"""Rust: modules hang under crate roots, declared by ``mod``."""

from __future__ import annotations

import posixpath
import re
import tomllib

from gitrecon.code.captor.modules.shared import (
    BLOCK_COMMENT,
    LINE_COMMENT,
    Targets,
    Texts,
    folder_of,
)

RUST_MOD = re.compile(
    r'(?:#\[path[ \t]*=[ \t]*"([^"]+)"\]\s*)?^[ \t]*(?:pub(?:\([^)]*\))?[ \t]+)?mod[ \t]+(?:r#)?(\w+)[ \t]*;',
    re.MULTILINE,
)


RUST_USE = re.compile(r"^[ \t]*(?:pub(?:\([^)]*\))?[ \t]+)?use[ \t\n]+([^;]+);", re.MULTILINE)


RUST_CRATE_PATH = re.compile(r"(?<![\w:])\$?crate((?:::\w+)+)")


RUST_EXTERN = re.compile(r"^[ \t]*(?:pub[ \t]+)?extern[ \t]+crate[ \t]+(\w+)", re.MULTILINE)


RUST_ROOTS = re.compile(
    r"^(?:src/(?:lib|main)\.rs|build\.rs|(?:src/bin|tests|examples|benches)/(?:[^/]+|[^/]+/main)\.rs)$"
)


def expand(tree: str) -> list[list[str]]:
    """``a::{b, c::{self, d as e}}`` -> ``[[a, b], [a, c, self], [a, c, d]]``."""
    tree = tree.strip()
    open_at = tree.find("{")
    if open_at < 0:
        path = tree.split(" as ")[0]
        return [[part.strip().removeprefix("r#") for part in path.split("::") if part.strip()]]
    head = [part.strip() for part in tree[:open_at].split("::") if part.strip()]
    branches, depth, start = [], 0, open_at + 1
    for at in range(open_at, len(tree)):
        if tree[at] == "{":
            depth += 1
        elif tree[at] == "}":
            depth -= 1
        if (tree[at] == "," and depth == 1) or (tree[at] == "}" and depth == 0):
            if branch := tree[start:at].strip():
                branches.append(branch)
            start = at + 1
            if depth == 0:
                break
    return [head + path for branch in branches for path in expand(branch)]


class RustCrates:
    def __init__(self, files: set[str], text: Texts) -> None:
        self.files = files
        self.libraries: dict[str, str] = {}  # crate name, as code writes it -> its lib root
        self.place: dict[str, tuple[str, tuple[str, ...]]] = {}  # file -> (crate root, module path)
        self.tree: dict[str, dict[tuple[str, ...], str]] = {}  # crate root -> module path -> file
        roots: list[str] = []
        for manifest in sorted(f for f in files if posixpath.basename(f) == "Cargo.toml"):
            folder = folder_of(manifest)
            try:
                data = tomllib.loads(text(manifest) or "")
            except tomllib.TOMLDecodeError:
                continue
            if "package" not in data:  # a workspace only
                continue
            library = data.get("lib") or {}
            lib_root = posixpath.normpath(posixpath.join(folder, library.get("path", "src/lib.rs")))
            name = library.get("name") or data["package"].get("name")
            if name and lib_root in files:
                self.libraries[str(name).replace("-", "_")] = lib_root
                roots.append(lib_root)
            prefix = f"{folder}/" if folder else ""
            named = [
                b["path"] for b in data.get("bin") or [] if isinstance(b, dict) and b.get("path")
            ]
            roots += [
                r for r in (posixpath.normpath(prefix + path) for path in named) if r in files
            ]
            roots += sorted(
                f for f in files if f.startswith(prefix) and RUST_ROOTS.match(f[len(prefix) :])
            )
        for root in dict.fromkeys(roots):
            self._walk(root, text)

    def _walk(self, root: str, text: Texts) -> None:
        """Follow ``mod x;`` from a crate root. A file reached from two roots belongs to the first."""
        tree = self.tree[root] = {(): root}
        waiting = [(root, ())]
        while waiting:
            file, path = waiting.pop()
            self.place.setdefault(file, (root, path))
            for name, child in self._children(file, text(file) or "", is_root=not path).items():
                if child not in tree.values():
                    tree[(*path, name)] = child
                    waiting.append((child, (*path, name)))

    def _children(self, file: str, source: str, is_root: bool) -> dict[str, str]:
        folder, stem = folder_of(file), posixpath.basename(file).removesuffix(".rs")
        base = folder if is_root or stem == "mod" else posixpath.join(folder, stem)
        found = {}
        for explicit, name in RUST_MOD.findall(BLOCK_COMMENT.sub("", source)):
            candidates = (
                [posixpath.join(folder, explicit)]
                if explicit
                else [posixpath.join(base, name + ".rs"), posixpath.join(base, name, "mod.rs")]
            )
            for candidate in map(posixpath.normpath, candidates):
                if candidate in self.files:
                    found[name] = candidate
                    break
        return found

    def _lookup(self, root: str, path: list[str]) -> str:
        tree = self.tree[root]
        return next(
            tree[tuple(path[:end])] for end in range(len(path), -1, -1) if tuple(path[:end]) in tree
        )

    def targets(self, file: str, source: str) -> Targets:
        inside: set[str] = set()
        outside: set[str] = set()
        root, own = self.place.get(file, (None, ()))
        if root:
            inside.update(self._children(file, source, is_root=not own).values())
        source = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", source))
        outside.update(name for name in RUST_EXTERN.findall(source) if name not in self.libraries)
        paths = [
            path
            for tree in RUST_USE.findall(source)
            for path in expand(re.sub(r"\s+", " ", tree))
            if path
        ]
        paths += [
            ["crate", *found.strip(":").split("::")] for found in RUST_CRATE_PATH.findall(source)
        ]
        for first, *rest in paths:
            if first in ("crate", "self", "super"):
                if root is None:
                    continue
                base = [] if first == "crate" else list(own)
                if first == "super":
                    base = base[:-1]
                    while rest and rest[0] == "super":
                        base, rest = base[:-1], rest[1:]
                inside.add(self._lookup(root, base + rest))
            elif root and (*own, first) in self.tree[root]:  # a child module named without self::
                inside.add(self._lookup(root, [*own, first, *rest]))
            elif first in self.libraries:
                inside.add(self._lookup(self.libraries[first], rest))
            elif re.fullmatch(r"[a-z_]\w*", first):  # `use Kind::*` names a type in the same file
                outside.add(first)
        return inside - {file}, outside
