#!/bin/sh
# Run only with a reviewed installed candidate wheel (not the stable 1.4.0 engine).
set -euC
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
  echo 'Usage: preproduction-job.sh targets|EXACT_PRESET PATH [BASELINE_JSON]' >&2
  exit 2
fi
mode=$1
path=$2
baseline=${3:-}
# Fixed fresh directory, never overwrite a checkout file or an earlier report.
reports=docflags-ci-reports
if ! mkdir -- "$reports"; then
  echo 'DocFlags report directory must not already exist.' >&2
  exit 2
fi
if [ "$mode" = targets ]; then
  set -- audit-targets --root "$PWD" --require-targets --format json
else
  set -- audit --root "$PWD" --workspace-root "$PWD" --preset "$mode" --shell-mode structured --require-match --format json
fi
if [ -n "$baseline" ]; then set -- "$@" --baseline "$baseline"; fi
status=0
python -I -m docflags "$@" -- "$path" > "$reports/audit.json" || status=$?
if [ "$status" -gt 2 ]; then exit "$status"; fi
if [ -s "$reports/audit.json" ]; then
  python -I -m docflags codequality "$reports/audit.json" --workspace-root "$PWD" > "$reports/gl-code-quality-report.json" || exit 2
else
  echo 'DocFlags produced no audit JSON; no Code Quality report was generated.' >&2
  exit 2
fi
if [ "$status" -eq 2 ]; then echo 'DocFlags audit gate failed; inspect audit.json.' >&2; fi
exit "$status"
