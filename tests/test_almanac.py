"""The almanac holds what BOS can read: rules that decide something, incidents that can be looked up."""

import json
from pathlib import Path

ALMANAC = Path(__file__).parents[1] / "docs" / "almanac"
RULES = [
    rule
    for path in (ALMANAC / "rulesets").glob("*.json")
    for rule in json.loads(path.read_text())["rules"]
]
CHAINS = [
    chain
    for path in (ALMANAC / "patterning").glob("*.json")
    for chain in json.loads(path.read_text())["chains"]
]


def test_every_rule_can_decide_and_says_where_it_comes_from():
    assert RULES and len({rule["id"] for rule in RULES}) == len(RULES)
    for rule in RULES:
        assert rule["verdict"] in ("allowed", "ask", "violation"), rule["id"]
        assert rule["when"].get("action") and rule["statement"] and rule["source"], rule["id"]


def test_every_incident_ends_in_its_cataclysm_and_was_seen_somewhere():
    assert CHAINS and len({chain["id"] for chain in CHAINS}) == len(CHAINS)
    for chain in CHAINS:
        assert len(chain["events"]) > 1 and chain["events"][-1] == chain["cataclysm"], chain["id"]
        assert chain["solution"] and chain["seen"], chain["id"]


def test_chain_page_and_article_point_at_each_other():
    for chain in CHAINS:
        page, (topic,) = f"{chain['id']}.md", chain["topics"]
        assert chain["page"] == f"cataclistics/{page}"
        text = (ALMANAC / chain["page"]).read_text()
        assert text.startswith(f"# {chain['title']}\n") and " → ".join(chain["events"]) in text, (
            chain["id"]
        )
        assert f"(../solutions/{topic}.md)" in text, chain["id"]
        assert f"(../cataclistics/{page})" in (ALMANAC / "solutions" / f"{topic}.md").read_text(), (
            chain["id"]
        )
    assert {page.stem for page in (ALMANAC / "cataclistics").glob("*.md")} == {
        chain["id"] for chain in CHAINS
    }
