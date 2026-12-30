# Network

> Repositories, users and organizations around one user, as a graph of relations.

## What it is

`member_of` (user → organization), `owned_by` (repository → owner) and `fork_of`
(repository → its upstream, whose owner joins the graph). Drawn at two zoom levels:
**owners** - who forks from whom, with counts - and **repos**, grouped by owner. Listings
come from REST; fork parents from GraphQL. Where GraphQL hides an upstream (it sits in an
organization refusing the token), REST is asked instead; an organization refusing the whole
query is listed under "not seen" in the summary (`notes` in JSON). A token of that
organization's own (`GITHUB_TOKEN__<OWNER>`, see [[installation]]) makes it visible.

The same graph as a Mermaid **mindmap** (`--format mindmap`): the user in the middle,
organizations and repositories around. Shapes are the legend - a circle is the user, a square
an organization, a rounded box a repository, a hexagon the repository a fork comes from.

Computed on it (`--analyze`): **centrality** - through which owners and repositories the shortest
connections pass; **communities** - groups that connect more among themselves than outwards;
**growth** - repositories per year, by the creation dates of those listed today (deleted ones are
missing). `--path-to NAME` shows the shortest connection to another account or repository. These
are statements about the collected network, not about GitHub or the people in it.

## Where

`gitrecon.mapping.activity.network` (`collect_network`, `owner_network`), `gitrecon.mapping.activity.render`
(Mermaid, DOT, JSON), `gitrecon.mapping.activity.measure` (what is computed). CLI: `gitrecon network USER [--format mermaid|dot] [--level owners|repos]
[--save]`.

> **Remember!** `--save` writes the diagram to `data/networks/<user>-<level>.md` in gitrecon's data
> folder (`GITRECON_DATA`), not to the folder you run the command from. The repos level of a big
> account is hundreds of lines - open the saved file in Obsidian or on GitHub rather than reading
> it in the terminal.

## Relations

Uses the same structure as the [[activity-graph]]; nodes are [[entity|entities]]; printed in
every [[output-mode]].
