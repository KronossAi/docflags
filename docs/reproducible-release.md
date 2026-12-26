# Verify reproducible distributions

The release workflow builds twice with the reviewed, pinned build toolchain and a commit-derived `SOURCE_DATE_EPOCH`. Both wheels must be byte-identical. The source distributions are also normalized for tar member order, uid/gid, timestamps, modes and gzip timestamp; their file bytes and executable bits remain intact. The helper accepts only ordinary files and directories under one archive root, rejects unsafe members, and fails if the two normalized distributions differ.

From a reviewed checkout with the same build tools installed:

```bash
python -m pip install build==1.6.1 twine==7.0.0 setuptools==80.9.0 wheel==0.45.1
python tools/build_reproducible.py --epoch "$(git show -s --format=%ct HEAD)" --output-dir dist
python -m twine check --strict dist/*
```

The helper performs no network or publication itself. It runs the project's trusted build backend and prints distribution hashes. The sdist includes the test suite, fixtures, CI action and integration sources, plus source provenance metadata. Run tests from an extracted sdist to verify that source-package users have what they need. The same candidate wheel is used for the browser playground's checksum-pinned WASM test. Reproducibility is asserted for the pinned environment, not claimed for arbitrary platform or build-tool combinations.

## Release preflight

Before tagging a reviewed release, synchronize the CLI/project version, changelog heading, registry version/runtime pin and README (remove the development-only notice). Build the core distributions, generate the same-origin playground config/wheel, stage/pack the desktop MCP bundle from that wheel, build the matching editor VSIX, and run:

```bash
python tools/release_preflight.py --version VERSION --complete \\
  --wheel dist/docflags-VERSION-py3-none-any.whl --sdist dist/docflags-VERSION.tar.gz \\
  --playground docs/playground-config.json --mcpb DocFlags-VERSION.mcpb --vsix docflags.vsix
```

This checks exact artifact identity, metadata consistency, source-package completeness, browser wheel checksum, bundle source/launch/tool integrity and VSIX identity/implementation. Use `--development` with the exact candidate version to check the draft metadata and local artifacts while the published registry stays on its stable version. A development preflight reports `registry_metadata_is_draft: true`; this is not a registry lookup or publication. The development README and Unreleased changelog markers deliberately prevent production preflight. Upon explicit release approval, synchronize install pins and versioned links, remove those markers, update the release notes, and re-run production preflight. Do not tag or publish during development. The PyPI manual release workflow also runs the core preflight before artifact upload. These checks do **not** publish, authenticate with marketplaces, verify a GUI installation, or substitute for live post-release checks. After publication, confirm PyPI artifacts, official MCP registry metadata, GitHub Pages engine and Marketplace extension separately.

### Presentation synchronization

The canonical GitHub introduction is `README.md`. The PyPI description
`README.pypi.md` is generated from it with absolute repository and image URLs.
After editing the release notice or installation pins, run
`python tools/render_pypi_readme.py` and
`python tools/render_pypi_readme.py --check` before building. The release
preflight rejects a stale generated presentation.
