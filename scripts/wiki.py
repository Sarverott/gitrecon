#!/usr/bin/env python3
"""The GitHub wiki, made from this repository: short pages, in every language of the locale packs.

    python3 scripts/wiki.py build [DIR]     write all pages (default: data/wiki)
    python3 scripts/wiki.py missing LANG    English lines without a translation
    python3 scripts/wiki.py publish         build into a fresh clone of the wiki, commit, push

- ``docs/wiki/pages/*.md``: the English pages, one paragraph per line
- the glossary is made from the tables of ``docs/glossary/README.md``; every word leads to its page
- ``docs/wiki/translations/<lang>.yml``: English line -> translated line. A line without one stays English,
  so a changed sentence is never shown with its old translation.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / "docs" / "wiki"
DOCS = "https://gitrecon.readthedocs.io/en/latest"
REMOTE = "https://github.com/Sarverott/gitrecon.wiki.git"
SOURCE = "en"
NAMES = {
    "en": "English",
    "pl": "polski",
    "de": "Deutsch",
    "es": "español",
    "jp": "日本語",
    "ru": "русский",
}
NOTE = "Translated by a machine and not yet read by a native speaker. If in doubt, the English page counts."
GLOSSARY_INTRO = (
    "Every element of gitrecon in one line. A word leads to its longer page, in English."
)


def languages() -> list[str]:
    packs = {p.stem for p in (ROOT / "resources" / "locales" / "langpacks").glob("*.json")}
    return [SOURCE, *sorted(packs - {SOURCE})]


def glossary() -> str:
    """The tables of the glossary's README as lists; sections without entries are left out."""
    out, heading = ["# Glossary", "", GLOSSARY_INTRO], None
    for line in (ROOT / "docs" / "glossary" / "README.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line
        elif row := re.match(r"\| \[(.+?)\]\(([\w-]+)\.md\) \| (.+) \|$", line):
            if heading:
                out += ["", heading, ""]
                heading = None
            out.append(f"- **[{row[1]}]({DOCS}/glossary/{row[2]}/)**: {row[3]}")
    return "\n".join(out) + "\n"


def pages() -> dict[str, str]:
    """English pages by name."""
    written = {p.stem: p.read_text(encoding="utf-8") for p in sorted((WIKI / "pages").glob("*.md"))}
    return written | {"Glossary": glossary()}


def _units(text: str):
    """(marker, line to translate) of every line; the second is None for code and blank lines."""
    code = False
    for line in text.splitlines():
        if line.startswith("```"):
            code = not code
            yield line, None
        elif code or not line.strip():
            yield line, None
        else:
            marker, rest = re.match(r"(#+ |- \*\*\[.+?\]\(\S+?\)\*\*: |- |)(.+)$", line).groups()
            yield marker, rest


def units() -> list[str]:
    """Every English line that is to be translated, once."""
    found = [rest for text in pages().values() for _, rest in _units(text) if rest]
    return list(dict.fromkeys([*found, NOTE]))


def translations(language: str) -> dict[str, str]:
    if language == SOURCE:
        return {}
    path = WIKI / "translations" / f"{language}.yml"
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else {}


def page_name(page: str, language: str) -> str:
    return page if language == SOURCE else f"{page}-{language}"


def translated(text: str, language: str, words: dict[str, str]) -> str:
    lines = [
        marker if rest is None else marker + words.get(rest, rest) for marker, rest in _units(text)
    ]
    names = "|".join(map(re.escape, pages()))
    return re.sub(
        rf"\]\(({names})\)", lambda m: f"]({page_name(m[1], language)})", "\n".join(lines) + "\n"
    )


def build(folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for language in languages():
        words = translations(language)
        for name, text in pages().items():
            choice = " · ".join(
                f"**{NAMES.get(other, other)}**"
                if other == language
                else f"[{NAMES.get(other, other)}]({page_name(name, other)})"
                for other in languages()
            )
            body = f"{choice}\n\n{translated(text, language, words)}"
            if language != SOURCE:
                body += f"\n---\n\n*{words.get(NOTE, NOTE)}*\n"
            out[page_name(name, language)] = body
    side = [
        f"- [{name.replace('-', ' ')}]({name})"
        for name in ("Home", "Getting-Started", "Tutorials", "Glossary")
    ]
    others = [f"- [{NAMES.get(x, x)}]({page_name('Home', x)})" for x in languages()]
    out["_Sidebar"] = (
        "\n".join(["**gitrecon**", "", *side, "", "**Languages**", "", *others]) + "\n"
    )
    out["_Footer"] = (
        "Made from [`docs/wiki`](https://github.com/Sarverott/gitrecon/tree/master/docs/wiki) by "
        f"`task wiki:publish`: edit there, not here. [Documentation]({DOCS}/)\n"
    )
    for name, text in out.items():
        (folder / f"{name}.md").write_text(text, encoding="utf-8")
    return [folder / f"{name}.md" for name in out]


def publish() -> int:
    """Pages of the wiki that are not made here are left alone."""

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=clone, check=True, text=True, capture_output=True
        ).stdout

    with tempfile.TemporaryDirectory() as folder:
        clone = Path(folder)
        subprocess.run(["git", "clone", "-q", REMOTE, folder], check=True)
        made = build(clone)
        git("add", "--", *(p.name for p in made))
        if not git("status", "--porcelain"):
            print("the wiki is up to date")
            return 0
        git("commit", "-q", "-m", "docs: update from docs/wiki")
        git("push", "-q")
        print(f"published {len(made)} pages")
    return 0


def main(args: list[str]) -> int:
    match args:
        case ["build", *rest] if len(rest) < 2:
            folder = Path(rest[0]) if rest else ROOT / "data" / "wiki"
            print(f"{len(build(folder))} pages in {folder}")
            return 0
        case ["missing", language]:
            words = translations(language)
            print("\n".join(unit for unit in units() if unit not in words))
            return 0
        case ["publish"]:
            return publish()
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
