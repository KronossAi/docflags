# Adaptable CLI help catalogs

DocFlags can use local help snapshots in Cobra, native kubectl, argparse,
plain Click/Typer, Clap-style, and GNU-style text formats. The automatic
classifier recognizes common layout markers, not every custom help renderer.
Use explicit format names when you know the source family.

The historical map from command prefix to help filename still works:

```json
{"rg": "rg-help.txt"}
```

For reproducible provenance across commands and snapshots, use the offline
manifest importer. Capture a help file yourself using a trusted local CLI
and an exact known version; do not capture or execute commands copied from
untrusted documentation. Import does not run binaries, fetch URLs or install
anything.

```shell
docflags import-catalog --output cli-help.json \
  --entry "rg" rg-help.txt "15.2.0" "local rg 15.2.0 --help" clap \
  --entry "uvicorn" uvicorn-help.txt "0.52.1" "local uvicorn 0.52.1 --help" click
docflags --catalog cli-help.json --recursive --require-match docs/
```

Each entry takes five values: literal command prefix, local UTF-8 snapshot
path, version, provenance description (or source URL), and format. The format
is one of `auto`, `cobra`, `kubectl`, `clap`, `click`, `argparse`, `gnu`.
The importer writes an exclusive new file (never overwrites), relative
snapshot paths and SHA-256 digests, and validates all sources before writing.
The normal linter re-verifies the digests. Source metadata records what the
user provided; it does not certify that source or its version.

Repeat the exact same prefix to combine complementary snapshots (e.g. local
and inherited options) only for the same CLI version/platform and syntax.
The manifest rejects version disagreement and conflicting declarations; it
does not silently mix incompatible versions. Use distinct catalogs for
documented versions with different flags.

## Limits

Plain help files are not machine-readable API schemas. The parser recognizes
structured option rows rather than example commands, supports aliases,
explicit boolean forms and common value metavars, and deliberately avoids
guessing ambiguity. The flag schema represents whether a separate value is
consumed, not complete multi-value arity or validation of values. Multi-value
options, optional separated values, custom parser output, colored/rich
box-rendered help, undocumented options and positional semantics remain
limited. Test the actual version before treating a warning as a confirmed
defect. No automatic installation, inference from untrusted documentation,
or executable capture is provided.

Cobra/pflag count options and optional attached-value declarations do not consume the next option. Boolean `--no-…` to `--…=false` hints are offered only when a Cobra/Go boolean is attested by the captured help (or a narrow verified built-in case); generic argparse, Click, GNU, pip and untyped catalogs do not inherit that assumption. Suggestions remain review hints rather than a runtime guarantee.

GNU help support includes common unsectioned prose headers, indented GNU tar headings, optional short attached values (`-i[SUFFIX]`), optional bare/attached forms (`--time` and `--time=WORD`) and grouped fixed-value aliases. The parser extracted every visibly declared long/short spelling in ten actual local GNU help outputs in a regression check; see [help evidence](../fixtures/benchmark/gnu-help-evidence.json). This does not establish hidden flags, every arity, or GNU find's separate expression grammar.

## Automatic command definitions (1.6.0)

`docflags detect-commands --root . --format json` runs bounded static source discovery for supported Python, Go, JavaScript, Rust, Java and .NET parser frameworks and uses exact configured/declared built-in versions. It reports resolved command prefixes, unknown candidates, proof-backed rejected subcommands, expected children and source locations. Literal leading prefixes can still be recognized when arguments contain unsupported expansions; such arguments abstain. A bare external command, ambiguous plugin or source graph is not declared invented without proof.

The `interpretation` section then defines each resolved scope: exact version or source/hash, known subcommands, option spellings/aliases, required separate values, source-attested required options, numeric types and allowed choices where available. It runs the existing strict static scanner against the matched catalog or freshly exported source graph without executing examples. It includes finding locations and aggregate parser outcomes but no supplied argument values, and does not infer a command's runtime behavior or unknown positional semantics. Conditional options and incomplete routing abstain. Reports cap definitions to 256, options to 1,024 per definition and 8,192 total, and findings to 256 with explicit truncation. `discover --interpret` adds the same evidence without changing the existing discovery command's exit convention. `detect-commands` exits 1 on proven rejected/missing subcommands or argument findings, 2 on unresolved/partial/no-record outcomes, and 0 only for resolved command prefixes and completed supported argument checks; even 0 is not runtime validation.

### Repository task definitions

The detector also inventories literal root-project package scripts, Make
targets, simple Just recipes, and Taskfile v3 tasks (including non-conflicting
aliases; Taskfile requires the optional `workflows` extra). It attaches the
declaration file and SHA-256 digest and never evaluates recipes, script bodies,
includes or YAML expressions. This is root-scope evidence, not proof that a
working directory, workspace, imported task, implicit target, or runner is
available on a user's machine. Names absent from the root inventory are
reported as unresolved, with known alternatives, rather than rejected.

When two supported spellings match the same directory entry on a
case-insensitive filesystem, development builds use the stored filename.
Distinct Just or Task files remain ambiguous. Make keeps its search order.
The extra directory check stops after 30,000 entries and leaves the
affected inventory unresolved if it cannot verify the names.

For a deliberately narrow but useful case, a bare literal npm script body
that matches a complete exact-version catalog prefix or freshly extracted CLI
source can be interpreted through the wrapper. For example, with
`"scripts": {"fetch": "curl"}` and selected catalog `curl-8.14.1`,
`npm run fetch -- --locatioon` reports the invalid option on the documentation
line with the originating task and delegated command. The separator is required
when forwarding nonempty arguments. Complex bodies, ambiguous branches,
unknown versions, shell substitutions and unproven argument forwarding remain
declaration-only and result in an incomplete check. No command, even
`--help`, is executed by the detector.

The GNU coreutils 9.7 catalog recognizes documented options on
13 native utilities. Simple unquoted `~/literal/path` arguments in these
explicit catalog scopes are represented as opaque one-word values, not expanded.
An opaque positional stops further option inspection. The structured lexer also
accepts one literal standard-input redirect such as `cat < file.txt --number`;
it removes the redirect operand from argv. Numbered descriptors, multiple
redirects, compounds with input redirection, unquoted globs and arbitrary
expansions remain unsupported. The linter never reads the redirected file.

### Verified quoted argument slots and local shell sources

For explicitly selected Docker/Buildx catalogs, the structured parser can
recover double-quoted simple variable references only when all opaque tokens
fall within proven required option-value slots. Literal command prefixes and
option names must be known, and unquoted expansion, command substitution,
arrays, dynamic names, arbitrary payloads, and shell compounds still abstain.
The variable contents are never evaluated or retained.

The detector also recognizes a closed initial POSIX `getopts` loop in an
explicit root-relative local script. It requires a literal option string
starting with a colon, an exhaustive set of simple assignment-only case arms,
and an explicit nonzero exit on unknown or missing options. A SHA-256 source
digest and exact short-option arities are reported. Unknown options, clusters
and missing values are checked only before the initial parser's positional
boundary. Arbitrary code, sourced helpers or dynamically registered parsers
remain unresolved; even a successful parser check is not a runtime guarantee.
The script is never imported or executed.

The additional exact local catalogs cover `python3 -m venv` and the verified
`python3.13` alias for CPython 3.13.5, and `sysctl` for procps 4.0.4.
Configuration-loading sysctl options abstain at their separate operand
boundary. These are help-derived parser schemas, not permission to execute
the documented operations.

The Bash 5.2.37 catalog is a ten-builtin subset, not a catalog of the
`bash` program's invocation flags. It is selected explicitly for POSIX shell
documentation, never PowerShell, CMD, Fish or explicitly Zsh examples. Source
and command payloads are not interpreted as builtin options. The dpkg 1.22.22
suite schemas cover dpkg, dpkg-deb and dpkg-query help declarations; forwarding
actions and unresolved dynamic option families abstain, and no package
operation runs. The Kustomize 5.4.2 catalog includes 42 checksum-verified
advertised leaves that rejected an invented option in native help-only probes.
Unverified parent/hidden dispatch is left unresolved. Simple home-directory
paths for the exact Kustomize scope are opaque words, not expanded.

For complex root-relative local text files, the detector now reports the
source path and fresh SHA-256 digest even when it cannot establish a parser
contract. An existing file is declaration evidence only, not a valid or
installed command. A Makefile with balanced conditional blocks may expose
literal rules outside those blocks; conditional rules, includes, dynamic
grammar, and evaluated target names remain unresolved.

In the detector, exact Docker/Buildx catalogs support a separate
literal-prefix check before shell expansions or template words. Only unknown
option spellings already present in the completed literal prefix can become
findings; apparent missing values at the truncation boundary, all later
arguments and runtime behavior remain unresolved. Prefix-only attempts are
reported separately. An opaque single home-directory word may also be
retained inside a simple pipeline for detector command separation. These
additional detector paths do not alter the default lint benchmark.


### Repository-local scripts and executable files

The development detector now recognizes direct and interpreter-invoked local
Python Argparse scripts without a package manifest, including closed same-file
factory graphs, literal subcommands, aliases, required options, numeric types
and choices. A plain `python path/to/tool.py` or `python3 ./tool.py` resolves from
fresh AST source evidence. Direct `./tool.py` requires a matching Python shebang.
Dynamic registration, uncertain imports, local standard-library shadows, and
unsupported entrypoints stay unresolved; source is never imported or executed.

For Bash and POSIX shell scripts, the detector recognizes a bounded leading
`while ...; do case "$1" in ... esac; done` parser. Exact option/alias arms,
separate and attached (`--key=value`) values, explicit missing-value guards,
help exits, end-of-options and a rejecting wildcard are extracted from the
source. `./script`, `bash script` and `sh script` are supported when the exact
local source and dialect can be established. Unsupported constructs (dynamic
setup, source/include, eval, arbitrary commands and open catch-alls) abstain.
The contract applies to the initial parser, not the script's execution.

`detect-commands` also inspects Dockerfile exec-form or explicitly understood
shell-form `RUN` commands and literal GitHub Actions `run` steps, without
executing them. Workflow YAML parsing requires `docflags[workflows]`; when it
is unavailable the detector reports an explicit unresolved input. Only the
root `.github/workflows` directory is traversed; symlinks, unrelated hidden
files and dynamic/ambiguous workflow syntax are not treated as commands. The
execution environment's working directory and local tool identity are not
assumed to match the checkout; selected exact catalog scopes are still checked.

These generic source and input adapters are tested against independent authored
repositories and native harmless parser controls. No catalog, benchmark or
static proof can establish every arbitrary program's runtime behavior; unknown
or unsupported semantics are reported as such, never invented as valid or invalid.

### Multiple projects in one repository

```sh
docflags detect-commands --root . --all-projects --format json
```

This opt-in mode identifies project directories by package/build manifests,
task files and local DocFlags configuration, then assigns documentation to
its nearest marked project directory. Each project is evaluated independently:
two packages can expose the same executable name with different options or
pin different CLI versions without merging the contracts. Nested documentation
is excluded from its parent's scan. Project-level reports retain relative
source paths and findings; prepend the reported `project_root` to locate
them in the repository. Explicit preset selections apply to every project;
otherwise version evidence is selected independently.

Development builds share task filenames with project discovery, including
`.justfile`, `Taskfile.dist.yml` and `Taskfile.dist.yaml`. A case variant such
as `PACKAGE.JSON` identifies a project only if the supported spelling resolves
to the same entry in that directory. Unreadable boundaries stop the scan.

The working-directory convention is explicit, not inferred from arbitrary
documentation prose or shell commands. For documentation intended to run
from the repository root, use the normal root scan instead. No ancestor
configuration is silently inherited; a missing version remains unresolved.
Dockerfile and workflow commands still do not bind local source contracts.
Discovery skips symlinks, hidden and common dependency/build directories.
The traversal, project count (16), aggregate document/record/byte budget
and JSON report size are bounded; incomplete boundary enumeration abstains
rather than blending projects. A proven finding returns exit 1; an
incomplete or unresolved result returns 2, as in single-project mode.

### Native Node.js argument parsing

The development detector recognizes a closed literal `node:util`
`parseArgs` call in an explicit `node ./script.mjs` or
`node ./script.cjs` invocation, a Node-shebang script, or a uniquely
declared package `bin` with that shebang. A `.js` file requires a
bounded package module-type context. Literal `options` objects may be
inline or a preceding constant; string and boolean options, short aliases,
clusters, attached/separate values, repeated options, and the explicit
positional policy are checked. The default argv and the exact literal
`process.argv.slice(2)` boundary are supported. Source and relevant manifest
digests are recorded. An unsupported or non-strict call, spread/computed
options, ambiguous executable name, custom argv, or additional imports
remains unresolved. The scanner never evaluates the JavaScript, and does
not attest the installed Node version or what the program does after parsing.

### Native Go argument parsing

The development detector also accepts explicit `go run ./file.go` and
`go run ./package` invocations when the latter identifies exactly one local,
unconditional main-package source file. It extracts literal registrations
using the standard library `flag` package (including an import alias,
package-level variables, and typed local `*Var` targets) before a closed
`flag.Parse()` call. Both one- and two-hyphen option spellings, exact aliases
declared as separate flags, boolean attached values, integer and floating
point values, durations, automatic help, missing values and the first
positional boundary are modeled. Architecture-dependent integer bounds and
near-overflow duration inputs can remain unresolved.

Multiple compilation units, compiler directives, foreign imports, custom
flag sets, dynamic registrations or arbitrary statements before parsing
abstain. No Go compiler is invoked on repository code. Native comparison
tests compile only an inert authored fixture; the verified local control
used the official Go 1.27.5 linux/amd64 toolchain (checksum recorded in
`fixtures/presets/release-metadata-observation-2026-12-26.json`).

### Extend detection to arbitrary external CLI help

A tool does not need a built-in preset or a recognized source language to
appear in the detector. Save its actual help text and explicitly import it
as a hash-pinned manifest using the existing `import-catalog` command:

```sh
docflags import-catalog --output tool-help.json --entry "custom-tool run" tool-run.txt 2.3.4 "reviewed upstream help" argparse
docflags detect-commands --root . --help-catalog tool-help.json --format json
```

The version and origin in this example are declarations supplied by the
operator; DocFlags does not invoke the tool, check an installed version, or
fetch the source. The detector verifies the SHA-256 of every snapshot and
uses exact literal command prefixes (including nested commands). The report
contains the declared version, manifest and snapshot digests, known option
spellings and aliases, and a conservative leading option run with
`documented-spelling` or `spelling-not-observed` observations. Attached
values are not reported or claimed valid. Unknown options, optional payloads,
hidden flags and unobserved subcommands are not asserted invalid. Help alone
is not a complete parser contract, so such a match remains unresolved
(exit 2 unless an independently proved finding causes exit 1). In contrast,
the ordinary explicit `--catalog` linter continues to operate as before.

The manifest is supplied explicitly, never auto-loaded from a repository.
Its path is relative to the scan root (or an absolute path inside it).
Snapshot paths must be relative to the manifest and cannot traverse parent
directories; symlinks, .git paths, out-of-root files, duplicate JSON keys,
hash mismatches, and mixed versions of the same executable are rejected.
The manifest and snapshots share a 4 MiB budget, up to 128 command scopes,
64 snapshots and 8,192 option spellings. Selected built-in catalogs cannot
share an executable with the imported manifest; locally declared source
commands take precedence. With `--all-projects`, the explicitly chosen
manifest is applied independently to each project, without merging local
source contracts. No repository code, example, or help command is executed.

### Automatically discover local CLI references

`detect-commands` and `discover --interpret` now look for conventionally
named help snapshots (`tool-help.txt`, `tool.help.txt`, `tool_help.txt`,
or text files in a help directory) and uncompressed section-1 manuals
(`tool.1`) within the scanned project. A reference is associated with a
command only when its literal Usage/SYNOPSIS invocation agrees with its
filename; e.g. `novel-tool run [OPTIONS]` in `novel-tool-run-help.txt`.
Nested scopes can therefore be identified without a built-in preset.
A stand-alone manual must have a matching section-1 title and a literal,
single-line synopsis; only straightforward option tags under an OPTIONS,
FLAGS or GLOBAL OPTIONS section are interpreted. Roff includes, macros
and unsupported structure are never executed.

Results appear in `repository_help_discovery`, with definitions sourced
from the repository-relative file and its SHA-256. The corresponding
`repository_help_observations` describe documented spellings or spellings
not observed in that reference. A repository reference is not proof of
an installed version, completeness, validity, or parser behavior. It never
causes a failure for an unlisted option, and no raw argument values are
returned. Identical duplicates are coalesced; differing references for
the same scope are reconciled as separate, attributed observations (see
below), never as merged versioned parser contracts. Explicit supplied help
and selected built-in catalogs retain authority, as do locally resolved
source commands.

The scan skips hidden directories, common dependencies, build output,
tests, sample/fixture directories and symlinks. Per project it inspects
at most 12,000 directory entries, 64 candidate files, 256 KiB per file,
4 MiB total, and 8,192 option spellings. If enumeration exceeds a budget,
automatic bindings are discarded and the report is partial. Use
`--no-auto-help` to disable discovery; explicit hash-pinned help manifests
still work. No program, script, shell completion or manual renderer runs,
and no external reference is fetched. Arbitrary completion formats,
compressed manuals and unrecognized structures remain unresolved.

### Automatically discover static completion specifications

The same bounded reference scan now recognizes literal Bash and Fish
completion declarations, and closed Fig/Amazon Q completion specs. It
recognizes `completions/tool.bash`, `tool.bash-completion`,
`completions/tool.fish`, `completions/tool.ts` with a literal
`const spec: Fig.Spec = {...}; export default spec;` declaration,
`tool.fig.ts` and `tool.fig.json` containing the equivalent JSON data.
For Bash, only a single literal `complete -W` registration is supported.
Fish supports literal command, long/short/old-style option, description,
and required-parameter registrations. Conditional Fish options are skipped;
unrecognized statements, replacements, wrapping and dynamic code abstain.
Literal positional completion words are not inferred to be subcommands.

Fig specs provide exact command names, nested subcommand names and aliases,
and option names/aliases, including scopes with no options. Argument objects
are only a hint that the completion suggests a value. Imports, spread
expressions, calls, unresolved references, duplicate properties, multiple
exports and other dynamic structures are not evaluated. All completion
suggestions are distinct from help and parser contracts:
`repository-completion-prefix` and `repository_completion_observations`
report suggested or unobserved spellings, not accepted or invalid options.
Parser arity is never inferred; observations stop after the first literal
option. Help/man and completion evidence retain their separate meanings;
cross-reference observations expose disagreements without attempting
parser validation. No completion generator,
script, importer, program, dependency, or network lookup runs during a scan.

The formats follow the [Fish completion builtin](https://fishshell.com/docs/current/cmds/complete.html),
[Bash programmable completion builtin](https://www.gnu.org/software/bash/manual/html_node/Programmable-Completion-Builtins.html),
and [Fig completion specification](https://github.com/withfig/autocomplete/tree/aef52acff84c45edde61ae610cc2c964802b9a38) conventions.
Independent controls include an authored inert Bash registration, a local
packaged `sqv.fish` reference (16 option spellings), and the upstream
[omz](https://github.com/withfig/autocomplete/blob/aef52acff84c45edde61ae610cc2c964802b9a38/src/omz.ts)
(19 declared scopes) and
[uniq](https://github.com/withfig/autocomplete/blob/aef52acff84c45edde61ae610cc2c964802b9a38/src/uniq.ts)
(20 option spellings) literal specs. The imported/dynamic upstream
mix, src and echo specifications remain unsupported. The reference report
contains actual per-file hashes rather than claiming installed versions.

### Generated Cobra Bash v1 and Zsh completion tables

The detector also extracts static command graphs and option suggestions
from conventionally named Bash completion files produced by Cobra's
legacy V1 generator. The file header and literal dispatcher registration
must agree with the executable, and each static table must begin with
its exact generated command identifier and contain the expected literal
array assignments. The graph is reconstructed from the root's declared
children rather than guessing where underscores in function names represent
command boundaries. Nested commands, literal command aliases, flags,
and the two-word option hints are recognized; duplicate, missing,
unreachable or ambiguous tables cause abstention. Custom completion
callbacks are not called. V2 scripts that delegate to the live executable
via `__complete` are deliberately not interpreted.

For generated Zsh completions in conventional completion directories
(`tool.zsh` or `_tool`), a matching `#compdef` declaration and one
literal root `_arguments` table are required. Literal option specifications,
exclusion/repetition syntax, aliases grouped in braces, and completion
value hints are extracted; exclusion lists are not runtime constraints.
Multiple state-dependent tables, dynamically expanded option arrays and
unknown formats stay unresolved. Neither Zsh nor Bash is invoked on
a repository's files, and no completion values are produced by executing
callbacks. Findings remain positive suggestions only.

Development builds accept LF and CRLF line endings in these generated
tables, including files with both forms. A bare carriage return prevents
recognition. The recorded SHA-256 covers the original bytes. This parsing
rule does not establish that the completion script would run in a shell.

The formats were checked against [Cobra's V1 generator](https://github.com/spf13/cobra/blob/v1.10.1/bash_completions.go)
and [Zsh's completion system documentation](https://zsh.sourceforge.io/Doc/Release/Completion-System.html).
Independent real-file controls: the pinned upstream
[sing-box legacy completion](https://github.com/amnezia-vpn/amnezia-box/blob/16724484cfa00d9b2c14d8280dc055564e2e12ba/release/completions/sing-box.bash)
(34 scopes, 297 per-scope option spellings), the locally packaged
`_sqv` Zsh completion (1 scope, 16 spellings), and the installed dynamic
`_gh` Zsh reference which correctly abstains. The latter is not executed
to obtain its suggestions.


### Cross-reference independent files without inventing validation

When more than one distinct reference describes the same exact literal
command scope, the detector now retains the union of *observations*, not
a union of parser contracts. It emits `repository-cross-reference-prefix`
and `repository_cross_reference_observations`. Each option has its source
indices into the definition's provenance list, distinct-content reference
count, number of references where it was not observed, explicit alias
targets, documented arity hints, and completion value hints. Three states
distinguish a spelling reported by multiple references, a spelling
reported by only one, and incompatible observations. A copied file with
the same SHA-256 does not count twice. Multiple different files are not
necessarily independent or version-matched sources.

A missing spelling in one reference is not proof of an invalid option;
unlisted spellings remain `spelling-not-observed`. Explicit alias targets
that disagree, incompatible documented arity hints, and completion value
hints that differ from help are reported without a failure. The reported
arity of every merged observation is unknown, and the detector stops
after the first literal option instead of inferring argument boundaries.
The scope has no attested version or complete parser contract. An
unresolved result still exits 2, unless an independently proved error
causes exit 1.

Version-selected built-in catalogs, explicitly supplied help, and
verified static source contracts continue to resolve their own scopes.
For exact shared scopes the detector additionally reports differences in
spellings as `authority_comparisons` or `local_source_comparisons`.
These comparisons do not change the authoritative check, infer a runtime
version mismatch, or automatically generate a finding. Reports include
counts and bounded samples of spelling differences and the reference
digests. Different projects remain isolated.

The existing 8,192-option input limit now counts observations before
deduplication of spellings across distinct references. A scope may retain
up to eight distinct snapshots, with 512 scope/reference rows per project.
If these budgets prevent a complete enumeration, all automatic reference
bindings are discarded, rather than silently promoting an incomplete set.

A real local control used the installed `sqv` help output and its packaged
Fish and Zsh completion files: all 16 option spellings were observed in
three distinct snapshots, no incompatible observations were reported,
and an invented spelling remained unobserved (not asserted invalid).

### Actionable evidence resolution plan

`detect-commands` and `discover --interpret` include a
`resolution_plan` object (`docflags-resolution-plan/v1`) alongside the
existing command and interpretation reports. Instead of one undifferentiated
unresolved count, it groups occurrences by literal command and the missing
evidence. Each group contains bounded location samples, observed statuses
and parser states, candidate catalog names, applicable version evidence,
stable `required_evidence` identifiers and a human-readable `next_step`.
Examples include an unbound executable, unavailable catalog version,
conflicting version declarations, missing nested command scope, unresolved
local parser or wrapper, opaque shell expansion, a positional payload
boundary, and incompatible or unobserved reference spellings.

The plan separates presentation/output candidates and ignored records,
proven issues, unresolved interpretation records and records without a
resolution blocker. Multiple missing-evidence groups can refer to the same
record; reason counts are not added as if they were distinct commands.
A known finding is not silently downgraded into an evidence request;
separately observed limitations can still be reported. Input and
report truncation, unavailable dependencies and incomplete project
boundaries produce bounded global blockers. No advice includes runnable
commands assembled from input, raw argument values, or automatic execution.

Groups are ordered by number of occurrences, with at most 256 groups,
three source locations per group and bounded catalog candidates. If a
group cap is reached the plan reports truncation while retaining aggregate
counts. Plain-text output displays the first 20 groups; use JSON for the
full bounded plan. Multi-project mode keeps the evidence and locations
separate and provides aggregate counts and project-level input blockers.
The existing detector exit codes and lint findings are unchanged.

A real-document control used the pinned
[ripgrep README](https://github.com/BurntSushi/ripgrep/blob/496a9db8afade4e21334133af92fabff15f7cf4e/README.md)
and [guide](https://github.com/BurntSushi/ripgrep/blob/496a9db8afade4e21334133af92fabff15f7cf4e/GUIDE.md).
Of 51 detected records, 46 were interpreted and five were ignored with
explicit reasons. The default unpinned scan identified 37 `rg` records
requiring version evidence. Choosing the 16.0.0 catalog after checking
the pinned [Cargo package declaration](https://github.com/BurntSushi/ripgrep/blob/496a9db8afade4e21334133af92fabff15f7cf4e/Cargo.toml)
removed the resolution blocker for those 37 records without running
ripgrep, leaving nine interpreted records and five ignored records still
unresolved. This is a static scope result, not a claim of runtime success.

### Automatically apply explicit documented version evidence

The detector now consumes the same explicit version declarations already
supported by `audit-targets`: top-level Markdown/MDX
`<!-- docflags:target family=exact-version -->` comments, block-local
`docflags-target=family@exact-version` attributes, and independently
attested literal `npx` / `npm exec --` invocations of supported exact
npm/pnpm package versions. No installation, wrapper, helper, project
code or shell command is executed.

A declaration routes the individual literal record through its own
isolated catalog plan, even when two versions of the same CLI occur in
a single document. The associated command rows retain their
`version_target` source and version, and findings identify their exact
preset and declaration. The normal root/tool metadata and source
resolution remain available to records without a specific declaration.
A conflicting explicit command-line `--preset` for the same family,
malformed or unsupported target, unavailable version, ambiguous
multi-family target, uncertain argument expansion or unmatched scope
does not fall back silently to the root catalog. The resolution plan
reports the blocker. Explicit Windows and Bash-only catalogs continue
to obey the corresponding shell-language constraints. Unsupported
wrapper grammars remain unresolved rather than guessing package versions.

This is evidence of the intended documentation target, not an installed
or running binary. Per scan, at most eight isolated target catalogs,
16,000 command scopes and 500,000 option spellings are prepared;
exceeding those limits is a partial result. The ordinary non-interpreting
`discover` mode is unchanged. For baselines and SARIF bound to exact
documentation versions, `audit-targets` retains its dedicated report.

As a held-out control, copies of the original pinned ripgrep README and
guide (see the preceding section) were given an explicit 16.0.0 target
comment selected from that project's Cargo package declaration. Without
passing a global preset, the detector resolved the same 37 ripgrep
records against that exact catalog and kept nine other command records
and five ignored records unresolved. The upstream documents were not
modified; their version directive was added only to the local test copies.


### Expected local npm lock targets

For a literal unwrapped `./node_modules/.bin/pnpm` or
`./node_modules/.bin/npm` in a root-level shell documentation example,
`detect-commands` can resolve the expected catalog version from a matching
npm manifest and lock. It proves a single explicit root bin claimant, checks
the direct dependency's supported literal version constraint, and refuses
competing lockfiles, mismatched declared targets, opaque wrappers or changed
working directories. The report marks the source as `locked-local-invocation`
and `runtime_verified: false`; its option findings concern that declared locked
version. No installation, local executable execution or symlink traversal is
performed. A bare executable still follows ordinary version selection, and
Yarn lock dependency evidence remains contextual pending equivalent executable
binding proof.

### Locked project-manager invocations

The detector also separates a literal `pnpm exec [--] npm ...` (or a same-version
local pnpm) and `uv run --locked [--exact] [--] pip ...` / `uv ... uv ...`
from the outer manager. The expected inner version is selected only when the
paired lock and manifest establish a supported, unambiguous root dependency.
For pnpm this additionally requires a reviewed manager version, one importer,
no competing direct bin claimant and no custom workspace/manager settings;
different local and self-switching pnpm manager versions abstain. For uv,
the narrow supported project is virtual, has just one declared and locked
CLI package, and has no competing dependency groups or custom configuration.
Extra wrapper options that change environment, project, synchronization or
recursive scope are not reinterpreted. Context changes such as directory,
shell environment or alias updates also prevent inference.

The inner command is checked with its own catalog, never the outer manager's.
An ordinary `uv run --locked` is not a guarantee of exact synchronization;
the report distinguishes `--exact` and marks all such claims as
`runtime_verified: false`. No project code or installer runs during the audit.


### Ephemeral version-pinned invocations

Literal temporary-tool targets can be resolved independently of local lockfiles:
`pnpm dlx npm@12.2.3 install …`, `npx --package pnpm@12.30.1 -- pnpm update …`,
`uvx pip@26.3 install …`, `uv tool run --from ansible-core==2.21.7 ansible-playbook …`,
and `pipx run --spec pip==26.3 pip install …`. A package named differently
from its executable requires an explicit package/executable selection. The
registry wheel metadata and exact catalog must both identify that executable.
These checks use the declared target only, never invoke the tool or assume the
temporary environment was actually created. Registry overrides, multi-package
wrappers, unverified binaries and ambiguous version expressions abstain.

The same routing recognizes literal `go run <main-package>@vX.Y.Z arguments`
for five source-attested CLI families. It requires the complete canonical
import path and a reviewed module release, not a guessed executable basename.
The [Go module evidence](../fixtures/benchmark/pinned-go-invocation-evidence.json)
records module checksums and main-package source digests for every selected
version. Compile flags, dynamic package patterns, local source and unknown tags
receive no inferred downstream catalog. DocFlags neither builds nor runs Go
modules during analysis.
