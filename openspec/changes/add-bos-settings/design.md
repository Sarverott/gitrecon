# Design

- **Keys only we know stay in the same file.** BOS passes over keys it does not know, so `loop.topics`,
  `loop.redrafts` and `versioning.breaking` can stand beside its own.
- **`bumps.revision` is `patch`, not absent.** BOS lays a project's bumps over its defaults, which hold
  `revision: minor`. Two patches amount to one: a station bumps only when the current version is released.
- **`feeders` is empty.** Left out, BOS would assume its own `dependabot/*` rule, which does not hold here.
- **Two readers, one check.** `flow.py` stays because `bos flow` does not start checks after opening a pull
  request, keep stacks as drafts, or attach issues. The check makes the double reading safe.
- **Wrong names are still refused at once.** The old flags were matched against the branches; the stations named in
  `automerge` are checked the same way.
