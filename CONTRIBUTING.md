# Contributing to DocFlags

Use GitHub Issues for reproducible bugs and feature proposals. For parsing issues,
include a minimal Markdown example, the CLI name and exact version, a redacted
help snapshot, the command you used to run DocFlags, and expected vs. actual output.
Never post credentials or private documentation.

## Test changes

Use Python 3.10 or later. Run `python -m unittest discover -s tests -v` from the
repository root. To exercise the MCP integration, install with
`python -m pip install -e '.[mcp]'` before running the suite. For editor changes
run `node --test integrations/vscode/extension.test.js`.

Add a regression test for behavior changes; do not make tests execute examples
extracted from Markdown. New fixtures should record provenance and clearly
identify reconstructed samples. Explain the problem and the expected behavior
in your pull request. AI-assisted contributions are welcome when reviewed,
tested and attributable to the contributor.

See [SECURITY.md](SECURITY.md) for security reports.
