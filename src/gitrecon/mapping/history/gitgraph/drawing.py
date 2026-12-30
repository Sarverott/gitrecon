"""The history as a Mermaid gitGraph."""

from __future__ import annotations

import re
from pathlib import Path

from gitrecon.mapping.history.gitgraph.lanes import assign_lanes
from gitrecon.mapping.history.gitgraph.log import Commit, _git, branch_tips, read_history


def _quote(text: str) -> str:
    return '"' + text.replace('"', "'") + '"'


def _commit_line(commit: Commit, labels: bool) -> str:
    label = commit.short
    if labels:
        subject = re.sub(r"\s+", " ", commit.subject)[:40].replace('"', "'")
        label = f"{commit.short} {subject}".strip()
    parts = [f"commit id:{_quote(label)}"]
    if commit.tags:
        parts.append(f"tag:{_quote(commit.tags[0])}")
    if commit.subject.startswith("Revert"):
        parts.append("type:REVERSE")
    elif len(commit.parents) > 1 or commit.subject.startswith("bump:"):
        parts.append("type:HIGHLIGHT")
    return " ".join(parts)


def render_gitgraph(commits: list[Commit], labels: bool = False, truncated: bool = False) -> str:
    """The Mermaid script for commits that already carry lanes (see :func:`assign_lanes`)."""
    if not commits:
        return "gitGraph\n"
    by_sha = {c.sha: c for c in commits}
    main = commits[0].lane
    # lanes opened right after the commit they start from: parent sha -> lanes
    opens: dict[str, list[str]] = {}
    first_of: dict[str, Commit] = {}
    for commit in commits:
        first_of.setdefault(commit.lane, commit)
    for lane, first in first_of.items():
        parent = first.parents[0] if first.parents else None
        if lane != main and parent in by_sha:
            opens.setdefault(parent, []).append(lane)

    lines = [
        "---",
        "config:",
        "  gitGraph:",
        f"    mainBranchName: {_quote(main)}",
        f"    showCommitLabel: {'true' if labels else 'false'}",
        "---",
        "gitGraph",
    ]
    if truncated:
        lines.append(f"  %% the newest {len(commits)} commits; older history is not drawn")
    created, heads, current = {main}, {}, main

    def checkout(lane: str) -> None:
        nonlocal current
        if current != lane:
            lines.append(f"  checkout {_quote(lane)}")
            current = lane

    for commit in commits:
        lane = commit.lane
        if (
            lane not in created
        ):  # starts from a commit outside the drawing: hang it on the main lane
            checkout(main)
            lines.append(f"  branch {_quote(lane)}")
            created.add(lane)
            if main in heads:
                heads[lane] = heads[main]  # it starts with the main lane's head
            current = lane
        checkout(lane)
        other = next(
            (by_sha[p].lane for p in commit.parents[1:] if p in by_sha and by_sha[p].lane != lane),
            None,
        )
        # Mermaid refuses a merge when the other lane has nothing new for this one
        if other and other in heads and heads.get(lane) != heads[other]:
            merge = f"  merge {_quote(other)} id:{_quote(commit.short)}"
            if commit.tags:
                merge += f" tag:{_quote(commit.tags[0])}"
            lines.append(merge)
        else:
            lines.append("  " + _commit_line(commit, labels))
        heads[lane] = commit.sha
        for opened in opens.get(commit.sha, []):
            checkout(lane)
            lines.append(f"  branch {_quote(opened)}")
            created.add(opened)
            heads[opened] = commit.sha
            current = opened
    return "\n".join(lines) + "\n"


def git_graph(path: str | Path, max_commits: int | None = 150, labels: bool = False) -> str:
    """Mermaid gitGraph of the repository at ``path`` (all branches; the newest ``max_commits``)."""
    commits = read_history(path, max_commits)
    assign_lanes(commits, branch_tips(path))
    total = int(
        _git(Path(path).expanduser(), "rev-list", "--count", "--branches", "--remotes").strip() or 0
    )
    return render_gitgraph(
        commits, labels=labels, truncated=bool(max_commits) and total > len(commits)
    )
