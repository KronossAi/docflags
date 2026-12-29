# DocFlags extended reference

For the concise project introduction, see the [README](../README.md).

**Catch stale command-line options in documentation before someone copies them into a terminal.**

[![Tests](https://github.com/KronossAi/docflags/actions/workflows/test.yml/badge.svg)](https://github.com/KronossAi/docflags/actions/workflows/test.yml) [![Release](https://img.shields.io/github/v/release/KronossAi/docflags)](https://github.com/KronossAi/docflags/releases/latest) [![PyPI](https://img.shields.io/pypi/v/docflags)](https://pypi.org/project/docflags/) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](../LICENSE)

CLI options change. A README may be perfectly formatted and still tell users to run a command that no longer exists. DocFlags checks documented options against **explicitly selected CLI versions**, without running the examples, contacting the CLI's services, or requiring credentials.

## Try it in your browser — no installation

**[Try the live playground](https://kronossai.github.io/docflags/?preset=helm-3.17.3).** The verified browser engine checks an obsolete Helm 3 example as soon as it loads, displaying the finding and source evidence. Select **Try the corrected example** and see the finding disappear. Then paste your own documentation or import the default-branch README of a public GitHub repository. Choose the documented CLI version; it is not inferred. Imported README paths generate a targeted CI starter only after a supported match. Nothing from your document is uploaded or executed.

| Outdated for Helm 3.17.3 | Corrected |
| --- | --- |
| `helm install --name sample ./chart` | `helm install sample ./chart` |

The release name is positional in Helm 3; [upstream source](https://github.com/helm/helm/blob/v3.17.3/cmd/helm/install.go). A clean match is not proof of runtime success.

## Run on your own README

Python 3.10+; use an activated virtual environment. From a repository with Helm 3.17.3 examples:

```bash
python -m pip install --only-binary=:all: docflags==1.6.0
python -m docflags --preset helm-3.17.3 --shell-mode structured --require-match README.md
```

Choose the preset for the documentation you actually maintain (`python -m docflags --list-presets`). Change README.md if needed. No CLI installation or service credentials are required for built-in presets. Exit 2 means no supported example matched or another input/configuration problem; it is not a pass.

[Full local demo (Linux, macOS, Windows) and GitHub Actions walkthrough](../docs/tutorials/check-cli-flags-in-github-actions.md) · [GitHub Action](https://github.com/marketplace/actions/docflags) · [MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.KronossAi%2Fdocflags) · [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=kronossai.docflags)

**Maintaining a public repository?** [Run the verified local pilot](../docs/pilot.md) or [ask for setup help or share a pilot result](https://github.com/KronossAi/docflags/issues/new?template=pilot.yml). The browser also generates a copyable local command and version-pinned CI workflow for simple Markdown checks.

To test local changes, install a reviewed checkout with `python -m pip install .`. Pin a reviewed release for CI. DocFlags reports physical flag locations where available, unknown options and cautious hints. A zero-match result never implies that all commands are valid. The browser also supports DocFlags 1.4.0’s opt-in bracketed usage declarations, separately from invocation checks.

## What can DocFlags check?

This reference describes 1.6.0, including the expanded catalogs below. Check the actual version on PyPI, the registry and the browser badge; distribution channels may update independently.

| Family | Explicit versions | Command-prefix entries |
| --- | --- | ---: |
| Kubernetes CLI | 1.17.17, 1.29.0, 1.35 | 156 |
| kind | 0.33.0 | 17 |
| Task | 3.55.0 | 1 |
| GitHub CLI | 2.46.0, 2.108.0 | 207 |
| Helm | 3.17.2, 3.17.3 | 49 |
| Docker CLI | 27.5.1 | 193 |
| Docker Compose | 2.39.4 | 76 |
| Docker Buildx | 0.20.1, 0.39.1 | 26 + 28 |
| pip | 25.3, 26.3, 26.3.1 | 255 |
| uv / uvx | 0.13.15, 0.14.0 | 108 |
| ripgrep | 15.2.0, 16.0.0 | 2 |
| Terraform | 1.11.4 | 24 |
| Git | 2.56.1 | 200 |
| AWS CLI v1 | 1.46.3 | 1,807 |
| AWS CLI v2 | 2.44.8 | 3,756 |
| Ansible Core | 2.21.7 | 34 |
| pnpm | 11.25.0, 12.30.1 | 43 + 105 |
| Go | 1.27.5 | 26 |
| Cargo | 1.101.0 | 39 |
| Yarn Berry | 4.19.0 | 59 |
| npm | 12.2.3 | 125 |
| Google Cloud CLI | 596.0.2 | 1,503 |
| Azure CLI | 2.94.1 | 2,719 |
| Kustomize | 5.4.2 | 42 |
| curl (Unix / Windows) | 8.14.1 / 8.21.0 | 2 |
| GNU coreutils | 9.7 | 13 |
| CPython venv | 3.13.5 | 2 |
| procps sysctl | 4.0.4 | 1 |
| Bash builtins | 5.2.37 | 10 |
| dpkg | 1.22.22 | 3 |
| PowerShell / Chocolatey (Windows) | 7.6.11 / 2.8.0 | 2 |

**11,633 versioned command-prefix entries across 43 presets** (382,143 per-entry option spellings), including explicitly attested invocation aliases and multiple version scopes. These counts are not distinct executables or proof of general coverage. Task 3.55.0 covers 67 default option spellings and one experiment-dependent spelling with explicit conditional abstention; task names and effective Taskfile configurations are not validated. Kind 0.33.0 covers all 17 advertised leaf paths including generated help, with verified inherited flag placement; root and intermediate dispatch are not inferred. GitHub CLI 2.108.0 covers 205 of 207 documented canonical leaf commands; external Copilot and extension argument forwarding are excluded. kubectl 1.35.0 and Helm 3.17.3 cover all 95 and 48 canonical leaves advertised in their built-in help, respectively; other parent scopes, aliases and plugin-defined commands are not implied. Docker CLI 27.5.1 covers 164 of 168 documented leaf paths plus explicit aliases (193 entries); four Buildx-forwarded paths are covered only by the separately selected Buildx 0.20.1 catalog when the documented command uses Buildx. Buildx 0.20.1 covers 19 advertised leaves, one callable parent and six aliases/forwarded paths (26 entries). Buildx 0.39.1 independently covers 25 advertised nonexperimental leaves, one callable parent and two explicit plugin aliases (28 entries); Docker CLI forwarding is not inferred for this newer release. Experimental-only commands and native legacy builder behavior remain excluded. Compose 2.39.4 covers all 37 advertised leaves plus a verified alias in both invocation forms (76 entries). Git 2.56.1 covers 200 explicit prefixes, including `git log`, `git show`, `git diff`, `git rev-list`, `git stash list/show` and `git reflog [show]`. Rev-list has an independently probed option subset rather than inheriting all diff flags; stash show models attached forwarded values. Explicit no-index mode uses its own option subset. Legacy config and all eleven submodule subcommands have separate source-backed parser scopes; submodule shell switches do not use Git’s native long-option abbreviation rules. Bisect start/terms use their exact custom parser switches; bisect run checks only its leading optional reset switch and never the child command. Update-index recognizes both cacheinfo forms and stops at terminal/forwarded callbacks. An independent help inventory shows 102 of 154 advertised top-level command names have at least one checked scope (not complete coverage of every leaf); 19 guide names are excluded from the denominator. Range-diff, history, hook, repo, read-tree and other native scopes are included. Other secondary dispatchers and opaque forwarding remain outside scope. AWS CLI v1 and v2 have separate catalogs; select the documented version, not both. Google Cloud covers selected GA service scopes, excluding unloaded commands and alpha/beta/preview. Azure CLI covers 31 built-in command scopes, not external extensions, and omits one malformed parser registration. Go excludes custom parser commands such as `go test` and `go vet`; npm 12's strict flag behavior does not describe npm 11. pnpm 12 uses a separate native Rust catalog including source-attested bare setting overrides; pnpm 11's abbreviation and repeated negation assumptions do not apply. Explicit version selection is required for pnpm, too. Unsupported command scopes remain outside validation. The exact inventory and source references are in the [preset evidence](../fixtures/presets/README.md).

For an unfamiliar local checkout, start with:

```bash
docflags discover --root . --format json
```

Discovery inventories literal executable and known command-prefix occurrences from Markdown, reStructuredText and AsciiDoc shell blocks (including explicit dollar prompts), and reports up to three source locations per group. It recognizes root-manifest project CLI declarations in package.json bin, Python project.scripts/setup.cfg console scripts, Cargo binary declarations and explicit package scripts, plus bounded existing local `./` files. It previews exact declared/configured catalog matches or accepts explicit `--preset` selections. Unresolved versions and uncovered executables are reported separately; a known prefix is not a validated command. No document example, project code, help command, package install, remote request or configuration write is performed. Unknown positional words and option values are not copied into the inventory. TOML declarations require Python 3.11+ with its standard reader; the rest of discovery supports Python 3.10. Skipped inputs and limits are visible in JSON. See the [pinned ripgrep and Black discovery smoke test](../fixtures/benchmark/command-discovery-smoke.json).

### Discover CLI source registrations

```bash
docflags discover --root . --source-options --format json
docflags source-catalog --root . --format json
```

The Python source reader follows only literal root console-script declarations into unambiguous in-repository Python modules. AST parsing extracts literal argparse options, groups, mutually exclusive groups, subcommands and aliases. Closed local factory graphs can be followed across Python modules: zero-argument parser builders, parameterized registration helpers with literal scalar values and tracked parser objects, direct parse helpers and inert package initializers. Scope and option origins plus every dependency hash are preserved. Dynamic factory calls or module setup remain positive evidence only. Closed literal Click command/group decorators, nested commands, inherited help names, switches and aliases can also be exported. Click wrappers, dynamically registered groups, custom types and callbacks remain positive evidence only. Typer entrypoints can also be inspected: literal app declarations, single-command flattening, nested named apps, typed parameters, explicit and implicit options, and dual boolean switches. Direct app wrappers and `typer.run` are recognized. No imports, builds or command execution occur. Dynamic branches, custom arities, escaped parser objects and unsupported wrappers are explicitly partial. TOML entrypoint metadata needs Python 3.11+; setup.cfg entrypoints also work on 3.10.

For the narrow supported straight-line argparse, closed local Argparse factory or closed Click/Typer subset, review the report, then explicitly export a source-hashed catalog at the repository root:

```bash
docflags source-catalog --root . --format catalog > source-catalog.json
docflags audit --root . --catalog source-catalog.json --shell-mode structured --format json
```

The catalog loader reconstructs the static evidence and rejects stale or altered JSON, including changes to a referenced constructor, helper or package initializer. [Pinned pip-audit source evidence](../fixtures/benchmark/argparse-factory-discovery-smoke.json) captures 36 literal option spellings where direct-only discovery previously found none; the project's dynamic setup prevents strict export. Partial scopes are **never** exported for unknown-option findings. Click export requires same-module registrations, inert group callbacks, no arbitrary import-time setup, and known single-value or switch arity; unrelated or dynamic setup falls back to evidence only. Typer export requires a closed same-module tree, understood scalar or repeated single-value option arity, and an inert group callback; automatic completion must be explicitly disabled (or use direct `typer.run`), since completion options may depend on the Typer version and shell. Source-derived catalogs establish literal registrations, not runtime interoperability; review settings and source before using them as CI policy.

For a verified closed Argparse source catalog, `--shell-mode structured --strict-options` also checks explicit single string values against bounded literal `choices` declarations. Parent and alias scopes are resolved in original argument order; help/version exits, unknown prefixes, opaque variables, attached short clusters, positional payloads and usage templates are not guessed. The diagnostic identifies the option without echoing the supplied value. Computed or unsupported choices are not inferred; closed `int`/`float` single-value declarations check bounded literal input types, and finite bounded integer choice sets are checked after conversion. Floating-point choice membership is deliberately not inferred. The same strict source scan also checks explicitly required options (including their exact aliases) and required closed subcommands. It reports absent requirements only after the literal invocation can be followed to its end; early help/version and unresolved arguments abstain. Groups of default-free, mutually exclusive boolean switches also report proven conflicts or a missing required choice. Known-option boundaries expose missing single values; incomplete contract inspection is reported separately from successful spelling scans. Regenerate older source catalogs if the re-extracted contract differs. The exact `gh-2.108.0` preset additionally checks ten native case-insensitive enum options across seven list commands (including the different `pr list` and `issue list` state sets). No enum rule is inferred for another version.

Go modules can be inspected with the same command:

```bash
docflags source-catalog --root . --language go --format json
docflags source-catalog --root . --language go --format catalog > source-catalog.json
docflags audit --root . --catalog source-catalog.json --shell-mode structured --format json
```

The dependency-free Go scanner reads a bounded set of root, `cmd/`, `pkg/cmd/` and `internal/cmd/` source files, ignoring strings and comments as executable syntax. It discovers literal Cobra command structs, aliases, local/persistent flag registrations and uniquely resolved package-scope parent/child links, including across files. Discovery is **not** runtime validation. It does not invoke Go or import, install, or execute a target repository. Strict export accepts isolated, closed `main.go` registration chains and closed literal factory graphs across files and local packages, with a matching binary name and a verified declared Cobra version (1.6.1, 1.8.1, 1.9.1, 1.10.2). It includes proven persistent flag inheritance, rejects parent-local flags on child invocations even before their command prefix, and refuses custom callbacks, dynamic registrations, build constraints, module replacements, ambiguous graphs and unknown arity. Literal constructor calls, returned command values, local flag-set aliases, bounded individually typed string/bool factory parameters, and cross-file parent/child factory links are resolved without running the constructors. Factories with unresolved, grouped, variadic or computed arguments, error-returning factories, dynamic control flow, custom callbacks, external imports and package initialization remain evidence only. [Pinned Helm factory evidence](../fixtures/benchmark/cobra-factory-discovery-smoke.json) covers 51 factories, 50 links and 201 literal option spellings in the actual repository; none is silently promoted to an authoritative catalog. Go-only modules are automatically selected; `--language go` selects Go in mixed repositories, and `discover --source-options` reports both. Exported catalogs are re-extracted from their original workspace and rejected if stale or altered. Direct Argparse, Click and Typer exports also require inert in-repository package initializers and no local shadowing of their parser framework; initializer fingerprints are included in the exported evidence. Active or ambiguous initialization remains partial source evidence. See [pinned Cobra CLI evidence](../fixtures/benchmark/cobra-source-discovery-smoke.json).

Node.js packages can also be inspected without running JavaScript or npm:

```bash
docflags source-catalog --root . --language javascript --format json
docflags source-catalog --root . --language javascript --format catalog > source-catalog.json
docflags audit --root . --catalog source-catalog.json --shell-mode structured --format json
```

Commander.js discovery follows literal package.json bin targets and recognizes named ESM imports and CommonJS destructuring, literal command trees, separate local Command objects linked with addCommand, chained options, aliases and version/help switches. Closed registration chains with a matching language mode, inert handlers and an exact verified Commander 14.0.3 or 15.1.0 dependency can be exported; a bounded npm lockfile can provide the exact version and verified package integrity. Parent options are accepted both before and after subcommands. Dynamic imports, callbacks, optional or variadic values, custom parser settings, ambiguous dependency resolution and unsupported code remain partial evidence only. Additional literal singleton registrations in complex scripts are reported separately and never used to reject unknown flags. [Pinned tldr source evidence](../fixtures/benchmark/commander-source-discovery-smoke.json) captures 22 literal spellings while its dynamic registrations remain unverified. The loader re-extracts the catalog from the workspace and verifies source and manifest fingerprints. JavaScript-only repositories are selected automatically; use `--language javascript` in mixed repositories.

Rust projects using Clap derive can be inspected with Python 3.11 or newer:

```bash
docflags source-catalog --root . --language rust --format json
docflags source-catalog --root . --language rust --format catalog > source-catalog.json
docflags audit --root . --catalog source-catalog.json --shell-mode structured --format json
```

Discovery reads bounded Cargo metadata and Rust sources without executing Rust, Cargo or macros. It recognizes Parser, Args and Subcommand derives, literal long/short flags and aliases, simple scalar and repeated options, and field provenance. A closed single-file CLI using verified Clap 4.6.7 can export a catalog, including local flattened arguments, enum subcommands, inherited global options and implicit help/version flags. Parent-local options are accepted before their subcommands, not after them. Custom builder methods, conditional compilation, dynamic arity, dependency overrides, local module setup and unsupported traits remain positive evidence only, not negative-checking authority. [Pinned fd source evidence](../fixtures/benchmark/clap-source-discovery-smoke.json) captures 85 literal spellings, including hidden switches, without building the project's code. Exact lockfile and source changes invalidate exported catalogs. Rust-only manifests auto-select Rust; use `--language rust` in mixed repositories.

Clap Builder registrations are discovered in the same Rust report, separately from derive declarations. Literal `Command::new` and `Arg::new` chains support local zero-argument factories, ownership-aware bindings and mutable reassignment, nested commands, literal argument arrays, aliases, global arguments, actions and known single-value or switch arity. Verified Clap 4.6.7 with or without the derive feature can export a closed builder graph; inherited help/version disabling is tested against the native parser. Literal Clap arg!, command!, crate_name! and crate_version! are recognized from token syntax, with Cargo metadata where needed. Closed local file-module graphs resolve zero-argument factories and explicit crate/self/super imports with visibility and bounded source checks. Option origins and every module fingerprint are recorded. Dynamic values, ranges, external factories, arbitrary callbacks, other macros and conditional registrations remain evidence only. [Pinned bat source evidence](../fixtures/benchmark/clap-builder-discovery-smoke.json) captures two command constructors and 60 argument constructors with 84 literal option spellings. The Cargo macro resolves the root name bat, but runtime setup prevents authoritative export; no target repository code is built or executed.

Java Picocli projects can be inspected with the same workspace-first workflow:

```bash
docflags source-catalog --root . --language java --format json
docflags source-catalog --root . --language java --format catalog > source-catalog.json
docflags audit --root . --catalog source-catalog.json --shell-mode structured --format json
```

Picocli discovery recognizes literal Command and Option annotations (including qualified and named imports), aliases, nested subcommand declarations, simple option arity, negatable boolean switches, regular help/version options and inherited option scope. Maven exact dependency versions and local version properties can establish a verified Picocli 4.7.7 dependency; Gradle literal dependencies and local version declarations are evidence only because the build script is executable. A closed single-file Java CLI with a simple inert Runnable entrypoint and local mixins can export a source-fingerprinted catalog. Arbitrary initializers, inherited Java classes, dynamic converter/arity settings, unresolved subcommands and other unsupported declarations cannot reject unknown flags. [Pinned JReleaser plugin evidence](../fixtures/benchmark/picocli-source-discovery-smoke.json) captures 187 literal option spellings across 33 files; its parent Gradle version declaration is separately fingerprinted and does not claim a closed catalog. Java-only manifests auto-select Java; use `--language java` in mixed repositories.

JavaScript projects using Yargs can use the same commands, with `--language yargs` to select this parser explicitly (Yargs-only packages auto-select it under JavaScript):

```bash
docflags source-catalog --root . --language yargs --format json
docflags source-catalog --root . --language yargs --format catalog > source-catalog.json
docflags audit --root . --catalog source-catalog.json --shell-mode structured --format json
```

Discovery recognizes literal Yargs option maps, aliases, command objects and simple builder functions, including direct literal bin-to-module import evidence. An export requires a closed strict parser, an exact npm lockfile for Yargs 17.7.2 or 18.2.1 and its independently verified yargs-parser dependency, known value arity, and source fingerprints. The native parser checks verify camel-case aliases, short/long aliases, boolean-negation spellings (including negation of value options), implicit help/version and custom disabling. Unlike Clap/Cobra, a Yargs parent option declared global:false is rejected even before a child command. Dynamic defaults, spread objects, optional/variadic values, custom parser settings and external builders are evidence only. [Pinned semantic-release evidence](../fixtures/benchmark/yargs-source-discovery-smoke.json) captures 31 literal option spellings in the bin-linked CLI module without executing it or promoting its non-strict parser into an audit catalog.

.NET System.CommandLine projects can be inspected with:

```bash
docflags source-catalog --root . --language dotnet --format json
docflags source-catalog --root . --language dotnet --format catalog > source-catalog.json
docflags audit --root . --catalog source-catalog.json --shell-mode structured --format json
```

Discovery recognizes literal C# RootCommand, Command and Option<T> constructors, including target-typed new expressions, aliases, recursive options and literal arity. Closed top-level parsers with verified System.CommandLine 2.0.16 or 3.0.1 NuGet dependency metadata can export source-fingerprinted catalogs: local options apply only to their own command, recursive options inherit, help flags include -? / -h / --help, and --version is a root option. Quote '-?' in shell examples to avoid glob expansion. Custom parsers, delegates, class factories, project references, dynamic arity and external MSBuild settings remain positive evidence only. [Pinned dotnet-trace evidence](../fixtures/benchmark/dotnet-source-discovery-smoke.json) captures seven command constructors, 27 option constructors and 34 literal spellings without building the actual diagnostics repository. .NET-only manifests auto-select .NET; use `--language dotnet` in mixed repositories.

When `discover --source-options --format json` runs on a Python, Commander or Yargs CLI, the `source_observations` section also correlates exact leading documented option spellings with literal source registrations and their physical file/line. This is **evidence only**, including when the overall source graph remains partial. It stops at unknown or dynamic option tokens, positional arguments, uncertain arity and ambiguous scopes, never returns unknown incoming token text or argument values, and does not infer a documentation version. It does not report unknown options as errors. Current replay: 50 source-correlated option occurrences across 32 documentation records of three pinned projects (Black, Typer, pip-audit); the pinned semantic-release Yargs project has one explicitly bin-linked source scope but no matching leading CLI examples in its three documentation files. Zero authoritative catalog prefixes in these complex projects. See the [replay fixture](../fixtures/benchmark/source-observation-smoke.json) and [development evidence](../docs/development-roadmap.md#iteration-3-source-to-documentation-observations).

For measured coverage, controlled-source regression and catalog-fingerprint performance, see [the candidate benchmark](../BENCHMARK.md#source-discovery-candidate-validation-december-26).

For version declarations alone, use `docflags suggest-presets --root . --format json`.
It reports exact versions declared in supported project metadata and proposes only exact bundled catalog matches. Conflicts, ranges and missing versions require review; project declarations are not necessarily the versions used by documentation examples. It never writes configuration, runs an installed CLI or installs dependencies. The browser playground on a compatible engine can also analyze pasted version declarations locally and lets you explicitly select one exact catalog before auditing. See [project configuration](../docs/project-config.md#discover-declared-tool-versions).

For documentation that intentionally describes several published CLI versions, use `docflags suggest-presets --root . --documents --format json`. A standalone, top-level Markdown/MDX comment declares an explicit target for a family until another declaration changes it:

~~~markdown
<!-- docflags:target gh=2.46.0 -->
```bash
gh pr list
```
<!-- docflags:target gh=2.108.0 -->
```bash
gh pr list --limit 10
```
~~~

For a single top-level shell block, a fence attribute such as `docflags-target=gh@2.108.0` overrides the document target for that block only. The prior document target is restored at its closing fence. The report distinguishes exact supported document targets, exact unavailable targets, conflicting or unresolved declarations, and absent targets. Nearby project manifests may suggest versions, but never silently become documentation targets. A malformed directive blocks inherited target evidence until an explicit valid declaration; declarations inside code, list/quote containers or raw HTML are ignored. The evidence report itself does not lint. Exact literal package invocations such as `npx --yes pnpm@12.30.1 update --long` and `npm exec -- pnpm@11.25.0 update --long` also declare an intended target directly, without a document comment. Only exact attested package versions and supported literal positional or single-package explicit wrapper grammar select a catalog, including pnpm/Yarn temporary execution, uvx/pipx and exact Go main-package imports; tags, ranges, arbitrary package options and contradictory directives do not select a catalog. See [pinned npm bin evidence](../fixtures/benchmark/pinned-npm-invocation-evidence.json) and [verified Python wheel and wrapper evidence](../fixtures/benchmark/pinned-python-invocation-evidence.json), and [pinned Go module evidence](../fixtures/benchmark/pinned-go-invocation-evidence.json). To audit these explicitly versioned examples, run `docflags audit-targets --root . --require-targets --format json`. Each example is routed against only its active exact preset, even when multiple versions of one CLI coexist in the same file. Findings include the selected version and declaration line; missing or ambiguous targets remain unchecked. The separate target-audit JSON schema supports version-bound baselines and SARIF: a prior complete `audit-targets --format json` report can be passed as `--baseline`, and `--format sarif` emits the exact target preset and physical source location. GitHub Actions supports `document-targets: true` and `require-targets: true` without a global preset. See [document version evidence](../docs/project-config.md#document-version-evidence).

Use `docflags --list-presets --summary-only --format json` for a compact inventory, and `docflags --list-presets --preset-name awscli-2.44.8 --command-prefix "aws s3" --format json` for targeted details. The MCP `list_presets` tool also supports compact and filtered responses. AI clients can call [`suggest_presets_from_metadata`](../docs/mcp.md#tool-suggest_presets_from_metadata) with literal authorized version declarations and review exact catalog suggestions without server-side file access.

Markdown/MDX, reStructuredText and AsciiDoc explicit shell blocks are supported. The structured parser handles a conservative subset of Bourne-shell commands, pipelines, literal wrappers and continuations. Explicit PowerShell blocks use a separate literal native-argument parser. Microsoft Learn Azure CLI and PowerShell labels are recognized; structured mode safely recognizes bounded initial literal scalar bindings. [Supported document formats and limitations](../docs/document-formats.md).

## A repeatable documentation CI check

Start with a project policy that pins the versions you actually document:

```bash
docflags init-config --preset gh-2.108.0 --preset compose-2.39.4 --path docs
docflags check --format markdown
```

[Project configuration](../docs/project-config.md) keeps checked paths, exclusions, parser options, version choices and optional audit gates in one `.docflags.json`. The starter never overwrites an existing configuration.

Use the GitHub Action after checking out the repository. Pin a reviewed release tag or exact commit SHA:

```yaml
- uses: KronossAi/docflags@v1.6.0
  with:
    config: .docflags.json
    report-format: sarif
    report-path: docflags.sarif
```

Run against only changed documents using the existing Git base ref; all findings in those selected files are checked, not just changed lines. The Action can also emit ordinary GitHub annotations, or accept a custom catalog/preset directly. [CI walkthrough](../docs/tutorials/check-cli-flags-in-github-actions.md) · [Audit workflow](../docs/repository-audit.md).

## Audit, migrate, review

**Audit documents and coverage**

```bash
docflags audit --preset gh-2.108.0 --preset kubectl-1.35 --shell-mode structured --include-format rst --format markdown docs/
```

Structured mode with a selected AWS CLI preset also recognizes explicitly introduced AWS reStructuredText operation examples, without treating generic literal/output blocks as shell input. Audit output distinguishes checked, uncatalogued and ignored shell records, explains parser rejection and early-stop reasons, and reports selected excluded content separately. JSON, Markdown and SARIF reports, minimum coverage gates and reviewable baselines support incremental adoption. [Audit reference](../docs/audit.md).

**Compare CLI versions without running commands**

```bash
docflags migrate --from-preset kubectl-1.17.17 --to-preset kubectl-1.35 --root . docs/
```

Migration reports changes within shared command coverage, not unverified claims that commands were removed. [Migration guide](../docs/version-migration.md).

**Review known deprecated-but-valid options**

```bash
docflags review --preset gh-2.108.0 --root . --format diff docs/
```

Catalog comparisons now distinguish a proven value contract change from newly available or incomplete evidence. A migration value finding requires independent strict source acceptance and target rejection in the same resolved command scope. It never echoes supplied values or assumes a missing proof represents removed support.

For a freshly verified Python source catalog, `docflags review --catalog source-catalog.json --root . --format json README.md` proposes only unique case-only corrections to known literal Argparse choices. JSON contains safe source-declared replacement values and physical spans, not the original values or patch context. Use `--format diff` explicitly for a local read-only patch preview. No fuzzy correction is applied. A whole-document strict recheck must remove exactly the intended findings without changing the other record outcomes.

Review is intentionally limited to source-attested deprecations in selected GitHub CLI, Docker Compose and Docker command scopes. It can preview narrow, nonconflicting mechanical changes, but does not edit files. Each candidate has an explicit reason/status and must pass a whole-document strict recheck with unchanged matched scope, findings and check outcomes. A preset match with no applicable deprecation rules is not a clean review. [Review limitations](../docs/document-formats.md#deprecated-options-and-read-only-previews).

## Check your own CLI

Capture `--help` from the exact version of a trusted installed command yourself. Never run examples from documentation to collect metadata. Map exact command prefixes to local snapshots:

```json
{"mycli deploy":"help/deploy.txt"}
```

```bash
docflags --catalog cli-help.json --require-match README.md
```

Use `init-catalog` for a simple starter or `import-catalog` for a versioned, SHA-256-verified manifest. Cobra, kubectl, argparse, Click/Typer, Clap, GNU, pip and Terraform-style help formats are supported for representative declarations. [Custom catalogs](../docs/adaptable-catalogs.md). A help snapshot can omit hidden flags or arity details; source-backed built-in presets supplement help where possible.

## Use DocFlags in development tools

- **MCP**: eight bounded, read-only stdio tools in 1.6.0, including version comparison, document checking and deprecation review. `uvx --from 'docflags[mcp]' docflags --mcp` starts the published package; pin a reviewed version, or install the current checkout with its `mcp` extra. [MCP setup](../docs/mcp.md). Registry listing enables discovery, not automatic installation. See [DocFlags on Glama](https://glama.ai/mcp/servers/KronossAi/docflags) for the public listing and setup information. Local installation is documented here.
- **Agent Plugin**: [portable Agent Plugins package](../docs/agent-plugin.md) for Copilot CLI and Codex CLI, with a Claude Code compatibility manifest; instructions only.
- **Agent Skill**: [portable Agent Skills workflow](../docs/agent-skill.md) for Claude Code and Codex; project-local opt-in, no automatic CLI installation or example execution.
- **Additional CI adapters**: [Reviewdog and GitLab templates](../docs/integrations/ci.md); local tests done, hosted catalog and remote reporting not yet verified.
- **Editor**: experimental VS Code integration with precise diagnostics, workspace trust boundaries and optional checking on save. [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=kronossai.docflags) · [Installation and configuration](../docs/integrations.md).
- **Pre-commit**: the project hook checks staged, in-scope documentation through the same configuration. [Pre-commit integration](../docs/integrations.md).
- **Browser**: the playground loads a version- and checksum-verified wheel in Pyodide and keeps pasted documentation local. [Playground build and tests](../docs/playground-build.md).

## Complement your existing documentation checks

The [five-fixture comparison](../examples/linter-comparison/README.md) uses Remark for Markdown style, a local file link check, Bash for grammar and the public DocFlags 1.3.0 release for CLI options. The stale-option fixture passes the first three checks and produces three DocFlags findings. Separate fixtures exercise each of the other checks. The historical results remain available, and the runner never executes the documented commands.

## Why trust the results?

- Source or checksum evidence for every versioned preset; source-backed hidden flags are not treated as unknown just because help omits them.
- No command execution from documentation, no shell expansion, no credential use, and no network requests by the core CLI or MCP checks.
- Original source line and column diagnostics, explicitly reported coverage, and conservative stops at dynamic syntax or known payload boundaries.
- [Labeled regression suite](../BENCHMARK.md) with 114 manually labeled cases, including real audit patterns and intended skip cases, plus public documentation smoke audits. Fixed-corpus metrics are not a claim of general real-world accuracy.
- [Reproducible distribution checks](../docs/reproducible-release.md), Python-version test matrix and real MCP stdio / WebAssembly integration tests.

## Limitations

DocFlags checks static option names and selected arity/compatibility facts, not correctness of arguments, flag combinations, command output, infrastructure plans, authentication, business logic or remote resources. Versioned coverage is deliberately explicit, not automatically detected. Unsupported constructs and uncatalogued commands may be skipped. Use static checks alongside real integration tests for your own trusted product.

Exit status: `0` no gating findings, `1` findings (or requested review/migration gate), `2` input, configuration or coverage-gate error. See each command's help for precise behavior.

Explicit `fish`, `cmd`, `bat` and `batch` fences support a conservative literal native-command subset in structured mode. Dynamic shell constructs and ambiguous command bodies are skipped, not executed.

Dockerfile `RUN` checking is opt-in with `--include-format dockerfile --shell-mode structured`. Literal JSON exec arrays and a bounded shell form with an explicit `SHELL` or a stage-local `# docflags:shell=sh` declaration are checked. Unknown inherited image shells, dynamic frontend flags and heredoc bodies remain unchecked; no image is pulled, built or run.

GitHub Actions workflow `run:` steps are available with the optional `docflags[workflows]` extra and `--include-format github-workflow --shell-mode structured`. Only `.github/workflows/*.yml`/`.yaml` files are discovered automatically. The parser resolves explicit step/job/workflow shell defaults and standard hosted runner defaults, and skips expressions, unknown shells, folded or unverified scalars and unsupported YAML constructs. Installation is fail-closed if the optional parser is missing.

## Contributing

Report a minimal reproducible example, exact CLI version, source/help evidence and expected vs. actual result in the [issue tracker](https://github.com/KronossAi/docflags/issues). Redact tokens and private data. See [contribution guidance](../CONTRIBUTING.md) and [security reporting](../SECURITY.md).

MIT license.

<!-- mcp-name: io.github.KronossAi/docflags -->

### Check bracketed CLI usage declarations

A usage declaration is not a shell invocation. Opt into the dedicated
`usage` mode separately if your docs contain declarations such as this:

```bash
gh pr list [--state state] [--author user] [--limit number]
```

```sh
docflags --preset gh-2.108.0 --shell-mode usage --format json README.md
```

This checks only explicitly shell-labelled usage lines with an exact catalog
command prefix followed by space-separated bracket groups. Groups can contain
a simple positional placeholder, an option, an option with one simple
placeholder (including `=value`), or independent option alternatives such as
`[--enabled|--disabled]`. Each declared option is checked independently of
its neighbors. A missing runtime value is not an error in a usage declaration;
`--strict-options` only adds checks for single-letter short option names here.

Ordinary invocations, nested brackets, wildcard suffixes, shell operators,
quoted or dynamic values, PowerShell and console sessions are deliberately
outside this mode. This is a conservative subset of documentation notation,
not a complete grammar. Use `structured` (or the default `conservative` mode)
in a separate invocation to check executable examples; neither existing
mode changes behavior. Audit coverage in usage mode refers to this dedicated
scan, not coverage of ordinary invocations. The audit command, project
configuration (including `init-config --shell-mode usage`), GitHub Action's `shell-mode` input, VS Code setting and MCP lint tools accept
`usage`; migration and review workflows continue to interpret invocations.
