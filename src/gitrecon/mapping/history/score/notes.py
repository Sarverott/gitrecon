"""From commits to notes, and authors to players."""

from __future__ import annotations

from dataclasses import dataclass, field

from gitrecon.mapping.history.gitgraph import Commit
from gitrecon.mapping.history.score.instruments import BAND, PENTATONIC, STRINGS

HOUR, DAY, WEEK = 3600, 86400, 604800


@dataclass
class Note:
    sha: str
    lane: str
    string: int  # 0 = lowest
    frets: dict[int, int] = field(
        default_factory=dict
    )  # string -> fret; two entries: a chord; none: a rest
    eighths: int = 2  # length in eighth notes: 1, 2, 4 or 8
    tag: str | None = None
    author: str = ""

    @property
    def pitches(self) -> list[int]:
        return sorted(STRINGS[s] + fret for s, fret in self.frets.items())


def _length(seconds: int) -> int:
    return 1 if seconds < HOUR else 2 if seconds < DAY else 4 if seconds < WEEK else 8


def score_notes(commits: list[Commit], ignore: list[str] | None = None) -> list[Note]:
    """One note per commit, in the order given (parents first, as ``read_history`` returns them).

    ``ignore``: ignorelist patterns (``contributors.read_ignorelist``). A commit of an ignored
    identity keeps its place in time but is silent, and its author is in no band.
    """
    from gitrecon.mapping.history.contributors import is_ignored

    lanes: list[str] = []
    for commit in commits:
        if commit.lane not in lanes:
            lanes.append(commit.lane)
    by_sha = {c.sha: c for c in commits}
    last: dict[str, tuple[int, int]] = {}  # lane -> (string, fret) of its last note
    notes = []
    for index, commit in enumerate(commits):
        string = lanes.index(commit.lane) % len(STRINGS)
        fret = PENTATONIC[int(commit.sha[0], 16) % len(PENTATONIC)]
        gap = commits[index + 1].time - commit.time if index + 1 < len(commits) else DAY
        note = Note(
            commit.sha,
            commit.lane,
            string,
            {string: fret},
            _length(max(gap, 0)),
            commit.tags[0] if commit.tags else None,
            commit.author,
        )
        if ignore and is_ignored(ignore, commit.author, commit.email):
            note.frets, note.author, note.tag = {}, "", None
        elif commit.subject.startswith("Revert"):
            note.frets = {}
        else:
            for parent in commit.parents[1:]:
                other = by_sha.get(parent)
                if other and other.lane in last and last[other.lane][0] != string:
                    note.frets[last[other.lane][0]] = last[other.lane][1]
                    break
            last[commit.lane] = (string, fret)
        notes.append(note)
    return notes


def band(notes: list[Note]) -> list[dict]:
    """The contributors as a band, busiest first: ``{"author", "notes", "program", "instrument"}``."""
    counts: dict[str, int] = {}
    for note in notes:
        if note.author:  # silenced by an ignorelist: not in the band
            counts[note.author] = counts.get(note.author, 0) + 1
    members = []
    for index, (author, count) in enumerate(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))):
        program, instrument = BAND[index % len(BAND)]
        members.append(
            {"author": author, "notes": count, "program": program, "instrument": instrument}
        )
    return members
