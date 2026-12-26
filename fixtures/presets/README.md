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

### Git, AWS CLI v1, Ansible and pnpm catalogs

| Preset | Exact command prefixes | Evidence |
| --- | ---: | --- |
| Git 2.56.1 | 200 | [Original help-all capture](git-provenance.json) and [expanded inventory](git-expanded-provenance.json), upstream commit `03b41523c576f26ad34085378717a0c1b287470f`. |
| AWS CLI v1 1.46.3 | 1,807 | [Registered argparse actions](aws-provenance.json), official SHA-verified PyPI wheel, 13 API services and nine high-level `aws s3` commands. |
| ansible-core 2.21.7 | 34 | [Registered argparse actions](ansible-provenance.json), official SHA-verified PyPI wheel, nine CLI executables including explicit Galaxy/Config/Vault subcommands. |
| pnpm 11.25.0 | 43 | [Registered nopt options and aliases](pnpm-provenance.json), official SHA-verified npm tarball. |

Regenerate these factual catalogs using the developer-only `tools/capture_*_catalog.py` scripts. Use trusted versions, isolated HOME, no credentials and no network at capture time. The AWS and Ansible tools construct argument parsers only; the pnpm tool replaces the entrypoint in a disposable copy so that it initializes metadata without executing handlers. The Git tool calls help only in a temporary empty repository. The public README [smoke sample](coverage-expansion-smoke.json) is deliberately small and chosen to exercise related tools; it is not representative of the internet or a correctness benchmark for version-unspecified documents.

The original Git inventory excluded secondary revision and diff parsers; log/show/diff now have separate verified parser evidence. Aliases from Git configuration are not inferred. AWS support is explicitly **v1 only**, with registered operations for the listed services, not v2 or every AWS service. Some nonstandard AWS operations are intentionally skipped. Ansible checks CLI flags, not playbook YAML or modules. pnpm checks the registered options for explicitly selected prefixes, including the combined `install`/`add` registration scope; custom scripts, arbitrary config keys, version switches, values, runtime behavior and mode-specific option combinations are outside scope. Child executable/script flags are not interpreted as pnpm flags. For these parsers, abbreviated long-option prefixes conservatively stop ordinary invocation checking, rather than invent a resolution or arity. Prefix matching is not a guarantee of accepted values, unambiguous abbreviations, or successful execution.


### Additional cloud and language ecosystems

| Preset | Exact command prefixes | Evidence |
| --- | ---: | --- |
| AWS CLI v2 2.44.8 | 3,756 | [Registered argparse actions](aws-v2-provenance.json), exact official source commit `cf1fccf34db466600aa114103c6e3b94acb12e23`, 31 API services and nine high-level S3 commands. |
| Go 1.27.5 | 26 | [FlagSet registration capture](go-provenance.json), official SHA-verified Go distribution, metadata-only compiled overlay. |
| Cargo 1.101.0 | 39 | [Verified built-in help](cargo-provenance.json), official SHA-verified Rust component and exact source commit. |
| Yarn Berry 4.19.0 | 59 | [Verified built-in usage declarations](yarn-provenance.json), official SHA-verified npm registry archive, explicit create alias help. |
| npm 12.2.3 | 125 | [Registered config and command definitions](npm-provenance.json), official SHA-verified npm archive, isolated parser-only probes. |

Regenerate with the matching `tools/capture_*_catalog.py` scripts (archive extraction tools require Python 3.12+; the resulting linter supports Python 3.10+). Source/binary and option registration evidence is pinned, and these tools do not dispatch documented examples, contact cloud services, run builds from user projects or log into registries. The Go capture compiles a metadata-only overlay against the official toolchain with telemetry/network module access disabled; original source is unchanged. Go custom parsers (`go doc`, `go fix`, `go test`, `go vet`) are excluded because they may delegate flags to custom tools/tests. Standard Go flag parsing stops at the first positional argument, and single-dash words are checked exactly without guessing short clusters. Cargo help includes some nightly-only declarations; availability at runtime is not asserted. Yarn opaque wrappers and npm commands that bypass config validation are intentionally excluded. npm 12 rejects unknown CLI options, abbreviated flags and single-hyphen multi-character shorthands as attested by parser-only probes, unlike earlier npm versions.

[Real document smoke evidence](coverage-wave2-smoke.json) compares explicit selections on eight fixed public files (65 shell records): 0 checked by the original catalog selection, 14 by the first expansion, and 28 by the second. This purposive sample is not a general corpus or accuracy estimate; versions in the documents were not inferred. [AWS routing microbenchmark](aws-v2-route-benchmark.json) compares identical compiled catalog plans on 500 repeated synthetic examples (global option before service), with identical findings and matched count. Timing is local and does not imply the same gain for every workload.

### Google Cloud CLI 596.0.2

1,503 explicit GA command prefixes and 51,328 per-entry flag spellings are captured directly from the Google Cloud SDK argument parsers. See [pinned component evidence](gcloud-provenance.json) and `tools/capture_gcloud_catalog.py`. The official rapid-channel component manifest identified core and vendored dependency archives by SHA-256. Construct parsers in an empty HOME/CLOUDSDK_CONFIG with telemetry, prompts and update checks disabled; do not execute command handlers. Only the listed scope tree is walked; hidden commands, alpha/beta/preview surfaces, selected pass-through commands, internal triple-hyphen parser markers and five unloaded worker-pool operations are excluded. Parent flags must be registered at the specific position and agree with the leaf's spelling and arity. The Cloud SDK parser explicitly disables abbreviated flag matching. Option values, account-dependent configuration, command success and arbitrary extensions are not guaranteed.

### Azure CLI 2.94.1

2,689 explicit built-in command prefixes and 62,106 per-entry option spellings from 31 selected command scopes. The [capture evidence](azure-provenance.json) records official `azure-cli` and `azure-cli-core` wheel SHA-256 values, installed Python source byte verification, Knack version, every command's flag count and an exact inventory digest. `tools/capture_azure_catalog.py` constructs registered leaf parsers using the same pre/post argument-loading events as the CLI; each retained bulk scope agrees with an individually loaded representative parser. Use an isolated empty HOME/AZURE_CONFIG_DIR with telemetry and dynamic extension installation disabled. No command handler, argument validator, login or Azure request is dispatched. External extensions and unrelated built-in scopes are not covered. `az ad app permission grant` is omitted because two upstream option registrations contain whitespace-separated aliases in a single spelling, which cannot be represented faithfully in the current catalog grammar. Azure's parser permits long-option abbreviations; ordinary invocation checking conservatively stops at an ambiguous or abbreviated spelling without guessing its arity. Parent-position options are not inferred. Runtime availability, credentials, option values and combinations remain outside scope.

### Native pnpm 12.30.1

The separate [105-prefix pnpm 12.30.1 catalog](pnpm12-provenance.json) is derived from the exact SHA-verified Linux native binary's built-in help plus the 51 registered bare setting flags and universal silent shorthands in the pinned Rust source. Direct parser-before-help probes establish strict incomplete-option rejection, boolean-only bare negations, install-to-add routing and selected inherited options. Commands whose option grammar is forwarded, script-overridden or version-switched are excluded; documented run/exec/dlx/create/install-test payloads remain opaque. Dotted `--config.*` settings stop invocation checking conservatively. The `install` scope uses the attested install/add union without validating mode-specific combinations. Select pnpm 11 or pnpm 12, never both. See the [same-document comparison](pnpm12-docs-smoke.json); the earlier public benchmark intentionally retains its original pnpm 11 selection for reproducibility.

### GitHub CLI 2.108.0 documented leaf expansion

`gh help reference` from the exact SHA-256 verified official Linux amd64
release lists 207 canonical leaf commands and 35 parent prefixes (excluding the
built-in `gh co` alias). Capture `gh help <literal path>` only, in an isolated
empty home, with no credentials, plugin invocation, or execution of examples.
The 40 previously catalogued leaves and their source-attested hidden options
remain unchanged; 165 new leaves add 1,330 option spellings. `gh copilot` and
`gh extension exec` deliberately remain outside validation because they forward
arguments to separate tools. Parent-only scopes and command aliases are not
counted as covered leaves. Routes use `--repo` only when explicitly shown as
inherited on the exact child and present on the corresponding parent.

Reproduce with `python tools/capture_gh_catalog.py /path/to/verified/gh`. The
script checks the fixed binary SHA-256, version, inventory, each usage line,
and agreement between independent strict declaration parsing and DocFlags'
Cobra parser. The [evidence](gh-expanded-provenance.json) retains declaration
rows, exact help hashes, and per-leaf routing. The old 40 entries were compared
with the same release help: only the six prior source-attested hidden spellings
(`gh repo create` and `gh repo list`) are additional. No runtime validity or
option-value validation is implied.

### kubectl 1.35.0 and Helm 3.17.3 documented leaf expansion

Recursively enumerate static `--help` from the exact checksum-verified Linux
amd64 binaries, in an isolated empty home with plugins disabled and no
cluster credentials. Capture 95 kubectl and 48 Helm canonical leaves; add
66 and 27 entries respectively (3,538 option spellings counted per entry, plus seven verified hidden spellings on existing entries),
preserving 30 earlier kubectl prefixes (including callable `apply`) and 21
Helm leaves. Other parent-only scopes and aliases are not represented.
`kubectl options` supplies independently documented global flags; local
long-name overrides remove shadowed inherited aliases (`config set-cluster
--server` has no `-s`). The optional string values `dry-run`, `validate`,
`cascade` are independently attested in v0.35.0 kubectl source (SHA-256
`40095e9b68f1733b2f7b2d7971dc6289d93659d2a5b0008c9aa715701e0cbc90`
for `pkg/cmd/util/helpers.go`;
`49c581fc844a22d1ef5e82552226a195eb2f4d7f29e33a56bf37f1694cf144e8`
for `pkg/cmd/delete/delete_flags.go`). The parser does not claim that
valid option values or runtime conditions are checked.

Reproduce with `python tools/capture_kubehelm_catalog.py /path/to/kubectl
/path/to/helm`. [Recorded evidence](kubehelm-expanded-provenance.json)
retains declarations, canonical inventories, and normalized help hashes
(temporary home paths replaced with `<HOME>`). No examples are executed.

Source-backed hidden flag probes (flag before `--help`) confirm `--record`
on the explicitly registered commands, `kubectl autoscale --cpu-percent`,
`helm version --client`/`-c`, and `helm upgrade --recreate-pods`. `kubectl
replace --record` is rejected by the binary and not added. The hidden
Helm klog infrastructure flags are not included in this documented-leaf scope.

### Docker and Compose expanded command inventories

[Expanded Docker/Compose evidence](docker-expanded-provenance.json) and
`tools/capture_docker_catalog.py` record the pinned Docker CLI tag commit
`9f9e4058019a37304dc6572ffcbb409d529b59d8`, its generated reference
subcommand tree, typed option rows, aliases, and source registration hashes.
Of 168 documented leaf paths, 164 are included; the four paths `docker build`,
`docker image build`, `docker builder build`, and `docker builder prune` can
forward to an independently versioned Buildx plugin and are excluded rather than
pretending native builder flags cover Buildx. Hidden internal `system dial-stdio`
is not part of the advertised reference tree. The 193 explicit prefixes count
registered aliases; prior source-attested hidden options are preserved. Native
`stack --orchestrator` is deprecated but still registered; the inherited help
shorthand is preserved unless shadowed by a local option. The Docker snapshot
is generated-reference/source evidence, not a binary or daemon test.

Compose 2.39.4 uses the independently SHA-256-verified official release binary
in an empty HOME and Docker config with a nonexistent daemon socket, running
only help requests (including fixed help-short-circuit flag probes). All 37
canonical leaves are represented with both `docker compose` and `docker-compose`;
`bridge transformations ls` is an additional verified alias of `list` (76
entries). Experimental hidden alpha commands are outside this scope. Root-local
Compose flags belong before the first subcommand; persistent `--dry-run` may
precede a nested subcommand. `-f` on `bridge transformations create` is local
`--from`, not root `--file`. Docker `service create`, `commit`, `top`, and `tag`
respect their source-attested first positional stop. No service is contacted or
command example executed.

### Docker Buildx 0.20.1

[Buildx provenance](buildx-provenance.json) and `tools/capture_buildx_catalog.py`
record official release Linux amd64 binary SHA-256
`8c38f60308a895fa570f1410e453c5de11aafd65a99fa99965d96d24b6225a78`, independently
verified against the release checksum file, and source tag commit
`245093b99ab74aa2c729a496759afca0704d6470`. The capture runs version and help
only in an empty HOME and Docker config with a nonexistent daemon socket,
experimental mode disabled; it does not dispatch builds, push/pull, pruning or
other handlers. The 19 exposed leaf paths and callable `history inspect` parent
are represented under `docker buildx`. The help-attested `b` and `f` aliases
and four Docker 27.5.1 source-attested forwarding paths add six entries
(26 explicit prefixes and 494 per-entry spellings). Those forwarded paths
are valid only when Buildx handles them, not the native legacy builder.

Source-attested hidden compatibility flags are tested with help-short-circuit
probes; hidden `--builder` on create/ls/version parses but is not claimed to
change behavior. `--check` is optional/attached-value only; `--config` on
create aliases `--buildkitd-config`, whereas Docker root `--config` is
prefix-local. The deprecated prune `--keep-storage` uses the reserved-space
parser. Explicit Buildx root persistent flags route through advertised nested
commands; Docker root-local flags require selecting both versioned catalogs.
Experimental-only command registrations, hidden install/uninstall and external
plugins are excluded.

### Git 2.56.1 expanded parse-options inventory

[Expanded provenance](git-expanded-provenance.json) records 113 additional
explicit command prefixes and 1,606 per-entry spellings. Together with the
unchanged original 39 prefixes, Git has 152 entries and 3,178 spellings.
`tools/capture_git_expanded_catalog.py` checks the same previously recorded
Git binary SHA-256 `97544cf49c1d8cd7e4963e396bea2b7a54c408992c7afbea6ecee013fe51a755`
and upstream commit `03b41523c576f26ad34085378717a0c1b287470f`. It cross-checks
registered builtins and subcommands against source and the actual `git help -a`
inventory, captures only `--help-all` in a temporary empty repository, and
records each typed, optional and negatable declaration. Sparse-checkout help
uses temporary `-c` overrides to reach help without performing a checkout.
`git config` explicit subcommands, worktree, sparse-checkout, notes, reflog,
maintenance, refs, commit-graph, multi-pack-index, bundle and stash subsets
are included alongside standard plumbing commands. The source-attested
parent-local notes `--ref` and remote `--verbose` scopes are routed separately
from leaf options, as are shared commit-graph/multi-pack-index options.
For bundle commands, `ls-remote` and `merge-tree`, the first positional
ends the local parser; subsequent arguments are not claimed checked.

`git log`, `show`, `diff`, `rev-list`, `reflog [show]`, and `stash list/show` have since received additional parser evidence below. `backfill` and other secondary dispatchers remain outside the checked scope.
`update-index` uses a custom multi-token `--cacheinfo` callback, and bisect
uses custom parsers; both originally remained excluded and have since received
separate evidence below. Legacy config syntax is also covered separately. Arbitrary
command forwarding, unregistered aliases, and runtime validity of values
are not inferred. No documented example or command handler was executed in this original help capture.

### Git log, show and diff secondary parsers

[Revision/diff provenance](git-revision-provenance.json) and
`tools/capture_git_revision_catalog.py` pin the same exact Git 2.56.1 source
commit and previously captured binary SHA-256. `git diff --no-index --help-all`
exposes the shared `add_diff_options` table from `diff.c`, including nested
optional metavars and explicit negations. `git log --help-all` and
`git show --help-all` attest their local parser. The manual option names and
separate/attached arities are extracted from `handle_revision_opt`,
`handle_revision_pseudo_opt`, `setup_revisions` and `diff_merges_parse_opts`;
ordinary diff dispatch options come from `builtin/diff.c`. The source-gated
`--exclude-promisor-objects` is not present for these commands.

The three explicit prefixes contribute 266, 266 and 257 option spellings
respectively (789 valid spellings; the help-advertised broken negation has
been removed after the later forwarding probes). The exact registered diff subset is used when
explicit `--no-index` occurs before the first non-option word; implicit
filesystem no-index mode is not inferred. `git diff --help-all` is checked
only in the explicit no-index mode. Bare `-<digits>` and attached optional
short values (`-U3`, `-M90%`, etc.) are recognized only for these preset
commands. `--end-of-options` ends ordinary invocation scanning. Literal
Git revision suffixes such as `HEAD~1`, `HEAD^{tree}` and `HEAD@{1}` are
accepted by the structured shell lexer only in a recognized Git command;
`~/…`, brace lists, variable expressions and globbing remain rejected.

Fixed read-only parser probes use a disposable two-commit repository with
no credentials, signing, hooks or external helpers. For example, the pinned
binary accepts `--max-count-oldest=1` but not the detached form, so the
catalog does not consume a separate word for it. Flag combinations,
values, repository state and implicit no-index mode are not validated.

### Git rev-list, stash list/show, and reflog [show]

[Forwarding and rev-list evidence](git-forward-provenance.json), generated by
`tools/capture_git_forward_catalog.py`, rechecks the exact same Git 2.56.1
binary/source and shared revision metadata. Source-attested `stash list`
forwards argv into `git log -g`; `reflog show` and default `reflog` call the
log reflog handler. They reuse its parser registrations, not a promise that
all combinations work with the forced reflog mode. `stash show` separates
non-dash words as stash references before calling the shared revision parser;
required forwarded values must be attached (e.g. `--diff-filter=M` or `-Gtext`).
Literal bare required forwarded options are flagged in strict option mode.
Local `-u` means `--include-untracked`, not the diff patch alias;
`--only-untracked` is local. `--default` requires a detached revision argument
and is excluded from stash show.

`rev-list` has 225 independently checked option spellings: the shared source
registration candidates plus its own flags, probed individually against a
disposable two-commit repository with synthetic data. Reject actual diff/notes
output switches (e.g. `--stat`, `--patch`, `--notes`); graph-indent is checked
with `--graph`, and object filtering in object traversal mode. Two explicit
source registrations (`--merge`, `--test-bitmap`) require repository conditions
not constructed here and are labeled source-only. Standalone `--help-all` is
accepted, not with a revision argument. Probes operate only on local synthetic
files/commits and a synthetic stash, with no configured hooks, external diff,
credentials or network. A probe that needs an output filename uses a bounded
fixture path. Values, runtime results and option combinations are not generally
validated. The five added prefixes provide 1,274 spellings: rev-list 225, stash
list 266, stash show 251, reflog show 266, and callable reflog 266. Total Git
inventory: 160 explicit prefixes, 5,241 per-entry spellings.

During rev-list probes the pinned binary aborted on the advertised
`--no-ignore-matching-lines` negation. The exact source `diff_opt_ignore_regex`
contains `BUG_ON_OPT_NEG(unset)`, so the broken spelling is removed from all
affected revision/diff scopes and gets version-specific guidance; the positive
`--ignore-matching-lines` remains. The capture records the earlier failure
without repeating a crashing invocation.

### Legacy config and submodule scopes

The [config/submodule capture](git-config-submodule-provenance.json) adds 13 prefixes and 162 total spellings. Legacy config uses the exact location, display, type and action registrations, not the union of modern subcommands. The submodule shell wrapper has separate exact case arms for every subcommand, with native helper metadata for absorbgitdirs. Prefix quiet and cached dispatch and the first positional boundary are modeled; arbitrary foreach commands are never interpreted as submodule flags. The fixed isolated binary probes use only a temporary empty repository and synthetic config. Option values, combinations and actual repository operations are not validated.

### Advanced Git callbacks and bisect

The [advanced parser capture](git-advanced-provenance.json) adds five prefixes and 72 spellings. Bisect start and terms use exact custom-parser switches (not abbreviations); start conservatively stops at the first literal revision/path. Run recognizes its optional leading reset switch without interpreting the remaining command. Update-index uses native parser help and explicit source evidence for cacheinfo's detached comma tuple or three detached words, and terminal or consuming callbacks. Fixed probes operate only on a temporary synthetic repository; no external bisect command is run. Other bisect state operations and visualization payloads and backfill remain outside the checked scope.

### Advertised Git command inventory

The [complete top-level inventory](git-inventory-provenance.json) distinguishes 154 command names from 19 documentation guide names in exact binary help. Before this wave, 85 command names had at least one explicit checked scope; now 102 do, with a precise list of the remaining 52 names. This is coverage of top-level families, not proof that all leaf subcommands, values or syntax combinations are checked. The 22 new prefixes (469 option spellings) use registered native parse-options help, including experimental history commands, repo and hook subcommands, range-diff, pack-objects and other plumbing. Range-diff excludes the previously identified crashing negation; for-each-repo stops at the child command. Credential helpers are queried for help only with an empty HOME; no credentials, hooks, examples, remote requests or history rewrites are executed.


### Reviewed maintenance inventory

`python tools/catalog_snapshot.py --check fixtures/presets/catalog-maintenance-snapshot.json` checks the exact bundled-version inventory, effective structured-catalog digest (including routes and verified contracts), source-reference coverage and digests, and hashes of checked-in provenance JSON. A changed existing preset, new/removed version or changed evidence file is reported separately. Use the no-argument command to generate a proposed inventory for review; do not silently replace the reviewed reference. This gate verifies checked-in data only, not current upstream URLs or release identity.

### Release metadata observations (developer-only)

`release-metadata-observation-2026-12-26.json` records a digest-matched offline replay of official metadata from all supported families, including separately retrieved published checksum metadata where applicable. These are review suggestions, not installed or tested new catalogs. `tools/plan_catalog_updates.py` accepts fixed `--source` identities and requires either explicit `--fetch` or local `--metadata-dir`; it never installs or executes CLI tools and never changes the preset inventory. Source tags are bounded observations, not proof of global latest. The original raw capture archive is retained separately; the normalized report records its SHA-256, and every metadata response has an individual digest and capture time.

`tools/review_catalog_update.py` checks supplied artifact bytes against the digest-matched metadata capture, compares exact bundled source/target presets, and fails if historical presets or evidence were changed or removed. `pip-26-3-1-provenance.json` is the separately captured native parser evidence for the 26.3.1 wheel; `pip-26-3-1-update-review.json` reports the exact version addition and no old-version drift. This does not certify target runtime behavior. The developer-only `tools/capture_pip_catalog.py` can rebuild the parser evidence from the same verified official wheel and exact-version metadata JSON without installing pip:

```sh
python tools/capture_pip_catalog.py --version 26.3.1 --wheel /path/to/verified-wheel.whl --metadata-dir /path/to/captures --release-metadata /path/to/exact-pypi.json --output-dir /new/empty/path
```


### ripgrep 16.0.0 (candidate)

The independently verified upstream release has 108 literal registered flags, 194 spellings and 150 visible help spellings. Five additions (`--glob-not`, `-G`, `--in`, `--in0`, `--max-bytes`), no removed/shared-shape changes; the earlier 15.2.0 catalog is untouched. Exact tag commit `669cb4c755db20b26c3af3d923c042ae224c7496`; official archive checksum `54268ab4643c00a290a29b0086066d64b3f56236dd805ec64629a86f9bd29fd0`. `tools/capture_rg16_catalog.py` verifies source, binary and help digests and 146 benign help-only controls, never searches or executes examples. `--max-bytes 10K` is natively rejected as nonnumeric; `1000` is accepted. Static spelling/arity does not certify value types. Two identical captures; see `rg16-provenance.json`.


### Kubernetes kind 0.33.0 (candidate)

The official `kind-linux-amd64` artifact SHA-256 `aee6151561422756b764a4ae28e7f44cda5af5a9eead3cc9985112b1de8d8e0d` was matched to release metadata and tagged source `407a9675e6d9af1200b5f57f9ca52ec6cdacce74`. Seventeen advertised leaves and 138 per-prefix spellings (including Cobra-generated `help`) were independently checked against native help and literal Go registrations. Root and non-leaf dispatchers are deliberately excluded; global `--quiet`/`--verbosity` positions are verified through help only. The generated help parser does not accept a leaf's flag merely because the leaf name follows `help`. No image, cluster, kubeconfig or container engine is accessed. Two byte-identical captures from `tools/capture_kind_catalog.py`; [proof](kind-033-provenance.json), [official metadata observation](kind-release-metadata-observation.json).


### Task 3.55.0 (candidate)

Exact official archive SHA-256 `82ed42072d958476ee5da1619366bcc6bff06cc567eb1403e83be3b03a21dd03`, tagged source `19bf8757e1f557c36fe074eb947b44d443af3016`; 67 default spellings and one source/native-attested conditional `--force-all`. The default parser rejects that flag; the Gentle Force experiment enables it. The checker records `conditional-option-unverified` and abstains, including when a literal-looking environment assignment is present, because effective config is not established by docs. Neither task names nor Taskfile schema versions prove an exact CLI version. Only help and version requests ran, in empty isolated scratch homes; no Taskfile or task ran. Two identical captures via `tools/capture_task_catalog.py`. [Proof](task-355-provenance.json), [official metadata observation](task-release-metadata-observation.json).

### uv 0.14.0 (candidate)

Official Linux archive SHA-256 `5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9`, peeled source `5fa93ac02c84eea0a6dd6eb672562b94d79a75a6` and both binaries independently verified. 54 advertised command leaves and 11 independently checked aliases (65 entries, 4,350 per-entry spellings), including version-specific auth, workspace and cache scopes. The exact source graph supplies hidden candidates; native help-only probes resolve spelling and arity, not successful runtime operations. Compatibility inputs that the source retains for later rejection, including pip's `--upgrade-group`, abstain rather than being marked clean. Scoped global routes preserve the pip-only `--cert`; delegated uvx payload options are not interpreted as uv flags. Root/group/help dispatch and other hidden commands are excluded. The two captures agree exactly. See [capture script](../../tools/capture_uv014_catalog.py), [provenance](uv-014-provenance.json).

Unreleased `curl-8.14.1`: exact source table and SHA-verified Debian curl native help, 596 spellings including negations and conditional expansions. See `curl-8141-provenance.json` and `tools/capture_curl_catalog.py`. Linux parser evidence does not establish a Windows curl.exe alias or build-specific TLS behavior.

Unreleased `coreutils-9.7`: 13 exact local GNU coreutils help captures, 243 spellings, including the complex touch timestamp metavar. See [capture script](../../tools/capture_coreutils_catalog.py) and [provenance](coreutils-97-provenance.json). Abbreviated names and potentially symbolic chmod short modes abstain.

Unreleased `python-3.13.5` and `procps-4.0.4`: exact observed local help for two verified Python executable aliases and sysctl. 53 per-entry spellings. See [capture script](../../tools/capture_local_cli_catalogs.py) and [provenance](local-cli-provenance.json). Configuration loading is outside the checked sysctl parser boundary.

Unreleased `bash-5.2.37`, `dpkg-1.22.22` and `kustomize-5.4.2`: 55 exact observed prefixes, 556 per-entry spellings. Kustomize archive checked against official SHA-256, with native help-only sentinel rejection for every included leaf. Bash builtin and dpkg suite help are version-attested local captures; no package operations or sourced scripts are executed. See [system capture](../../tools/capture_system_cli_catalogs.py), [system provenance](system-cli-provenance.json), [Kustomize capture](../../tools/capture_kustomize_catalog.py) and [Kustomize provenance](kustomize-542-provenance.json).


### Post-1.5.0 explicit help and forwarding routes

The [Azure group-help proof](azure-group-help-provenance.json) adds 30 exact
root-group help-only entries to the development inventory; original leaf
proofs are unchanged. Extra tokens are not validated because native group
help bypasses unknown flags. The [Docker/Buildx forwarding proof](buildx-0-39-1-forwarding-provenance.json)
checks the three build aliases only with Docker 27.5.1, Buildx 0.39.1 and an
explicit literal `DOCKER_BUILDKIT=1` in an isolated configuration. No daemon,
registry, build or public documentation example is executed.
