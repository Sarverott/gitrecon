"""Imports that name modules or packages instead of files: Go, Rust, Java.

Each reader is built once per repository from its files and then answers, for one file, which
files of the repository it uses and which names come from outside:

    inside, outside = GoModules(texts).targets("cmd/main.go", text)

- **Go**: the module path of the nearest ``go.mod`` turns an import into a folder. A folder is a
  package, so the edge goes to every file of it except its tests.
- **Rust**: ``mod x;`` builds the tree of modules from each crate's root; ``use`` and
  ``crate::`` paths are looked up in it, the longest known prefix first. Crates of one
  repository see each other.
- **Java**: the ``package`` line and the file's name make its full name. ``import a.b.*`` leads
  only to the classes of that package which the file names.

Not seen: files that use each other without an import (one Go package, one Java package),
build tags, macros, conditional compilation.
"""

from gitrecon.code.captor.modules.go import GoModules
from gitrecon.code.captor.modules.java import JavaClasses
from gitrecon.code.captor.modules.readers import READERS
from gitrecon.code.captor.modules.rust import RustCrates

__all__ = ["GoModules", "JavaClasses", "READERS", "RustCrates"]
