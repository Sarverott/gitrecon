"""The notes as a MIDI file."""

from __future__ import annotations

import struct

from gitrecon.mapping.history.score.instruments import GUITAR
from gitrecon.mapping.history.score.notes import Note, band


def _varlen(value: int) -> bytes:
    out = [value & 0x7F]
    while value := value >> 7:
        out.append((value & 0x7F) | 0x80)
    return bytes(reversed(out))


def _track(
    notes: list[Note],
    eighth: int,
    channel: int,
    program: int,
    author: str | None = None,
    name: str | None = None,
) -> bytes:
    """One MIDI track; with ``author`` only that contributor's notes sound (the others are time passing)."""
    track = bytearray()
    if name:
        label = name.encode("utf-8")[:120]
        track += b"\x00\xff\x03" + _varlen(len(label)) + label
    track += b"\x00" + bytes([0xC0 | channel, program])
    rest = 0
    for note in notes:
        duration = note.eighths * eighth
        pitches = note.pitches
        if not pitches or (author is not None and note.author != author):
            rest += duration
            continue
        velocity = 112 if note.tag else 84
        for index, pitch in enumerate(pitches):
            track += _varlen(rest if index == 0 else 0) + bytes([0x90 | channel, pitch, velocity])
        for index, pitch in enumerate(pitches):
            track += _varlen(duration if index == 0 else 0) + bytes([0x80 | channel, pitch, 0])
        rest = 0
    track += _varlen(rest) + b"\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(track)) + bytes(track)


def to_midi(notes: list[Note], tempo: int = 96, ticks: int = 480, band_mode: bool = False) -> bytes:
    """A standard MIDI file: one steel guitar (format 0), or in ``band_mode`` a track and an
    instrument per contributor (format 1)."""
    eighth = ticks // 2
    set_tempo = b"\x00\xff\x51\x03" + struct.pack(">I", 60_000_000 // tempo)[1:]
    if not band_mode:
        single = _track(notes, eighth, 0, GUITAR)
        body = set_tempo + single[8:]
        return (
            b"MThd"
            + struct.pack(">IHHH", 6, 0, 1, ticks)
            + b"MTrk"
            + struct.pack(">I", len(body))
            + body
        )
    conductor = set_tempo + b"\x00\xff\x2f\x00"
    tracks = [b"MTrk" + struct.pack(">I", len(conductor)) + conductor]
    channels = [c for c in range(16) if c != 9]  # channel 10 is percussion
    for index, member in enumerate(band(notes)):
        tracks.append(
            _track(
                notes,
                eighth,
                channels[index % len(channels)],
                member["program"],
                member["author"],
                name=f"{member['author']} ({member['instrument']})",
            )
        )
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), ticks) + b"".join(tracks)
