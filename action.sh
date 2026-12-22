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
python "$DOCFLAGS_ACTION/docflags.py" --catalog="$DOCFLAGS_CATALOG" --require-match --format github -- "${files[@]}"
