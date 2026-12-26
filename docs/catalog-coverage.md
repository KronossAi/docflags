# Exact versioned catalog inventory

This is the **1.5.0 inventory**, not the 1.4.0 package. Each row represents a separately selected catalog. Entries include scoped aliases and options may repeat across commands. Counts are not general runtime-validity or accuracy claims.

| Preset | Command-prefix entries | Per-entry option spellings |
| --- | ---: | ---: |
| `ansible-core-2.21.7` | 34 | 730 |
| `awscli-1.46.3` | 1,807 | 40,697 |
| `awscli-2.44.8` | 3,756 | 105,703 |
| `azure-cli-2.94.1` | 2,689 | 62,106 |
| `buildx-0.20.1` | 26 | 494 |
| `buildx-0.39.1` | 28 | 415 |
| `cargo-1.101.0` | 39 | 1,160 |
| `compose-2.39.4` | 76 | 768 |
| `docker-27.5.1` | 193 | 1,790 |
| `gcloud-596.0.2` | 1,503 | 51,328 |
| `gh-2.108.0` | 205 | 2,016 |
| `gh-2.46.0` | 2 | 38 |
| `git-2.56.1` | 200 | 5,944 |
| `go-1.27.5` | 26 | 886 |
| `helm-3.17.2` | 1 | 67 |
| `helm-3.17.3` | 48 | 1,332 |
| `kind-0.33.0` | 17 | 138 |
| `kubectl-1.17.17` | 30 | 1,536 |
| `kubectl-1.29.0` | 30 | 1,384 |
| `kubectl-1.35` | 96 | 4,397 |
| `npm-12.2.3` | 125 | 56,298 |
| `pip-25.3` | 85 | 4,135 |
| `pip-26.3` | 85 | 4,270 |
| `pip-26.3.1` | 85 | 4,270 |
| `pnpm-11.25.0` | 43 | 5,098 |
| `pnpm-12.30.1` | 105 | 14,031 |
| `ripgrep-15.2.0` | 1 | 189 |
| `ripgrep-16.0.0` | 1 | 194 |
| `task-3.55.0` | 1 | 68 |
| `terraform-1.11.4` | 24 | 441 |
| `uv-0.13.15` | 43 | 3,338 |
| `uv-0.14.0` | 65 | 4,350 |
| `yarn-4.19.0` | 59 | 379 |
| **Total (33 catalogs)** | **11,528** | **379,990** |

[Exact capture proofs and parser boundaries](../fixtures/presets/README.md) · [Machine-readable inventory](../fixtures/presets/catalog-maintenance-snapshot.json) · [Benchmark](../BENCHMARK.md)

Version choices are explicit. Verify the supported inventory of your installed release: `docflags --list-presets --summary-only --format json`.

## Post-1.5.0 development catalog

| Preset (unreleased) | Command-prefix entries | Per-entry option spellings |
| --- | ---: | ---: |
| `curl-8.14.1` | 1 | 596 |
| `coreutils-9.7` | 13 | 243 |
| `python-3.13.5` | 2 | 22 |
| `procps-4.0.4` | 1 | 31 |
| `bash-5.2.37` | 10 | 46 |
| `dpkg-1.22.22` | 3 | 258 |
| `kustomize-5.4.2` | 42 | 252 |
| `azure-cli-2.94.1` | 2,719 | 62,166 |
| `curl-windows-8.21.0` | 1 | 605 |
| `powershell-windows-7.6.11` | 1 | 39 |
| `choco-windows-2.8.0` | 1 | 1 |

Azure’s development row includes the 30 additional exact group help-only routes; it replaces the stable Azure row, rather than adding a second catalog.

Candidate: 43 catalogs, 32 families, 11,633 prefixes, 382,143 spellings. The stable inventory remains unchanged.
