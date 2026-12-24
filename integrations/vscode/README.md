# DocFlags for VS Code

Report CLI documentation problems in the **Problems** panel. DocFlags checks text against captured versioned help; it never runs the examples. Extension 0.4.0 supports CLI 1.4.0; detailed coverage requires CLI 1.5.0. Choose only presets supported by the installed engine.

1. Install the matching DocFlags CLI separately and check that `docflags --help` works from the local extension host's PATH.
2. Open a trusted local folder. Set `docflags.presets` to explicit installed catalog names (for example `gh-2.108.0` and `uv-0.13.15`), or leave it empty to use a workspace-relative `docflags.catalog` (default `cli-help.json`).
3. Save a Markdown, reStructuredText, or AsciiDoc document, then run **DocFlags: Check Active Documentation File**. Optional: enable `docflags.checkOnSave`.

Settings include structured, conservative or opt-in bracketed usage mode, optional strict option checks, prompt-only unlabelled Markdown fences, and opaque simple quoted variables (structured only). In structured mode the Problems panel underlines the physical flagged option when source coordinates are available. No matched examples is reported separately from no findings. The active file status bar shows checked versus emitted records. Click it or run **DocFlags: Show Active File Coverage** to inspect ignored/uncatalogued reasons, matched-record outcomes, excluded extraction events and up to three sample lines per reason in the output channel. Results clear on edits, setting changes or document close. The legacy 1.4.0 engine still returns findings and a matched count without pretending detailed coverage is available.

Requires VS Code 1.85+ and a trusted local workspace with the matching CLI; untrusted and web workspaces are not supported. The extension confines input paths to the workspace and invokes the CLI without shell evaluation. No findings does not mean every command was checked.

[Source and setup guide](https://github.com/KronossAi/docflags/blob/main/docs/integrations.md)
