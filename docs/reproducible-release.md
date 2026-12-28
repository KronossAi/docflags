# Verify reproducible distributions

See [release operations](release-operations.md) for the read-only candidate workflow, the separate production trigger and recovery.

The release workflow builds twice with the reviewed, pinned build toolchain and a commit-derived `SOURCE_DATE_EPOCH`. Both wheels must be byte-identical. The source distributions are normalized for tar member order, uid/gid, timestamps, modes and gzip timestamp. File contents stay intact. The executable list in `tools/sdist_modes.py` is checked against Git in the test suite. Listed files use mode `0755`, and all other regular files use `0644`. This policy also applies when building from an export without Git. The helper accepts only ordinary files and directories with safe paths under one archive root and fails if the two normalized distributions differ.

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

This checks exact artifact identity, metadata consistency, source-package completeness and regular-file modes, browser wheel checksum, bundle source/launch/tool integrity and VSIX identity/implementation. If you copy the preflight script to another directory for an archive check, keep `sdist_modes.py` alongside it. Use `--development` with the exact candidate version to check draft metadata and local artifacts. A development preflight reports `registry_metadata_is_draft: true`. The development README and Unreleased changelog markers deliberately prevent production preflight. See the candidate workflow for installed package tests, the VS Code host smoke test and the public verification steps that follow approved publication.

### Presentation synchronization

The canonical GitHub introduction is `README.md`. The PyPI description
`README.pypi.md` is generated from it with absolute repository and image URLs.
After editing the release notice or installation pins, run
`python tools/render_pypi_readme.py` and
`python tools/render_pypi_readme.py --check` before building. The release
preflight rejects a stale generated presentation.
