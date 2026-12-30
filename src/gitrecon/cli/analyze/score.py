"""``gitrecon score``: the git history as music."""

from __future__ import annotations

import argparse

from gitrecon.cli.analyze.ignorelist import add_ignorelist_flag, read_ignored
from gitrecon.cli.output import Output, add_output_flags
from gitrecon.config import Config


def cmd_score(args: argparse.Namespace, config: Config, out: Output) -> int:
    from pathlib import Path

    from gitrecon.mapping.history import score
    from gitrecon.mapping.history.gitgraph import assign_lanes, branch_tips, read_history

    path = Path(args.path).expanduser().resolve()
    commits = read_history(path, args.max_commits or None)
    lanes = assign_lanes(commits, branch_tips(path))
    notes = score.score_notes(commits, ignore=read_ignored(args, out))
    folder = config.data_dir / "scores"
    band = args.contributors_band_mode
    members = score.band(notes) if band else None
    suffix = "-band" if band else ""
    if args.format == "midi":
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{path.name}{suffix}.mid"
        target.write_bytes(score.to_midi(notes, tempo=args.tempo, band_mode=band))
        played = (
            f"{len(members)} contributors: "
            + ", ".join(f"{m['author']} ({m['instrument']})" for m in members[:8])
            if band
            else f"{min(len(lanes), 6)} strings"
        )
        out.result(
            {"repository": path.name, "notes": len(notes), "file": str(target), "band": members},
            text=f"{path.name}: {len(notes)} notes, {played} -> {target}",
        )
        return 0
    text = (
        score.to_tab(notes, band_mode=band)
        if args.format == "tab"
        else score.to_abc(notes, title=path.name, band_mode=band)
    )
    out.result(
        {
            "repository": path.name,
            "format": args.format,
            "lanes": lanes,
            "band": members,
            "score": text,
            "notes": [
                {
                    "sha": n.sha,
                    "lane": n.lane,
                    "string": n.string,
                    "frets": n.frets,
                    "eighths": n.eighths,
                    "pitches": n.pitches,
                    "tag": n.tag,
                    "author": n.author,
                }
                for n in notes
            ],
        },
        text=text.rstrip("\n"),
    )
    if args.save:
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{path.name}{suffix}.{'abc' if args.format == 'abc' else 'tab.txt'}"
        target.write_text(text, encoding="utf-8")
        out.note(f"saved {target}")
    return 0


def register(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "score", help="a cloned repository's history as music: guitar tab, ABC notation or MIDI"
    )
    p.add_argument(
        "path", nargs="?", default=".", help="the repository (default: the current folder)"
    )
    p.add_argument(
        "--format",
        choices=["tab", "abc", "midi"],
        default="tab",
        help="tab (default), abc, or midi - written to data/scores/<repository>.mid",
    )
    p.add_argument("--max-commits", type=int, default=64, help="play the newest N commits (0: all)")
    p.add_argument("--tempo", type=int, default=96, help="midi: quarter notes per minute")
    p.add_argument(
        "--contributors-band-mode",
        action="store_true",
        help="an instrument per contributor: the busiest plays guitar, then bass, piano, violin ...",
    )
    add_ignorelist_flag(p, "their commits are silent and they get no instrument")
    p.add_argument(
        "--save",
        action="store_true",
        help="tab, abc: also write data/scores/<repository>.abc | .tab.txt",
    )
    add_output_flags(p, urls=False)
    p.set_defaults(func=cmd_score)
