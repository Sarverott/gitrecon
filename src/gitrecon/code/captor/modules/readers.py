"""Which reader takes which language."""

from __future__ import annotations

from gitrecon.code.captor.modules.go import GoModules
from gitrecon.code.captor.modules.java import JavaClasses
from gitrecon.code.captor.modules.rust import RustCrates

READERS = {"Go": GoModules, "Rust": RustCrates, "Java": JavaClasses}
