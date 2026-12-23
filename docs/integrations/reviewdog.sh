#!/bin/sh
# Run from the repository root with DocFlags 1.3.0 and reviewdog 0.21.3 installed.
set -eu
if [ "$#" -lt 2 ]; then
  echo "Usage: $0 PRESET PATH [REPORTER]" >&2
  exit 2
fi
preset=$1
path=$2
reporter=${3:-local}
report=$(mktemp)
trap 'rm -f "$report"' EXIT HUP INT TERM
status=0
docflags audit --root . --workspace-root . --preset "$preset" --shell-mode structured --require-match --format sarif -- "$path" > "$report" || status=$?
if [ "$status" -gt 1 ]; then
  echo "DocFlags validation failed (exit $status); inspect the coverage or configuration." >&2
  exit "$status"
fi
reviewdog -f=sarif -name=docflags -reporter="$reporter" -filter-mode=nofilter -fail-level=none < "$report"
exit "$status"
