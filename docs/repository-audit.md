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
  uses: KronossAi/docflags@v1.3.0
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

The example targets v1.3.0. Pin the reviewed full commit SHA for reproducibility in production. For SARIF ingestion, follow
the requirements of your code-scanning provider. Artifact upload needs no
extra code-scanning service or paid plan.

## Limitations and security

No example is executed, no version is guessed, and results are not a runtime
proof. A finding identifies an unrecognized option, not a fully validated
semantic correction. Pin the catalog to the CLI release, review the report and
retain end-to-end command tests where correctness matters. Treat third-party
documentation and help snapshots as data.

## Optional strict option checks

Enable `--strict-options` to report known options that require a separate value but occur at the end of a command, and isolated alphabetic short options absent from captured help. This mode is opt-in because captured help can omit hidden options. It does not guess whether a token beginning with `-` is a value, does not reject explicitly empty `--option=`, and does not report unknown clusters or negative numbers. GitHub Action input: `strict-options: true`. Strict mode is reflected in JSON and SARIF rules and a strict-mode baseline cannot suppress normal-mode findings (or vice versa). MCP lint tools accept `strict_options: true`.

Opt into additional documentation formats through `--include-format rst --include-format asciidoc`; see [document formats](document-formats.md). The regular Markdown discovery default is unchanged.

### Quoted variables (optional, structured mode)

`--quoted-variables` accepts simple double-quoted `$NAME` or `${NAME}` as an **opaque value**, without reading environment variables or expanding them. A known option may consume such a value, including `--namespace="$NS"`. If an opaque token can itself determine a command, unknown option name, or positional argument, DocFlags does not guess the remaining host flags. Unquoted variables, command/arithmetic substitutions, parameter expressions such as `${VAR:-default}`, positional and array expansions, globbing, redirections and complex shell constructs are still rejected. This is intentionally opt-in and requires `--shell-mode structured`; the Action input is `quoted-variables: true` and MCP tools accept `quoted_variables: true`. Baselines cannot mix this mode. Nothing is evaluated or executed.

For shared local/CI settings, use [project configuration](project-config.md) with `docflags init-config` and `docflags check`.

In structured mode, findings carry the original option's `flag_line`, `column` (one-based Unicode code-point column), and `end_column` when the spelling is a contiguous literal. The legacy `line` remains the logical command's starting line and the baseline anchor. Text/GitHub/SARIF reporting uses the precise position when available; SARIF declares its column kind explicitly. Split/escaped option spellings may have only a start position rather than an invented contiguous range.

## Changed-document audits for pull requests

Use `--changed-since` with an **existing local** Git commit SHA or ref. The audit computes its merge base with checked-out HEAD, selects added/modified/current renamed documentation files, and checks their current checkout content. It scans every supported example in those changed files (not merely new lines); a stored baseline can suppress known findings. Deleted files, discovered symlinks, excluded paths, hidden directories and other file types are omitted. No changed documents means a successful no-op rather than a failed coverage gate. An existing changed document with zero matched examples still honors the selected gates. `--worktree` additionally includes staged, unstaged, and nonignored untracked documents. No automatic fetch or network call is performed.

```sh
docflags audit --root . --preset gh-2.108.0 --changed-since main --shell-mode structured --format markdown
```

On GitHub Actions, configure `actions/checkout` with sufficient history (often `fetch-depth: 0`) and set `changed-since: ${{ github.event.pull_request.base.sha }}` on a pull-request workflow. It also works alongside `config: .docflags.json`. If the base cannot be resolved locally, the check fails clearly rather than scanning the wrong scope. The JSON/SARIF report records both base and merge-base SHAs and selected document count. Git's external diff, text conversions, optional locks, fsmonitor, hooks, and global/system config are disabled; only fixed read-only Git metadata subcommands are run. Document examples still never execute.

The additive `coverage_diagnostics.catalogs` rows attribute checked records and findings to the exact matched catalog owner. Each row includes the selected prefix count, distinct observed prefixes, checked records, records with findings, total findings (including baselined ones), and parser outcomes. Custom catalogs use a null preset. Overall rows include selected catalogs with zero matches; per-file rows omit zero-match catalogs. Prefix counts are distinct across the repository, not a sum of per-file distinct counts. Ignored and uncatalogued records are not attributed to any catalog, and neither a match nor reaching the parser end establishes runtime validity. The same breakdown is available in JSON, SARIF properties, Markdown and GitHub summaries.
