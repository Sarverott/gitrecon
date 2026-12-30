# Design

## Decisions

- **The owner is read from the request's path** (`/repos/X`, `/orgs/X`, `/users/X`), not passed by every
  caller. Two cases cannot be read there and are told: later pages of a listing, which GitHub addresses
  by number, and GraphQL.
- **Upper case, everything but letters and digits as `_`**, the way environment variables are written.
  Alternative: a JSON map in one variable. Rejected: harder to write, and one mistake loses all tokens.
- **Scheme and host must be the API's own**, compared whole: a prefix comparison would accept
  `api.github.com.example.org`.
- **Refused once, set aside for the run**, with one warning; then the general token, then no token, as before.

## Risks

- Two owners whose names differ only in `-` and `_` would share a variable. GitHub allows `_` only in
  names managed by an enterprise.
- A token that reaches private repositories makes listings of that organization include them, as the
  token of a member always did.
