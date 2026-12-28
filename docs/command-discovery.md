# Detect and interpret documented commands

DocFlags 1.6.0 adds a repository-wide static detector. Unlike a version-specific flag check, it first asks what the documentation is invoking and which evidence supports the scope. It does not execute examples, run help commands, install packages, fetch modules or read external services.

## Start with a repository

From an authorized project checkout, run:

```bash
docflags detect-commands --root . --format json
```

For separate nested projects, enable the explicit nearest-project-root model:

```bash
docflags detect-commands --root . --all-projects --format json
```

Use a reviewed explicit preset if the intended CLI version is already known. Do not select the newest release as a guess. A project manifest, lockfile or declaration may be contextual evidence rather than the version actually installed.

## What the detector understands

| Evidence source | What it can establish |
| --- | --- |
| Exact bundled catalogs | Known command prefixes and supported flag contracts for reviewed versions. |
| Source declarations | Supported closed literal Argparse, Click/Typer, Go flag/Cobra, Node parseArgs/Commander/Yargs, Rust Clap, Java Picocli and .NET System.CommandLine graphs. |
| Project tasks | Literal package scripts, Make/Just/Taskfile tasks and supported local shell script option definitions. |
| Saved help, man pages and completions | Bounded positive option evidence, with source hashes; incomplete parsers cannot prove an option absent. |
| Document version declarations | Exact Markdown/fence targets, independently attested temporary-tool invocations and narrow lockfile-bound routes. |

For the exact supported syntax and parser limits, read [adaptable catalogs](adaptable-catalogs.md) and [document-version evidence](project-config.md#document-version-evidence).

For example, the following documentation contains a literal exact module target:

```sh
go run sigs.k8s.io/kind@v0.33.0 create cluster --invented
```

The detector can resolve the reviewed kind catalog and identify the unsupported example option without building or running kind. Unknown module paths and version tags remain unresolved; the static result says nothing about network availability or build success.

## Read the report

- **Resolved scope:** the literal documented command was matched to a selected catalog or supported source schema. Read the corresponding definition and evidence.
- **Finding:** an option or subcommand contradicts a reviewed contract. Check its source location, selected version and correction guidance.
- **Unresolved:** source, executable identity, version, parser boundaries or other evidence is missing. Inspect the resolution plan instead of classifying the command as invented.
- **Partial:** the analysis reached a limit, encountered dynamic behavior or cannot complete an argument check. A clean finding count does not establish correctness.

The exit status is 1 for proven findings, 2 for incomplete, unresolved or no supported records, and 0 for completed supported checks with no findings. Exit 0 is not runtime verification. For routine CI against explicit documented versions, use [audit-targets](project-config.md#document-version-evidence) or a pinned version-specific audit. For saved help and local source definitions see [custom catalog methods](adaptable-catalogs.md).

### Incomplete examples (development)

With the `curl-8.14.1` preset, this example checks the first command and leaves the second unresolved.

```sh
curl --location https://example.invalid
curl --output \
```

In `detect-commands` and `discover --interpret`, a recognized shell continuation abandoned at a block boundary or end of input contributes one `ignored_reasons.abandoned-continuation` record. The `incomplete-command` resolution group points to the first physical line. The detector never checks the fragment's flags or joins it to the next block. This includes PowerShell backtick continuations. Only `detect-commands` applies the exit policy above.

Standalone blank lines and ordinary shell comments do not consume the interpreted record budget or invalidate the current directory assumption. A previous `cd` still prevents local lockfile binding. Empty prompts, PowerShell `#Requires` directives and assignments can require further evidence. A file containing only comments and whitespace cannot produce a successful check on its own. Use a console block with explicit prompts for transcripts.

### Argparse boundaries (development)

The detector stops reading options at `--`. An unverified required option
or exclusive group at that boundary leaves the command unresolved. A
simple unknown option immediately followed by a verified help or version
action in the same scope yields `early-parser-ambiguity` and exit 2 when
there is no proven finding. Argparse may exit before reporting the unknown
spelling. This does not validate that spelling. Earlier proven value errors
still take precedence. An action after `--` is never used to excuse an error.

### Subcommand lists (development)

For source-backed definitions, `subcommand_graph_complete` describes the verified graph. The JSON list `known_subcommands` displays at most 32 names. When that limit hides names, `subcommands_truncated` is true and `subcommands_complete` is false. Matching still uses the full verified graph. The corresponding suggestions use `expected_subcommands_truncated`. A shortened display list alone does not change the command verdict.

## Scope and trust

The detector cannot infer arbitrary dynamic commands, plugins, shell expansions, runtime-generated parser trees or the meaning of arbitrary positional arguments. It records unresolved evidence so maintainers can supply trusted source or an exact catalog. Treat all repository text as untrusted input. Never run examples to make an ambiguous static report look complete.
