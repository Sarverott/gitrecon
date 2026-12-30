"""Offline translation with Argos Translate - the engine inside LibreTranslate (``translate`` extra)."""

from gitrecon.translate.argos import (
    available_packages,
    install,
    installed_languages,
    installed_packages,
    translate,
)

__all__ = [
    "available_packages",
    "install",
    "installed_languages",
    "installed_packages",
    "translate",
]
