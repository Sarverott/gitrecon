"""Building blocks of the menu: a selectable list, a scrolling viewer, and prompts.

``Selector`` and ``Viewer`` keep their state apart from drawing: ``handle(key)``
changes state, ``render(height)`` draws it, ``run()`` connects both to a terminal.
"""

from gitrecon.tui.widgets.prompts import ask_int, ask_text, ask_yes, wait_key
from gitrecon.tui.widgets.selector import CANCEL, DONE, Item, Selector, choose
from gitrecon.tui.widgets.viewer import Viewer

__all__ = [
    "CANCEL",
    "DONE",
    "Item",
    "Selector",
    "Viewer",
    "ask_int",
    "ask_text",
    "ask_yes",
    "choose",
    "wait_key",
]
