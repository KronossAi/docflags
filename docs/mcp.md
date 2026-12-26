# DocFlags MCP: check Markdown CLI snippets from an AI client

DocFlags can run as a **local stdio MCP server**. It finds stale long options in fenced shell examples by comparing them against captured, versioned CLI help. It does not execute the commands, read arbitrary paths, open URLs or transmit the inputs. Your MCP client controls what inputs it sends and may keep its own logs.

## Install from a checkout

```bash
python -m pip install '.[mcp]'
```

Set your MCP client's local command to the **absolute path** of the installed `docflags-mcp` executable (e.g. `.venv/bin/docflags-mcp` or `.venv\Scripts\docflags-mcp.exe`). No arguments or environment secrets. Alternatively, use the venv's Python executable and args `["-m", "docflags_mcp"]`. The process waits for MCP protocol messages on stdin; launch with an MCP client instead of pasting Markdown into the terminal.

For 1.5.0, once the package is available on PyPI, the portable launch command is:

```bash
uvx --from 'docflags[mcp]==1.5.0' docflags --mcp
```

## Tool: lint_markdown

The tool accepts two arguments: `markdown` (the complete text containing fenced examples) and `help_snapshots` (literal command prefix → captured help text). Here's a minimal tool payload:

```json
{"markdown":"~~~bash\ngh ruleset view --no-parents\n~~~","help_snapshots":{"gh ruleset view":"FLAGS\n  --parents    Include parent rulesets"}}
```

Expected finding: line 2, unknown flag `--no-parents`, suggested fix `--parents=false`. A suggestion is not proof of semantic correctness. Check the actual release docs before editing.

Use snapshots captured from a trusted CLI at the version your documentation targets. Complex shell syntax and commands outside the catalog are skipped. The result reports `matched_examples`, `finding_count`, `findings`, and `truncated`. **Zero matches does not mean the docs are valid.** Input limits: Markdown 64,000 characters, 1–8 snapshots, 24,000 characters per snapshot and 96,000 combined, 2,000 characters per line. The report returns at most the first 100 findings.

All three lint tools also return additive `coverage` and `coverage_diagnostics`
objects. For example, a document with one supported invocation, an unknown
executable and an unresolved variable can report three emitted records, one
checked, one uncatalogued, one ignored, and zero findings. That is not a clean
audit of all examples. The exact counts are independent of the 100-finding
display cap. `record_reasons` explains ignored/uncatalogued records;
`check_outcomes` distinguishes reaching the parser end from an early stop or
payload boundary; `scope_events` separately counts selected extraction events.
`sample_lines` provides at most three original line numbers per reason without
returning document text, values or unknown executable names. These fields use
the same static parser and counting rules as [repository audit](audit.md).
Migration and deprecation tools retain their own narrower coverage semantics. The document lint tool recognizes the narrow AWS RST literal-example convention when structured mode and an explicitly selected AWS preset are used. See [supported document formats](document-formats.md).

## Use built-in presets

Call `list_presets` with no arguments to get a structured object of the form
`{"presets":[{"name":"helm-3.17.3","commands":["helm list"],"command_count":1}]}`. The actual result
lists all bundled versions and their exact command prefixes. For a compact overview, call
`list_presets` with `{"include_commands":false}`. To avoid returning thousands of unrelated names,
filter an exact preset (`{"preset_name":"awscli-2.44.8","command_prefix":"aws s3"}`) or
a literal command word prefix across versions. `command_count` counts matching prefixes even
when the detailed list is omitted.

Pass an explicit list of versioned names to `lint_markdown_with_presets` instead
of pasting help. Choose the versions your documentation actually targets; the
tool does not infer a version from example text. Example payload:

```json
{"markdown":"~~~bash\ngh ruleset view --no-parents\nhelm list --all-namespace\n~~~","presets":["gh-2.46.0","helm-3.17.3"]}
```

This checks both catalogued commands and returns the same report schema and
Markdown/result limits as `lint_markdown`. Unknown presets and command-prefix
overlap between selected versions produce an error. For another version or an
uncatalogued command, pass captured help to `lint_markdown` instead. The three lint tools accept optional `shell_mode: "structured"` for supported simple command chains and pipelines or `shell_mode: "usage"` for bracketed option declarations only. Use a separate invocation-mode scan for actual commands. The default is conservative. Neither tool executes examples, opens files or makes network calls.

## Tool: suggest_presets_from_metadata

Provide literal contents of selected, authorized version declarations (not
paths or URLs). For example:

```json
{"metadata":{"package.json":"{\"packageManager\":\"pnpm@12.30.1\"}",".tool-versions":"aws-cli 2.44.8\n"}}
```

The suggested presets are `awscli-2.44.8` and `pnpm-12.30.1`. The report uses
the same version-declaration parser and schema as `docflags suggest-presets`.
It explains the evidence, conflicts, unavailable versions and existing
configured mismatches. Review the suggestions and the documentation target
before passing them to a lint tool. No settings are changed automatically.

Allowed filenames are `package.json`, `.tool-versions`,
`.terraform-version`, `.go-version`, `go.mod`, `requirements.txt`,
`requirements-dev.txt`, `requirements-ci.txt`, `.docflags.json`,
`mise.toml`, `.mise.toml`, `pyproject.toml` and `Cargo.toml`. TOML parsing uses
the Python 3.11+ standard library; on earlier versions these inputs abstain.
Own package releases remain contextual, not selected presets. For lockfile context,
include `package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml` or
`yarn.lock` (Classic or modern) with `package.json` (modern YAML requires the workflows extra), or
`uv.lock` with `pyproject.toml`. A lockfile alone does not establish a direct
dependency or an active executable.
Send only necessary metadata; omit unrelated confidential fields. Combined
UTF-8 input is capped at 256 KiB and each file at 128 declarations.
Unsupported names or oversized inputs are rejected; malformed documents
are reported as skipped. The server never opens these files, resolves paths,
runs commands or makes network calls. Client logging is outside its control.

## Tool: audit_document_targets (1.5.0)

Supply literal Markdown containing explicit document or fence targets, or a supported literal exact npm/pnpm/Yarn/uv/pipx/Go package invocation. For example:

```json
{"document":"<!-- docflags:target gh=2.108.0 -->\n~~~sh\ngh pr list --reviewers\n~~~\n<!-- docflags:target gh=2.46.0 -->\n~~~sh\ngh pr list --docflags-absent\n~~~","document_format":"markdown","require_targets":true}
```

This selects two exact catalog versions independently, checks both records, and identifies the original physical locations and exact target identities. The text-only schema `docflags-target-text-audit/v1` reports total findings, up to 100 returned findings, catalog digests, checked and recognized-but-unchecked records, reasons and explicit gate failures. Optional `strict_options` and `prompted_fences` apply to structured checks; no global preset or project-metadata fallback is available. The tool accepts `markdown`, `rst` and `asciidoc` (only explicit supported evidence is used), reads no files, performs no network calls, runs no CLI examples and never changes configuration. The usual 64,000-character/2,000-character-per-line input bounds apply. File-based baselines are only supported by the CLI audit-targets interface; no findings are silently suppressed by this tool.

## Maintainers: registry listing is not automatic

The repository's `server.json` is a draft until the referenced PyPI release exists and the launch command and manifest have been verified. See the [official MCP Registry package-type documentation](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/package-types.mdx). The package's published README must carry the exact ownership marker `mcp-name: io.github.KronossAi/docflags`; authorize that namespace before publishing the registry entry. The listing makes the server discoverable to registry consumers; it does not install it or enable it in anyone else's assistant.

Use `review_deprecated_options` with literal `document`, `document_format` (`markdown`, `rst`, `asciidoc`) and explicit `presets` to identify known, version-attested deprecated-but-valid options. It returns precise source ranges and strictly limited preview replacements where appropriate, never writes or runs commands, and caps returned findings. `reviewed_examples` counts only commands with attested deprecation rules, while `matched_examples` counts the broader catalog. Zero reviewed examples is not a clean review.

## Experimental desktop MCP bundle

For distributors, stage an MCPB UV-runtime extension from the **exact reviewed DocFlags wheel**, then validate and pack it with the official MCPB CLI:

```bash
python tools/build_mcpb.py --wheel dist/docflags-VERSION-py3-none-any.whl --output-dir mcpb-stage
npx --yes --package @anthropic-ai/mcpb@2.1.2 mcpb validate mcpb-stage/manifest.json
npx --yes --package @anthropic-ai/mcpb@2.1.2 mcpb pack mcpb-stage DocFlags-VERSION.mcpb
```

Replace `VERSION` with the actual distribution version. The staged source modules are byte-for-byte copies of the verified wheel; provenance records each module hash. The manifest declares a local UV-managed process and the exact declared read-only tool inventory (eight in candidate 1.5.0), with no secrets or user configuration. Dependencies are managed by the host rather than bundling a virtual environment. The bundle format and local stdio launch have been tested, but installation/operation in the actual Claude Desktop GUI is experimental and not claimed to be verified across platforms. See the [official MCPB UV runtime example](https://github.com/modelcontextprotocol/mcpb/tree/main/examples/hello-world-uv).

On newer engines, `coverage_diagnostics.catalogs` includes the same exact-owner catalog breakdown as the CLI: matched records, distinct matched prefixes, records with findings, total findings and parser outcomes (before the response's 100-finding display limit). Selected catalogs with zero matches are included; custom catalogs use a null preset. Unmatched and ignored records remain unattributed.
