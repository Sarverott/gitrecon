"""Links in code and text, the weakest ties."""

from __future__ import annotations

import re
from typing import Any

from gitrecon.code.ties.mentions import LINK_CODE, LINK_TEXT, repository_mentions
from gitrecon.code.ties.relations.kinds import FORK, GIT
from gitrecon.code.ties.relations.manifests import GIT_URL


def add_link_ties(found: dict[str, Any]) -> None:
    """Add repositories that are only mentioned to what ``outward_ties`` found: in code, then in text.

    Not repeated: the repository itself, its fork parent, and dependencies taken straight from git.
    """
    source = found["origin"]
    known = {f"{source['owner']}/{source['name']}".lower()} if source else set()
    for tie in found["ties"]:
        if tie["kind"] == FORK:
            known.add(tie["name"].lower())
        elif tie["kind"] == GIT and (match := GIT_URL.search(tie["detail"])):
            known.add(f"{match.group(1)}/{match.group(2)}".lower())
        elif tie["kind"] == GIT and re.fullmatch(
            r"[\w.-]+/[\w.-]+(#.*)?", tie["detail"]
        ):  # npm's user/repo
            known.add(tie["detail"].split("#")[0].lower())
    mentions = [m for m in repository_mentions(found["path"]) if m["name"].lower() not in known]
    for mention in mentions:
        more = len(mention["places"]) - 1
        found["ties"].append(
            {
                "kind": mention["kind"],
                "ecosystem": "github",
                "name": mention["name"],
                "detail": mention["places"][0] + (f" (+{more} more)" if more else ""),
            }
        )
    found["counts"] |= {
        kind: sum(m["kind"] == kind for m in mentions) for kind in (LINK_CODE, LINK_TEXT)
    }
