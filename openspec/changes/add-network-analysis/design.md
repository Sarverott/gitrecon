# Design

## Decisions

- **Betweenness, not the number of ties.** The owner of 150 repositories always has the most ties; the
  share of connections passing through a node also finds small but connecting ones. Ties are shown beside it.
- **Exact up to 400 nodes, estimated from 400 sampled ones above**, and said so. An exact answer grows
  with nodes times edges.
- **Louvain communities with a fixed seed and sorted input**, so that runs agree. Tested across processes
  with different string hashing, which plain set order would break.
- **Relations without direction**: a fork ties two repositories whichever way it points.
- **Growth from creation dates of what is listed today**, not from stored snapshots, which do not exist.

## Risks

Percentages of an estimate look exact. The heading of the list says "estimated", and JSON carries the flag.
