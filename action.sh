#!/usr/bin/env bash
set -euo pipefail

files=()
while IFS= read -r line; do
  line="${line%$'\r'}"
  [[ -n "${line//[[:space:]]/}" ]] && files+=("$line")
done <<< "${DOCFLAGS_FILES:-}"

config="${DOCFLAGS_CONFIG:-}"
target_mode="${DOCFLAGS_DOCUMENT_TARGETS:-false}"
target_gates=()
case "$target_mode" in true|false) ;; *) echo "docflags: document-targets must be true or false" >&2; exit 2 ;; esac
case "${DOCFLAGS_REQUIRE_TARGETS:-false}" in
  true) target_gates=(--require-targets) ;;
  false) ;;
  *) echo "docflags: require-targets must be true or false" >&2; exit 2 ;;
esac
if [[ "$target_mode" == false && "${#target_gates[@]}" -gt 0 ]]; then echo "docflags: require-targets requires document-targets" >&2; exit 2; fi
changed=()
[[ -z "${DOCFLAGS_CHANGED_SINCE:-}" ]] || changed=(--changed-since="$DOCFLAGS_CHANGED_SINCE")
if [[ -z "$config" && "${#files[@]}" -eq 0 && "${#changed[@]}" -eq 0 ]]; then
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
if [[ "$target_mode" == true ]]; then
  if [[ -n "$config" || -n "$catalog" || "${#presets[@]}" -gt 0 || "${#changed[@]}" -gt 0 ]]; then
    echo "docflags: document-targets cannot be combined with config, catalog, preset or changed-since" >&2; exit 2
  fi
  selection=()
elif [[ -n "$config" ]]; then
  if [[ -n "$catalog" || "${#presets[@]}" -gt 0 || "${#files[@]}" -gt 0 ]]; then
    echo "docflags: config cannot be combined with catalog, preset or files" >&2; exit 2
  fi
  selection=()
elif [[ -n "$catalog" && "${#presets[@]}" -eq 0 ]]; then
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
formats=()
while IFS= read -r line; do
  line="${line%$'\r'}"
  case "$line" in
    rst|asciidoc) formats+=(--include-format="$line") ;;
    dockerfile|github-workflow)
      if [[ "$target_mode" == true ]]; then echo "docflags: document-targets currently supports Markdown, rst and asciidoc" >&2; exit 2; fi
      formats+=(--include-format="$line")
      if [[ "$line" == github-workflow ]] && ! python -I -c 'import yaml; assert yaml.__version__=="6.0.3"' >/dev/null 2>&1; then
        echo "docflags: github-workflow requires PyYAML 6.0.3; install the docflags[workflows] extra before this action" >&2; exit 2
      fi
      ;;
    '') ;;
    *) echo "docflags: include-formats accepts rst, asciidoc, dockerfile or github-workflow, one per line" >&2; exit 2 ;;
  esac
done <<< "${DOCFLAGS_INCLUDE_FORMATS:-}"
shell_mode="${DOCFLAGS_SHELL_MODE:-conservative}"
case "$shell_mode" in
  conservative|structured|usage) ;;
  *) echo "docflags: shell-mode must be conservative, structured, or usage" >&2; exit 2 ;;
esac
quoted=()
case "${DOCFLAGS_QUOTED_VARIABLES:-false}" in
  true) quoted=(--quoted-variables) ;;
  false) ;;
  *) echo "docflags: quoted-variables must be true or false" >&2; exit 2 ;;
esac
prompted=()
case "${DOCFLAGS_PROMPTED_FENCES:-false}" in
  true) prompted=(--prompted-fences) ;;
  false) ;;
  *) echo "docflags: prompted-fences must be true or false" >&2; exit 2 ;;
esac
strict=()
case "${DOCFLAGS_STRICT_OPTIONS:-false}" in
  true) strict=(--strict-options) ;;
  false) ;;
  *) echo "docflags: strict-options must be true or false" >&2; exit 2 ;;
esac
if [[ "$target_mode" == true && ( "$shell_mode" == usage || "${#quoted[@]}" -gt 0 || "${DOCFLAGS_REQUIRE_MATCH:-true}" != true ) ]]; then
  echo "docflags: document-targets uses structured parsing, requires a match and does not support quoted-variables" >&2; exit 2
fi
report_format="${DOCFLAGS_REPORT_FORMAT:-}"
report_path="${DOCFLAGS_REPORT_PATH:-}"
baseline="${DOCFLAGS_BASELINE:-}"
min_coverage="${DOCFLAGS_MIN_COVERAGE:-}"
if [[ -n "$config" ]]; then
  if [[ "${#exclusions[@]}" -gt 0 || "${#formats[@]}" -gt 0 || "${#strict[@]}" -gt 0 || "${#prompted[@]}" -gt 0 || "${#quoted[@]}" -gt 0 || "$shell_mode" != conservative || "${DOCFLAGS_REQUIRE_MATCH:-true}" != true || -n "$baseline" || -n "$min_coverage" ]]; then
    echo "docflags: config controls scan mode, paths and gates; do not combine scan overrides" >&2; exit 2
  fi
fi
if [[ -z "$report_format" ]]; then
  if [[ -n "$report_path" || -n "$baseline" || -n "$min_coverage" ]]; then
    echo "docflags: report-path, baseline and min-coverage require report-format" >&2
    exit 2
  fi
  if [[ "$target_mode" == true ]]; then
    python "$DOCFLAGS_ACTION/docflags.py" audit-targets --root "$PWD" "${strict[@]}" "${prompted[@]}" "${formats[@]}" "${exclusions[@]}" "${target_gates[@]}" --format github -- "${files[@]}"
    exit
  fi
  if [[ -n "$config" ]]; then
    python "$DOCFLAGS_ACTION/docflags.py" check --config "$config" --workspace-root "$PWD" "${changed[@]}" --format github
    exit
  fi
  if [[ "${#changed[@]}" -gt 0 ]]; then
    python "$DOCFLAGS_ACTION/docflags.py" audit --workspace-root "$PWD" --root "$PWD" "${changed[@]}" --shell-mode="$shell_mode" "${selection[@]}" "${matching[@]}" "${strict[@]}" "${prompted[@]}" "${quoted[@]}" "${formats[@]}" "${exclusions[@]}" --format github -- "${files[@]}"
    exit
  fi
  python "$DOCFLAGS_ACTION/docflags.py" --workspace-root "$PWD" --shell-mode="$shell_mode" "${selection[@]}" "${matching[@]}" "${strict[@]}" "${prompted[@]}" "${quoted[@]}" "${formats[@]}" --recursive "${exclusions[@]}" --format github -- "${files[@]}"
  exit
fi
case "$report_format" in
  json|markdown|sarif) ;;
  *) echo "docflags: report-format must be json, markdown or sarif" >&2; exit 2 ;;
esac
# Resolve a user-specified report path within the current checkout; reject
# absolute paths, path traversal, existing destinations and symlinks.
report_target=$(python -I - "$report_path" "$DOCFLAGS_ACTION" <<'PYTHON'
from pathlib import Path
import sys
sys.path.insert(0,sys.argv[2])
from docflags_io import report_target
try:
    print(report_target(Path.cwd(),sys.argv[1]))
except (OSError,ValueError) as err:
    print(f"docflags: {err}",file=sys.stderr)
    sys.exit(2)
PYTHON
) || exit 2
gates=()
[[ -n "$baseline" ]] && gates+=(--baseline="$baseline")
[[ -n "$min_coverage" ]] && gates+=(--min-coverage="$min_coverage")
temporary=$(mktemp "$(dirname "$report_target")/.docflags-audit.XXXXXX")
trap 'rm -f -- "$temporary"' EXIT
status=0
if [[ "$target_mode" == true ]]; then
  python "$DOCFLAGS_ACTION/docflags.py" audit-targets --root "$PWD" "${strict[@]}" "${prompted[@]}" "${formats[@]}" "${exclusions[@]}" "${target_gates[@]}" "${gates[@]}" --format "$report_format" -- "${files[@]}" > "$temporary" || status=$?
elif [[ -n "$config" ]]; then
  python "$DOCFLAGS_ACTION/docflags.py" check --config "$config" --workspace-root "$PWD" "${changed[@]}" --format "$report_format" > "$temporary" || status=$?
else
  python "$DOCFLAGS_ACTION/docflags.py" audit --workspace-root "$PWD" --root "$PWD" "${changed[@]}" --shell-mode="$shell_mode" "${selection[@]}" "${matching[@]}" "${strict[@]}" "${prompted[@]}" "${quoted[@]}" "${formats[@]}" "${exclusions[@]}" "${gates[@]}" --format "$report_format" -- "${files[@]}" > "$temporary" || status=$?
fi
if [[ -s "$temporary" ]]; then
  # Exact-target hard-link: never overwrite or link inside a racing directory.
  python -I - "$report_path" "$temporary" "$DOCFLAGS_ACTION" <<'PYTHON' || exit 2
from pathlib import Path
import sys
sys.path.insert(0,sys.argv[3])
from docflags_io import commit_report
try:
    commit_report(Path.cwd(),sys.argv[1],sys.argv[2])
except (OSError,ValueError) as err:
    print(f"docflags: failed to create report without overwriting: {err}",file=sys.stderr)
    sys.exit(2)
PYTHON
  printf 'DocFlags report: %s\n' "$report_path"
  if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    printf 'report-path=%s\n' "$report_path" >> "$GITHUB_OUTPUT"
  fi
fi
exit "$status"
