"""Questions: a text, a number, yes or no, any key."""

from __future__ import annotations

from rich.prompt import Confirm, IntPrompt, Prompt

from gitrecon.tui import keys
from gitrecon.tui.theme import console


def ask_text(label: str, default: str | None = None, required: bool = False) -> str:
    while True:
        answer = Prompt.ask(
            f"[accent]{label}[/accent]",
            default=default or "",
            console=console(),
            show_default=bool(default),
        )
        if answer or not required:
            return answer
        console().print("[warn]a value is needed here[/warn]")


def ask_int(label: str, default: int | None = None) -> int | None:
    if default is None:
        answer = Prompt.ask(
            f"[accent]{label}[/accent] (number, empty to skip)", default="", console=console()
        )
        return int(answer) if answer.strip().lstrip("-").isdigit() else None
    return IntPrompt.ask(f"[accent]{label}[/accent]", default=default, console=console())


def ask_yes(label: str, default: bool = False) -> bool:
    return Confirm.ask(f"[accent]{label}[/accent]", default=default, console=console())


def wait_key(message: str = "press any key to return to the menu") -> str:
    console().print(f"\n[muted]{message}[/muted]")
    return keys.read_key()
