"""Commits and branch tips, read from git."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

SEP = "\x1f"


@dataclass
class Commit:
    sha: str
    parents: list[str]
    time: int
    author: str
    subject: str
    tags: list[str] = field(default_factory=list)
    lane: str = ""
    email: str = ""

    @property
    def short(self) -> str:
        return self.sha[:7]


def _git(path: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(path), *args], capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        raise RuntimeError(done.stderr.strip() or f"git {' '.join(args)} failed")
    return done.stdout


def read_history(path: str | Path, max_commits: int | None = None) -> list[Commit]:
    """Commits of every branch (local and remote), parents before children; newest ``max_commits``."""
    path = Path(path).expanduser()
    fmt = SEP.join(["%H", "%P", "%ct", "%aN", "%aE", "%s"])
    args = ["log", "--branches", "--remotes", "--topo-order", "--use-mailmap", f"--format={fmt}"]
    if max_commits:
        args.append(f"--max-count={max_commits}")
    commits = []
    for line in _git(path, *args).splitlines():
        sha, parents, time, author, email, subject = line.split(SEP, 5)
        commits.append(Commit(sha, parents.split(), int(time), author, subject, email=email))
    commits.reverse()
    tags = _git(
        path,
        "for-each-ref",
        "refs/tags",
        f"--format=%(refname:short){SEP}%(objectname){SEP}%(*objectname)",
    )
    by_sha = {c.sha: c for c in commits}
    for line in tags.splitlines():
        name, sha, peeled = line.split(SEP)
        if commit := by_sha.get(peeled or sha):
            commit.tags.append(name)
    return commits


def branch_tips(path: str | Path) -> dict[str, str]:
    """Branch name -> tip commit. A remote branch counts under its own name (``origin/x`` -> ``x``);
    when a local and a remote branch differ, the newer tip wins."""
    path = Path(path).expanduser()
    out = _git(
        path,
        "for-each-ref",
        "refs/heads",
        "refs/remotes",
        f"--format=%(refname){SEP}%(objectname){SEP}%(committerdate:unix)",
    )
    tips: dict[str, tuple[int, str]] = {}
    for line in out.splitlines():
        ref, sha, time = line.split(SEP)
        if ref.startswith("refs/heads/"):
            name = ref.removeprefix("refs/heads/")
        else:
            name = ref.removeprefix("refs/remotes/").split("/", 1)[-1]
            if name == "HEAD":
                continue
        if name not in tips or int(time) > tips[name][0]:
            tips[name] = (int(time), sha)
    return {name: sha for name, (_, sha) in tips.items()}
