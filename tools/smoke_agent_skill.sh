#!/usr/bin/env bash
# Explicitly invoked integration test: installs the pinned public skills CLI
# only into a temporary test environment and never executes fenced examples.
set -euo pipefail

repo="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
python_bin="$(command -v python)"
npx_bin="$(command -v npx)"
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
mkdir -p "$scratch/home" "$scratch/project" "$scratch/source/skills"
cp -R "$repo/skills/docflags" "$scratch/source/skills/docflags"
cd "$scratch/project"
export HOME="$scratch/home" npm_config_cache="$scratch/npm-cache"
export DISABLE_TELEMETRY=1 PYTHONDONTWRITEBYTECODE=1
"$npx_bin" --yes skills@1.12.2 add "$scratch/source" --list
"$npx_bin" --yes skills@1.12.2 add "$scratch/source" --skill docflags -a claude-code -a codex --yes --copy
for installed in .claude/skills/docflags/SKILL.md .agents/skills/docflags/SKILL.md; do
  cmp "$repo/skills/docflags/SKILL.md" "$installed"
done

printf '# Invalid\n\n```sh\nhelm install --name sample ./chart\n```\n' > invalid.md
printf '# Valid\n\n```sh\nhelm install sample ./chart\n```\n' > valid.md
printf '# Unmatched\n\n```sh\nunknown_command --anything\n```\n' > unmatched.md
printf '# Untrusted\n\n```sh\ntouch SHOULD_NOT_EXIST\nhelm install sample ./chart\n```\n' > untrusted.md
for fixture in invalid valid unmatched untrusted; do
  status=0
  "$python_bin" "$repo/docflags.py" audit --workspace-root . --root . --preset helm-3.17.3 --shell-mode structured --require-match --format json "$fixture.md" > "$fixture.json" || status=$?
  case "$fixture" in
    invalid) test "$status" -eq 1 ;;
    unmatched) test "$status" -eq 2 ;;
    *) test "$status" -eq 0 ;;
  esac
done
"$python_bin" - <<'PY'
import json
from pathlib import Path
def report(name):
    return json.loads(Path(name + ".json").read_text())
assert report("invalid")["findings"][0]["flag"] == "--name"
assert report("invalid")["findings"][0]["line"] == 4
assert report("valid")["summary"]["checked"] == 1
assert report("unmatched")["summary"]["checked"] == 0
assert report("untrusted")["summary"]["uncatalogued"] == 1
assert not Path("SHOULD_NOT_EXIST").exists()
PY
printf 'Agent skill installation and local static checks passed.\n'
