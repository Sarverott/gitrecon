"""The notes as guitar tablature."""

from __future__ import annotations

from gitrecon.mapping.history.score.instruments import STRING_NAMES, STRINGS
from gitrecon.mapping.history.score.notes import Note, band

MARKS = "123456789abcdefghijklmnopqrstuvwxyz"


def to_tab(notes: list[Note], width: int = 96, band_mode: bool = False) -> str:
    """ASCII guitar tablature, highest string on top; a note's width follows its length.

    ``band_mode`` adds a line above the strings saying who plays each note, and a legend.
    """
    rows = [f"{name}|" for name in STRING_NAMES]
    members = band(notes) if band_mode else []
    marks = {m["author"]: MARKS[i % len(MARKS)] for i, m in enumerate(members)}
    if band_mode:
        rows.append(" |")  # printed first: the block is reversed
    blocks: list[list[str]] = []
    current = list(rows)
    for note in notes:
        cell = max(
            1 + note.eighths, 1 + max((len(str(fret)) for fret in note.frets.values()), default=1)
        )
        column = []
        for string in range(len(STRINGS)):
            text = (
                str(note.frets[string])
                if string in note.frets
                else ("x" if not note.frets and note.author and string == note.string else "")
            )
            column.append(text.ljust(cell, "-") if text else "-" * cell)
        if band_mode:
            column.append(marks.get(note.author, " ").ljust(cell))
        if len(current[0]) + cell + 1 > width:
            blocks.append([row + "|" for row in current])
            current = list(rows)
        current = [row + part for row, part in zip(current, column, strict=False)]
    blocks.append([row + "|" for row in current])
    tab = (
        "\n\n".join(
            "\n".join(
                line.rstrip("| ") if line.startswith(" |") else line for line in reversed(block)
            )
            for block in blocks
        )
        + "\n"
    )
    if band_mode:
        tab += (
            "\n"
            + "\n".join(
                f"{marks[m['author']]} = {m['author']} ({m['instrument']}, {m['notes']} notes)"
                for m in members
            )
            + "\n"
        )
    return tab
