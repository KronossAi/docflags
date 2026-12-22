# DocFlags for VS Code

Preview extension: report unknown long CLI options in Markdown shell examples in the **Problems** panel. DocFlags checks the example text against saved help; it never runs the examples.

1. Install the DocFlags CLI separately and check that `docflags --help` works from the local extension host's PATH.
2. Open a trusted local folder with a version-matched catalog at `cli-help.json`, or set `docflags.catalog` to a workspace-relative path.
3. Save a Markdown file, then run **DocFlags: Check Active Markdown File**. Optional: enable `docflags.checkOnSave`.

Requires VS Code 1.85+. Untrusted and web workspaces are not supported. No result does not mean every command was checked. This extension is not listed on the VS Code Marketplace.

[Source and setup guide](https://github.com/KronossAi/docflags/blob/main/docs/integrations.md)
