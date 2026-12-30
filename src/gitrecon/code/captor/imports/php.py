"""``use`` of PHP files, by the PSR-4 folders of composer.json."""

from __future__ import annotations

import json
import posixpath
import re
from pathlib import Path


def psr4_folders(root: Path) -> dict[str, str]:
    """``{"App\\\\": "app/"}`` from composer.json (autoload and autoload-dev)."""
    try:
        composer = json.loads((root / "composer.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    table: dict[str, str] = {}
    for section in ("autoload", "autoload-dev"):
        for prefix, folder in ((composer.get(section) or {}).get("psr-4") or {}).items():
            table[prefix] = (folder[0] if isinstance(folder, list) else folder).strip("/")
    return table


# unindented only: an indented `use X;` inside a class is a trait, not an import
PHP_USE = re.compile(
    r"^use[ \t]+(?:function[ \t]+|const[ \t]+)?\\?([A-Za-z_][\w\\]*)", re.MULTILINE
)


def php_uses(text: str, psr4: dict[str, str], files: set[str]) -> tuple[set[str], set[str]]:
    internal: set[str] = set()
    external: set[str] = set()
    for name in PHP_USE.findall(text):
        for prefix, folder in sorted(psr4.items(), key=lambda kv: -len(kv[0])):
            if name.startswith(prefix):
                path = posixpath.join(
                    folder, name[len(prefix) :].replace("\\", "/") + ".php"
                ).lstrip("/")
                if path in files:
                    internal.add(path)
                break
        else:
            external.add(name.split("\\")[0])
    return internal, external
