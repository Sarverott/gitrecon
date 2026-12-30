"""What a repository publishes, and the kinds of addresses its manifests hold."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any

GIT_URL = re.compile(
    r"(?:github\.com[:/]|github:|gitlab\.com[:/]|gitlab:)([\w.-]+)/([\w.-]+?)(?:\.git)?(?:[#@/?].*)?$"
)


def read_toml(path: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def published_names(root: Path) -> dict[str, str]:
    """Ecosystem -> the package name this repository publishes (from its root manifests)."""
    names: dict[str, str] = {}
    if name := read_json(root / "package.json").get("name"):
        names["npm"] = str(name)
    if name := read_json(root / "composer.json").get("name"):
        names["composer"] = str(name)
    pyproject = read_toml(root / "pyproject.toml")
    name = (pyproject.get("project") or {}).get("name") or (
        (pyproject.get("tool") or {}).get("poetry") or {}
    ).get("name")
    if name:
        names["pypi"] = str(name).lower().replace("_", "-")
    if name := (read_toml(root / "Cargo.toml").get("package") or {}).get("name"):
        names["cargo"] = str(name)
    try:
        module = re.search(
            r"^module\s+(\S+)", (root / "go.mod").read_text(encoding="utf-8"), re.MULTILINE
        )
    except OSError:
        module = None
    if module:
        names["go"] = module.group(1)
    return names
