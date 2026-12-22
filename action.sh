#!/usr/bin/env bash
set -euo pipefail

files=()
while IFS= read -r line; do
  line="${line%$'\r'}"
  [[ -n "${line//[[:space:]]/}" ]] && files+=("$line")
done <<< "$DOCFLAGS_FILES"

if [ "${#files[@]}" -eq 0 ]; then
  echo "docflags: pass at least one Markdown path in files" >&2
  exit 2
fi
catalog="${DOCFLAGS_CATALOG:-}"
preset="${DOCFLAGS_PRESET:-}"
if [[ -n "$catalog" && -z "$preset" ]]; then
  selection=(--catalog="$catalog")
elif [[ -z "$catalog" && -n "$preset" ]]; then
  selection=(--preset="$preset")
else
  echo "docflags: specify exactly one of catalog or preset" >&2
  exit 2
fi
python "$DOCFLAGS_ACTION/docflags.py" "${selection[@]}" --require-match --format github -- "${files[@]}"
