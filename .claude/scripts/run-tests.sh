#!/bin/bash
# Run the whole test suite. On a pass, record exactly which files passed, so the
# push guard (.claude/hooks/guard_bash.py) lets that code be pushed.
#
#   .claude/scripts/run-tests.sh            all tests
#   .claude/scripts/run-tests.sh -x -q ...  extra pytest arguments
#
# Only a run of the whole suite (no test paths given) is recorded.
set -uo pipefail
cd "$(dirname "$0")/../.."
STATE=.claude/state
mkdir -p "$STATE"

venv/bin/python -m pytest -q tests "$@"
rc=$?

if [[ $rc -eq 0 && $# -eq 0 ]]; then
    # The tree of the working folder as it is now (tracked and new files, minus
    # .gitignore'd ones), written without touching the real index.
    tmp_index=$(mktemp)
    cp .git/index "$tmp_index"
    GIT_INDEX_FILE="$tmp_index" git add -A >/dev/null 2>&1
    tree=$(GIT_INDEX_FILE="$tmp_index" git write-tree)
    rm -f "$tmp_index"
    printf '%s\n' "$tree" > "$STATE/tests-passed-tree"
    echo "Recorded: this code passed (tree ${tree:0:12})."
elif [[ $rc -ne 0 ]]; then
    rm -f "$STATE/tests-passed-tree"
    echo "Tests FAILED (exit $rc). Nothing recorded; git push stays blocked."
fi
exit $rc
