# DocFlags for VS Code

**Catch stale command-line flags while writing documentation.**

DocFlags checks Markdown, reStructuredText and AsciiDoc shell examples against explicitly selected CLI versions. Findings appear in the Problems panel, with physical flag locations where available. It never executes documented commands.

[Try DocFlags in your browser](https://kronossai.github.io/docflags/) · [Project documentation](https://github.com/KronossAi/docflags) · [Install the CLI](https://pypi.org/project/docflags/)

> Extension 0.5.0 pairs with DocFlags 1.6.0 for expanded catalogs and literal package-version routing. CLI 1.5.0 still supports detailed coverage and explicit document targets; 1.4.0 supports legacy checks. The editor does not install or upgrade the CLI. Marketplace and CLI publication are independent.

## Get started in three steps

1. Install the matching DocFlags CLI separately and check that `docflags --help` works from the local extension host's PATH.
2. Open a trusted local folder. Set `docflags.presets` to explicit installed catalog names (for example `gh-2.108.0` and `uv-0.13.15`), or leave it empty to use a workspace-relative `docflags.catalog` (default `cli-help.json`).
3. Save a Markdown, reStructuredText, or AsciiDoc document, then run **DocFlags: Check Active Documentation File**. Optional: enable `docflags.checkOnSave`.

Settings include structured, conservative or opt-in bracketed usage mode, optional strict option checks, prompt-only unlabelled Markdown fences, and opaque simple quoted variables (structured only). In structured mode the Problems panel underlines the physical flagged option when source coordinates are available. No matched examples is reported separately from no findings. The active file status bar shows checked versus emitted records. Click it or run **DocFlags: Show Active File Coverage** to inspect ignored/uncatalogued reasons, matched-record outcomes, excluded extraction events and up to three sample lines per reason in the output channel. Newer engines also show checked records, findings, distinct prefixes and parser outcomes separately for each selected catalog; zero matches are explicitly not validation. Results clear on edits, setting changes or document close. The legacy 1.4.0 engine still returns findings and a matched count without pretending detailed coverage is available.

Requires VS Code 1.85+ and a trusted local workspace with the matching CLI; untrusted and web workspaces are not supported. The extension confines input paths to the workspace and invokes the CLI without shell evaluation. No findings does not mean every command was checked.

[Source and setup guide](https://github.com/KronossAi/docflags/blob/main/docs/integrations.md)

### Discover the project's declared CLI versions

With DocFlags CLI 1.5.0 or later, run **DocFlags: Suggest Workspace Presets**. The extension inspects the active trusted local workspace folder (or asks which folder to inspect) using the engine's read-only project metadata discovery. The DocFlags output channel lists exact catalog candidates, original evidence fields or line numbers, conflicts, unavailable versions, and any project config mismatch. A declared build-tool version is not proof of the CLI version a documentation example describes.

To change editor settings explicitly, run **DocFlags: Review and Apply Suggested Presets**. Select only the exact catalogs you want, then review the old and new list in a separate confirmation. The extension rechecks the evidence and settings before applying the selection, replaces only the selected tool families, preserves unrelated presets, and writes the workspace-folder editor setting only. A nonempty preset list takes precedence over the editor's custom help catalog. The project's `.docflags.json` is never modified. No suggestions run on activation or save. CLI 1.4.0 retains ordinary checking; the new discovery commands report that a newer CLI is required.

### Check explicitly versioned examples in one document

Enable `docflags.documentTargets` with CLI 1.5.0 or later and structured mode. This opt-in replaces global presets and custom catalog selection for saved-file checks, including check-on-save. A Markdown directive such as `<!-- docflags:target gh=2.108.0 -->`, a shell fence attribute such as `docflags-target=gh@2.108.0`, or a supported literal exact package invocation (including versioned Go, npm/pnpm/Yarn and uv/pipx with engine 1.6.0) selects only that record's intended version. Multiple versions can coexist in one file. Unknown, unsupported or conflicting targets are not guessed. The Problems panel labels findings with the exact catalog; the status bar and coverage output distinguish checked, recognized but unchecked, ignored records and review gates. No target is inferred from project metadata, and the extension never falls back to a global preset if an older engine cannot perform this mode. Quoted-variable mode is not supported with document targets. Disable the setting to restore ordinary checking with CLI 1.4.0.
