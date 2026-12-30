# Design

## Decisions

- **Code, not entries of `resources/imports.yml`.** The table turns a written target into a path; here the
  answer depends on manifests and on other files. Python is read by code for the same reason.
- **Go: an edge to every file of the imported package but its tests.** Go imports folders. Alternative: one
  file standing for the package. Rejected: any choice of that file would be invented.
- **Rust: the module tree is built from `mod` lines**, starting at each crate's roots, rather than guessed
  from paths; `#[path]` and `mod.rs` then need no special cases. The longest known prefix of a path wins, so
  a type leads to the file that holds its module.
- **Java: a wildcard leads only to the classes the file names.** All classes of the package would claim uses
  that are not there.
- **No syntax trees.** tree-sitter is an optional extra; `imports` works in the core.

## Risks

- Files of one Go package, or of one Java package, use each other without an import: not seen.
- A Rust re-export leads to the file that re-exports, not to the one that defines.
