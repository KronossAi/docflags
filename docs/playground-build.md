# Playground build

The web playground loads the exact, SHA-256 verified DocFlags wheel using Pyodide 0.27.7. It passes literal input to the Python engine as data; no shell commands, network uploads of input, or document persistence. It displays the installed version, all versioned presets, precise positions, optional parser policies, document format and version migration results.

## Build a local preview

```sh
python -m build --wheel --outdir /tmp/docflags-wheel
python tools/build_playground.py --wheel /tmp/docflags-wheel/docflags-1.4.0-py3-none-any.whl --output-dir /tmp/docflags-preview
```

Serve the preview directory over a suitable local development server. HTML, both JavaScript modules, local wheel and checksum config must all be present. Keep development wheels outside the published `docs/` directory; committed Pages assets contain the reviewed released wheel and its version-specific config. For release, generate reviewed `docs/playground-config.json` and the matching wheel under `docs/assets/`, or specify the exact verified PyPI file URL with `--wheel-url`. Confirm the engine version and checksum match the reviewed release before publishing the Pages build. Do not copy an old wheel into a new release. Optional real WebAssembly smoke test (requires npm and the local wheel):

```sh
npm install --prefix /tmp/docflags-pyodide --no-audit --no-fund --save-exact pyodide@0.27.7
node tests/playground/smoke.mjs /tmp/docflags-preview /tmp/docflags-pyodide/node_modules/pyodide
```

The smoke test checks invalid and valid flags, no match, original source positions, reStructuredText, payload boundaries, migration and tampered package rejection using the actual Python wheel in WebAssembly. A visual browser check against the published HTTPS Pages site remains part of release verification.

The playground also supports source-attested deprecation review, precise review coverage (distinct from generic catalog matches), and a bounded copyable static patch preview. On first load, a verified built-in example runs automatically. Choosing the corrected example runs a new static check. Explicit configuration changes preserve pasted content and invalidate old results. The starter CLI and CI snippets use only the selected preset and the reviewed published release; they never embed document contents. Run `node --test tests/playground/*.test.mjs` for control-wiring regressions; this is a DOM fixture, not a visual browser test. The actual engine is separately exercised using Pyodide WASM.

The release Pages directory includes a small factual `llms.txt`, canonical/social metadata and a one-page sitemap for discoverability. These are ordinary documentation/indexing aids; they cannot guarantee search ranking or model adoption. The browser independently checks wheel name, version, member set and decompression bounds before importing the SHA-256 verified engine. A valid checksum alone does not permit unsafe archive paths. The actual WASM smoke tests reject a crafted unsafe zip even if its supplied checksum matches.

The optional GitHub import requests one public default-branch README using the official unauthenticated API, checks byte count and Git blob identity, enforces response and input limits, and never follows response URLs or transmits editor contents. A chosen versioned preset is required; a zero match never produces a targeted starter. The generated workflow checks only the imported path and its workflow file, uses read-only permissions, and is manually copyable. Tests exercise failures and cancellation without contacting private repositories.

The candidate playground uses the same in-memory coverage inspection as repository audits and the MCP lint tools. It shows read/matched/ignored/uncatalogued counts, bounded sample line numbers and distinct parser-stop/extraction reasons. These diagnostics are cleared whenever the input or settings change and shown only for invocation and usage checks. Verified older wheels remain compatible without these additive diagnostics. Test every available built-in invocation and usage example with the candidate wheel before deployment.

On engines exposing the shared catalog merger, the optional **Audit more CLI tools together** panel adds versioned catalogs for invocation and bracketed usage checks. It uses a single parser pass across the merged scope, not a sum of independent audits. Duplicate families and overlapping prefixes are rejected; Docker and Compose may be combined. Migration/deprecation review temporarily pauses additional catalogs. Selection changes preserve the editor, invalidate results and cancel pending imports. The reviewed 1.4.0 release supports multi-catalog starter snippets; they repeat the CLI `--preset` argument and use a multiline action `preset` input. Unreleased catalogs never generate published-release snippets.

For engines that provide catalog diagnostics, the result panel separates matched records, distinct observed command prefixes, finding counts and parser outcomes by explicitly selected catalog. Zero matches for one selected catalog remain visible even if another catalog matched. Unmatched/ignored records stay in the overall diagnostics, since assigning them to a CLI version would be speculative. The published older wheel retains its existing results.

**Local report downloads.** After a successful check, download JSON (`docflags-playground-report/v1`) or Markdown. The report snapshots the verified engine version and wheel SHA-256, effective parser settings, selected catalog versions, source identity where applicable, counts, diagnostic details and up to 2,000 findings (the on-screen preview still shows 100). A truncation flag and total count make any omitted findings explicit. Downloading uses only a local Blob; no document text, project metadata contents or review patch are included. Findings retain option spellings and positions, so review before sharing. Imported README reports distinguish an edited copy from the original verified blob; zero matches and absent legacy coverage are documented, not reported as validation. Input/selection changes and failed checks invalidate the download. This independent browser report is not compatible with repository audit baselines.
