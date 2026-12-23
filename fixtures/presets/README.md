# Expanded versioned presets

The new GitHub CLI, Helm and kubectl entries use real help output captured from
official Linux amd64 release binaries, verified by SHA-256 before execution:

| Binary | Version | Archive/binary SHA-256 |
| --- | --- | --- |
| [GitHub CLI](https://github.com/cli/cli/releases/tag/v2.108.0) | 2.108.0 | `09e70fd99387e52be0194131aafbac111d3404970ccc0a936f77654bba5f691e` |
| [Helm](https://github.com/helm/helm/releases/tag/v3.17.3) | 3.17.3 | `ee88b3c851ae6466a3de507f7be73fe94d54cbf2987cbaa3d1a3832ea331f2cd` |
| [kubectl](https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256) | 1.35.0 | `a2e984a18a0c063279d692533031c1eff93a262afcc0afdc517375432d060989` |

For each new command, capture `<binary> <command> --help` (never execute the
documented examples). kubectl requires a separate `kubectl options` capture
to include inherited global flags; `--help` and `-h` are included as
Cobra's help option. The kubectl binary formats option rows as
`--option=default:`; unquoted true/false defaults are boolean, other values
are treated as separate arguments except established optional values:
`--dry-run`, `--validate`, and `--cascade` (see Kubernetes v0.35.0 util and
delete flag helpers linked in each command's provenance). Helm's
`--dry-run string[="client"]` accepts its value only with an attached equals
sign, so the catalog marks it optional, not a separate argument. GH's modern
boolean annotation `[=true|false]` does not consume the next token.
Representative captured help fixtures (trailing whitespace normalized and host-specific default home-directory paths redacted) are included here; other
commands can be reproduced from the pinned binaries.

Docker 27.5.1 extension entries are instead **reconstructed** from the official
versioned Docker CLI repository's generated command-reference Markdown Options
tables. Long/short names and option types are taken from the table; bools take
no separate argument. Standard `--help` is included (avoid assuming a short
alias; `docker run -h` means hostname). This is not a Docker binary help
snapshot. Undocumented or hidden aliases may be absent, and this Docker CLI preset does not claim plugin commands. Compose is a separate, independently verified preset.

Preset scopes stay versioned; reviewed corrections may add hidden valid spellings or correct arity for an existing version. A version
scope is not a statement of compatibility with other CLI releases. Catalogs
check documented option names and approximate arity, not valid option values,
platform support, authentication, cluster state, or execution behavior.

### Historical Kubernetes migration presets (kubectl-1.17.17, kubectl-1.29.0)

Thirty command entries per version, matching the command prefixes of kubectl-1.35. Captured from upstream Linux amd64 binaries after independently comparing the SHA-256 files published by dl.k8s.io and checking `kubectl version --client`. Only option metadata is preserved, not help descriptions. `kubectl options` supplies the persistent flags for each leaf. `config use-context` and `config current-context` have no local option rows in these old versions; their global options and standard help are recorded. See `legacy-kubectl-provenance.json` for binary digests and raw help capture hashes (environment paths can change raw text). These are historical references, not recommendations to install unsupported versions. Parent flag routing uses the captured version's persistent options and excludes help/version short circuits.

For Helm 3.17.3, the verified binary's root help supplies global routing metadata; for gh 2.108.0, the verified binary's `pr`, `issue`, `release`, `run`, `workflow` and `ruleset` parent help explicitly lists `--repo`. The prior gh 2.46.0 Debian binary's `pr --help` independently verifies this option for that group. No root-level gh `--repo` is inferred.

### Non-Cobra versioned presets: uv 0.13.15 and ripgrep 15.2.0

The uv preset covers 35 explicit command entries (including `uvx`): 1,934 option spellings counted per command. The official upstream Linux GNU archive was SHA-256 verified; the binary version was checked; only `--help` was invoked. Every recognized declaration row was matched by an independent spelling scan. Parent routing uses root help and leaf-compatible inherited options. For `uv run`, `uv tool run`, and `uvx`, everything after the first positional command/tool is payload and not checked against uv options. See `uv-provenance.json`.

The ripgrep preset covers `rg` and all 189 option spellings in the 15.2.0 tagged Rust flag definitions (104 primary long options, 41 short spellings, 42 negations, and 2 alternate long aliases). The official upstream archive checksum and client version were verified. The 143 spellings recognized by the earlier plain help parser agreed exactly with the corresponding source arities and aliases; the 46 extra source spellings (including `-.`, `--no-heading`, `--maxdepth`, and `--no-context-separator`) were checked via the same release binary using fixed help-only invocations in an empty directory. `--print0` is not accepted. The catalog contains factual option data only. See `rg-provenance.json` for source/archive hashes and details.


### Additional source-backed catalogs

| Preset | Evidence |
| --- | --- |
| pip 25.3 / 26.3 | [Official wheel hashes, help and optparse registration metadata](pip-provenance.json); five explicit invocation prefixes; aliases not printed in help are retained. |
| Terraform 1.11.4 | [Official archive/checksum and exact tagged Go registration source](terraform-provenance.json); single-dash words, precise registered aliases and root-only `-chdir=...` routing. |
| Compose 2.39.4 | [Official plugin binary/checksum, command help and exact tagged registration sources](compose-provenance.json); separate Compose version, root-local options before subcommands, persistent options and normalized aliases. |
| GitHub CLI 2.108.0 | [40 tagged command source files](gh-hidden-provenance.json), including deprecated-but-valid options hidden by help. |

[Guidance evidence](guidance-provenance.json) records exact tagged source hashes for narrow semantic hints and review rules. A hidden-but-registered option is not a stale option solely because help omits it. A parser registration does not establish that a specific option value or combination succeeds at runtime. See the [public documentation smoke evidence](../benchmark/upstream-smoke-evidence.json) and [labeled regression corpus](../benchmark/cases.json).

uv 0.13.15 now supplements help with [explicit tagged Clap hidden/alias and flatten-scope evidence](uv-source-provenance.json), including the valid hidden `uv sync --dev`, registered global aliases and eight command aliases whose help was separately checked. This is not a full inventory of every hidden option.

Docker CLI 27.5.1 supplements its original generated-reference capture with [tagged command registration, shared container argument and root option evidence](docker-source-provenance.json): 23 exact aliases, four additional command prefixes, hidden valid spellings and two corrected boolean arities. The Docker and Compose parent option scopes remain independently versioned.
