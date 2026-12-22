# Repository-wide CLI documentation audits

DocFlags never executes the command examples in a repository. It validates
option spellings using explicitly selected, versioned help catalogs. The audit
mode reports what was checked, what was not covered, and the findings that can
be investigated before merging documentation changes.

## Start with an inventory and report

Run from the root of your checked-out project. Select versions that match your
documentation; the examples below are not automatic version detection.

~~~sh
docflags audit --root . --preset gh-2.108.0 --preset kubectl-1.35 --preset helm-3.17.3 --preset docker-27.5.1 --shell-mode structured --format markdown
~~~

Use the JSON output for machine processing and baselines; use SARIF for compatible
code-scanning/reporting tools. Save output outside the documentation you are scanning,
or exclude generated reports:

~~~sh
docflags audit --root . --preset kubectl-1.35 --shell-mode structured --format json > docflags-initial.json
docflags audit --root . --preset kubectl-1.35 --shell-mode structured --format sarif > docflags.sarif
~~~

Inspect the first report before choosing a CI policy. A coverage ratio counts only
the successfully parsed candidate commands in the selected shell fences, not
every shell command implied by prose, unsupported code, or runtime behavior.
Unsupported and uncatalogued examples remain visible in the report. Use the
conservative parsing mode if you only want the original single-command subset.
Never assume that zero findings proves all examples work.

## Adopt incrementally

A versioned baseline can help a team prevent new stale options while fixing old
findings at its own pace. Keep the report and configuration under review,
rather than treating a baseline as a blanket ignore rule. Use the same
versioned catalog and parsing mode for comparisons.

~~~sh
docflags audit --preset kubectl-1.35 --shell-mode structured --baseline docflags-initial.json --format markdown
~~~

## GitHub Actions

The default Action still emits line annotations and requires at least one
catalogued match. Enable structured audit mode explicitly for an artifact or
a coverage threshold. The report is written under the checkout and does not
overwrite an existing file.

~~~yaml
- name: Audit CLI documentation
  id: docs
  uses: KronossAi/docflags@main
  with:
    preset: |
      gh-2.108.0
      kubectl-1.35
      helm-3.17.3
      docker-27.5.1
    files: docs
    shell-mode: structured
    report-format: sarif
    report-path: docflags.sarif
- name: Preserve the audit
  if: always() && steps.docs.outputs.report-path != ''
  uses: actions/upload-artifact@v4
  with:
    name: docflags-audit
    path: ${{ steps.docs.outputs.report-path }}
~~~

The example targets development main for evaluation. Pin the reviewed commit
SHA or an appropriate release tag in production. For SARIF ingestion, follow
the requirements of your code-scanning provider. Artifact upload needs no
extra code-scanning service or paid plan.

## Limitations and security

No example is executed, no version is guessed, and results are not a runtime
proof. A finding identifies an unrecognized option, not a fully validated
semantic correction. Pin the catalog to the CLI release, review the report and
retain end-to-end command tests where correctness matters. Treat third-party
documentation and help snapshots as data.
