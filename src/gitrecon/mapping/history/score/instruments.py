"""Strings, scale and instruments."""

from __future__ import annotations

STRINGS = [40, 45, 50, 55, 59, 64]  # MIDI pitches of E2 A2 D3 G3 B3 E4, lowest first


STRING_NAMES = ["E", "A", "D", "G", "B", "e"]


PENTATONIC = [0, 3, 5, 7, 10]  # frets of the minor pentatonic scale on one string


GUITAR = 25  # General MIDI program: acoustic guitar (steel)


# band mode: instruments in the order contributors get them (General MIDI program, name)
BAND = [
    (25, "steel guitar"),
    (32, "acoustic bass"),
    (4, "electric piano"),
    (40, "violin"),
    (73, "flute"),
    (56, "trumpet"),
    (11, "vibraphone"),
    (42, "cello"),
    (71, "clarinet"),
    (12, "marimba"),
    (19, "organ"),
    (46, "harp"),
    (65, "alto sax"),
    (21, "accordion"),
    (105, "banjo"),
]
