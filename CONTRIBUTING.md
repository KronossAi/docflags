# Contributing to DocFlags

Thanks for helping make CLI documentation reliable. Start with a reproducible problem, not a large generated change. An issue should include the minimal document, CLI/version, redacted captured help or tagged source, DocFlags command, expected finding and actual output. Never post credentials or private documentation.

## Development and review

Use Python 3.10 or later in a virtual environment:

```bash
python -m pip install -e '.[mcp]'
python -m unittest discover -s tests -v
python tools/evaluate_fixtures.py --fail-on-regression
node --test integrations/vscode/extension*.test.js tests/playground/ui.test.mjs
```

The full CI matrix tests Python 3.10, 3.12 and 3.14. For packaging, use the [reproducible build instructions](docs/reproducible-release.md); for the real browser Python runtime, use the [WASM smoke test](docs/playground-build.md). DOM wiring tests do not replace a real visual browser check.

## Adding or modifying a preset

- Use an explicit upstream CLI version and exact command prefix. Do not silently combine overlapping versions of the same command.
- Capture help from a trusted versioned binary, with official archive checksum where available. Inspect tagged source when help omits hidden aliases, option arity, inheritance or payload boundaries. Add links and hashes in `fixtures/presets/`; distinguish help capture, reconstructed evidence and source-backed registrations.
- Never execute commands extracted from documentation. For real public-document examples, record the pinned commit, avoid private data, and distinguish a genuine current defect from old-version examples or coverage gaps.
- Include both valid and intentionally invalid examples, plus a no-match or unsupported case. Update the [labeled regression corpus](fixtures/benchmark/cases.json) with independently justified expectations; avoid fitting labels to the current implementation.
- Keep semantic suggestions scoped to verified versions and exact commands; do not propose blind rewrites where the intended behavior is ambiguous.

Submit focused changes with tests and a clear explanation of impact. AI-assisted contributions are welcome when reviewed, tested and attributable to the contributor. Please do not file bulk automated promotional issues in other projects.

See [SECURITY.md](SECURITY.md) for private vulnerability reporting.
