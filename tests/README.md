# tests

`task test` runs them, `task test -- tests/test_flow.py` one file. They work offline: `conftest.py` blocks real
HTTP and keeps git away from the real repository. `fixtures/` holds what they compare with.
