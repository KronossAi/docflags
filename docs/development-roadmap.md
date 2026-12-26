# DocFlags excellence programme (development only)

This is a working engineering checklist, not a release commitment or a claim of market leadership. The starting candidate is `d3a23072ccbf8853205a8297ab232f9da53490f0` (1.5.0), with 420 Python and 40 JavaScript passing tests in the full native-oracle environment. The stable public version remains 1.4.0. No automatic release or deployment is part of this programme.

## Priorities and acceptance gates

Every stage must record a reproducible before/after result, native or source evidence at an exact version, regression tests, and explicit abstentions. A metric is never a substitute for correctness. Static inspection must not import or execute a target repository or run examples. A separately authored, inert test fixture may be executed under controlled conditions to establish parser semantics.

| Stage | Work | Evidence required to close |
| --- | --- | --- |
| 1. Repository discovery | Resolve closed registration graphs and metadata across modules; preserve positively observed but incomplete declarations separately; support additional parser families where useful. | Pinned real-project replay plus independently executed controlled parser fixtures; count authoritative prefixes separately from positive evidence. Report each unresolved dependency, scope and dynamic path. |
| 2. Version resolution | Hierarchical exact version evidence per example/file/project; support multiple versions, conflicts, absent catalogues, and explicit user override. | Version-labeled corpus (including historical variants and ambiguous docs); never infer a documentation target merely from a documentation site's build dependency. |
| 3. Command contracts | Missing commands, required positional/optional values, exact arity, enumerations/types, mutually exclusive options, and version-specific constraints. | Native parser controls for each enabled rule, diagnostics with positions and proven scope, unknown cases abstain; distinguish usage from invocation. |
| 4. Corrective review | Preview evidence-backed replacements and migration advice; confidence/reasoning labels based on deterministic provenance. | Corrected controlled examples accepted by the exact target parser, no unsafe/conflicting edits, original files untouched by default. |
| 5. Input coverage | Extend documented shell syntax and source formats (Bourne, PowerShell, CMD, Fish/Zsh, CI YAML and Dockerfile forms). | Per-format valid, invalid and ignored samples, no execution or expansion; measured improvement on pinned public docs, no false positives on output/data blocks. |
| 6. Catalog maintenance | Discover command/version additions and changes, record source/checksum/coverage, propose reviewed updates. | Repeatable pipeline, stale/tampered metadata rejected, exact version controls, reviewed diffs and no automatic releases. |
| 7. Integration | One-command audit and configuration preview; GitHub/GitLab, VS Code, IDE/MCP agent support with explicit capability limits. | Installed-wheel/extension end-to-end checks; hosted preproduction where available, static offline default. Never assume a registry listing equals adoption. |
| 8. Independent evaluation | Broader preselected, pinned corpus with labeled valid, invalid and unknown cases, including held-out docs and projects; compare deterministic baselines. | Separate precision, recall, checked coverage, abstentions, false-positive types, timings and reproducible methodology; aspirational >90% coverage and >99% precision require actual evidence, not cherry-picked tests. |
| 9. Robustness and speed | Resource limits, symlink/path boundaries, adversarial fixtures, bounded/invalidation-safe caches, incremental checks. | No target code execution, no credential or document leakage; deterministic output parity and resource/performance measurements. |
| 10. Adoption readiness | Reproducible pilot workflow, simple CI onboarding, documented contribution path and controlled case studies. | Distinguish external independent CI usage from stars, marketplace downloads or our own CI. Prepare pilots; external outreach, account changes and production publication remain separately approved. |

## Stage 1: baseline gap matrix

The [source-discovery benchmark](../BENCHMARK.md#source-discovery-candidate-validation-december-26) found 746 literal spellings across 11 pinned real projects, **zero authoritative prefixes**. These are selected complex cases, not a random population. The matrix below is based on the checked-in exact-revision fixtures. A blocker is not a license to weaken the parser's proof requirements. Unknown runtime callbacks, dependencies, plugins, and build scripts must remain unknown until independently resolved.

| Family / pinned project | Spellings | Main observed proof blockers | Next tractable work |
| --- | ---: | --- | --- |
| Python Click / Black | 45 | Wrapper unverified, Click evidence only; conflicting entrypoint; custom server parser | Closed wrapper/decorator graph and exact option semantics; separate per-entrypoint status. |
| Python Typer / Typer | 11 | Dynamic decorators, completion arity, imports/helper signatures and module initialization | Exact-version completion options and bounded local declarations. |
| Python Argparse / pip-audit | 36 | Dynamic argument metadata, custom types/optional arity, active module setup, parser use after parse | Resolve parameterized registration helpers; separate proven arity/choice metadata from full negative-checking eligibility. |
| Go Cobra / cobra-cli | 10 | Literal commands but an open application graph, package initialization and callbacks | Prove local initialization and registration links, not arbitrary package execution. |
| Go Cobra / Helm | 201 | 51 factories, 50 links; many take inputs or return errors | Model literal parameter binding and recognized local factory return shapes; preserve dynamic paths. |
| Node Commander / tldr | 22 | No unique terminal root parse, unsupported statements; supplemental spellings only | Closed cross-module entrypoint graph and parser instance tracking. |
| Rust Clap derive / fd | 85 | Build/toolchain overrides, Cargo metadata, dynamic help and arity, conditional attributes | Distinguish display metadata from topology where provably safe; parse exact typed attributes. |
| Rust Clap builder / bat | 84 | Dynamic argument metadata, unsupported methods, build and lock resolution | Expand native-verified argument methods and exact module/lock identity. |
| Java Picocli / JReleaser plugin | 187 | Unverified version from Gradle; inherited/unsupported members, classes and arity | Resolve static dependency evidence separately from executable Gradle; prove local annotation graphs. |
| Node Yargs / semantic-release | 31 | Unverified lock, spread objects, optional arity, non-strict/dynamic parser | Bound literal object composition and exact parser settings; do not reject unknown flags on non-strict parsers. |
| C# System.CommandLine / dotnet-trace | 34 | External MSBuild metadata, unverified version, unsupported initializer, dynamic constructors | Static property graph restricted to literal in-repository declarations; native tests for literal option metadata. |

### Iteration 1: bounded Argparse helper parameters

Support local closed registration helpers with up to eight positional parameters, using tracked parser objects and scalar literals only. Immutable local scalar bindings and nested forwarding are supported; reassignments, computed values, kwargs/spreads, unresolved calls and modified/fixed argv remain non-authoritative. The actual pip-audit revision remains partial (36 spellings); the new capability is demonstrated with an independent Python parser fixture across three local modules and two authoritative scopes rather than claiming that pip-audit is now fully understood.

### Iteration 2: bounded Cobra constructor parameters

Support closed cross-package constructors with up to eight individually typed `string` or `bool` parameters and literal call-site arguments. Forwarded parameters can define command names, option spellings, descriptions, simple defaults and aliases. The interpreter substitutes only at recognized scalar value positions; grouping, variadic or computed arguments, shadowing/reassignment, unsupported types, and error-returning constructors remain unverified. A separately compiled Go 1.27.5 / Cobra 1.9.1 fixture independently checked all three authoritative prefixes against native help and verified a valid invocation and an injected absent flag. The actual pinned Helm revision was replayed unchanged: 51 factories, 50 links, 201 option spellings, zero authoritative prefixes. The pinned cobra-cli revision likewise retained 10 option spellings and zero authoritative prefixes. This is native evidence for the controlled subset, not a claim that Helm is fully understood.

Reproduce the direct, factory and parameterized Cobra native controls with the verified Go 1.27.5 toolchain, optionally using an already prepared, checksummed module cache offline:

```sh
python tools/run_cobra_oracles.py --go /path/to/go
python tools/run_cobra_oracles.py --go /path/to/go --module-cache /path/to/module-cache
```

The helper builds only the three locally authored fixtures, using exact dependency checksums and read-only dependency metadata. It executes no inspected real project.

### Iteration 3: source-to-documentation observations

`discover --source-options` now links leading option tokens to explicit Python (Argparse/Click/Typer) and Commander source scopes, including exact direct aliases. A collision between scopes is excluded. It deliberately stops at positional or unknown boundaries, unsupported argument forms and unknown arity; only observed safe source spellings, file/line and bounded documentation locations are returned. The result is not a lint finding, cannot establish runtime validity, and never emits unmatched incoming tokens, values or credentials.

The exact pinned project replay was run on 117 documentation files across Black (33), Typer (81), and pip-audit (3). It associated 50 option occurrences with 25 distinct source registrations across 32 documented command records. The projects still have zero fully authoritative exported prefixes. This is a new actionable source-evidence view on real complex repositories, not an increase in authoritative checking or the public coverage benchmark. Reproduce using `python tools/replay_source_observations.py --corpus /path/to/checkouts`; the stored fixture pins three revisions and output SHA-256 digests.

### Iteration 4: Yargs bin-linked source observations

Extend observation to Yargs only when the parser analyzer established an explicit manifest bin-to-file identity (direct bin or literal relative import from that bin) and a unique root scope. Multiple possible bins, unlinked files, duplicate roots and uncertain arity never become authoritative. The pinned semantic-release repository associates 31 literal source spellings with one bin-linked scope; its three documentation files contain no matching leading `semantic-release` invocations, so the honest observation count is zero. Controlled direct and linked fixtures confirm exact alias matching, source provenance and abstention on optional arity or unlinked sources.

### Iteration 5: Python import-boundary proof

A safety review found that directly declared Argparse parsers could bypass the factory interpreter's module initialization proof. Direct parser export now requires the same closed straight-line environment, including terminal `return parser.parse_args(argv)` when its input is proven. Fixed/reassigned argv, unverified imports, active package initialization and local `argparse` shadowing remain evidence only. Click/Typer exports additionally fingerprint inert ancestor initializers and reject active/ambiguous package layouts and local Click/Typer shadowing. Controlled tests cover stale initialization, literal parser registration, active source sentinels (never executed), and shadowed dependencies.

The five source iterations establish broader controlled static support and useful partial evidence on real projects. Complex dynamic graphs still cannot safely be treated as complete merely because their names or registrations appear in source. Other families' partial observations are deliberately deferred when no authoritative entrypoint-to-scope identity is established. Proceed to version evidence resolution (stage 2); return to remaining source gaps in the final measured improvement pass. Investigate closed real-project scopes, including Clap/Commander, without relaxing proof requirements. Then continue the stage table. Keep this checkpoint up-to-date as each stage is tested.


## Stage 2: version evidence resolution

### Iteration 1: explicit per-region targets and contextual candidates

New `suggest-presets --documents` reports a target for each recognized CLI family and Markdown/MDX region when explicitly declared with a top-level `<!-- docflags:target family=exact-version -->` comment. It uses the existing fence, list, quote and opaque-content boundaries, preserving source line positions. Different versions of a family can coexist in one file. Unknown, unsupported, conflicting or malformed targets do not silently select a preset. The nearest bounded ancestor tool metadata is exposed separately as context, never treated as authority; ambiguous shared executable prefixes abstain. No command content beyond the recognized family, validated version fields and source locations is retained.

Controlled tests cover multi-version regions, malformed/unknown/conflicting target handling, non-shell/opaque containment, nearest project candidates, shared Docker routing, limits and CLI opt-in. The pinned real-document proof replays nine exact docs and two root manifests from pnpm.io and Vite: 54 recognized shell records, no explicit document target. The pnpm.io build manifest declares 12.18.0 (unavailable preset), Vite declares 12.30.1 (available contextual candidate), neither is inferred as an example's target. Next: use explicit version targets to perform isolated per-version checks, preserve locations/coverage and keep unproven targets unvalidated.


### Iteration 2: isolated version-target auditing

New `audit-targets` structured lint mode consumes the explicit document evidence. It routes each supported record with its own exact preset rather than trying to merge overlapping versions. Catalog digests, physical finding positions and the target declaration line are included. Missing, malformed, conflicting, unavailable and ambiguous targets or unmatched versioned command prefixes remain unchecked with reason counts. Project candidate metadata can never select a catalog. Zero matches, incomplete scans, malformed declarations or conflicting/unavailable explicit targets fail closed; optional recognized-target and coverage gates provide stricter CI policy. This is intentionally a separate versioned JSON/Markdown report while integration is developed.

Controlled regression: the same `pnpm update --long` example under 11.25.0 and 12.30.1 selects two separate catalog digests, checks both, and reports exactly one finding under the earlier preset. An unbundled 12.18.0, contradictory declarations, and shared Docker roots with unresolved family are not linted. The exact nine pnpm.io/Vite files remain zero matched because no explicit target exists, with an explicit no-match gate failure (not a green audit). Native parser acceptance is not implied by a static match. Next: improve version evidence from safely scoped exact installation declarations and begin command-contract validation (stage 3).

### Iteration 3: automatic literal package-invocation version evidence

Recognize the narrow documented npm-exec/npx positional grammar with exact package specs for the three source-attested npm/pnpm packages. `npx --yes pnpm@11.25.0 update --long`, `npx -- pnpm@12.30.1 update --long` and `npm exec -- pnpm@12.30.1 update --long` can now select their intended version without an inline document directive; the wrapper is never executed. Official registry metadata verifies bin selection and exact pnpm 12 native dependency; the provenance fixture retains the registry URLs and integrity strings. Unavailable versions, tags/ranges, unknown packages, unsupported wrapper options and mismatched active document directives cannot select a catalog. Downstream physical flag coordinates remain unchanged. The explicit `npm@12.2.3` control also checks against its separate npm catalog.

The nine existing pnpm.io/Vite files contain no supported exact package invocation targets, so their 54 recognized records still abstain rather than inferring a documentation target from build metadata. This is measured behavior, not a population-wide accuracy claim. Stage 2 now has both explicit document targets and automatic evidence for literal exact package invocations. Next: block-level target overrides or additional independently attested invocation forms, then stage 3 command contracts; keep unproven version selection out of the audit.

### Iteration 4: block-local exact version targets

The existing Markdown shell parser now signals actual fence openings and closings to the version-target state. A top-level explicit shell fence can override specific document targets using `docflags-target=family@exact-version`; the surrounding target resumes on closure. Other families continue using their surrounding declaration. Malformed metadata blocks inherited evidence only inside that block, and unsupported/quoted/non-shell fence metadata does not acquire authority. Controlled tests verify precedence/expiry and version-specific linting after the override. Stage 2 now supports project context, document regions, block-local targets and the narrow independently attested literal package invocation grammar. Remaining heuristic version inference is deliberately not authoritative. Proceed to stage 3 contract validation.

## Stage 3: command contracts

### Iteration 1: source-verified Argparse literal choices

Closed Argparse source catalogs now carry bounded literal string-choice contracts, with exact alias ownership, single-value store/append arity, and recognized terminating help/version actions. Contracts are reconstructed from the same hashed source graph, not accepted from arbitrary catalog JSON, and included in the catalog scope digest only when present. The strict structured POSIX scan retains original argument order across parent routing and reports the first proven value outside the choices without copying it into findings, SARIF or diagnostics. Unknown/abbreviated options, opaque values, combined short options, non-POSIX syntax and positional payloads stop the contract scan; numeric/custom/dynamic choices remain outside this subset. Existing source observation reports and catalogs without supported contracts remain unchanged.

The independently constructed native Python Argparse control covered 11 invocations: five accepted (including aliases and two terminating-action paths plus child help), six rejected exactly at the attested choice. All rejected choices matched the reported scope. Additional controls cover source tampering, digest change, physical continuation coordinates, safe abstention, no incoming value leakage, SARIF and VS Code message mapping. These are controlled examples, not population-level precision. Next: exact built-in choice contracts with independently verified native version, followed by closed subcommand and required/conflict rules.


### Iteration 2: exact native GitHub CLI enum contracts

For the pinned gh 2.108.0 catalog only, add nine `StringEnumFlag` contracts across six read-only list commands: pull request and issue state, cache sort/order, release order, discussion state/sort/order and workflow run status. The exact source revision 2f28d66fec4786d7e0fe6e549407932b73435b81 and eight SHA-256 source hashes are in `fixtures/presets/gh-enum-contracts.json`. The source setter uses `strings.EqualFold`; only a bounded ASCII subset is checked (uppercase spellings accepted). Values are scoped per command and version, so `merged` is valid for pull requests but invalid for issues. Both long and exact short aliases, including directly attached short values, are covered. Unknown arity, opaque arguments, positional payloads, usage and non-POSIX syntax abstain. JSON/SARIF/IDE findings omit supplied values, and catalog digests cover contract semantics. The strict `audit-targets` path retains the actual shell qualification, so the exact version declaration enables the rule only for supported POSIX examples.

Independent native replay: the official 2.108.0 Linux amd64 release archive and binary matched their pinned checksums. Eight exact source files matched, all 52 accepted native controls were accepted by DocFlags and all 16 rejected native controls were detected. Each native invocation used `--help` to exercise the parser without running remote list operations, isolated home/environment and a loopback-only proxy. Reproduce: `python tools/replay_gh_enum_contracts.py /path/to/gh --source-root /path/to/pinned/cli`. This verifies the enumerated native parser subset, not remote API validity or universal precision.


### Iteration 3: closed required subcommands and required options

Only an authoritative Argparse source graph with an explicit literal `add_subparsers(required=True)` and no positional ambiguity can reject an unknown subcommand. Exact names and all aliases are preserved at every nested scope. The first unambiguous lowercase literal candidate can receive an `unknown-subcommand` diagnostic without echoing that candidate; the physical location remains available. A missing required subcommand or `required=True` option is reported only after the entire recognized invocation has been followed, with alias equivalence (including both polarities of BooleanOptionalAction). Missing requirements are anchored to their actual scope. The current implementation reports the first proven failure in a record. Unknown options, optional/unknown subparser settings, positional payloads, complex syntax, variables, ambiguous arity and help/version exits deliberately prevent guesses. Contracts and aliases enter the verified source catalog digest, while positional coordinates are captured only for relevant source roots.

Native independent controls: six accepted invocations and seven rejected, covering root and nested missing/unknown subcommands, required option consumption across routing and alias paths, both boolean polarities and help/version before requirements. All matched the static diagnosis/no-diagnosis. Additional tests cover physical lines after continuation, omitted private subcommand tokens, stale required settings, dynamic or positional-ambiguous source and distinct SARIF/IDE messages. No arbitrary repository code is run. Next: mutually exclusive groups (native default/identity semantics matter), more arity/type constraints and then corrective review.


### Iteration 4: mutually exclusive switch groups, numeric types and proven arity

Closed Argparse graphs can now attest optional or required mutually exclusive groups when every member is a literal default-free builtin `store_true` or `store_false` switch. Alternate spellings of the same action do not conflict. Explicit defaults, any parser `set_defaults` mutation, mixed value-taking groups and unsupported registrations are excluded from this contract (the historical spelling catalog remains available when the graph is otherwise closed). Conflict diagnostics identify only exact source-declared option names, and a required group is checked only after a fully visited invocation. Native control: six accepted and five rejected paths, including both polarities, repeated aliases, parent-local groups, required groups and help exits. All matched.

Closed single-value `type=int` or `type=float` store/append registrations now check bounded ASCII literals using only the two pure built-in conversions. Explicit finite integer choice lists of bounded signed integers are checked after conversion, including leading zeros and signs. Float membership and any unproved numeric choice list abstain explicitly; separate dash-prefixed literals remain unguessed because they can change parsing, while safe attached values are evaluated. A known option spelling or explicit terminator where a separate single Argparse argument is required yields a missing-value finding, including before `--help`. Other dash-prefixed/opaque values remain uncertain. Native controls: eight accepted (one intentionally partial separate negative literal) and ten rejected invocations including typed conversions, integer choices, arity-before-option/help and terminal missing values. Both diagnostic families preserve scope/location, omit raw argument values and extend the source digest. JSON/SARIF/IDE message consistency is covered. Contract scans that abstain but would otherwise be reported as reaching spelling-parser end now use `contract-abstained`, while retaining ordinary spelling/arity findings; no coverage claim is inflated.


## Stage 4: corrective review

### Iteration 1: strict, explainable approval-free previews

Existing source-attested deprecation previews now distinguish manual review, competing options, help exits, incomplete/invalid records, missing target spellings and unverifiable physical spans. Only an unambiguous literal record that reaches its parser end is considered. Overlapping spans are rejected. The complete candidate is re-linted in strict mode with identical matched scope sequence, check outcomes and finding signatures, including type and related-option metadata; all edits are discarded if the recheck changes them. The diagnostic records whether its static recheck passed, without writing the original file. Simulated target enum changes prove that spelling-only parity can miss a newly invalid replacement and that the strict guard rejects it.

The repository visibility migration is additionally constrained by the exact GitHub CLI 2.108.0 `repo list --visibility` enum (public/private/internal) and verified source hash 3370f1dbad6251f2110d138cc9b038b4c65e366dfa55868f664f346ef33f7d13. Native source explicitly maps the two deprecated switches to their corresponding visibility field and disallows simultaneous conflicting flags. The checksummed release replay accepts both old/new spellings for each of the two safe pairs using the native parser with --help; this does not assert remote API equivalence beyond the source evidence. All 56 accepted and 17 rejected enum controls match the static checker across seven prefixes and ten contracts. A positional owner before flags remains outside the strict enum subset, so ambiguous previews are withheld.
