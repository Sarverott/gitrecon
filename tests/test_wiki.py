"""The wiki: every language of the locale packs, complete, with names, commands and addresses untouched."""

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("wiki", ROOT / "scripts" / "wiki.py")
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)
OTHERS = [x for x in wiki.languages() if x != wiki.SOURCE]


def kept(line):
    """What a translation must not change: code and addresses."""
    return sorted(re.findall(r"`[^`]+`|\]\(\S+?\)", line))


@pytest.mark.parametrize("language", OTHERS)
def test_translation_is_complete_and_keeps_code_and_links(language):
    words, units = wiki.translations(language), wiki.units()
    assert [u for u in units if u not in words] == [], f"python3 scripts/wiki.py missing {language}"
    assert [u for u in words if u not in units] == [], "translations of lines that are gone"
    assert [u for u in units if kept(u) != kept(words[u])] == []


def test_build_links_only_to_pages_that_exist(tmp_path):
    made = {p.stem for p in wiki.build(tmp_path)}
    assert len(made) == len(wiki.pages()) * len(wiki.languages()) + 2
    for page in tmp_path.glob("*.md"):
        targets = re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8"))
        assert {t for t in targets if "://" not in t} <= made, page.name


def test_glossary_has_every_element():
    pages = {p.stem for p in (ROOT / "docs" / "glossary").glob("*.md")} - {"README"}
    assert pages == set(re.findall(r"/glossary/([\w-]+)/\)", wiki.glossary()))


def test_an_untranslated_line_stays_english():
    text = "# Title\n\nHello `x`.\n\n```sh\nTitle\n```\n\n[Go](Home)\n"
    assert wiki.translated(text, "pl", {"Title": "Tytuł"}) == (
        "# Tytuł\n\nHello `x`.\n\n```sh\nTitle\n```\n\n[Go](Home-pl)\n"
    )
