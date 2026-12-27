# Security policy

## Reporting a vulnerability

Do not post exploit details, credentials, or private documents in public issues.
If GitHub shows **Report a vulnerability** under
[Security](https://github.com/KronossAi/docflags/security), use it to contact the
maintainer privately. If the private form is unavailable, open a public issue
asking for a private reporting channel without describing the vulnerability.
Include the affected DocFlags version, impact, and a minimal redacted
reproduction in the private report.

## Scope

Report unexpected command execution, unsafe handling of file paths or sensitive
data, and CI/MCP or extension behavior that violates the documented trust
boundaries. Ordinary incorrect findings belong in the public issue tracker.

Use catalogs from sources you trust: they refer to local help files; DocFlags
is not a filesystem sandbox. Run the editor extension only in trusted workspaces.
DocFlags does not execute examples extracted from Markdown. The optional MCP
server accepts bounded supplied Markdown/help text, rather than arbitrary commands.

## Workspace and resource boundaries

The composite GitHub Action confines explicit files, scan roots, catalog documents and their help snapshots, baselines, and report outputs to the checkout. Paths resolving outside through absolute references or symlinks are rejected; discovered symlinks are not followed. Maintainers should still use trusted, versioned help files and avoid running untrusted pull-request code or unsafe workflow permissions. The local CLI accepts an optional `--workspace-root` for the same confinement; without it, explicitly chosen local files remain supported.

Documentation and help text reads are capped at 16 MiB per file, catalogs at 4 MiB, baseline JSON at 32 MiB, project configuration at 256 KiB. Non-regular files, invalid UTF-8, paths with control characters, and duplicate JSON object keys are rejected rather than silently interpreted. Static checks do not expand shell expressions, execute examples, or fetch provenance URLs.


## Execution boundaries

Structured shell and PowerShell parsing operate on literal text; no variable or command substitution, process invocation, remote API contact, or interpretation of script bodies is performed from the document. Version migration and deprecation review are static; patch previews are never applied by DocFlags. The optional changed-document selector calls the local Git executable with fixed read-only arguments and disables external diff/text conversion, hooks and filesystem monitors; it does not fetch.

The local stdio MCP server operates only on literal supplied documentation/help and caps input and returned findings. The browser playground downloads a pinned Pyodide runtime and SHA-256 verified wheel but keeps document text in browser memory. The VS Code integration runs the installed CLI only in trusted workspaces, using argument arrays rather than a shell command string. Review the installed CLI and action commit before use.

The reproducible build helper is separate from the linter: use it only on a trusted, reviewed checkout and pinned build environment. Workspace confinement is a guardrail, not an operating-system sandbox against hostile concurrent writes. Do not run untrusted PR code with repository write tokens or deployment secrets.

Git changed-file discovery disables lazy fetch and all Git protocols, and kills a metadata process if its stdout/stderr exceeds the allowed bound. Reads verify regular files at descriptor level after nonblocking open where supported. Action reports require a relative, non-control-character output path with nonsymlink parents; exact-target hard-link creation refuses existing destinations, including a directory created while a scan was running.

For local worktree comparisons only, an isolated Git config query can read
the user's literal `core.autocrlf` preference from a regular file up to 1 MiB.
Includes are disabled. The diff process receives only the allowlisted value,
never the user configuration file. A repository setting takes precedence.

Document scanning caps line-index size at 200,000 logical lines, each pending logical command at 16,384 characters and its continuation accumulation at 512 physical lines. Overlong/ambiguous commands are skipped conservatively, with later explicit fences still eligible for checking. This prevents pathological multiline data or giant continuation chains from growing unbounded source mappings. The format-specific lexer also bounds tokens and container nesting.
