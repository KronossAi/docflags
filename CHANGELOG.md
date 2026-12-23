# Changelog

## 1.3.0

### Catalogs and precision
- Expand to 14 presets and 501 explicit command/version-prefix entries: older kubectl, uv/uvx, ripgrep, two pip versions, Terraform, Docker Compose; source-backed hidden aliases and arity; prefix-local vs inherited options; literal payload boundaries.
- Add static version migration and catalog comparison, source-scoped review guidance, deprecated-but-valid option review for GitHub CLI, Docker Compose and Docker, and non-mutating patch previews.
- Support Markdown/MDX nested containers and explicit MkDocs tabs, RST/AsciiDoc, PowerShell literal native commands, strict terminal/short checks, prompt-only fences and simple opaque Bourne quoted variables. Precise physical flag coordinates and Unicode-safe ranges.

### Workflow and integration
- Project `.docflags.json` policy, changed-document Git scope, pre-commit project hook, bounded reports and coverage gates. Six read-only MCP tools. VS Code diagnostic/config improvements. Rebuilt checksum-pinned browser playground with migration/deprecation modes and safe patch copy.
- Harden workspace confinement, input size/path/JSON safety, shell data skipping and Git subprocess behavior.

### Verification
- 114 labeled regression cases, public documentation smoke audits and independent PowerShell AST evidence; batch catalog compilation improves actual audit throughput without changed report content.
- Python 3.10/3.12/3.14 matrix, actual installed wheel/MCP and WASM smoke tests, deterministic distribution builds and complete source-package tests.

## 1.2.0

- Support representative plain-text argparse, Click/Typer, Clap and GNU help alongside Cobra and kubectl, plus an offline hash-verified version/provenance catalog importer.
- Offer structured shell mode through the CLI, composite Action and read-only MCP tools.

- Add opt-in structured shell parsing, including simple command lists, pipelines, literal prefixes, and known short clusters without execution.
- Add repository-wide audits with per-file and command coverage, JSON/Markdown/SARIF, verified baselines, and optional coverage gating.
- Expose audit reports and structured shell mode in the composite GitHub Action.

- Expand to 112 explicitly versioned command entries with documented provenance and representative help fixtures.
- Match the longest known command prefix using a bounded number of lookups rather than scanning the entire catalog for each line.
- Add read-only MCP tools to enumerate presets and lint Markdown against explicit built-in versions.

- Parse native kubectl option declarations and inherited global option snapshots; support explicit command-only console fences.
- Create custom catalogs from trusted local help files without command execution or overwrites.
- Recursively discover Markdown and MDX files with exclusion patterns; combine non-overlapping versioned presets.
- GitHub Action supports directory scans, multiple versioned presets, exclusions, and optional no-match behavior.

- Recognize explicit boolean options such as `--name-only[=true|false]` in GitHub CLI help.
- Stop linting Docker options at the image or container argument for `docker run` and `docker exec`, including their `docker container` aliases.
- Add the Helm 3.17.2 install preset, checked against the official versioned executable.
- Add a real installed VS Code extension smoke test in CI for trusted and restricted workspaces.

- Check fenced shell examples in Markdown blockquotes, including nested quotes, while preserving source line numbers.
- Document contribution and security reporting procedures.

## 1.1.1

- Correct MCP Registry namespace to match the case-sensitive GitHub account name. No runtime changes.

## 1.1.0

- Explicit version-scoped presets for five supported commands across kubectl, GitHub CLI, Helm and Docker.
- Built-in preset selection in the CLI and composite GitHub Action.
- Optional local stdio MCP server with bounded inputs and structured findings.
- Pre-commit hook and experimental VS Code integration.
- Suppress fuzzy flag suggestions that reverse enable/disable or negation polarity; suggestions remain hints.
- Reproducible public-documentation audits, installation via PyPI and interactive demo.

## 1.0.0

- Offline linter for fenced shell examples and Cobra-style help snapshots.
- CLI, JSON report, and reusable GitHub Action with file annotations.
- Historical bug fixtures and a benchmark on GitHub CLI help.
