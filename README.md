# DocFlags

**Find stale CLI flags in README examples before users copy them.**

[![Tests](https://github.com/KronossAi/docflags/actions/workflows/test.yml/badge.svg)](https://github.com/KronossAi/docflags/actions/workflows/test.yml) [![Release](https://img.shields.io/github/v/release/KronossAi/docflags)](https://github.com/KronossAi/docflags/releases/latest) [![PyPI](https://img.shields.io/pypi/v/docflags)](https://pypi.org/project/docflags/) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Example: the old `gh ruleset view --no-parents` example should be `gh ruleset view --parents=false`. DocFlags reports the Markdown file, line, unknown option and a possible fix.

DocFlags reads Markdown and captured versioned CLI help. The core CLI has no runtime dependencies and does not execute examples or make network requests. Python 3.10+.

**[Try the interactive demo in your browser](https://kronossai.github.io/docflags/)** — no installation; Markdown stays in your browser. The demo uses v1.1.1 and offers four versioned presets (five selected commands).

## What's new in 1.1

- Version-scoped, offline presets for selected commands: `kubectl-1.35` (`run`), `gh-2.46.0` (`pr list`, `ruleset view`), `helm-3.17.3` (`list`), `docker-27.5.1` (`ps`).
- Optional local MCP integration for AI clients, plus a pre-commit hook and an experimental VS Code extension.
- The GitHub Action accepts either a custom catalog or a built-in preset. No installed CLI version is auto-detected; choose the preset matching your docs.

~~~bash
python -m pip install docflags
docflags --list-presets
docflags --preset gh-2.46.0 README.md
~~~

For Claude, Codex or another stdio MCP client, see the [MCP guide](docs/mcp.md). For example:

~~~bash
uvx --from 'docflags[mcp]==1.1.1' docflags --mcp
~~~

**[Download the experimental Claude Desktop extension (.mcpb)](https://github.com/KronossAi/docflags/releases/download/v1.1.1/DocFlags-1.1.1.mcpb)**. Official MCPB validation and a real stdio MCP session passed; installation in the Claude Desktop GUI has not been tested. [Release notes and checksum](https://github.com/KronossAi/docflags/releases/tag/v1.1.1).

DocFlags is also [listed in the official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.KronossAi%2Fdocflags). Registry listing enables discovery, not automatic installation.

See [pre-commit and VS Code integration instructions](docs/integrations.md). The editor extension passed an [installed-VSIX smoke test on Linux](https://github.com/KronossAi/docflags/actions/runs/51171256753) and is still experimental; it is not on the Marketplace.

## Next release (development main)

The development version supports **112 versioned command entries** (30 kubectl, 40 modern gh, 2 older gh, 21 Helm 3.17.3, 1 Helm 3.17.2, 18 Docker), native kubectl help, GitHub CLI explicit booleans, and safe boundaries for Docker container commands. It also adds recursive Markdown/MDX discovery, combined non-overlapping presets, and catalog setup from local help files. Its MCP server can list the indexed commands and lint snippets against selected built-in presets without requiring help text to be copied into every request. [Preset provenance](fixtures/presets/README.md). These features are not in the v1.1.1 package yet.

From a checkout of main:

~~~sh
python -m docflags --preset gh-2.46.0 --preset kubectl-1.35 --recursive --exclude 'generated/**' docs/
~~~

The explicit presets must not overlap on an exact command prefix. Recursive discovery skips hidden directories, common dependency/build directories and discovered symlinks. Excludes are root-relative path or basename patterns, and only filter discovered entries. Fences in MDX are checked like Markdown; JSX is not interpreted.

To prepare a custom catalog from trusted, already captured help:

~~~sh
python -m docflags init-catalog --output cli-help.json --entry "mycli deploy" help/deploy.txt
~~~

This command validates the local help format and creates the catalog without running the CLI or overwriting an existing file. For kubectl, collect the pinned leaf command help and `kubectl options` from the same trusted version into one snapshot file.

For a console fence containing only commands, add `docflags-commands` after the fence language (for example `console docflags-commands`). Ordinary console fences still require a shell prompt. Do not opt in for output transcripts.

The development composite Action also accepts a directory under `files`, multiple presets (one per line), optional `exclude` patterns, and explicit `require-match: 'false'` when no-match should be acceptable. Use the default `true` for dedicated documentation checks.

### Repository-wide audit (development main)

Run a version-pinned audit of Markdown and MDX in a checkout, with structured shell parsing enabled:

~~~bash
python -m docflags audit --preset gh-2.108.0 --preset kubectl-1.35 --preset helm-3.17.3 --preset docker-27.5.1 --shell-mode structured --format markdown
~~~

The structured parser supports a safe subset of shell pipelines, command chains, assignments, simple wrappers and known short-option clusters. It rejects dynamic shell constructs rather than executing them. The default conservative mode remains available.

The adaptable catalog importer handles representative plain-text help from Cobra, kubectl, argparse, Click/Typer, Clap and GNU-style tools. It records versions, provenance and SHA-256 snapshots, rejecting mismatched or conflicting catalogs. It never runs CLI commands on your behalf. See [adaptable catalogs](docs/adaptable-catalogs.md).

The audit separates matched, uncatalogued and ignored shell records; produces JSON, Markdown or SARIF reports; supports a minimum coverage gate; and allows reviewed baselines for new-findings-only checks. Baselines are tied to the effective catalog and shell mode. See [repository audit](docs/audit.md) and [CI audit workflow](docs/repository-audit.md).

## Try it in 30 seconds

~~~sh
python -m docflags --catalog fixtures/catalog.json --require-match fixtures/known-bugs.md
python -m docflags --catalog fixtures/catalog.json --require-match fixtures/valid.md
python -m unittest discover -s tests -v
~~~

The first command reports two historical bugs and exits 1. The second exits 0.

| Command | Incorrect flag | Historical report |
| --- | --- | --- |
| `gh ruleset view` | `--no-parents` | [cli/cli#14718](https://github.com/cli/cli/issues/14718) |
| `databricks bundle run` | `--select` | [databricks/cli#5252](https://github.com/databricks/cli/issues/5252) |

The GitHub CLI fixture is a flags-only excerpt from GitHub CLI 2.46.0 local help,
which was observed to contain the same erroneous example. The Databricks fixture
is a **reduced, reconstructed** help snapshot for the reported v0.299.2 case,
not a new live validation. See the upstream reports for context. Neither case
is presented as an open issue or as evidence of adoption.

## Real-world audit

The [December 22 audit](docs/audits/2026-12-22.md) documents three stale `kubectl run` flags detected in two public repositories when checked against the modern v1.35 reference, as well as a coverage gap. It includes a reproducible procedure and an [upstream report](https://github.com/yokawasa/kubectl-tips/issues/3). The [GitHub CLI audit](docs/audits/2026-12-22-github-cli.md) verifies eight further suggested corrections in two public repositories, while also documenting false positives and why suggestions require review. The seven CloudyPad corrections were [reported upstream](https://github.com/PierreBeucher/cloudypad/issues/401). A [Helm installation audit](docs/audits/2026-12-22-helm-install.md) verifies three additional obsolete options against real help from the project's pinned Helm v3.17.2 executable. The [targeted follow-up audit](docs/audits/2026-12-22-targeted-followup.md) screened 20 further documents and validates two distinct corrections against actual Helm and GitHub CLI help. Both follow-up corrections were reported as documentation issues; neither has been merged. The [expanded cross-project audit](docs/audits/2026-12-23-expanded.md) documents four more upstream reports for seven examples, plus improvements prompted by false positives in modern CLI help. No downstream adoption is claimed.

## Install locally (optional)

DocFlags is available on [PyPI](https://pypi.org/project/docflags/). In a virtual environment:

~~~sh
python -m pip install docflags
~~~

Run `docflags --help` to see the CLI options.

From a checkout, run `python -m pip install .` to install the `docflags` entry
point. The direct script or module invocation needs no installation.

To install the released version directly from GitHub without cloning the repository (requires Git):

~~~sh
python -m pip install 'git+https://github.com/KronossAi/docflags.git@v1.1.1'
~~~

Use a virtual environment for installation. This installs the CLI, not the demo fixtures.

## Use it in your repository

1. Save `--help` output from your trusted, pinned binary for each **leaf command** you want to check. Do not execute commands copied from untrusted documentation.
2. Create a JSON catalog, mapping exact command prefixes to saved help files.
   Relative help paths are relative to the catalog.
3. Run DocFlags on Markdown files in CI. Regenerate trusted snapshots when the CLI changes.

~~~json
{"mycli deploy": "help/deploy.txt"}
~~~

~~~sh
python -m docflags --catalog cli-help.json --require-match README.md
~~~

Use `--format github` for file-and-line annotations in GitHub Actions or
`--format json` for machine-readable findings. Exit codes: `0` clean,
`1` unknown flags found, `2` configuration/input error. `--require-match`
fails when no supported examples matched, rather than silently passing.

### GitHub Actions

[Follow the complete GitHub Actions walkthrough](docs/tutorials/check-cli-flags-in-github-actions.md) for a version-pinned workflow, reproducible examples, and troubleshooting.

After checking out your repository, add a step like this. Pin the action
reference to a reviewed commit SHA for repeatable CI.

~~~yaml
- uses: KronossAi/docflags@v1.1.1
  with:
    catalog: cli-help.json
    files: |
      README.md
      docs/quickstart.md
~~~

DocFlags checks simple commands in fenced shell blocks. It recognizes long flags,
inherited options, and continuation lines. It skips common shell constructs
such as pipes and substitutions. It does not interpret prose, execute commands,
validate flag values or combinations, or validate arguments against live APIs.
Uncatalogued commands are not checked. Suggestions are hints, not verified semantic corrections. Help from a different release can produce
misleading results; pin the help snapshots to the version your documentation targets.

## When should I use DocFlags?

**Can I check Cobra CLI flags in a Markdown README without running the examples?**
Yes. Capture `--help` from the exact version of a trusted CLI and map each command to its snapshot. The linter reads Markdown and help text only. It never invokes commands extracted from documentation.

**What does it report?**
Unknown long flags in supported fenced shell examples. Use `--format github` for file-and-line annotations or `--format json` for structured output. An empty result only covers the examples actually checked; use `--require-match` to catch a catalog that matches none.

**Is this a replacement for end-to-end CLI tests?**
No. It catches option-name drift. It does not verify output, flag combinations, arguments, or access to remote services.

**How do I report a false positive?**
[Open an issue](https://github.com/KronossAi/docflags/issues/new) with a minimal Markdown example, the CLI version, and a redacted `--help` snapshot. Do not include tokens or internal fixture data.

## Contributing

See [contribution guidelines](CONTRIBUTING.md) to report bugs or propose changes, and [the security policy](SECURITY.md) to report vulnerabilities.

License: MIT.

<!-- mcp-name: io.github.KronossAi/docflags -->
