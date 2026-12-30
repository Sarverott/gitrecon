"""Java: classes are found by their package."""

from __future__ import annotations

import posixpath
import re

from gitrecon.code.captor.modules.shared import BLOCK_COMMENT, LINE_COMMENT, Targets, Texts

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
