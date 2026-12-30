# Tests and Python

What to know before writing a test or a command.

- **Tests are offline and touch nothing real.** `tests/conftest.py` blocks HTTP and removes git's hook variables.
- **The checks run an older Python than we do.** Try it: `uv run --python 3.12.3 --isolated --no-default-groups --group test pytest`.
- **Generated files are made again, never repaired:** `task openapi`, `task docs:lock`, `task sync`.

## Cases

- [A test commits into the real repository](../cataclistics/tests-write-into-the-real-repository.md)
- [Tests pass here and fail on GitHub](../cataclistics/older-python-refuses-words-after-options.md)
- [The interface document is behind the commands](../cataclistics/interface-document-behind-the-commands.md)
