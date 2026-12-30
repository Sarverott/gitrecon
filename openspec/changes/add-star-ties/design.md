# Design

## Decisions

- **Asked for, not default.** A popular repository has thousands of stargazers. Alternative: always read
  the first page. Rejected: it changes the output of an existing command and costs requests nobody asked for.
- **One limit for both directions, 100 by default** - one page each. A cut list is always said, with the total.
- **Two kinds, `star` and `starred-by`**, rather than one kind with a direction field: consumers filter ties by `kind`.
- **Stargazers earliest first**, as GitHub sends them. Newest first would need a request for the last pages
  and GitHub serves only the first 400 of them. The owner's stars are newest first.
- **Only login and date** of a stargazer are kept.

## Risks

An owner who is an organization stars nothing: the list is empty, which is true and not an error.
