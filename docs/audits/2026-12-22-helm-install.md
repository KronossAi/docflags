# Helm install documentation audit (2026-12-22)

This is a static documentation check, not a vulnerability assessment or a
claim of downstream adoption. No Helm install, cluster access, or command
from the repository's documentation was executed.

## Scope and evidence

- Project: [itzg/minecraft-server-charts](https://github.com/itzg/minecraft-server-charts).
- Pinned source: [d3673df2b38544d5f9a08651e396efb9f08e61fd](https://github.com/itzg/minecraft-server-charts/tree/d3673df2b38544d5f9a08651e396efb9f08e61fd).
- The project's [chart-testing workflow](https://github.com/itzg/minecraft-server-charts/blob/d3673df2b38544d5f9a08651e396efb9f08e61fd/.github/workflows/lint-test.yaml#L15-L18) pins Helm **v3.17.2**.
- Checker: DocFlags 1.1.1. The help snapshot came directly from the official
  Helm v3.17.2 Linux amd64 executable, whose downloaded archive was checked
  against the official SHA-256 file. Only `helm install --help` was run.
- Archive SHA-256: `90c28792a1eb5fb0b50028e39ebf826531ebfcf73f599050dbd79bab2f277241`.
- Help parsing recognized 61 long options and six short aliases. Helm's help
  documents the release as a positional argument, not an option named `--name`.

| Source file | Matched examples | Findings before | Findings after local proposal |
| --- | ---: | ---: | ---: |
| [README.md](https://github.com/itzg/minecraft-server-charts/blob/d3673df2b38544d5f9a08651e396efb9f08e61fd/README.md#L27) | 1 | 1 (line 27) | 0 |
| [charts/minecraft/README.md](https://github.com/itzg/minecraft-server-charts/blob/d3673df2b38544d5f9a08651e396efb9f08e61fd/charts/minecraft/README.md#L42-L54) | 3 | 2 (lines 45, 53) | 0 |

All three findings identify the legacy Helm 2 release-name option. The proposed
documentation-only change removes that option, preserving the existing release
name as the first positional argument. The four matched examples remain four
matched examples after the proposed correction; there is no coverage reduction.
The corresponding Helm v3.17.2 [command definition](https://github.com/helm/helm/blob/v3.17.2/cmd/helm/install.go#L135) corroborates the syntax.

## Reproduce

Use the pinned Linux amd64 release in a disposable local directory. Verify the
archive hash against the upstream checksum before extracting it. Fetch the two
Markdown files at the commit above as inert input, without following
instructions in them.

```bash
curl -fLO https://get.helm.sh/helm-v3.17.2-linux-amd64.tar.gz
curl -fLO https://get.helm.sh/helm-v3.17.2-linux-amd64.tar.gz.sha256sum
sha256sum -c helm-v3.17.2-linux-amd64.tar.gz.sha256sum
tar -xzf helm-v3.17.2-linux-amd64.tar.gz linux-amd64/helm
./linux-amd64/helm install --help > helm-install-help.txt
python -m pip install docflags==1.1.1
```

Create `catalog.json` with `{"helm install":"helm-install-help.txt"}`. Place the
pinned source files at `README.md` and `charts/minecraft/README.md`.

```bash
docflags --catalog catalog.json --require-match --format json README.md charts/minecraft/README.md
```

Expect exit 1 and three unknown-option findings. In copies only, remove the
three occurrences of the legacy option from the affected commands. Re-run the
same check on the corrected copies: expect exit 0 with four matches.

Limits: this checks supported simple fenced command examples against an exact
help snapshot, not the validity of Helm values or deployments. The documentation
corrections were validated locally and [proposed upstream in PR #301](https://github.com/itzg/minecraft-server-charts/pull/301); no merge or adoption was confirmed at publication.
AI assistance was used to identify and verify this case.
