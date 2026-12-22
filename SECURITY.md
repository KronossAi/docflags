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
