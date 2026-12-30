"""The devlog keeps the shape BOS reads: phases with items, numbered questions, the owner's pages with their line."""

import re
from pathlib import Path

DEVLOG = Path(__file__).parents[1] / "docs" / "devlog"


def text(name):
    return (DEVLOG / name).read_text(encoding="utf-8")


def test_every_phase_has_items_and_the_roadmap_knows_it():
    parts = re.split(r"^## Phase (\d+): .*$", text("TODO.md"), flags=re.M)[1:]
    phases = dict(zip(parts[::2], parts[1::2], strict=True))
    assert phases and list(phases) == [str(n) for n in range(1, len(phases) + 1)]
    for number, body in phases.items():
        assert re.search(r"^- \[[ x]\] ", body, re.M), number
        assert re.search(rf"^\| {number} \|", text("ROADMAP.md"), re.M), number


def test_questions_are_numbered_once_and_carry_a_lean():
    questions = re.split(r"^## (Q\d+)\. ", text("BRAINSTORM.md"), flags=re.M)[1:]
    assert len(set(questions[::2])) == len(questions[::2])
    assert all("*Lean:*" in body for body in questions[1::2])


def test_the_owners_pages_keep_their_line():
    assert all(
        len(re.findall(r"^---$", text(name), re.M)) == 1 for name in ("ORDERS.md", "INQUIRIES.md")
    )
