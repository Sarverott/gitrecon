"""Imports that name modules rather than files: Go, Rust, Java."""

import pytest

from gitrecon.code.captor.imports import import_graph
from gitrecon.code.captor.modules.rust import expand

GO = {
    "go.mod": "module example.org/app // the app\n\nrequire (\n\tgithub.com/spf13/cobra v1.8.0\n\tgolang.org/x/sync v0.1.0 // indirect\n)\n",
    "main.go": 'package main\n\nimport (\n\t"fmt"\n\t"net/http"\n\n\tst "example.org/app/internal/store"\n\t_ "example.org/tools/gen"\n'
    '\t// "example.org/app/internal/old"\n\t"github.com/spf13/cobra/doc"\n)\n\nfunc main() {}\n',
    "internal/store/store.go": 'package store\n\nimport "example.org/app"\n',
    "internal/store/disk.go": "package store\n",
    "internal/store/store_test.go": 'package store\n\nimport "testing"\nimport "example.org/app/internal/store"\n',
    "internal/old/old.go": "package old\n",
    "tools/go.mod": "module example.org/tools\n",
    "tools/gen/gen.go": 'package gen\nimport "example.org/app/missing"\n',
}
RUST = {
    "Cargo.toml": '[workspace]\nmembers = ["core", "cli"]\n',
    "core/Cargo.toml": '[package]\nname = "my-core"\n',
    "core/src/lib.rs": "pub mod parse;\nmod util;\n// mod ghost;\npub use parse::tree::Node;\nuse std::fmt;\n",
    "core/src/parse/mod.rs": "pub(crate) mod tree;\nuse super::util::{self, trim as t};\nuse serde::{Serialize, de::Visitor};\n",
    "core/src/parse/tree.rs": "use crate::util;\nuse super::super::Error;\npub enum Kind { A }\nuse Kind::*;\n",
    "core/src/util.rs": "fn f() { crate::parse::tree::walk() }\n",
    "core/src/ghost.rs": "",
    "cli/Cargo.toml": '[package]\nname = "cli"\n',
    "cli/src/main.rs": '#[path = "arguments.rs"]\nmod args;\nuse my_core::{\n    parse::{tree::Node, Thing},\n};\n',
    "cli/src/arguments.rs": "",
}
JAVA = {
    "src/main/java/org/app/Main.java": "/* import org.app.model.Ghost; */\npackage org.app;\n\nimport java.util.List;\nimport org.app.model.*;\n"
    "import static org.app.util.Text.trim;\nimport org.app.util.Text.Inner;\n"
    "import org.springframework.boot.web.Server;\nclass Main { User user; }\n",
    "src/main/java/org/app/model/User.java": "package org.app.model;\nclass User {}\n",
    "src/main/java/org/app/model/Ghost.java": "package org.app.model;\nclass Ghost {}\n",
    "src/main/java/org/app/util/Text.java": "package org.app.util;\nclass Text {}\n",
}


@pytest.fixture
def read(tmp_path):
    def read(files):
        for name, text in files.items():
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / name).write_text(text)
        graph = import_graph(tmp_path)
        edges = {file: [t for s, t in graph["edges"] if s == file] for file in graph["files"]}
        return edges, set(graph["external"])

    return read


def test_go_imports_lead_to_packages(read):
    edges, external = read(GO)
    assert edges["main.go"] == [
        "internal/store/disk.go",
        "internal/store/store.go",
        "tools/gen/gen.go",
    ]  # another module here
    assert edges["internal/store/store.go"] == ["main.go"]
    assert edges["internal/store/store_test.go"] == [
        "internal/store/disk.go",
        "internal/store/store.go",
    ]
    assert not any(
        "internal/store/store_test.go" in targets for targets in edges.values()
    )  # nobody imports a test
    assert external == {
        "fmt",
        "net/http",
        "testing",
        "github.com/spf13/cobra",
        "example.org/app/missing",
    }


def test_rust_modules_and_crates(read):
    edges, external = read(RUST)
    assert edges["core/src/lib.rs"] == [
        "core/src/parse/mod.rs",
        "core/src/parse/tree.rs",
        "core/src/util.rs",
    ]
    assert edges["core/src/parse/mod.rs"] == ["core/src/parse/tree.rs", "core/src/util.rs"]
    assert edges["core/src/parse/tree.rs"] == [
        "core/src/lib.rs",
        "core/src/util.rs",
    ]  # Error lives in the root
    assert edges["core/src/util.rs"] == ["core/src/parse/tree.rs"]  # a path without `use`
    assert edges["cli/src/main.rs"] == [
        "cli/src/arguments.rs",
        "core/src/parse/mod.rs",
        "core/src/parse/tree.rs",
    ]
    assert edges["core/src/ghost.rs"] == [] and external == {"std", "serde"}


def test_rust_use_trees():
    assert expand("a::{b, c::{self, d as e}, }") == [
        ["a", "b"],
        ["a", "c", "self"],
        ["a", "c", "d"],
    ]
    assert expand("::std::io") == [["std", "io"]]


def test_java_classes_by_their_full_names(read):
    edges, external = read(JAVA)
    assert edges["src/main/java/org/app/Main.java"] == [  # of model.* only the class it names
        "src/main/java/org/app/model/User.java",
        "src/main/java/org/app/util/Text.java",
    ]
    assert external == {"java.util", "org.springframework.boot"}


def test_broken_manifests_do_not_stop_the_reading(read):
    edges, _ = read(
        {
            "Cargo.toml": "[package\n",
            "src/lib.rs": "mod a;\nuse crate::a;\n",
            "src/a.rs": "",
            "x.go": 'package x\nimport "fmt"\n',
        }
    )
    assert edges == {"src/a.rs": [], "src/lib.rs": [], "x.go": []}
