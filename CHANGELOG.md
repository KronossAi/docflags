# Changelog

## 1.6.1

- Report early-parser ambiguity for a simple unknown option immediately before a verified Argparse help or version action.

- Respect a literal user core.autocrlf preference during worktree comparison when no repository setting applies.

- Distinguish a closed command graph from its bounded list of 32 displayed subcommands.

- Use the same task filenames for discovery and project boundaries, checking case aliases against the directory before binding nested commands.

- Keep unresolved Argparse requirements visible at `--` without treating positional data as options.

- Preserve PowerShell commands after quoted values ending in `@` and leading block comments. Report unclosed here-strings and block comments during detection.

- Report abandoned shell continuations as incomplete in `detect-commands` and `discover --interpret`. A supported command elsewhere no longer hides a lost fragment.
- Keep standalone blank lines and shell comments out of interpreted command counts. They no longer invalidate an otherwise supported local lockfile context.
- Recognize CRLF in generated Cobra Bash v1 and Zsh suggestion tables while preserving the original file hashes.
- Count a single Justfile or Taskfile once on case-insensitive filesystems and retain the actual Makefile spelling in provenance.

- Raise the optional MCP minimum to 1.30 and update the Python build tools and the dependencies of the local Markdown comparison and Dockerfile probe.
- Normalize executable permissions in source distributions and verify archived modes, MCP bundle contents and release artifact hashes before promotion.
- Verify public package downloads in the release report and recheck all core destinations before staging an upload.

## 1.6.0

- Introduce `detect-commands` and source-backed command interpretation: known command prefixes, accepted options, source-attested required values and choices, closed-parser rejection of missing subcommands, and an actionable resolution plan for unresolved evidence.
- Discover literal parser registrations across Python Argparse/Click/Typer, Go flag/Cobra, JavaScript Node parseArgs/Commander/Yargs, Rust Clap, Java Picocli and .NET System.CommandLine. Export reviewed source-backed schemas only for supported closed graphs; dynamic declarations remain unresolved.
- Add nearest-project-root isolation for multi-project repositories, local package scripts and Make/Just/Taskfile tasks, selected shell getopts and case dispatch, Dockerfile RUN and literal workflow commands.
- Read saved help, man pages and supported Bash/Fish/Zsh/Fig completion definitions without running code; cross-check independent evidence and preserve conflict/positive-only boundaries.
- Resolve exact version metadata and document/fence targets, npm/pnpm/Yarn/uv lockfile context and narrowly supported direct shims/managed wrappers. Route literal pinned npm/pnpm/Yarn, uv/pipx and Go main-package invocations to the intended exact catalog. Unknown packages, version ranges and conflicting targets are not guessed.
- Expand to 43 exact catalogs spanning 32 CLI families, 11,633 command-prefix entries and 382,143 per-entry option spellings, including 30 Azure group help-only routes. Preserve old versions and historical benchmark results.
- Refresh the repository presentation, package descriptions, editor 0.5.0 documentation, MCP/agent metadata and command-discovery guide. Distribution channels must be independently verified.

- Review all 55 residual benchmark records without changing the historical denominator. Add source-digest declarations for complex local scripts, balanced Makefile conditional boundaries, a separate exact Docker/Buildx literal-prefix argument check and detector-only home-path pipeline separation.

- Add checksum-verified Kustomize 5.4.2 native help for 42 leaves, Bash 5.2.37 for ten builtins, and dpkg 1.22.22 for three suite tools. Explicit shell and delegated-action boundaries prevent treating payload arguments as host options.

- Recover quoted scalar variables only in proven required Docker/Buildx option-value slots; preserve opaque values and reject unquoted or compound expressions. Detect the initial option parser in a closed literal local shell getopts loop without executing it. Add exact CPython venv 3.13.5 and procps sysctl 4.0.4 help-derived catalogs.

- Add exact GNU coreutils 9.7 help-derived schemas for 13 utilities (243 spellings); recognize one literal stdin redirection and opaque home-path values in selected coreutils scopes without expanding or executing them. Keep unquoted globs, command substitutions and unknown option boundaries unresolved.

- Inventory declared project scripts, literal Make targets, simple Just recipes and optional Taskfile v3 tasks with source digests. Resolve literal npm wrappers to exact known command definitions and validate explicitly forwarded arguments; undeclared or dynamic task names remain unresolved.

## 1.5.0

- Expand from 501 to 11,528 explicit command/version prefixes across 33 presets and 22 CLI families. Add Git 2.56.1, AWS CLI v1 1.46.3 and v2 2.44.8, ansible-core 2.21.7, pnpm 11.25.0 and native 12.30.1, Go 1.27.5, Cargo 1.101.0, Yarn 4.19.0, npm 12.2.3, Google Cloud CLI 596.0.2 (selected GA scopes) and Azure CLI 2.94.1 (31 built-in scopes).
- Extend GitHub CLI 2.108.0 from 40 to 205 documented canonical leaf commands (1,330 added option spellings); exclude Copilot and extension dispatch, preserve existing hidden flags and verify inherited routing.
- Expand kubectl 1.35.0 to 95 advertised leaves plus existing apply parent, Helm 3.17.3 to 48 leaves, adding 3,545 per-entry spellings. Preserve historical catalogs; check optional values and shadowed inherited flags, and preserve source-attested hidden deprecated flags accepted by help-only probes.
- Expand Docker CLI 27.5.1 to 193 explicit prefixes using tagged generated documentation and source registrations, excluding four Buildx-forwarded paths; expand Compose 2.39.4 to 76 prefixes, covering all 37 advertised leaves in both invocation forms plus a verified alias. Add 988 per-entry spellings and preserve prefix-local and payload boundaries.
- Add independent Docker Buildx 0.20.1 coverage: 19 advertised leaves, callable history inspect, two command aliases and four Docker-forwarded paths (26 entries, 494 option spellings). Include hidden valid compatibility flags, separate Docker root routing and a version-specific playground sample.
- Expand Git 2.56.1 from 39 to 152 explicit prefixes (1,606 added spellings), including config, refs, reflog, notes, maintenance, worktree, remote, bundle, sparse-checkout and plumbing commands. Verify parent-local options, optional arity, and stop-at-positional/forwarded revision boundaries. Secondary revision/diff parsers remain separate.
- Add Git 2.56.1 log/show/diff secondary revision and diff parser inventories (789 additional valid spellings after removing the broken negation). Explicit no-index mode uses its verified subset; support numeric counts, attached optional short options, end-of-options and bounded literal Git revision references without admitting shell expansions.
- Audit all 154 advertised Git command names separately from 19 guide names; add 22 checked prefixes and 469 option spellings across 17 previously uncovered command families. Capture native help only, with bounded forwarding and shared diff callback exclusions.
- Add Git bisect start/terms/run and parent plus update-index (72 option spellings), including the exact multi-word cacheinfo callback and terminal/opaque argument boundaries.
- Add legacy Git config and all eleven submodule subcommands plus default status (162 per-entry option spellings), distinguish old and modern config syntax, and preserve shell-wrapper prefix and positional command boundaries.
- Add Git rev-list, stash list/show and reflog [show] (1,274 per-entry spellings). Verify the rev-list subset with isolated per-spelling probes, preserve attached-only stash show forwarding, and flag the help-advertised `--no-ignore-matching-lines` callback abort across the affected revision scopes.
- Capture exact upstream source registries and SHA-verified binary/distribution help without running documentation examples. Add explicit scoped globals, aliases, conservative payload boundaries, Go single-dash word flags, and npm 12 strict abbreviated/multi-hyphen flag behavior.
- Optimize identical sibling routing scopes: one parse and direct prefix lookup instead of per-leaf scans, with the old resolver retained for heterogeneous scopes. Verify matching output and a targeted 500-record AWS benchmark.
- Add compact, filtered CLI and MCP preset inventories so agents can discover relevant versions without loading thousands of unrelated command names; preserve the no-argument full inventory response.
- Recognize Microsoft Learn Azure CLI/PowerShell fence labels and bounded initial literal scalar bindings in structured mode, preserving source coordinates and skipping unresolved dynamic syntax. Six-page documentation smoke: 0 to 20 checked records.
- Add reconciled audit diagnostics for ignored and uncatalogued records, matched-record stop reasons, and separate extraction events, with bounded source locations and unchanged coverage gates and finding fingerprints.
- Share the same in-memory coverage inspection with all three MCP lint tools and the browser playground; surface bounded reason/location data without additional command text, preserve older playground engines, and add verified invocation/usage samples for every new preset.
- Add opt-in single-file JSON coverage diagnostics without altering default CLI output; VS Code extension 0.4.0 surfaces them for saved local files, clears stale state on edits/config changes, and retains legacy 1.4.0 lint support.
- Add pnpm 12.30.1 native help, source-attested bare settings, version-specific strict long flags and script payload boundaries. Replay the six pinned pnpm documents from the public benchmark against both versions.
- Recognize explicitly introduced, single-command AWS CLI RST examples in structured mode with an explicit AWS catalog. Preserve original coordinates and exclude output, ambiguous literal blocks, shell compounds and Windows continuations; seven upstream files replay at 0 to 38 checked records.
- Add opt-in Python AST source discovery for literal argparse groups, subcommands, aliases and option arity, plus Click decorator evidence; export only the narrow understood argparse subset as a source-hashed catalog and reject stale/altered snapshots during audit.
- Add read-only `discover` repository command inventory: observed literal executables and known prefixes, declared project binaries and package scripts, exact version candidates, uncovered scopes and bounded source locations. No project execution or catalog generation from undocumented arguments.
- Add read-only `suggest-presets` discovery from bounded, explicit project version declarations. Report exact catalog matches, conflicts, unavailable versions and existing configuration mismatches without executing tools or writing configuration.
- Add VS Code workspace catalog discovery with read-only evidence, explicit selection and confirmation before folder-scoped editor updates, stale evidence rechecks, and legacy CLI lint compatibility. Verify every packaged runtime JavaScript module in release preflight.
- Verify every new command prefix with a deliberately unknown flag, preserve existing tests, and record bounded public-document smoke evidence.

- Add Task 3.55.0 (67 default spellings, one explicit conditional experiment spelling with abstention and catalog-bound semantics). Add exact kind 0.33.0 (17 leaves, 138 option spellings, four new matched records in an explicitly marked development replay) and ripgrep 16.0.0 (194 spellings, five new relative to the prior version).
- Add isolated explicit document/fence/package-version target audit, version-bound baselines and SARIF/GitHub/Code Quality output; no project metadata selects a target silently. Candidate VS Code saved-file mode and text-only MCP target audit share explicit gates, including an abstention when no exact target is supported.
- Extend proof-limited source discovery for closed literal parser/import graphs, strict independently attested enum, required group, mutex and numeric contracts, and exact case-only/static correction previews. Dynamic graph evidence remains partial.
- Add literal Fish, CMD/batch and Zsh examples, explicit Dockerfile RUN parsing and optional conservative GitHub workflow YAML run parsing. No documented command executes.
- Add deterministic catalog inventories, official release metadata proposal and artifact-digest review, with separate pip 26.3.1 and Buildx 0.39.1 catalogs preserving old versions.
- Add a fixed independent 31-document/17-repository held-out benchmark and 53 independently adjudicated native spelling controls; the candidate checked all 53 and detected all 26 confirmed invalid controls without findings on 27 confirmed valid controls. These finite controls do not establish population accuracy.
- Add bounded audit-local identical-document caching, exact per-file baseline replay, aggregate analysis limits, and linear exact same-line diff previews. Real synthetic duplicate-file benchmark demonstrated approximately 10.7× ordinary and 6.4× target audit speedups with byte-identical reports; unique files received no benefit. No persistent cache.
- Add offline verified-wheel stable and candidate pilot controls. Release artifacts are version-bound and reproducibly checked before publication.

## 1.4.0

### Static checking
- Add opt-in usage mode for explicit bracketed CLI option declarations; preserve existing conservative and structured modes and exact source locations. Expose the mode in CLI, project config, GitHub Action, MCP and VS Code. Ambiguous or dynamic declarations remain outside scope.
- Document a reproducible Valar CLI regression using pinned source evidence. No example is executed.

### Adoption and integrations
- Add a portable, instructions-only Agent Skill and plugin compatible with Codex, Claude Code and Copilot CLI; no bundled executable or automatic installation.
- Add Reviewdog and GitLab CI templates, a configuration-gated external MegaLinter plugin, and a reproducible complementary-linter comparison. External integration acceptance is not implied by template availability.
- Improve first-use browser guidance, version-pinned CI starters, focused documentation guides and explicit pilot intake. The current public browser demo and independently reviewed CI adapters retain their verified 1.3.0 pins until separately upgraded.

### Packaging
- Include integration, skill and plugin source in the source distribution, validate release metadata, and test the candidate editor extension against the matching checkout.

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
