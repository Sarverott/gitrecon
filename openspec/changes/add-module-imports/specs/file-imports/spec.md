# Spec Delta

## ADDED Requirements

### Requirement: Go imports lead to packages
The system SHALL resolve a Go import through the module paths declared in the repository to every file of the imported package except its tests. Other imports SHALL count as external, under the required module they belong to.

#### Scenario: Two modules in one repository
- **WHEN** a file of one module imports a package of another module of the same repository
- **THEN** it is tied to the files of that package

#### Scenario: A package of a required module
- **WHEN** a file imports `github.com/spf13/cobra/doc` and `go.mod` requires `github.com/spf13/cobra`
- **THEN** `github.com/spf13/cobra` is counted as external

### Requirement: Rust modules lead to files
The system SHALL follow module declarations from each crate's roots and resolve `use` declarations and `crate::` paths to the file of the deepest module they name, crates of the same repository included. Other crates SHALL count as external.

#### Scenario: A type inside a module
- **WHEN** a file uses `my_core::parse::tree::Node` and `my_core` is a crate of the repository
- **THEN** it is tied to the file of the module `parse::tree`

#### Scenario: A file no module declares
- **WHEN** a `.rs` file is not reached by any `mod` declaration
- **THEN** no other file is tied to it

### Requirement: Java imports lead to classes
The system SHALL resolve a Java import by the full class name, a static member or nested class to the file of its class, and a wildcard to those classes of the package that the file names. Other packages SHALL count as external.

#### Scenario: A wildcard
- **WHEN** a file imports `org.app.model.*` and mentions `User` but not `Ghost`
- **THEN** it is tied to `User` only

### Requirement: A broken manifest does not stop the reading
The system SHALL read the rest of the repository when a manifest cannot be parsed.

#### Scenario: Invalid Cargo.toml
- **WHEN** a `Cargo.toml` is not valid TOML
- **THEN** its files are listed without ties and the command succeeds
