"""CaptorLex, step 2 (inside one repository): which file uses which.

    graph = import_graph("~/__WORKSHOP/forge/redscope-technologies/gitrecon")

Python is read exactly, through ``ast``, with module names resolved to the repository's
files. Go, Rust and Java name modules too, and have their readers in ``code.modules``. Other
languages are read by the patterns in ``resources/imports.yml`` (import /
require / include statements) and their rules for turning a target into a file. What does
not resolve to a file of the repository is *external*: a library, or a file that is not there.
"""

from gitrecon.code.captor.imports.diagram import imports_mermaid
from gitrecon.code.captor.imports.graph import folder_edges, import_graph
from gitrecon.code.captor.imports.patterns import rules

__all__ = ["folder_edges", "import_graph", "imports_mermaid", "rules"]
