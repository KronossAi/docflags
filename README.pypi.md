<!-- Generated from README.md. Run python tools/render_pypi_readme.py. -->

# DocFlags

![DocFlags: catch CLI documentation drift without executing examples](https://raw.githubusercontent.com/KronossAi/docflags/main/assets/docflags-hero.svg)

**Catch stale command-line options in documentation before someone copies them into a terminal.**

[![Tests](https://github.com/KronossAi/docflags/actions/workflows/test.yml/badge.svg)](https://github.com/KronossAi/docflags/actions/workflows/test.yml) [![Release](https://img.shields.io/github/v/release/KronossAi/docflags)](https://github.com/KronossAi/docflags/releases/latest) [![PyPI](https://img.shields.io/pypi/v/docflags)](https://pypi.org/project/docflags/) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/KronossAi/docflags/blob/main/LICENSE)

[Try the browser demo](https://kronossai.github.io/docflags/?preset=helm-3.17.3) · [Quick start](#quick-start) · [GitHub Action](https://github.com/marketplace/actions/docflags) · [Documentation](#documentation) · [MCP](https://github.com/KronossAi/docflags/blob/main/docs/mcp.md)

A README can look perfect and still contain a flag removed from a CLI release. DocFlags is a static linter that compares documented commands with **explicitly selected versioned option catalogs**. It finds stale flags, shows what it could not check, and helps maintainers review corrections before publishing documentation.

The Python core runs locally, with no runtime dependencies, credentials or example execution.

> **Version 1.5.0:** this source tree documents the reviewed 1.5.0 release. Check the release and PyPI badges above for public availability; the browser, editor and registry may update separately.

## See the problem in seconds

| Documentation targeting Helm 3.17.3 | Static result |
| --- | --- |
| `helm install --name sample ./chart` | Unsupported flag `--name` |
| `helm install sample ./chart` | No flag finding |

Helm 3 expects the release name as a positional argument ([upstream source](https://github.com/helm/helm/blob/v3.17.3/cmd/helm/install.go)). A clean static check is not proof that the command will run successfully.

**[Open the live demo](https://kronossai.github.io/docflags/?preset=helm-3.17.3)**. Try the failing example, switch to the corrected sample, then paste your own documentation. The browser does the analysis locally. You can also import the default-branch README of a public GitHub repository without signing in.

## Quick start

Python 3.10+; use an activated virtual environment. From a repository containing Helm 3.17.3 examples:

```bash
python -m pip install --only-binary=:all: docflags==1.5.0
python -m docflags --preset helm-3.17.3 --shell-mode structured --require-match README.md
```

Choose the exact CLI version your documentation targets using `python -m docflags --list-presets`. Built-in presets do not require the target CLI to be installed. Exit code 2 means no supported example matched or another input/configuration problem, not a pass.

If 1.5.0 is not yet available on PyPI, use a reviewed source checkout and `python -m pip install .`, or use 1.4.0 with its documented capabilities.

## Coverage by version

| Verified inventory | 1.4.0 | 1.5.0 |
| --- | ---: | ---: |
| Exact versioned catalogs | 14 | **33** |
| Versioned command-prefix entries | 501 | **11,528** |
| Per-entry option spellings | 19,838 | **379,990** |

Counts include aliases and repeated options across commands/versions. They are not unique flags, unique executables, or a guarantee of all-command coverage.

Version 1.5.0 spans **22 CLI families**: Git, GitHub CLI, Kubernetes, kind, Helm, Docker, Compose, Buildx, AWS CLI, Azure CLI, Google Cloud CLI, Ansible, Terraform, pip, uv/uvx, npm, pnpm, Yarn, Go, Cargo, ripgrep and Task. Exact versions and individual command scopes matter.

**Unreleased development candidate:** 43 catalogs, 32 CLI families, 11,633 versioned command prefixes (including 30 Azure group help-only routes), and 382,143 per-entry option spellings, including Windows curl, PowerShell and Chocolatey, unreleased curl, GNU coreutils, CPython venv, procps sysctl, Bash builtins, dpkg and Kustomize. These additions and `docflags detect-commands` are not part of the published 1.5.0 package. The development detector also resolves standalone Python Argparse scripts, closed shell option-dispatch loops, Dockerfile RUN commands and literal GitHub Actions run steps without executing repository code.

[Full version inventory and source evidence](https://github.com/KronossAi/docflags/blob/main/docs/catalog-coverage.md) · [Capture proofs](https://github.com/KronossAi/docflags/blob/main/fixtures/presets/README.md)

## What it does

| Capability | Why it matters |
| --- | --- |
| Version-aware flag checking | Flag names, aliases and selected parser contracts are tied to the selected CLI version. |
| Repository audits | Report checked, unsupported and ignored examples instead of interpreting zero findings as full validation. |
| Migration and deprecation review | Compare explicit versions and review source-backed guidance, without executing commands. |
| Custom CLI catalogs | Capture trusted help snapshots and check your own project's documentation. |
| CI and editor integration | Report line-level findings in pull requests, JSON, Markdown, SARIF and VS Code. |
| Source discovery and document targets | Discover literal registrations in supported frameworks, suggest exact declared versions, and check examples that target several versions in one document. Ambiguous source graphs remain partial. |

Markdown/MDX, reStructuredText and AsciiDoc shell blocks are supported. Bracketed usage declarations use a separate opt-in mode. Dockerfile RUN and GitHub Actions workflow checking are opt-in, with conservative parser boundaries. [Supported formats and limitations](https://github.com/KronossAi/docflags/blob/main/docs/document-formats.md).

## Add a repeatable CI gate

Create a project configuration using the versions actually documented:

```bash
docflags init-config --preset gh-2.108.0 --preset compose-2.39.4 --path docs
docflags check --format markdown
```

After a repository checkout, select the reviewed GitHub Action release (resolve its immutable commit SHA before pinning in production):

```yaml
- uses: KronossAi/docflags@v1.5.0
  with:
    config: .docflags.json
    report-format: sarif
    report-path: docflags.sarif
```

[CI walkthrough](https://github.com/KronossAi/docflags/blob/main/docs/tutorials/check-cli-flags-in-github-actions.md) · [Project configuration](https://github.com/KronossAi/docflags/blob/main/docs/project-config.md) · [GitLab, reviewdog and other integrations](https://github.com/KronossAi/docflags/blob/main/docs/integrations/ci.md)

## Use it wherever documentation is written

| Surface | Setup |
| --- | --- |
| Browser | [Interactive playground](https://kronossai.github.io/docflags/) |
| Python CLI | [PyPI](https://pypi.org/project/docflags/) |
| GitHub Actions | [Action Marketplace](https://github.com/marketplace/actions/docflags) |
| VS Code | [Marketplace](https://marketplace.visualstudio.com/items?itemName=kronossai.docflags) · [Local setup](https://github.com/KronossAi/docflags/blob/main/integrations/vscode/README.md) |
| AI agents / MCP | [MCP setup and tools](https://github.com/KronossAi/docflags/blob/main/docs/mcp.md) · [Official registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.KronossAi%2Fdocflags) · [Agent skill](https://github.com/KronossAi/docflags/blob/main/docs/agent-skill.md) |
| MegaLinter | [External plugin integration](https://github.com/oxsecurity/megalinter/pull/10027), accepted in the upstream project |

The VS Code extension requires a separately installed matching CLI and a trusted local workspace. The MCP server runs locally over stdio. The agent plugin is instructions-only, not a hosted execution service. Individual platforms may still expose earlier releases.

## Evidence, not hype

Version 1.5.0 was tested through the Python distribution, browser WebAssembly, real MCP stdio, the installed VS Code extension and the GitHub Actions test matrix. Captured upstream help and exact source/version records are inspectable.

On a frozen independent set of 31 public documents (184 shell records), the post-holdout development replay checked **106/184 (57.6%)** versus **7/184 (3.8%)** using the 1.4.0 engine and its selected catalogs. This is coverage on that corpus, not universal accuracy. Of the 53 independently confirmed native control cases, 26 invalid and 27 valid controls were correctly classified; 17 additional ambiguous cases are reported separately.

[Benchmark methodology](https://github.com/KronossAi/docflags/blob/main/BENCHMARK.md) · [Frozen replay](https://github.com/KronossAi/docflags/blob/main/fixtures/benchmark/heldout-uv014-development-replay.json) · [Development and acceptance evidence](https://github.com/KronossAi/docflags/blob/main/docs/development-roadmap.md) · [Reproducible releases](https://github.com/KronossAi/docflags/blob/main/docs/reproducible-release.md)

External integrations and corrections demonstrate value, not verified independent CI adoption. See [audit examples](https://github.com/KronossAi/docflags/tree/main/docs/audits) and [the local pilot](https://github.com/KronossAi/docflags/blob/main/docs/pilot.md).

## Documentation

- [Audits, coverage and baselines](https://github.com/KronossAi/docflags/blob/main/docs/audit.md)
- [Custom catalogs and source discovery](https://github.com/KronossAi/docflags/blob/main/docs/adaptable-catalogs.md)
- [Project configuration and exact document-version targets](https://github.com/KronossAi/docflags/blob/main/docs/project-config.md)
- [Version migration](https://github.com/KronossAi/docflags/blob/main/docs/version-migration.md)
- [Document formats and parser limitations](https://github.com/KronossAi/docflags/blob/main/docs/document-formats.md)
- [MCP server and agent tools](https://github.com/KronossAi/docflags/blob/main/docs/mcp.md)
- [Editor and CI integrations](https://github.com/KronossAi/docflags/blob/main/docs/integrations.md)
- [Extended technical reference](https://github.com/KronossAi/docflags/blob/main/docs/reference-overview.md)

## Safety and limitations

DocFlags never executes documented commands, checks remote resources, performs infrastructure changes, or assumes the version of an unsupported command. A zero-match result is not validation. Dynamic shell constructs, unresolved expressions and unknown parser scopes are reported as outside coverage or abstained from. Static checks do not prove runtime success, argument semantics, flag combinations, authentication, or side effects.

Use it alongside ordinary documentation linting and trusted integration tests. See [security policy](https://github.com/KronossAi/docflags/blob/main/SECURITY.md) and [contribution guidance](https://github.com/KronossAi/docflags/blob/main/CONTRIBUTING.md).

**MIT licensed.** [Report a reproducible issue](https://github.com/KronossAi/docflags/issues) or [share a pilot result](https://github.com/KronossAi/docflags/issues/new?template=pilot.yml). Include the exact CLI version, a minimal example and source/help evidence; redact credentials.

<!-- mcp-name: io.github.KronossAi/docflags -->
