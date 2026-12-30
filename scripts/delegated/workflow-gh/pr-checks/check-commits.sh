#!/usr/bin/env bash
# Check the messages of a pull request's commits (Conventional Commits), oldest first.
# Commits that are on master already are left out: they cannot be reworded any more, and
# refusing them (a file edited on master in the browser) would only stop the branch loop.
#
# arg 1, 2  base and head commit of the pull request
# shellcheck source=scripts/delegated/workflow-gh/_lib.sh
source "$(dirname "$0")/../_lib.sh"

commits=$(git rev-list --reverse "$1..$2" --not origin/master)
refused=0
for commit in $commits; do
  uv run --no-sync cz check --message "$(git log -1 --format=%B "$commit")" > /dev/null || {
    echo "refused: $(git log -1 --format='%h %an: %s' "$commit")"
    refused=$((refused + 1))
  }
done
echo "$(wc -w <<< "$commits") commit(s) checked, $refused refused"
[ "$refused" -eq 0 ]
