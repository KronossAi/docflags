# DocFlags integrations: pre-commit and VS Code

Both integrations call DocFlags with a saved, version-matched catalog. They read Markdown; they never run the commands inside it. Only use catalogs and help files that you trust.

## pre-commit

Add under the `repos:` key of `.pre-commit-config.yaml`:

```yaml
- repo: https://github.com/KronossAi/docflags
  rev: v1.1.1 # Pin to the reviewed full commit SHA for reproducible CI.
  hooks:
    - id: docflags
```

The hook expects `cli-help.json` in the repository root. To override that path, add `entry: docflags --catalog=docs/cli-help.json --` under the hook ID. Paths in the catalog are relative to the catalog itself. Run `pre-commit run docflags --all-files` to check the full set; `pre-commit install` enables it on commits. Files with no supported examples do not block unrelated Markdown changes. See the [pre-commit documentation](https://pre-commit.com/).

## VS Code prototype

Install DocFlags on the local extension host's PATH and verify `docflags --help` in a terminal. Open a trusted local workspace; put `cli-help.json` at its root or set `docflags.catalog` (workspace-relative). Use **DocFlags: Check Active Markdown File** after saving a Markdown file. Unknown options appear in **Problems** on the affected lines. Enable `docflags.checkOnSave` to run the check when a Markdown file is saved. No-match is not confirmation of full coverage.

This prototype is not published to the VS Code Marketplace. If you have the packaged `.vsix`, choose **Extensions: Install from VSIX…** in the Command Palette, or run `code --install-extension ./docflags-0.1.0.vsix` from the directory containing the package. The package does not bundle the CLI. To try it from this repository, run `code --extensionDevelopmentPath="$PWD/integrations/vscode" /path/to/your/project`. This opens an Extension Development Host. Run `node --test integrations/vscode/extension.test.js` to test the catalog path and diagnostic parser. The extension requires VS Code 1.85+ and does not run in untrusted or web-only workspaces.

Verified on Linux using official VS Code 1.106.3, the exact released VSIX 0.1.0, and DocFlags 1.1.1: [installed extension smoke test](https://github.com/KronossAi/docflags/actions/runs/51171256753). A trusted workspace produced the expected warning and a clean check; a restricted workspace did not activate the extension or launch the CLI. Windows/macOS have not been tested.
