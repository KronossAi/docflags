#!/usr/bin/env bash
set -euo pipefail
test_kit="$(cd "$(dirname "$0")" && pwd)"
vsix="$(realpath "${1:?pass VSIX path}")"
engine="$(realpath "${2:?pass DocFlags CLI source path}")"
runbox="$(mktemp -d)"
trap 'rm -rf "$runbox"' EXIT
cd "$runbox"
mkdir -p code extensions
curl -fLsS --retry 2 'https://update.code.visualstudio.com/1.106.3/linux-x64/stable' -o code.tar.gz
echo '57dbe7b9925a6b516205813a6e0818810403409877e0161f55198ce7678607ce  code.tar.gz' | sha256sum --check
tar xzf code.tar.gz --strip-components=1 -C code
cp -R "$test_kit/workspace" "$test_kit/tester" "$test_kit/bin" .
mv workspace/known.md 'workspace/known;touch MARKDOWN_INJECTION_SENTINEL;.md'
chmod +x bin/docflags
code="$PWD/code/bin/code"
export PATH="$PWD/bin:$PATH" DOCFLAGS_TEST_ENGINE="$engine"
"$code" --user-data-dir "$PWD/install" --extensions-dir "$PWD/extensions" --install-extension "$vsix" --force
for mode in trusted untrusted; do
  mkdir -p "$mode/User"
  cp "$test_kit/$mode/User/settings.json" "$mode/User/"
  export DOCFLAGS_TEST_MODE="$mode" DOCFLAGS_TEST_LOG="$PWD/$mode.args.jsonl" DOCFLAGS_TEST_RESULT="$PWD/$mode.result"
  trust=()
  [ "$mode" != trusted ] || trust+=(--disable-workspace-trust)
  set +e
  xvfb-run -a -e "$PWD/$mode.xvfb.log" timeout 120 "$PWD/code/code" --disable-gpu --no-sandbox --disable-updates --skip-welcome --skip-release-notes --user-data-dir "$PWD/$mode" --extensions-dir "$PWD/extensions" "${trust[@]}" --extensionDevelopmentPath="$PWD/tester" --extensionTestsPath="$test_kit/suite.cjs" "$PWD/workspace" > "$PWD/$mode.log" 2>&1
  status=$?
  set -e
  cat "$mode.log"
  [ "$status" -eq 0 ] || { cat "$mode.xvfb.log"; find "$mode/logs" -type f -name '*.log' -exec tail -20 {} + || true; exit "$status"; }
  if [ ! -s "$DOCFLAGS_TEST_RESULT" ]; then
    echo "Extension host did not report completed assertions ($mode)"
    find "$mode/logs" -type f -name '*.log' -exec tail -20 {} + || true
    exit 1
  fi
  cat "$DOCFLAGS_TEST_RESULT"
done
