# Case study: checking bracketed CLI usage declarations

The Valar CLI maintainers already identified documentation drift in [issue #52](https://github.com/valar/cli/issues/52). This is a regression-check example, not a discovery of previously unknown bugs or an endorsement by Valar.

At Valar commit [`2a1257e`](https://github.com/valar/cli/tree/2a1257ef15be38a25d56582c78d8501d2f3a7a23), the README documents these forms:

```bash
valar builds status [--exit] [buildid]
valar cron set [name] [schedule] [--path path] [--data payload] [--service service] [--enabled|--disabled]
```

The local catalog is a deliberately limited help-shaped fixture reconstructed from the pinned Go/Cobra source, not a captured binary help transcript. The [build command and its alias](https://github.com/valar/cli/blob/2a1257ef15be38a25d56582c78d8501d2f3a7a23/cmd/builds.go#L38-L43), [status definition](https://github.com/valar/cli/blob/2a1257ef15be38a25d56582c78d8501d2f3a7a23/cmd/builds.go#L338-L344), [build options](https://github.com/valar/cli/blob/2a1257ef15be38a25d56582c78d8501d2f3a7a23/cmd/builds.go#L583-L591), [cron options](https://github.com/valar/cli/blob/2a1257ef15be38a25d56582c78d8501d2f3a7a23/cmd/cron.go#L201-L209) and [global JSON option](https://github.com/valar/cli/blob/2a1257ef15be38a25d56582c78d8501d2f3a7a23/cmd/root.go#L45) are the evidence. Neither Valar nor its documented examples were executed.

From a DocFlags checkout containing this case study (the usage parser was introduced in `56408426dae784e1dd4c8eb7526ba2e4440d9ce0`, after the 1.3.0 PyPI release), run:

```sh
python -m docflags --catalog docs/audits/valar-usage/catalog.json --shell-mode usage --require-match --format json docs/audits/valar-usage/README.md
```

Expected: two matched declarations; `--exit` and `--data` flagged. On the full pinned Valar README, the same source-derived catalog yielded exactly two findings, lines 403 and 583. `--data` should be `--payload` per source; `--exit` is not present in the status command. No automatic replacement is proposed. This does not claim coverage of the other issues listed in #52, actual invocation semantics, or uncovered command prefixes. For long-term CI use, a maintainer can replace the fixture with help snapshots from a reviewed build of their own CLI.
