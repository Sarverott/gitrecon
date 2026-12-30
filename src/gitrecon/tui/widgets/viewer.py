"""A scrolling, coloured view of anything rich can print."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from rich.console import Console, ConsoleOptions, RenderableType, RenderResult
from rich.live import Live
from rich.panel import Panel
from rich.segment import Segment
from rich.text import Text

from gitrecon.tui import keys
from gitrecon.tui.theme import LOGO, console
from gitrecon.tui.widgets.selector import CANCEL


class _Lines:
    """Pre-rendered lines as a renderable (a window of a longer document)."""

    def __init__(self, lines: Sequence[list[Segment]]):
        self.lines = lines

    def __rich_console__(self, console: Console, options: ConsoleOptions) -> RenderResult:
        for line in self.lines:
            yield from line
            yield Segment.line()


@dataclass
class Viewer:
    """A scrolling view of any renderable (markdown, JSON, tables); extra keys go back to the caller."""

    title: str
    body: RenderableType
    extra_keys: dict[str, str] = field(
        default_factory=dict
    )  # key -> what it does, shown in the footer
    offset: int = 0
    _lines: list[list[Segment]] | None = None

    def layout(self, out: Console) -> list[list[Segment]]:
        if self._lines is None:
            options = out.options.update(width=max(20, out.width - 4))
            self._lines = out.render_lines(self.body, options, pad=False)
        return self._lines

    def handle(self, key: str, height: int, total: int) -> str | None:
        page = max(1, height - 4)
        moves = {
            keys.UP: -1,
            keys.DOWN: 1,
            keys.PAGE_UP: -page,
            keys.PAGE_DOWN: page,
            keys.SPACE: page,
            keys.HOME: -(10**9),
            keys.END: 10**9,
        }
        if key in moves:
            self.offset = max(0, min(max(0, total - page), self.offset + moves[key]))
        elif key in (keys.ESCAPE, keys.ENTER, "q"):
            return CANCEL
        elif key in self.extra_keys:
            return key
        return None

    def render(self, out: Console) -> RenderableType:
        lines = self.layout(out)
        room = max(1, out.height - 4)
        window = lines[self.offset : self.offset + room]
        shown_to = min(len(lines), self.offset + room)
        extra = "".join(f" · {k} {what}" for k, what in self.extra_keys.items())
        footer = Text(
            f"↑↓ pgup pgdn scroll · q back{extra} · {shown_to}/{len(lines)}", style="muted"
        )
        return Panel(
            _Lines(window),
            title=Text.from_markup(f"{LOGO} · {self.title}"),
            subtitle=footer,
            subtitle_align="left",
            border_style="red",
            height=out.height,
        )

    def run(self, out: Console | None = None) -> str | None:
        """Show until q/esc/enter (returns ``None``) or one of ``extra_keys`` (returns that key)."""
        out = out or console()
        with Live(self.render(out), console=out, screen=True, auto_refresh=False) as live:
            while True:
                state = self.handle(keys.read_key(), out.height, len(self.layout(out)))
                if state == CANCEL:
                    return None
                if state:
                    return state
                live.update(self.render(out), refresh=True)
