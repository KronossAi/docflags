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

## VS Code extension

Install the matching DocFlags CLI on the local extension host's PATH and verify `docflags --help` in a terminal. Open a trusted local workspace; set `docflags.presets` to explicit installed versioned preset names, or use `docflags.catalog` (workspace-relative). Use **DocFlags: Check Active Documentation File** after saving a Markdown, reStructuredText or AsciiDoc document. Unknown options appear in **Problems** at the precise source position if available. Enable `docflags.checkOnSave` to check supported documents on save. Optional structured shell mode, dedicated bracketed usage mode, strict option checks, prompt-only fences and simple opaque quoted variables are configurable. Choose usage mode only with a DocFlags CLI version supporting it. No-match is displayed separately from no findings. Extension 0.4.0 with CLI 1.5.0 shows checked/emitted counts in the status bar and reason counts with bounded sample lines via **DocFlags: Show Active File Coverage**. The released CLI 1.4.0 remains usable with findings and matched count only.

Use **DocFlags: Suggest Workspace Presets** with CLI 1.5.0 for a read-only report of declared versions. **DocFlags: Review and Apply Suggested Presets** lets you select exact matches and confirm the workspace-folder editor setting changes; unrelated presets are preserved and stale evidence aborts application. No shared project configuration is changed.

The extension does not bundle the CLI. To try the current source, run `code --extensionDevelopmentPath="$PWD/integrations/vscode" /path/to/your/project`. Use **Extensions: Install from VSIX…** for a reviewed packaged release. Run `node --test integrations/vscode/extension*.test.js` for helper tests and an integration harness that invokes the real CLI through a mock editor API. The extension requires VS Code 1.85+ and does not run in untrusted or web-only workspaces.

Verified previously on Linux using official VS Code 1.106.3, the exact released VSIX 0.1.0, and DocFlags 1.1.1: [installed extension smoke test](https://github.com/KronossAi/docflags/actions/runs/51171256753). A trusted workspace produced the expected warning and a clean check; a restricted workspace did not activate the extension or launch the CLI. Extension 0.2.0 has unit and real-CLI mock tests including precise ranges and a locally installed VSIX. A full host smoke test on this specific release is still required before Marketplace publication. Windows/macOS have not been tested.

### Shared project policy in pre-commit

If `.docflags.json` defines the versions, scopes and gates, choose the `docflags-project` hook instead of the legacy catalog-only hook. Pre-commit supplies staged filenames, and DocFlags checks only the intersection of those files and configured documentation scopes. Files outside policy do not trigger coverage gates. All options in the config, including baselines and strict rules, are preserved. For a strict minimum coverage gate across the entire project rather than the staged subset, also run `docflags check` in CI. The legacy `docflags` hook is still available and now confines input paths to the checkout.
