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
shell_mode="${DOCFLAGS_SHELL_MODE:-conservative}"
case "$shell_mode" in
  conservative|structured) ;;
  *) echo "docflags: shell-mode must be conservative or structured" >&2; exit 2 ;;
esac
report_format="${DOCFLAGS_REPORT_FORMAT:-}"
report_path="${DOCFLAGS_REPORT_PATH:-}"
baseline="${DOCFLAGS_BASELINE:-}"
min_coverage="${DOCFLAGS_MIN_COVERAGE:-}"
if [[ -z "$report_format" ]]; then
  if [[ -n "$report_path" || -n "$baseline" || -n "$min_coverage" ]]; then
    echo "docflags: report-path, baseline and min-coverage require report-format" >&2
    exit 2
  fi
  python "$DOCFLAGS_ACTION/docflags.py" --shell-mode="$shell_mode" "${selection[@]}" "${matching[@]}" --recursive "${exclusions[@]}" --format github -- "${files[@]}"
  exit
fi
case "$report_format" in
  json|markdown|sarif) ;;
  *) echo "docflags: report-format must be json, markdown or sarif" >&2; exit 2 ;;
esac
# Resolve a user-specified report path within the current checkout; reject
# absolute paths, path traversal, existing destinations and symlinks.
report_target=$(python - "$report_path" <<'PYTHON'
from pathlib import Path
import sys
value = sys.argv[1]
root = Path.cwd().resolve()
raw = Path(value)
try:
    if (not value or raw.is_absolute() or "\n" in value or "\r" in value
            or ".." in raw.parts or raw.name in {"", ".", ".."}):
        raise ValueError("use a non-empty, relative report path inside the checkout")
    path = root / raw
    parent = path.parent
    if not parent.resolve().is_relative_to(root):
        raise ValueError("report directory is outside the checkout")
    parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise ValueError("report path already exists")
    print(path)
except (OSError, ValueError) as err:
    print(f"docflags: {err}", file=sys.stderr)
    sys.exit(2)
PYTHON
) || exit 2
gates=()
[[ -n "$baseline" ]] && gates+=(--baseline="$baseline")
[[ -n "$min_coverage" ]] && gates+=(--min-coverage="$min_coverage")
temporary=$(mktemp "$(dirname "$report_target")/.docflags-audit.XXXXXX")
trap 'rm -f -- "$temporary"' EXIT
status=0
python "$DOCFLAGS_ACTION/docflags.py" audit --root "$PWD" --shell-mode="$shell_mode" "${selection[@]}" "${matching[@]}" "${exclusions[@]}" "${gates[@]}" --format "$report_format" -- "${files[@]}" > "$temporary" || status=$?
if [[ -s "$temporary" ]]; then
  # Use a hard-link creation so an existing destination cannot be overwritten.
  ln -- "$temporary" "$report_target" || { echo "docflags: failed to create report without overwriting" >&2; exit 2; }
  printf 'DocFlags report: %s\n' "$report_path"
  if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    printf 'report-path=%s\n' "$report_path" >> "$GITHUB_OUTPUT"
  fi
fi
exit "$status"
