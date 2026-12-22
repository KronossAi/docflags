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
presets=()
while IFS= read -r line; do
  line="${line%$'\r'}"
  [[ -n "${line//[[:space:]]/}" ]] && presets+=(--preset="$line")
done <<< "$preset"
if [[ -n "$catalog" && "${#presets[@]}" -eq 0 ]]; then
  selection=(--catalog="$catalog")
elif [[ -z "$catalog" && "${#presets[@]}" -gt 0 ]]; then
  selection=("${presets[@]}")
else
  echo "docflags: specify catalog or one or more presets, not both" >&2
  exit 2
fi
matching=()
case "${DOCFLAGS_REQUIRE_MATCH:-true}" in
  true) matching=(--require-match) ;;
  false) ;;
  *) echo "docflags: require-match must be true or false" >&2; exit 2 ;;
esac
exclusions=()
while IFS= read -r line; do
  line="${line%$'\r'}"
  [[ -n "${line//[[:space:]]/}" ]] && exclusions+=(--exclude="$line")
done <<< "${DOCFLAGS_EXCLUDE:-}"
python "$DOCFLAGS_ACTION/docflags.py" "${selection[@]}" "${matching[@]}" --recursive "${exclusions[@]}" --format github -- "${files[@]}"
