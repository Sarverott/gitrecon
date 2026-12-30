# Branches and pull requests

What to know before cutting, stacking or merging.

- **One way in per topic:** straight into `development`, or through the stack of `dev/<name>`. Never both.
- **Oldest first**, and the next topic takes the stack in before it is merged.
- **A new branch tracks nothing:** `git switch --no-track -c dev-<name>/<type>/<label> origin/development`.
- **After a release** issues are closed by hand, and topic branches that are on `master` are deleted.

## Cases

- [The stack was merged and its topics became pointless](../cataclistics/stack-merged-over-its-topics.md)
- [An issue stays open after "Closes #N"](../cataclistics/closes-does-not-close.md)
- [gh cannot merge a stacked pull request](../cataclistics/stacked-pull-request-refuses-merge.md)
- [The push after a commit is refused](../cataclistics/branch-tracks-development.md)
