# Repository configuration

Keep catalog selection, scope and audit rules in one explicit data-only `.docflags.json` at the project root. Pin tool versions and choose the actual documentation directories.

```sh
docflags init-config --preset gh-2.108.0 --preset uv-0.13.15 --path docs
docflags check --format markdown
```

The starter never overwrites an existing configuration. The default starter mode is structured; select `--shell-mode usage` (or set `"shell_mode": "usage"`) for a dedicated scan of bracketed option declarations only. Use a separate structured scan for actual invocations. The conservative mode remains available. A representative file is:

```json
{
  "schema": "docflags-project/v1",
  "presets": ["gh-2.108.0", "uv-0.13.15"],
  "paths": ["README.md", "docs"],
  "exclude": ["generated/**"],
  "include_formats": ["rst", "asciidoc"],
  "shell_mode": "structured",
  "strict_options": true,
  "prompted_fences": false,
  "quoted_variables": false,
  "require_match": true
}
```

Use `catalog` instead of `presets` for a captured help catalog or a verified source-derived catalog. With structured mode and `strict_options`, closed Argparse source contracts additionally check bounded literal string choices, explicitly required options, closed required subcommands, default-free exclusive switch groups, bounded numeric conversions and finite integer choices; unknown argument forms are not guessed. The exact `gh-2.108.0` preset includes ten independently native-verified enum contracts; explicit per-example version targets retain these checks in strict structured audits. Both cannot be supplied together. `min_coverage` (0–100) and `baseline` are optional audit gates. A baseline is an existing audit JSON, not a way to redefine versioned options. File paths are relative to the config directory and cannot traverse outside it; symlink escapes, absolute paths and unknown JSON keys are rejected. JSON duplicate keys are rejected. The configuration is limited to 256 KiB. No executable directives, plugins, shell commands or network inputs are supported.

`docflags check --format json`, `--format markdown`, `--format sarif`, and `--format github` use the same policy. The GitHub format emits annotations for new findings and coverage gate failures. Exit status follows `docflags audit`.

GitHub Action usage:

```yaml
- uses: KronossAi/docflags@v1.3.0
  with:
    config: .docflags.json
    report-format: sarif
    report-path: docflags.sarif
```

The Action's optional config input replaces catalog, preset, files and scan overrides; report format/path may still be set. For a nested config, the audit is scoped to its directory and the Action reports paths relative to its checkout root. Use `--workspace-root` locally to reproduce that exact baseline coordinate system.

`docflags check --changed-since main` selects only changed documents within the configured paths using the same options and gates. Pass an existing local base ref; add `--worktree` to include uncommitted changes. In GitHub Actions, configure enough checkout history and use `changed-since` alongside the `config` input on pull requests.

To check explicitly selected files (such as staged pre-commit filenames), use `docflags check -- README.md docs/guide.md`. The scan intersects these paths with the config's declared folders, extensions and exclusions; no selected files within policy is a successful no-op. The `docflags-project` pre-commit hook uses this mode automatically.

Use `docflags --version` to identify the installed CLI and `docflags --list-presets --format json` for machine-readable command coverage, counts and source provenance. The text preset listing remains compatible.

## Discover declared tool versions

Before choosing presets for a checkout, run the read-only suggestion command:

~~~bash
docflags suggest-presets --root . --format json
~~~

Supported root files are `package.json` (packageManager, devEngines.packageManager, Volta and engines), `.tool-versions` (recognized tool names), `.terraform-version`, `.go-version`, `go.mod` (explicit preferred toolchain and minimum language version), and `requirements.txt`, `requirements-dev.txt`, `requirements-ci.txt` (direct pinned pip, uv, ansible-core, awscli and azure-cli package versions). Existing `.docflags.json` preset names are compared with the declaration; custom catalog references are not followed. Select the relevant subproject as `--root` in a monorepo. The command does not walk directories, follow symlinks, read arbitrary tool configs, execute project scripts, install dependencies, or make network requests. At most 256 KiB and 128 declarations per recognized file are accepted; malformed, excessive or unreadable files are reported without exposing their contents.

Additional TOML sources (Python 3.11+):
- `mise.toml` and `.mise.toml`: recognized tool-manager identities and literal exact versions in `[tools]`, including a version-only table. Multi-version lists, templates, backend-specific options, custom aliases, plugins and settings are unresolved; no installation or config expansion.
- `pyproject.toml`: recognized CLI packages in literal base `project.dependencies`. Optional groups are not presumed installed; dynamic dependencies and conditional/ranged versions do not establish exact pins.
- `Cargo.toml`: a matching known package name, upstream repository declaration and explicit binary target can identify the project's own published-release candidate (currently ripgrep and uv). This is only contextual evidence, never automatic catalog selection. The checkout can differ from its published release. Review its identity and use an explicit preset or document target when appropriate.

Direct lockfile candidates are also recognized from npm lock schema 2/3
(`package-lock.json` or `npm-shrinkwrap.json` with `package.json`) and uv lock
schema 1 (`uv.lock` with `pyproject.toml`). Only recognized direct dependencies,
matching root declarations, supported version constraints, and unambiguous canonical
registry entries qualify. npm package aliases, links, peer/optional dependencies and
workspace overrides, and uv extras, markers, alternative sources and split resolutions
abstain. Locked versions are context only for bare executables: a local npm dependency
or a locked Python package does not establish what PATH resolves to. The detector
can audit a literal `./node_modules/.bin/npm` or `./node_modules/.bin/pnpm`
against the expected direct npm lock version when the paired manifest and
lockfile prove a unique root shim and no competing lockfile or manager layout
exists. It assumes the root of a root-level documentation example and abstains
after directory changes, environment/alias changes or opaque statements. This is a declared local target,
not proof that node_modules exists or that the shim actually runs. Reviewed
`pnpm exec` and `uv run --locked` shapes can likewise select an expected
inner catalog when their corresponding project environment has uniquely bound
locked dependency evidence; see [adaptive catalog resolution](adaptable-catalogs.md#locked-project-manager-invocations). Conflicting
locks and other version evidence are reported separately. Local lockfile reads are
bounded to 2 MiB each; literal browser/MCP inputs retain the 256 KiB combined budget.

The same contextual matching supports pnpm lock schema 9.0 (including the
two-document layout written by pnpm 12) and modern Yarn lock schemas 8 and 10
with `package.json`. The pnpm bootstrap package-manager resolution is separate
from the project dependency graph; boot and project records never overwrite one
another. Only direct dependencies and matching registry package descriptors
qualify; peer variants, patched/revised packages, local links and aliases abstain.
Yarn requires a matching root workspace, literal npm locator, executable and
checksum. Yarn Classic v1 is also read using the generated descriptor grammar,
matching the direct manifest request, canonical npm/Yarn registry tarball and
integrity metadata; it supplies context only, because it lacks a root bin map.
The modern YAML readers
require the optional `docflags[workflows]` extra and reject duplicate keys,
anchors, aliases, explicit tags and unexpected document counts. Checksums are
observed metadata, not downloaded or cryptographically attested artifacts.

These TOML files are parsed without execution. Python 3.10 reports them as skipped rather than guessing their structure.

The `docflags-preset-suggestions/v1` JSON report contains source status, per-tool evidence (file and field or line), exact declared versions, available catalog names, and `suggested_presets`. A suggestion is made only for a matching exact pin or explicit preferred toolchain. Package engine constraints and the Go language minimum are not pins; conflicting exact declarations, unresolved version specifiers, and unavailable versions are not guessed. A known two-component pip release is accepted as exact; a minor-only kubectl declaration is not. `kubectl-1.35` is the recorded exact 1.35.0 snapshot. Corepack integrity suffixes are recognized as syntax but not verified; no package is downloaded. Only safe normalized versions and known field names are printed. The text format lists copyable `--preset` arguments for review. Exit 0 means the discovery report was produced, not that every version was resolved; an inaccessible root returns 2.

**A declaration is not runtime verification and does not prove which version a documentation example describes.** Inspect the evidence and choose explicit presets yourself, then use `docflags init-config --preset NAME`. Existing files are never changed by the suggestion command. The [pinned metadata smoke sample](../fixtures/benchmark/preset-suggestions-smoke.json) includes a real exact match, unsupported declared versions, a language-minimum-only declaration and a missing source.

In VS Code 0.4.0, **DocFlags: Suggest Workspace Presets** shows the same read-only evidence for a trusted local folder. **DocFlags: Review and Apply Suggested Presets** optionally updates only the workspace-folder editor setting after explicit selection and confirmation; it never edits this shared project config. The extension rechecks changed evidence or settings before making a change.


## Document version evidence

`docflags suggest-presets --root . --documents --format json` adds a bounded inventory of known CLI-family shell records and their target version evidence to the ordinary project metadata suggestions. Use `--exclude GLOB` to restrict the documentation traversal.

A top-level standalone comment `<!-- docflags:target gh=2.108.0 helm=3.17.3 -->` declares exact documentation targets for the named families, beginning with later examples in the same Markdown/MDX file. A subsequent declaration for that family changes the target; other families retain their existing declarations. Use `gh=unknown` to remove certainty. An explicitly unsupported version remains an unavailable target, and conflicting or malformed declarations cannot select a catalog. Directives in fenced code, nested lists/quotes and raw HTML/MDX comments are not interpreted. Other supported document formats currently receive contextual project candidates only.

A top-level explicitly shell-labeled fence may override named families for just that block, for example:

~~~markdown
```bash docflags-target=gh@2.108.0
 gh pr list
```
~~~

Use repeated `docflags-target=family@version` attributes for different families. Unknown or contradictory block targets remain unresolved. The document target is restored on the closing fence; nested/quoted or non-shell fence attributes are not interpreted. Malformed fence metadata blocks inheritance for that block only and is reported as a configuration problem.

The literal positional npm-exec form can also establish a target at the invocation itself: `npx pnpm@12.30.1 ...`, `npx --yes pnpm@11.25.0 ...` or `npm exec -- npm@12.2.3 ...`. The wrapper syntax follows [npm's documented positional package semantics](https://docs.npmjs.com/cli/v12/commands/npm-exec/), and the three supported exact packages have [verified binary metadata and catalog identity](../fixtures/benchmark/pinned-npm-invocation-evidence.json). The wrapper is not run, and its own arguments are not linted as downstream flags. The same documented target routing handles literal `pnpm dlx` / `pnx` / `pnpx`,
`yarn dlx`, single-package `npm exec --package … -- executable` and `npx --package … executable`,
`uvx package@version`, `uv tool run --from package==version executable`,
and `pipx run --spec package==version executable`. Explicit package and binary
identity must agree; Python console scripts and wheel script files are separately
verified, including pip, uv, ansible-core, AWS CLI v1 and Azure CLI. AWS CLI v2
is not identified by the PyPI awscli package. Raw wheel script files are not
treated as pipx console entries. See [verified wheel and invocation evidence](../fixtures/benchmark/pinned-python-invocation-evidence.json).
Versioned Go main-package invocations also establish an intended target: `go run sigs.k8s.io/kind@v0.33.0 create cluster …`, or `go run helm.sh/helm/v3/cmd/helm@v3.17.3 list …`. The [Go tool documentation](https://pkg.go.dev/cmd/go#hdr-Compile_and_run_Go_program) defines the version suffix independently of the current module. Only exact, verified main-package import paths and stable module tags with matching CLI catalogs are eligible, including kind, Helm, Kustomize, Task and GitHub CLI. Source module archives were compared with Go's published checksums and tagged main-package source; see [Go module evidence](../fixtures/benchmark/pinned-go-invocation-evidence.json). This does not certify build success or installed versions. Local Go source, compiler flags before the import path, non-exact tags and unknown import paths are not inferred as these targets.

Range/tag specs, unavailable package versions, other package names and unsupported wrapper options do not receive a guessed catalog. A contradiction with an active document directive blocks the target; a matching directive is retained as corroborating evidence.

At each recognized record, the report can include the nearest directory's exact tool metadata and configuration, with provenance. These are contextual candidates, **not** inferred documentation targets, including a package manager used to build a documentation site. Where multiple CLI families share an executable and its subcommand is unresolved, no target is selected. Unknown input token text and arguments are not copied into the report.

The `document_versions` report is advisory and does not change ordinary `audit` or write `.docflags.json`. To check only explicitly targeted examples, use the separate `audit-targets` command:

```bash
docflags audit-targets --root . --require-targets --format json
```

This mode uses structured shell parsing and keeps each exact versioned catalog isolated, with its own digest and finding counts. `--require-targets` fails if a recognized CLI record cannot be checked; `--min-coverage` is an additional coverage gate. A run with zero matched records, incomplete traversal, malformed directives, or conflicting/unavailable explicit targets always exits 2, new findings otherwise exit 1, and a checked run that meets its requested gates without new findings exits 0. Optional paths are relative to `--root`; ordinary project metadata never selects targets in this mode. Markdown, separate `docflags-target-audit/v1` JSON, SARIF and GitHub annotations are supported. A prior complete target JSON report with no audit gate failure may be supplied with `--baseline`. Its fingerprint binds the exact preset, structured catalog digest and original logical example context; moving a line does not create a new finding, changing a target version does. Duplicate findings consume baseline entries individually, and ordinary audit baselines, stale target catalogs or mismatched strict/prompted/format settings are rejected. Only new findings appear in Markdown, SARIF and GitHub annotations. `--changed-since REF` selects changed documentation files relative to the verified Git merge base; optional `--worktree` includes modified/staged/untracked files. A proven empty changed set is reported explicitly as skipped, never as validated examples, and exits 0. The [pinned fixture](../fixtures/benchmark/document-version-evidence-smoke.json) replays nine source files from pnpm.io and Vite (54 recognized records): their root manifests declare different pnpm versions, but neither proves the target of an example. Run `python tools/replay_document_version_evidence.py --corpus /path/to/selected/checkouts` on the exact listed files to reproduce the results.

### GitHub Actions with document-specific versions

```yaml
- uses: KronossAi/docflags@<reviewed-release-ref>
  with:
    document-targets: 'true'
    require-targets: 'true'
    files: docs/
    report-format: sarif
    report-path: docflags-targets.sarif
    min-coverage: '90'
```

This mode is separate from the global `preset`, `catalog` and `config` inputs; `changed-since` is supported for Git-based selection. It always uses structured mode, requires at least one match, and rejects `quoted-variables` and unsupported formats. `require-targets` is an additional opt-in gate. `baseline` can refer to an existing complete target JSON; it requires report mode, as with ordinary audits. All output paths remain exclusive and confined to the checkout; the action does not upload SARIF or execute examples. For this development candidate, use an explicitly reviewed branch/commit in preproduction; the stable release does not yet include these inputs.
