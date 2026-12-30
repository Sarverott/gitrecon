# Design

## Decisions

- **Public only, without an option for more.** A dataset is made to be shared; a private one would be a
  separate dataset. Alternative: `--privacy all` as in `gist-catalog`. Rejected: one flag away from a leak.
- **Forks out by default**: they are other people's work under other people's licences.
- **Rows sorted by creation date and name**, not left as GitHub sends them, so that two runs can be compared.
- **The date only in the manifest**, so that the catalogs change only when the work does.
- **Three answers about a licence**: its id, `NOASSERTION` when GitHub finds one it does not recognise, `null`
  when it finds none. Reading `null` as "free to use" would be wrong.

## Risks

Stars, forks and sizes change by themselves, so the rows do too. Accepted: they describe the day of the catalog.
