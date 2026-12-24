# MegaLinter plugin for DocFlags (0.1.0)

This external plugin checks documented CLI examples against versioned help catalogs with DocFlags 1.3.0. It reads examples as text, never executes them. The plugin is independently maintained by KronossAi and not affiliated with MegaLinter.

## Enable

Docker integration targets MegaLinter v10.2.0. Add the following to your existing .mega-linter.yml, replacing main with the reviewed commit SHA of this descriptor when pinning it for CI:

```yaml
PLUGINS:
  - https://raw.githubusercontent.com/KronossAi/docflags/main/mega-linter-plugin-docflags/docflags.megalinter-descriptor.yml
ENABLE_LINTERS:
  - DOCFLAGS_DOCFLAGS
VALIDATE_ALL_CODEBASE: true
```

If ENABLE_LINTERS is already present, append DOCFLAGS_DOCFLAGS rather than replacing your existing list.

Commit a versioned .docflags.json in the repository root. For example, generate one using the actual CLI you document:

```bash
pip install docflags==1.3.0
docflags init-config --preset helm-3.17.3 --path docs
docflags check
```

DocFlags defines the scope and exclusions using project configuration. MegaLinter project mode intentionally audits all policy-selected files, independent of MegaLinter's PR file filters. The default "require_match": true requires at least one supported command per audit, not complete catalog coverage. Use "min_coverage": 90 to require a 90% coverage threshold, or explicitly set "require_match": false if an unmatched-only project is acceptable. With no configuration file MegaLinter skips DocFlags, even if the linter is enabled. Commit .docflags.json at the repository root; if the file is present but invalid, the lint run fails. Running `docflags check` directly without a configuration still produces a nonzero configuration error. A passing result means no new findings for the checked scope, not that every command in the repository is validated. The Markdown report includes checked, uncatalogued and ignored records; MegaLinter's error count is the number of new findings (fallback 1 for a nonzero config/coverage-only error).

The Docker installation runs a single restricted RUN command, installs only the universal DocFlags wheel pinned by SHA-256, and uses an isolated Python environment. The native installation specification pins the same version via pip and requires Python 3.10 or later. It declares the five platforms supported by MegaLinter's native installer based on the portable Python wheel; end-to-end native MegaLinter execution on those platforms has not been verified. No extra service/account needed. External plugins require trusting the plugin author and reviewed descriptor.

When opting into MegaLinter SARIF reports (`SARIF_REPORTER: true`), DocFlags emits SARIF 2.1.0, including source file and line locations for new findings. Its SARIF finding level is warning, while nonzero DocFlags exit status still fails the lint run.

## Local/container acceptance checks

Run tests/test-plugin.sh from this directory on a machine with Docker. It runs the real MegaLinter v10.2.0 image against six synthetic project cases (including missing and invalid configuration) plus a SARIF finding case, checking plugin initialization, CLI summary/exit codes and the generated SARIF file. It does not execute any commands appearing in documentation.

```bash
bash tests/test-plugin.sh
```

The CI workflow runs the same test. The descriptor follows the current MegaLinter descriptor schema, which adds native installation metadata beyond the older v10.2.0 schema.
