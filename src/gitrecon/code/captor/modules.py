"""Imports that name modules or packages instead of files: Go, Rust, Java.

Each reader is built once per repository from its files and then answers, for one file, which
files of the repository it uses and which names come from outside:

    inside, outside = GoModules(texts).targets("cmd/main.go", text)

- **Go**: the module path of the nearest ``go.mod`` turns an import into a folder. A folder is a
  package, so the edge goes to every file of it except its tests.
- **Rust**: ``mod x;`` builds the tree of modules from each crate's root; ``use`` and
  ``crate::`` paths are looked up in it, the longest known prefix first. Crates of one
  repository see each other.
- **Java**: the ``package`` line and the file's name make its full name. ``import a.b.*`` leads
  only to the classes of that package which the file names.

Not seen: files that use each other without an import (one Go package, one Java package),
build tags, macros, conditional compilation.
"""

from __future__ import annotations

import posixpath
import re
import tomllib
from collections.abc import Callable

Texts = Callable[[str], str | None]  # file -> its text, None when unreadable
Targets = tuple[set[str], set[str]]

BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
LINE_COMMENT = re.compile(r"//[^\n]*")


def _folder(file: str) -> str:
    return posixpath.dirname(file)


def _above(folder: str) -> list[str]:
    """``a/b`` -> ``["a/b", "a", ""]``."""
    parts = folder.split("/") if folder else []
    return ["/".join(parts[:end]) for end in range(len(parts), -1, -1)]


# --- Go -------------------------------------------------------------------------------------------

GO_MODULE = re.compile(r'^[ \t]*module[ \t]+"?([^\s"]+)', re.MULTILINE)
GO_REQUIRE = re.compile(
    r"^[ \t]*(?:require[ \t]+)?([\w.-]+\.[\w-]+/\S+|[\w-]+\.[\w.-]+)[ \t]+v\d", re.MULTILINE
)
GO_IMPORT = re.compile(r"^import[ \t]*(?:\((.*?)^[ \t]*\)|([^(\n]+))", re.MULTILINE | re.DOTALL)
GO_PATH = re.compile(r'^[ \t]*(?:[\w.]+[ \t]+)?["`]([^"`\n]+)["`]', re.MULTILINE)


class GoModules:
    def __init__(self, files: set[str], text: Texts) -> None:
        self.modules: dict[str, str] = {}  # module path -> its folder
        self.required: set[str] = set()
        for file in sorted(f for f in files if posixpath.basename(f) == "go.mod"):
            content = LINE_COMMENT.sub("", text(file) or "")
            if match := GO_MODULE.search(content):
                self.modules.setdefault(match.group(1), _folder(file))
            self.required.update(GO_REQUIRE.findall(content))
        self.packages: dict[str, set[str]] = {}
        for file in files:
            if file.endswith(".go") and not file.endswith("_test.go"):
                self.packages.setdefault(_folder(file), set()).add(file)

    @staticmethod
    def _longest(path: str, prefixes: object) -> str | None:
        return max(
            (p for p in prefixes if path == p or path.startswith(p + "/")), key=len, default=None
        )

    def targets(self, file: str, source: str) -> Targets:
        inside: set[str] = set()
        outside: set[str] = set()
        for block, single in GO_IMPORT.findall(BLOCK_COMMENT.sub("", source)):
            for path in GO_PATH.findall(block or single):
                if (module := self._longest(path, self.modules)) is not None:
                    folder = posixpath.join(
                        self.modules[module], path[len(module) :].strip("/")
                    ).strip("/")
                    if folder in self.packages:
                        inside |= self.packages[folder]
                        continue
                outside.add(self._longest(path, self.required) or path)
        return inside - {file}, outside


# --- Rust -----------------------------------------------------------------------------------------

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


def _expand(tree: str) -> list[list[str]]:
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
    return [head + path for branch in branches for path in _expand(branch)]


class RustCrates:
    def __init__(self, files: set[str], text: Texts) -> None:
        self.files = files
        self.libraries: dict[str, str] = {}  # crate name, as code writes it -> its lib root
        self.place: dict[str, tuple[str, tuple[str, ...]]] = {}  # file -> (crate root, module path)
        self.tree: dict[str, dict[tuple[str, ...], str]] = {}  # crate root -> module path -> file
        roots: list[str] = []
        for manifest in sorted(f for f in files if posixpath.basename(f) == "Cargo.toml"):
            folder = _folder(manifest)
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
        folder, stem = _folder(file), posixpath.basename(file).removesuffix(".rs")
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
            for path in _expand(re.sub(r"\s+", " ", tree))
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


# --- Java -----------------------------------------------------------------------------------------

JAVA_PACKAGE = re.compile(r"^[ \t]*package[ \t]+([\w.]+)[ \t]*;", re.MULTILINE)
JAVA_IMPORT = re.compile(
    r"^[ \t]*import[ \t]+(?:static[ \t]+)?([\w.]+?)(\.\*)?[ \t]*;", re.MULTILINE
)


class JavaClasses:
    def __init__(self, files: set[str], text: Texts) -> None:
        self.classes: dict[str, str] = {}  # full name -> file
        self.packages: dict[str, dict[str, str]] = {}  # package -> class -> file
        for file in sorted(f for f in files if f.endswith(".java")):
            match = JAVA_PACKAGE.search(BLOCK_COMMENT.sub("", text(file) or ""))
            package, name = (
                match.group(1) if match else "",
                posixpath.basename(file).removesuffix(".java"),
            )
            self.classes.setdefault(f"{package}.{name}".lstrip("."), file)
            self.packages.setdefault(package, {}).setdefault(name, file)

    def targets(self, file: str, source: str) -> Targets:
        inside: set[str] = set()
        outside: set[str] = set()
        source = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", source))
        body = JAVA_IMPORT.sub("", source)
        for name, wildcard in JAVA_IMPORT.findall(source):
            parts = name.split(".")
            known = next(
                (
                    self.classes[".".join(parts[:end])]
                    for end in range(len(parts), 0, -1)
                    if ".".join(parts[:end]) in self.classes
                ),
                None,
            )  # a member or a nested class: its file
            if known:
                inside.add(known)
            elif wildcard and name in self.packages:
                inside.update(
                    f
                    for c, f in self.packages[name].items()
                    if re.search(rf"\b{re.escape(c)}\b", body)
                )
            else:
                package = (
                    [p for p in parts if not p[:1].isupper()]
                    if any(p[:1].isupper() for p in parts)
                    else parts
                )
                outside.add(".".join(package[:3]) or name)
        return inside - {file}, outside


READERS = {"Go": GoModules, "Rust": RustCrates, "Java": JavaClasses}
