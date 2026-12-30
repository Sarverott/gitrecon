"""Who made a repository, read from its git log: commits, lines, first and last day.

    people = contributors("~/__WORKSHOP/forge/rattish/mit-license")

One person often appears under several names and addresses. Git's own ``.mailmap`` is
honoured, and records that share an address or a name are joined. An *ignorelist*
(``resources/ignorelist.txt`` by default: bots) removes identities before anything is
counted for display - listings, the AUTHORS text, the pie, the band of ``gitrecon score``.
"""

from gitrecon.mapping.history.contributors.ignorelist import is_ignored, read_ignorelist
from gitrecon.mapping.history.contributors.people import Contributor, authors_text, contributors
from gitrecon.mapping.history.contributors.pies import contributors_pie, pie

__all__ = [
    "Contributor",
    "authors_text",
    "contributors",
    "contributors_pie",
    "is_ignored",
    "pie",
    "read_ignorelist",
]
