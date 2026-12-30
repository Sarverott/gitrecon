"""The notes in ABC notation."""

from __future__ import annotations

from gitrecon.mapping.history.score.notes import Note, band

_ABC_NAMES = ["C", "^C", "D", "^D", "E", "F", "^F", "G", "^G", "A", "^A", "B"]


def _abc_pitch(midi: int) -> str:
    name, octave = _ABC_NAMES[midi % 12], midi // 12 - 1  # MIDI 60 = C4 = "C" in ABC
    if octave >= 5:
        return name.lower() + "'" * (octave - 5)
    return name + "," * (4 - octave)


def _abc_voice(notes: list[Note], author: str | None = None) -> list[str]:
    """Lines of bars; with ``author`` only that contributor's notes sound, the rest are rests."""
    bar, filled, bars = [], 0, []
    for note in notes:
        length = "" if note.eighths == 1 else str(note.eighths)
        silent = author is not None and note.author != author
        pitches = [] if silent else [_abc_pitch(p) for p in dict.fromkeys(note.pitches)]
        text = (
            "z"
            if not pitches
            else pitches[0]
            if len(pitches) == 1
            else "[" + "".join(pitches) + "]"
        )
        mark = f'"^{note.tag}"' if note.tag and not silent else ""
        bar.append(f"{mark}{text}{length}")
        filled += note.eighths
        if filled >= 8:
            bars.append(" ".join(bar))
            bar, filled = [], 0
    if bar:
        bars.append(" ".join(bar))
    return [" | ".join(bars[start : start + 4]) + " |" for start in range(0, len(bars), 4)]


def to_abc(notes: list[Note], title: str = "git history", band_mode: bool = False) -> str:
    """ABC notation (abcjs, abc2midi, EasyABC ... render and play it); sounds an octave lower on a guitar.

    ``band_mode``: one voice per contributor, each with its instrument.
    """
    lines = ["X:1", f"T:{title}", "C:gitrecon", "M:4/4", "L:1/8", "Q:1/4=96"]
    if not band_mode:
        return "\n".join([*lines, "K:Em clef=treble-8", *_abc_voice(notes)]) + "\n"
    members = band(notes)
    for number, member in enumerate(members, start=1):
        name = member["author"].replace('"', "'")
        lines.append(f'V:{number} name="{name}" clef=treble-8')
    lines.append("K:Em")
    for number, member in enumerate(members, start=1):
        lines += [
            f"V:{number}",
            f"%%MIDI program {member['program']}",
            *_abc_voice(notes, member["author"]),
        ]
    return "\n".join(lines) + "\n"
