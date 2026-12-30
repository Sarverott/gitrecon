"""A repository's history across all branches, as a Mermaid ``gitGraph``.

    print(git_graph("~/__WORKSHOP/forge/redscope-technologies/gitrecon", max_commits=80))

Mermaid's gitGraph is a script (``commit``, ``branch``, ``checkout``, ``merge``) replayed in
order; git history is a graph of commits with parents. Turning one into the other takes two
decisions:

1. **Lanes** - which branch a commit is drawn on. Every branch claims the commits along its
   *first-parent* chain, in priority order (``master``/``main``, the BOS loop branches, then
   the rest), so a commit shared by several branches belongs to the most senior one. Commits
   that came in only through a merge of a branch that no longer exists get a lane named after
   the merge message (``Merge pull request #7 from user/feature`` -> ``feature``).
2. **Order** - parents before children (``git log --topo-order --reverse``). A lane is opened
   right after the commit it starts from, so branch points are exact.

Limits Mermaid sets: one root (extra roots are attached to the main lane), merges take one
other branch (octopus merges show their first two parents), and a merge is drawn from the
other lane's *current* head.
"""

from gitrecon.mapping.history.gitgraph.drawing import git_graph, render_gitgraph
from gitrecon.mapping.history.gitgraph.lanes import assign_lanes
from gitrecon.mapping.history.gitgraph.log import Commit, branch_tips, read_history

__all__ = ["Commit", "assign_lanes", "branch_tips", "git_graph", "read_history", "render_gitgraph"]
