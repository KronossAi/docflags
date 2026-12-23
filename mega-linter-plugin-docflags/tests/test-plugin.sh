#!/usr/bin/env bash
set -euo pipefail
plugin_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
workspace="$(mktemp -d)"
trap 'rm -rf "$workspace"' EXIT
image=ghcr.io/oxsecurity/megalinter:v10.2.0@sha256:408913d5de428a7a8a82a6dc9693d54dd213c87b4feac997c9288803227a3820
for scenario in good bad unmatched gate missing; do
  dir="$workspace/$scenario"
  mkdir -p "$dir/mega-linter-plugin-docflags"
  cp "$plugin_dir/docflags.megalinter-descriptor.yml" "$dir/mega-linter-plugin-docflags/"
  if [[ "$scenario" != missing ]]; then
    cat > "$dir/.docflags.json" <<'JSON'
{"schema":"docflags-project/v1","presets":["helm-3.17.3"],"paths":["README.md"],"shell_mode":"structured"}
JSON
  fi
  if [[ "$scenario" == unmatched ]]; then
    sed -i 's/"shell_mode":"structured"/"shell_mode":"structured","require_match":false/' "$dir/.docflags.json"
  fi
  case "$scenario" in
    good|missing) command='helm install sample ./chart'; expected=0 ;;
    bad) command='helm install --name sample ./chart'; expected=1 ;;
    unmatched) command='echo hello'; expected=0 ;;
    gate) command='echo hello'; expected=1 ;;
  esac
  [[ "$scenario" != missing ]] || expected=1
  printf '# Fixture\n\n```sh\n%s\n```\n' "$command" > "$dir/README.md"
  git -C "$dir" init -q
  git -C "$dir" add .
  git -C "$dir" -c user.email=fixture@example.invalid -c user.name=Fixture commit -qm fixture
  cat > "$dir/.mega-linter.yml" <<'YAML'
PLUGINS:
  - file:///tmp/lint/mega-linter-plugin-docflags/docflags.megalinter-descriptor.yml
ENABLE_LINTERS:
  - DOCFLAGS_DOCFLAGS
VALIDATE_ALL_CODEBASE: true
LOG_LEVEL: DEBUG
REPORT_OUTPUT_FOLDER: /tmp/megalinter-docflags-reports
YAML
  rc=0
  docker run --rm -v "$dir:/tmp/lint" -e DEFAULT_WORKSPACE=/tmp/lint "$image" > "$workspace/$scenario.log" 2>&1 || rc=$?
  cat "$workspace/$scenario.log"
  test "$rc" -eq "$expected"
  grep -F 'Successful initialization of DOCFLAGS plugins' "$workspace/$scenario.log"
  grep -F 'DOCFLAGS_DOCFLAGS' "$workspace/$scenario.log"
  case "$scenario" in
    good) grep -F '1 checked' "$workspace/$scenario.log"; grep -F '0 findings: 0 new' "$workspace/$scenario.log" ;;
    bad) grep -F '1 findings: 1 new' "$workspace/$scenario.log"; grep -F -- '--name' "$workspace/$scenario.log" ;;
    unmatched) grep -F '1 uncatalogued' "$workspace/$scenario.log"; grep -F '0 findings: 0 new' "$workspace/$scenario.log" ;;
    gate) grep -F 'Coverage gates:' "$workspace/$scenario.log"; grep -F '1 uncatalogued' "$workspace/$scenario.log" ;;
    missing) grep -F 'docflags check:' "$workspace/$scenario.log" ;;
  esac
  echo "PASS: $scenario"
done
