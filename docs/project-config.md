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

Use `catalog` instead of `presets` for a captured help catalog. Both cannot be supplied together. `min_coverage` (0–100) and `baseline` are optional audit gates. A baseline is an existing audit JSON, not a way to redefine versioned options. File paths are relative to the config directory and cannot traverse outside it; symlink escapes, absolute paths and unknown JSON keys are rejected. JSON duplicate keys are rejected. The configuration is limited to 256 KiB. No executable directives, plugins, shell commands or network inputs are supported.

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
