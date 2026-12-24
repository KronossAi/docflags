#!/usr/bin/env bash
set -euo pipefail
plugin_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
workspace="$(mktemp -d)"
cleanup() {
  if [[ -s "$workspace/sarif.cid" ]]; then
    docker rm -f "$(cat "$workspace/sarif.cid")" >/dev/null 2>&1 || true
  fi
  rm -rf "$workspace"
}
trap cleanup EXIT
image=ghcr.io/oxsecurity/megalinter:v10.2.0@sha256:408913d5de428a7a8a82a6dc9693d54dd213c87b4feac997c9288803227a3820
for scenario in good bad unmatched gate missing invalid sarif; do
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
    invalid) command='helm install sample ./chart'; expected=1 ;;
    bad|sarif) command='helm install --name sample ./chart'; expected=1 ;;
    unmatched) command='echo hello'; expected=0 ;;
    gate) command='echo hello'; expected=1 ;;
  esac
  if [[ "$scenario" == invalid ]]; then
    printf '{invalid json\n' > "$dir/.docflags.json"
  fi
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
SARIF_REPORTER: false
REPORT_OUTPUT_FOLDER: /tmp/megalinter-docflags-reports
YAML
  rc=0
  if [[ "$scenario" == sarif ]]; then
    sed -i 's/SARIF_REPORTER: false/SARIF_REPORTER: true/' "$dir/.mega-linter.yml"
    docker run --cidfile "$workspace/sarif.cid" -v "$dir:/tmp/lint" -e DEFAULT_WORKSPACE=/tmp/lint "$image" > "$workspace/$scenario.log" 2>&1 || rc=$?
    docker cp "$(cat "$workspace/sarif.cid"):/tmp/megalinter-docflags-reports/sarif/DOCFLAGS_DOCFLAGS.sarif" "$workspace/sarif.json"
    python3 - "$workspace/sarif.json" <<'PY'
import json
import sys
from pathlib import Path
report = json.loads(Path(sys.argv[1]).read_text())
assert report["version"] == "2.1.0", report
findings = [result for run in report["runs"] for result in run["results"]]
assert len(findings) == 1, findings
result = findings[0]
assert "--name" in result["message"]["text"], result
location = result["locations"][0]["physicalLocation"]
assert location["artifactLocation"]["uri"].endswith("README.md"), location
assert location["region"]["startLine"] == 4, location
PY
  else
    docker run --rm -v "$dir:/tmp/lint" -e DEFAULT_WORKSPACE=/tmp/lint "$image" > "$workspace/$scenario.log" 2>&1 || rc=$?
  fi
  cat "$workspace/$scenario.log"
  test "$rc" -eq "$expected"
  grep -F 'Successful initialization of DOCFLAGS plugins' "$workspace/$scenario.log"
  grep -F 'DOCFLAGS_DOCFLAGS' "$workspace/$scenario.log"
  case "$scenario" in
    good) grep -F '1 checked' "$workspace/$scenario.log"; grep -F '0 findings: 0 new' "$workspace/$scenario.log" ;;
    bad) grep -F '1 findings: 1 new' "$workspace/$scenario.log"; grep -F -- '--name' "$workspace/$scenario.log" ;;
    unmatched) grep -F '1 uncatalogued' "$workspace/$scenario.log"; grep -F '0 findings: 0 new' "$workspace/$scenario.log" ;;
    gate) grep -F 'Coverage gates:' "$workspace/$scenario.log"; grep -F '1 uncatalogued' "$workspace/$scenario.log" ;;
    sarif) grep -F -- '--name' "$workspace/$scenario.log" ;;
    missing)
      grep -F '[Activation] DOCFLAGS_DOCFLAGS has been set inactive' "$workspace/$scenario.log"
      if grep -Fq 'docflags check:' "$workspace/$scenario.log"; then
        echo 'Unexpected DocFlags execution without config' >&2
        exit 1
      fi ;;
    invalid) grep -F 'docflags check:' "$workspace/$scenario.log" ;;
  esac
  echo "PASS: $scenario"
done
