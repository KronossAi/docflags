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
snapshot. Undocumented or hidden aliases may be absent, and no plugin commands
(e.g. buildx or Compose) are claimed.

The previous presets and individual entries remain unchanged for backwards
compatibility; the extension adds only explicitly listed commands. A version
scope is not a statement of compatibility with other CLI releases. Catalogs
check documented option names and approximate arity, not valid option values,
platform support, authentication, cluster state, or execution behavior.
