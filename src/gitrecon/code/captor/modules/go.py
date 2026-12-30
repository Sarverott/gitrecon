"""Go: packages are folders below the path that go.mod names."""

from __future__ import annotations

import posixpath
import re

from gitrecon.code.captor.modules.shared import (
    BLOCK_COMMENT,
    LINE_COMMENT,
    Targets,
    Texts,
    folder_of,
)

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
                self.modules.setdefault(match.group(1), folder_of(file))
            self.required.update(GO_REQUIRE.findall(content))
        self.packages: dict[str, set[str]] = {}
        for file in files:
            if file.endswith(".go") and not file.endswith("_test.go"):
                self.packages.setdefault(folder_of(file), set()).add(file)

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
