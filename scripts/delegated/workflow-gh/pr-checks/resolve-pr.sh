#!/usr/bin/env bash
# Look up the pull request the checks run for, so every job checks the same commits.
# GitHub remakes a pull request's test merge (refs/pull/N/merge) a little after its base moved;
# until then the old one is served, and the checks would read files from before. So: wait for it.
#
# arg 1     pull request number
# env       TRIES, PAUSE  how often to ask, seconds between (default 20 times, 3 s)
# outputs   number, base_sha, head_sha
# shellcheck source=scripts/delegated/workflow-gh/_lib.sh
source "$(dirname "$0")/../_lib.sh"

current=""
for ((try = 1; try <= ${TRIES:-20}; try++)); do
  # asking for the pull request is also what makes GitHub remake the test merge
  read -r state mergeable base head merge names < <(gh api "repos/{owner}/{repo}/pulls/$1" \
    --jq '[.state, (.mergeable | tostring), .base.sha, .head.sha, (.merge_commit_sha // "none"), "\(.head.ref)→\(.base.ref)"] | join(" ")')
  if [ "$state" != open ]; then
    echo "#$1 is $state: no test merge to wait for"
    current=yes
  elif [ "$mergeable" = false ]; then
    echo "::error::#$1 conflicts with its base: solve that in its branch first"
    exit 1
  elif [ "$mergeable" = true ] &&
    [ "$(gh api "repos/{owner}/{repo}/commits/$merge" --jq '[.parents[].sha] | join(" ")')" = "$base $head" ]; then
    current=yes
  fi
  [ -n "$current" ] && break
  sleep "${PAUSE:-3}"
done
if [ -z "$current" ]; then
  echo "::error::GitHub has no current test merge of #$1 yet: run the checks again"
  exit 1
fi

printf '%s\n' "number=$1" "base_sha=$base" "head_sha=$head" "branches=$names" | tee -a "${GITHUB_OUTPUT:-/dev/null}"
