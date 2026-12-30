"""A full-screen list to choose from, filtered while typing."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from rich.console import Console, Group, RenderableType
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from gitrecon.tui import keys
from gitrecon.tui.theme import LOGO, console

DONE, CANCEL = "done", "cancel"


@dataclass
class Item:
    label: str
    value: Any = None
    hint: str = ""
    section: str = ""

    def matches(self, needle: str) -> bool:
        haystack = f"{self.section} {self.label} {self.hint}".lower()
        return all(word in haystack for word in needle.lower().split())


@dataclass
class Selector:
    """A list chosen from with the arrows; typing filters it; space marks items in ``multi`` mode."""

    title: str
    items: list[Item]
    multi: bool = False
    subtitle: str = ""
    cursor: int = 0
    query: str = ""
    marked: set[int] = field(default_factory=set)  # indexes into items

    def visible(self) -> list[tuple[int, Item]]:
        return [
            (i, item)
            for i, item in enumerate(self.items)
            if not self.query or item.matches(self.query)
        ]

    def current(self) -> Item | None:
        shown = self.visible()
        return shown[self.cursor][1] if shown else None

    def result(self) -> Any:
        if self.multi:
            return [self.items[i].value for i in sorted(self.marked)]
        item = self.current()
        return item.value if item else None

    def handle(self, key: str, page: int = 10) -> str | None:
        shown = len(self.visible())
        moves = {
            keys.UP: -1,
            keys.DOWN: 1,
            keys.PAGE_UP: -page,
            keys.PAGE_DOWN: page,
            keys.HOME: -(10**9),
            keys.END: 10**9,
        }
        if key in moves:
            self.cursor = max(0, min(shown - 1, self.cursor + moves[key])) if shown else 0
        elif key == keys.ENTER:
            if self.multi or shown:
                return DONE
        elif key == keys.ESCAPE:
            if not self.query:
                return CANCEL
            self.query, self.cursor = "", 0
        elif key == keys.BACKSPACE:
            self.query, self.cursor = self.query[:-1], 0
        elif key == keys.SPACE and self.multi:
            if picked := self.visible()[self.cursor : self.cursor + 1]:
                self.marked ^= {picked[0][0]}
        elif key == keys.SPACE:
            self.query += " "
        elif len(key) == 1 and key.isprintable():
            self.query, self.cursor = self.query + key, 0
        return None

    def render(self, height: int = 24) -> RenderableType:
        shown = self.visible()
        room = max(3, height - 7)
        top = min(max(0, self.cursor - room // 2), max(0, len(shown) - room))
        table = Table.grid(padding=(0, 1), expand=True)
        table.add_column(width=2)
        table.add_column(ratio=2, no_wrap=True)
        table.add_column(ratio=3, no_wrap=True, style="muted")
        section = None
        for row, (index, item) in enumerate(shown[top : top + room], start=top):
            if item.section and item.section != section:
                section = item.section
                table.add_row("", Text(f"── {section}", style="section"), "")
            mark = ("[chosen]●[/chosen]" if index in self.marked else "○") if self.multi else ""
            style = "cursor" if row == self.cursor else ""
            table.add_row(
                Text.from_markup(mark), Text(item.label, style=style or "default"), item.hint
            )
        if not shown:
            table.add_row("", Text("nothing matches", style="warn"), "")
        filter_line = Text.assemble(
            ("filter: ", "muted"),
            (self.query or "type to filter", "accent" if self.query else "muted"),
        )
        help_keys = "↑↓ move · enter choose · esc back" + (" · space mark" if self.multi else "")
        footer = Text(f"{help_keys} · {len(shown)}/{len(self.items)}", style="muted")
        head = [Text.from_markup(self.subtitle), Text("")] if self.subtitle else []
        return Panel(
            Group(*head, filter_line, Text(""), table),
            title=Text.from_markup(f"{LOGO} · {self.title}"),
            subtitle=footer,
            subtitle_align="left",
            border_style="red",
        )

    def run(self, out: Console | None = None) -> Any:
        """Show it full-screen until enter (returns the choice) or escape (returns ``None``)."""
        out = out or console()
        with Live(self.render(out.height), console=out, screen=True, auto_refresh=False) as live:
            while True:
                state = self.handle(keys.read_key(), page=max(1, out.height - 8))
                if state == DONE:
                    return self.result()
                if state == CANCEL:
                    return None
                live.update(self.render(out.height), refresh=True)


def choose(title: str, options: Iterable[str | tuple[str, Any, str]], subtitle: str = "") -> Any:
    """Shortcut: pick one of plain strings or ``(label, value, hint)`` tuples."""
    items = [Item(o, o) if isinstance(o, str) else Item(*o) for o in options]
    return Selector(title, items, subtitle=subtitle).run()
