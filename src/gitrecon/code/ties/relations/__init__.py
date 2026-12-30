"""CaptorLex, step 2, second circle: how the repositories of one owner hold on to each other.

    relations = owner_relations("~/__WORKSHOP/forge/rattish")

Two kinds of tie, strongest first:

1. **submodule** - one repository carries another inside itself (``.gitmodules``): it cannot be
   built or even fully checked out without it;
2. **dependency** - a manifest names another repository's package (by the name that
   repository publishes: ``package.json`` name, ``[project] name``, composer name, crate name,
   Go module path) or points straight at its git URL. Softer: versions, registries and
   replacements stand in between.

Links in code and text are the weakest tie of all: ``add_link_ties``, for one repository.
"""

from gitrecon.code.ties.relations.diagram import relations_mermaid
from gitrecon.code.ties.relations.kinds import (
    CUSTOM_REGISTRY,
    FORK,
    GIT,
    HTTP,
    LOCAL,
    OUTWARD_ORDER,
    REGISTRY,
    STAR,
    STARRED_BY,
)
from gitrecon.code.ties.relations.links import add_link_ties
from gitrecon.code.ties.relations.manifests import published_names
from gitrecon.code.ties.relations.outward import custom_registries, outward_ties
from gitrecon.code.ties.relations.owner import DEPENDENCY, SUBMODULE, owner_relations, submodules
from gitrecon.code.ties.relations.stars import add_star_ties

__all__ = [
    "CUSTOM_REGISTRY",
    "DEPENDENCY",
    "FORK",
    "GIT",
    "HTTP",
    "LOCAL",
    "OUTWARD_ORDER",
    "REGISTRY",
    "STAR",
    "STARRED_BY",
    "SUBMODULE",
    "add_link_ties",
    "add_star_ties",
    "custom_registries",
    "outward_ties",
    "owner_relations",
    "published_names",
    "relations_mermaid",
    "submodules",
]
