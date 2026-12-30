"""A repository's history as music: guitar tablature, ABC notation, a MIDI file.

    notes = score_notes(commits)            # commits with lanes, see gitgraph.assign_lanes
    print(to_tab(notes))

A gitGraph already has what a score has - parallel lines, events in time order, lines
meeting. The reading, with no decision left to a musician:

- **lane -> string.** The main lane is the lowest string of a guitar in standard tuning
  (E2 A2 D3 G3 B3 E4); a seventh lane starts again on the lowest string.
- **commit -> note.** The fret comes from the commit itself: the first hexadecimal digit of
  its hash picks a step of the minor pentatonic scale (frets 0, 3, 5, 7, 10), so the same
  history always plays the same tune and stays in one key per string.
- **time -> length.** The pause before the next commit: under an hour an eighth, under a day
  a quarter, under a week a half, longer a whole note.
- **merge -> chord** of the merging lane's note and the last note of the lane merged in.
- **revert -> rest.** **tag -> accent** (and a text mark in ABC).

Band mode (``band=True``) gives every contributor an instrument of their own: whoever
committed most plays the guitar, the next the bass, then piano, violin, flute ... Everybody
keeps the common time and rests while the others play.
"""

from gitrecon.mapping.history.score.abc import to_abc
from gitrecon.mapping.history.score.instruments import (
    BAND,
    GUITAR,
    PENTATONIC,
    STRING_NAMES,
    STRINGS,
)
from gitrecon.mapping.history.score.midi import to_midi
from gitrecon.mapping.history.score.notes import Note, band, score_notes
from gitrecon.mapping.history.score.tab import MARKS, to_tab

__all__ = [
    "BAND",
    "GUITAR",
    "MARKS",
    "Note",
    "PENTATONIC",
    "STRINGS",
    "STRING_NAMES",
    "band",
    "score_notes",
    "to_abc",
    "to_midi",
    "to_tab",
]
