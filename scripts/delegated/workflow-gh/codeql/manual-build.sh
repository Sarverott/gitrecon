#!/usr/bin/env bash
# Build the code for CodeQL, for a language whose build mode is "manual" (.github/workflows/advanced-codeql.yml).
# No language here needs it. If one ever does, replace the message with its build commands.
# shellcheck source=scripts/delegated/workflow-gh/_lib.sh
source "$(dirname "$0")/../_lib.sh"

echo 'If you are using a "manual" build mode for one or more of the languages you are analyzing,' \
  'replace this with the commands to build your code, for example:'
echo '  make bootstrap'
echo '  make release'
exit 1
