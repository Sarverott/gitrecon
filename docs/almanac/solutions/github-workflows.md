# Workflows and GitHub's API

What to know before touching `.github/workflows/` or asking GitHub something.

- **A bot's action starts nothing.** What a workflow does with its own token starts no other workflow, except by an
  explicit `gh workflow run`. So every step of the loop starts the next one itself.
- **What is on `master` counts for** schedules, Dependabot's settings and `pull_request_target`. A change there works
  only after a release.
- **Two runs of the checks on a loop's pull request are normal.** The one started by the loop decides; the other is
  cancelled and shows red.
- **"It worked" is what the tool says.** Look at the result: the reviewer, the merge, the number of pages.

## Cases

- [A commit made in the browser stops the loop](../cataclistics/browser-commit-blocks-the-loop.md)
- [The checks read files from before the merge](../cataclistics/checks-read-a-stale-test-merge.md)
- [A review was asked for, and nobody was asked](../cataclistics/review-asked-of-nobody.md)
- [Four alerts reported, eleven were open](../cataclistics/first-page-taken-for-all.md)
