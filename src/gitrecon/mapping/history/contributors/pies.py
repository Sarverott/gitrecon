"""Shares as Mermaid pies."""

from __future__ import annotations

from gitrecon.mapping.history.contributors.people import Contributor


def pie(shares: dict[str, float], title: str, top: int = 12) -> str:
    """A Mermaid pie of ``label -> amount``; what does not fit in ``top`` slices becomes ``others``."""
    ranked = sorted(
        ((label, amount) for label, amount in shares.items() if amount > 0),
        key=lambda kv: (-kv[1], kv[0]),
    )
    shown, rest = ranked[:top], ranked[top:]
    if rest:
        shown.append((f"others ({len(rest)})", sum(amount for _, amount in rest)))
    clean = lambda text: text.replace('"', "'")  # noqa: E731
    lines = ["pie showData", f"    title {clean(title)}"]
    lines += [f'    "{clean(label)}" : {amount:g}' for label, amount in shown]
    return "\n".join(lines) + "\n"


def contributors_pie(
    people: list[Contributor], repository: str, by: str = "commits", top: int = 12
) -> str:
    amount = {
        "commits": lambda c: c.commits + c.merges,
        "lines": lambda c: c.added + c.deleted,
        "added": lambda c: c.added,
    }[by]
    what = {"commits": "Commits", "lines": "Lines changed", "added": "Lines added"}[by]
    return pie(
        {person.name: amount(person) for person in people},
        f"{what} in {repository} by contributor",
        top,
    )
