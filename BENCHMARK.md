# Initial validation

## Historical reports

The frozen sample catches both documented regressions:
- [cli/cli#14718](https://github.com/cli/cli/issues/14718): `gh ruleset view --no-parents`.
- [databricks/cli#5252](https://github.com/databricks/cli/issues/5252): `databricks bundle run … --select …`.

The Databricks snapshot is reconstructed from the report and the tagged command
source, not taken from a running Databricks installation.

## Local real-world check

Trusted local GitHub CLI version: 2.46.0 (Debian package). For each command
below, select the lines beginning with a shell prompt under the printed
EXAMPLES heading of its local help. Wrap them in a Markdown console block and
run DocFlags with the output of the same installed command as its help
snapshot. Only the help command is invoked; none of the examples runs.

| Command | Examples linted | Findings |
| --- | ---: | --- |
| `gh ruleset view` | 5 | `--no-parents` |
| `gh search issues` | 7 | 0 |
| `gh issue list` | 5 | 0 |
| `gh workflow run` | 4 | 0 |
| `gh run view` | 5 | 0 |
| `gh repo clone`, `gh pr checkout` | 0 | Not covered by this sample |
| **Total** | **26** | **1 known bug** |

This establishes behavior against an actual installed binary, not performance or
accuracy across all Cobra tools. The corresponding
[current GitHub CLI manual](https://cli.github.com/manual/gh_ruleset_view)
uses the corrected flag. There is no newly confirmed upstream bug in this
initial sample.


## Expanded catalog prefix-matching benchmark (development)

A synthetic fenced block of 20,000 command lines, consisting of 4,000 copies of
five lines (valid gh, kubectl, Helm, Docker commands and one unmatched command), was
checked against 109 selected versioned command entries. Both versions matched
16,000 commands, with zero findings. Median of five runs in the same Linux
Python environment: 0.7931 seconds before indexed prefix lookup, 0.5340 seconds
after (about 33% less elapsed time). This measures static parsing of this
synthetic input, not general end-to-end performance. Actual results vary by
content and environment.

Reproduce on a checkout of the expanded version with:

~~~python
import statistics
import time
from docflags import source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset

specs = merge_presets(
    ["gh-2.108.0", "kubectl-1.35", "helm-3.17.3", "docker-27.5.1"], load_preset
)
text = "```bash\n" + (
    "gh pr list --state open\n"
    "kubectl get pods --all-namespaces\n"
    "helm list --all\n"
    "docker ps --all\n"
    "other command\n"
) * 4000 + "```\n"
times = []
for _ in range(5):
    start = time.perf_counter()
    findings, matched = source_lint(text, specs)
    times.append(time.perf_counter() - start)
    assert matched == 16000 and not findings
print(len(specs), statistics.median(times))
~~~

## Structured shell and repository-report acceptance checks (development)

The 23 December 00:15 audit had 35 pinned public Markdown documents. On those
same downloaded documents, with the same four selected catalogs (gh 2.108.0,
kubectl 1.35, Helm 3.17.3, Docker 27.5.1), the default conservative scanner
matched 182 commands and the structured mode matched 187. Both reported the
same single candidate: a removed Helm `--name` option in an upgrade example.
The structured audit reported 575 parsed but uncatalogued records and 170
ignored records, showing the remaining coverage gap. Record denominators
differ between shell modes (e.g. complex multi-line data is conservatively
suppressed); this is not a comparative accuracy or recall percentage.

Reusing the structured JSON report as a baseline returned exit 0 with one
existing finding and zero new findings, while retaining the finding in the
JSON inventory. No examples were executed and no upstream changes were made
during this acceptance check.

## Fixed labeled regression corpus

`fixtures/benchmark/cases.json` contains 75 manually labeled synthetic examples and reconstructed patterns from verified public audits. It covers eight CLI families, version changes, hidden aliases, shell wrappers and payloads, strict option checks, Markdown/MDX, RST and AsciiDoc, intentional unsupported syntax and nested containers. Every case has an explicitly expected matched-command count and finding identity (physical source line where available, spelling and rule kind).

Run the deterministic evaluator:

```bash
python tools/evaluate_fixtures.py --fail-on-regression
```

The 75 labels include 59 expected catalog matches and 32 expected findings. Before the Markdown container fix, 69 cases matched the labels exactly: 29 true positives, 3 false positives (hidden HTML/MDX examples), and 3 false negatives (list-container examples). After the fix, all 75 cases match their labels, with all 32 findings detected and no extra findings. The fixed-corpus precision and recall numbers are **not a field accuracy claim**; the corpus is a regression suite, not a random sample. An independent set of 66 fetched public documentation files retained 524 actual matches and three findings before and after the change, with identical finding identities.

The evaluator fails on any changed finding or match count, including a false clean result caused by matching nothing. It never executes the documented commands. Extend the labels when new, independently verified edge cases are found.

Docker Compose source-backed extension: ten additional manually labeled cases exercise prefix-local vs leaf flags, exact legacy aliases, payload and case-sensitive TTY options. The expanded 85-case suite matches its labels exactly. Separately, eleven sample READMEs from [docker/awesome-compose at commit 2fee7d3](https://github.com/docker/awesome-compose/tree/2fee7d3e736cd8a6576bdbc8ac8b85508b5f5959) provided 27 matched examples with zero findings under the Compose 2.39.4 catalog. These public docs do not all declare the exact target CLI version; this is a coverage smoke, not a proof of runtime validity or adoption.

PowerShell and MkDocs extension: twelve additional labeled cases bring the corpus to 97. Eight literal native argument sequences were independently compared with the static AST parser of the checksum-verified PowerShell 7.5.2 release, without invoking the sample commands; all token sequences agreed. Two dynamic examples were deliberately rejected. A tagged uv project guide with a Windows `pwsh-session` content tab increased from 13 to 15 matched examples, with no findings, after support for explicit indented tabs and PowerShell transcripts.

Four additional continuation/resource-boundary cases bring the corpus to 101 cases (83 expected catalog matches, 44 expected findings). Comments ending in a slash/backtick no longer swallow the next independent command, literal token splicing preserves the flag name, and a pathological continuation chain is skipped with safe recovery in the next fence. Across the same 66 previously captured public docs, matched count (528) and finding identities (3) were unchanged by this continuation correction.

Fresh independent coverage check: 74 newly retrieved, pinned public Markdown documents selected through CLI-related code searches (not a representative random repository sample). Stable v1.2.0 and the candidate using the same four legacy presets each matched three commands. The expanded candidate with nine current-version families and opt-in parser policies matched 273 commands. Initial three findings included `uv sync --dev`, which tagged uv 0.13.15 source proves is a valid hidden option: source-backed alias/hidden-option capture corrected that false positive. The two remaining issues, `uv venv --python-version` and `uv pip install --dev`, were checked against the selected CLI release's source. Target document versions are not universally declared, so these are version-scoped observations, not proof of failure on every installed environment. No example commands or external outreach were performed in this check.

Three additional real-pattern labels capture the UV hidden `--dev` fix and two actual version-scoped option incompatibilities, bringing the fixed corpus to 104 cases. The source-backed hidden/alias expansion distinguishes these rather than reporting all three as unknown.

Generated robustness check: `python tools/fuzz_static.py --cases 5000 --noise 10000` uses an explicit seed, ten verified command templates, shuffled known options, literal Windows/POSIX quoting, format/container variations and deliberate unknown-option mutations. It checks 5,000 known-valid commands, 5,000 mutations, 500 hidden-data contexts and 10,000 random syntax probes (20,500 checks total). The run completed with zero invariant failures. This tests static parser correctness and resilience, **not statistical production accuracy**.

Docker source-backed follow-up: 30 additional pinned public Markdown documents selected for Docker container/image aliases and root-context examples. Before source corrections, the candidate matched 86 examples and flagged two options; afterward it matched 110 examples and flagged one. Tagged Docker CLI source confirms the hidden `docker run --net` spelling is valid, and confirms that restart policy belongs to `docker update --restart …`, not `docker start --restart …`. New source-scoped guidance explains the distinction without running either command. The labeled corpus now contains 114 cases. No target-version or adoption claims are inferred from these public docs.

Final convergence validation: 181 distinct previously pinned public documentation files (deduplicated by content hash), 1,030 matched examples with the nine current-version families and enhanced static parsing. Four version-scoped findings all correspond to previously verified source-backed incompatibilities; there were no additional findings or unexpected coverage changes in the final checks. A second deterministic robustness run used seed `40261223` with 10,000 valid commands, 10,000 mutations, 1,000 ignored-data cases and 20,000 random syntax probes (41,000 cases), with zero invariant failures. A separate 15,000-case deprecation review property check confirmed only exact, conflict-free supported replacements received previews, and that applying suggested literal edits did not create further preview edits. These tests are regression and coverage evidence, not a random accuracy estimate or proof of CLI execution.

## Pinned public documentation coverage comparison (1.5.0 candidate)

A predetermined purposive sample contains 76 retrieved documents from 17 public
repositories; 33 retrievals or repository-resolution attempts failed and are
excluded. The actual 1.4.0 wheel and candidate 1.5.0 checked identical source
bytes. Sources and SHA-256 digests are recorded in the
[manifest](fixtures/benchmark/public-docs-manifest.json); summaries, per-document
counts, mutation outcomes and reviewed alert evidence are in the
[results](fixtures/benchmark/public-docs-results.json).

| Mode | 1.4.0 checked / emitted | 1.5.0 checked / emitted |
| --- | ---: | ---: |
| Structured | 513 / 1084 (47.32%) | 659 / 1097 (60.07%) |
| Structured with prompt-only fences | 551 / 1169 (47.13%) | 715 / 1182 (60.49%) |
| Bracketed usage templates | 0 / 725 | 0 / 737 |

The three unique alerts in the expanded run occur in current pnpm documentation
scanned with the **11.25.0** preset; all three options are supported in pnpm
**12.30.1**, verified against the versioned native help or source override
registration and upstream parser test. These are version mismatches, not
evidence of upstream documentation bugs. Select the version that the documentation
actually describes; the native pnpm 12 parser is not covered by the pnpm 11
catalog. This also illustrates why a warning cannot be treated as a confirmed
defect in a repository with an unspecified CLI version.

A separate deterministic positive-control check replaced one known literal
first option in each of 24 eligible finding-free documents with an absent
synthetic option. All 24 were detected at the exact physical source location.
This is not a statistical precision or recall estimate, nor does it mean every
argument was scanned. Unlabelled reStructuredText literal blocks (including AWS
CLI examples) were outside scope in this frozen run, and unsupported command families are not
validated. No source example was executed and no external repository was
modified or contacted.

To reproduce, retrieve each manifest source from
`https://raw.githubusercontent.com/{repo}/{revision}/{path}` into a separate
corpus directory at `{repo}/{path}`. The offline evaluator verifies every hash
and never runs documented commands:

~~~bash
python tools/evaluate_public_docs.py --manifest fixtures/benchmark/public-docs-manifest.json --corpus /path/to/corpus --output /tmp/docflags-candidate.json
~~~

For the released baseline, download the DocFlags 1.4.0 wheel separately, verify
its SHA-256 from the results file, extract it, and repeat the evaluator with
`--engine-root /path/to/extracted-wheel`. No source code or document contents are
included in the stored benchmark.

### AWS RST example extraction (subsequent candidate)

Replaying the seven exact AWS CLI v2 2.44.8 example sources from the original
manifest against the preceding candidate and new extraction rule, using the
same AWS v2 preset and structured mode, increases matched records from **0 to
38**, all with no option-name findings. All seven independent unknown-option
insertions into the original documents are detected at the exact physical
location. Previous unsupported output blocks remain outside scope. The
[result](fixtures/benchmark/aws-rst-literal-smoke.json) records source hashes
and outcomes. This remains a purposive comparison, not a population-wide
accuracy estimate. No examples were executed.

Use the same pinned corpus directory described above and run
`python tools/evaluate_aws_rst_examples.py --manifest fixtures/benchmark/public-docs-manifest.json --corpus /path/to/corpus --mutate --output /tmp/aws-rst-after.json`. For the earlier candidate, pass its checkout to `--engine-root` and omit `--mutate`.

### Exact project version-declaration suggestions

The [pinned metadata smoke](fixtures/benchmark/preset-suggestions-smoke.json)
contains five retrieved public project files and one failed retrieval. Vite's
packageManager declaration matches pnpm 12.30.1; the pnpm documentation site
declares 12.18.0 and Yarn Berry declares 4.2.1, both absent from this catalog.
The Go website supplies a language minimum, not a selected toolchain; npm's
manifest supplies no supported pin in this sample. The tool does not guess
adjacent versions or infer which version a documentation example describes.

Retrieve each successful source from the exact revision and verify its SHA-256
in a separate corpus directory at `{repo}/{path}`, then run
`python tools/replay_preset_suggestions.py --evidence fixtures/benchmark/preset-suggestions-smoke.json --corpus /path/to/corpus`.
No scripts, dependency installers or CLI executables run.

## Source-discovery candidate validation (December 26)

The [current replay results](fixtures/benchmark/source-discovery-benchmark-results.json) retain the original frozen public corpus and add a separate source-discovery benchmark. The released 1.4.0 wheel was downloaded and SHA-256 verified; the candidate inspected precisely the same 76 documents from 17 public repositories. All 76 source hashes matched. The earlier 33 excluded retrieval attempts remain excluded. Neither documented commands nor inspected repository code were executed.

| Mode and catalog selection | Checked / emitted | Coverage | Findings |
| --- | ---: | ---: | ---: |
| 1.4.0, structured | 513 / 1084 | 47.32% | 0 |
| Candidate, same expanded preset selection | 760 / 1135 | 66.96% | 3 |
| 1.4.0, prompted structured | 551 / 1169 | 47.13% | 0 |
| Candidate, prompted structured | 816 / 1220 | 66.89% | 3 |
| Candidate, explicit pnpm 12.30.1 sensitivity | 761 / 1135 | 67.05% | 0 |

The primary comparison checks 247 additional examples and gains 19.64 percentage points. The emitted denominator also changed because structured parser coverage improved. All 29 deterministic known-option replacements in the primary candidate were found at the precise source location. In the alternate pnpm 12 run, 31 of 32 replacements were found; the remaining mutation replaces `--recursive` **before** the subcommand in `pnpm --recursive update`. The unknown prefix flag prevents an authoritative scope match; the router deliberately abstains rather than inventing its arity. This limitation remains visible in the results.

### Version-sensitive findings

The three findings occur in the pnpm documentation examined with the 11.25.0 preset. The pinned documentation site's packageManager is pnpm 12.18.0, whereas the Vite repository declares 12.30.1. A documentation site's build-tool version does not prove which CLI version each page describes. Independently verified native parser-before-help probes (no install or package operation) show that 12.18.0 accepts `--save-types` but rejects `--minimum-release-age` and `--long`; 12.30.1 accepts all three, and both reject the synthetic absent flag. The 12.30.1 sensitivity run has no findings, but neither result establishes a documentation bug in the absence of an exact target-version declaration. No unsupported flags were silently added to a historical catalog.

### Source discovery and controlled audits

Eleven repositories were checked out at exact pinned commits and the recorded source evidence summary was reproduced:

| Source family | Real repository | Literal option spellings (per source scope, not unique global flags) |
| --- | --- | ---: |
| Python Click | Black | 45 |
| Python Typer | Typer | 11 |
| Python Argparse factories | pip-audit | 36 |
| Go Cobra | cobra-cli | 10 |
| Go Cobra factories | Helm | 201 |
| JavaScript Commander | tldr | 22 |
| Rust Clap derive | fd | 85 |
| Rust Clap Builder | bat | 84 |
| Java Picocli | JReleaser plugin | 187 |
| JavaScript Yargs | semantic-release | 31 |
| C# System.CommandLine | dotnet-trace | 34 |
| **Total** | **11** | **746** |

All eleven real projects remain **partial source evidence**, with zero authoritative exported prefixes on this complex-repository sample. These registrations are not equivalent to verified runtime availability, nor to flags that can safely reject unknown options. In eleven separate controlled static fixtures covering the extractors, 33 command prefixes were exported; all 33 labeled valid examples were checked with zero unexpected findings, and all 33 injected absent flags were detected after a routing correction. These are deterministic regression examples, not population-level accuracy estimates. Native oracle tests separately exercise controlled fixtures using pinned framework dependencies.

The correction concerns Cobra's default parent-local flags: native Cobra 1.9.1 rejected `--quiet` both before and after the child command. The source-derived catalog formerly failed to route through a known but non-inherited parent-local option; it now routes that flag to the resolved child for the expected rejection, without treating it as inherited or guessing an unknown flag's arity. A regression test covers both positions and retains the parent-only valid invocation.

### Performance and fingerprint compatibility

Profiling the expanded catalog found repeated serialization of identical route dictionaries. Canonical routing JSON now reuses the encodings of equal validated option maps within a fingerprint calculation, never caching across mutable catalog instances. The canonical SHA-256 scope digest is byte-for-byte identical for unchanged catalogs, checked against the previous algorithm including large bundled catalogs and source-derived parser properties. Reusing the same scope within the two structured benchmark modes also avoids duplicate hashing. On the measured machine the median same-catalog structured fingerprint fell from 680.93 ms to 435.17 ms; the three-mode audit-only evaluator fell from 2826.8 ms to 1570.8 ms. The candidate still takes longer than the small 1.4.0 selection, while validating more commands and recording richer diagnostics. Timing is machine-specific, not a universal speed claim.

Reproduce the two public-document runs with the existing offline evaluator, optionally supplying `--pnpm-preset pnpm-12.30.1` for explicitly labeled sensitivity and `--skip-mutation-controls` for audit-only timing. For source discovery, use the exact commits listed in the individual pinned fixtures, checking out each repository into a folder named for its fixture stem (or supply a checkout override with `--repo FIXTURE=CHECKOUT`):

```bash
python tools/evaluate_source_discovery.py --corpus /path/to/checkouts --output /tmp/source-evidence-results.json
```

The evaluator verifies the pinned commit, clean tracked and untracked source state, reproduces the pinned summary, and runs its small controlled audit corpus offline. Complex real-project evidence is never promoted into an authoritative catalogue by the benchmark.

## Independent held-out evaluation (2026-12-26)

Before inspecting lint results, the [held-out selection](fixtures/benchmark/heldout-selection.json) fixed 46 documentation paths across 18 public repositories absent from the previous 76-document corpus. Exact HEAD revisions and SHA-256 bytes are pinned in the [manifest](fixtures/benchmark/heldout-public-docs-manifest.json). 31 documents from 17 repositories were retrieved; 15 missing paths are recorded as exclusions and were not replaced. The mix deliberately includes unrelated developer-tool docs, examples outside bundled catalogs, and newer upstream documentation with unknown intended CLI versions. No examples were executed.

| Engine and explicit catalog selection | Emitted records | Checked | Coverage | Findings (not adjudicated) |
| --- | ---: | ---: | ---: | ---: |
| Released 1.4.0, nine common catalogs | 184 | 7 | 3.80% | 0 |
| Candidate 1.5.0, same nine catalogs | 184 | 7 | 3.80% | 0 |
| Candidate 1.5.0, 20 distinct tool families | 184 | 99 | 53.80% | 5 |

The improvement here is expansion of supported catalog scope, not a proven parser improvement for the nine common catalogs. The expanded run still has 45 uncatalogued and 40 ignored records; 43 are uncatalogued executables, two unmatched command prefixes, 22 unsupported glob/tilde markers, ten unsupported shell operators and eight unresolved expansions. The five findings are in newer Buildx documentation checked with the explicitly selected older `buildx-0.20.1` catalog; these are **unadjudicated version-sensitive observations**, not five verified upstream bugs. Coverage is not correctness, and all 31 files are retained even when a file contains no emitted records. The prior 76-doc corpus is separate.

### Independent native labels

The [native plan](fixtures/benchmark/native-heldout-plan.json) was fixed before observing the checker. Native execution was confined to benign, generated read-only scratch Git/ripgrep probes and help/readonly-only exact GitHub CLI, pip and Go probes. GitHub CLI, Go and pip binaries/wheel were matched to verified artifacts; installed Git and ripgrep report exact observed versions and binary digests but are not independently release-checksummed. Native acceptance/rejection labels were reproduced twice separately from linting, including a requirement that a mutated option is explicitly named in the native rejection. No public-doc code was run. Unproven native outcomes remain ambiguous. The 70 controls include 27 accepted originals, 26 confirmed invalid mutations, and 17 ambiguous controls (11 unresolved native probes and six unexecuted dynamic/output examples). Literal examples are rendered across seven input forms: Markdown, RST, AsciiDoc, Fish, CMD, Dockerfile exec RUN, and workflow run steps.

| Engine | Confirmed controls checked | Confirmed invalid detected | Observed precision | Observed recall | Confirmed coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Released 1.4.0 | 12 / 53 | 6 / 26 | 6 / 6 = 100% | 23.08% | 22.64% |
| Candidate 1.5.0 | 53 / 53 | 26 / 26 | 26 / 26 = 100% | 100% | 100% |

The candidate checked all 27 confirmed valid controls with zero unexpected findings. Unsupported preset/format controls count as unvalidated and missed invalids, not deleted from the denominator. The candidate matched nine of 17 ambiguous controls and diagnosed five mutations whose native probe was inconclusive; these are excluded from precision and recall and are **not counted as verified detections**. All six explicitly dynamic/output ambiguity controls abstained. Overall candidate control coverage was 62/70 = 88.57%. These small purposive controlled tests establish observed spelling behavior only; neither 100% precision nor recall is a representative real-world accuracy estimate. Real-doc coverage still falls far below 90%.

Evidence: [stable results](fixtures/benchmark/heldout-stable-results.json), [candidate results](fixtures/benchmark/heldout-candidate-results.json), [native labels](fixtures/benchmark/native-heldout-labels.json). The pinned stable wheel SHA-256 is `8c3f34b5f2fd17e871412815903fd5b0a53d12a2ef44c35d0e2e4da20bc11d65`; extraction and engine versions were verified. Single-pass elapsed times are descriptive only; cache, filesystem and runner differences prevent a speed claim from one run. The raw corpus tar snapshot SHA-256 is `4088ab1edf8eb48ea2b5edc34ff9c18d3cfbd189315464564df6a94a9c379cf1`; exact pinned files can also be retrieved by the explicit bounded downloader.

```sh
python tools/fetch_heldout.py --manifest fixtures/benchmark/heldout-public-docs-manifest.json --output-dir /tmp/new-heldout-corpus
python tools/evaluate_heldout.py --manifest fixtures/benchmark/heldout-public-docs-manifest.json --corpus /tmp/new-heldout-corpus --native-plan fixtures/benchmark/native-heldout-plan.json --native-labels fixtures/benchmark/native-heldout-labels.json --engine-root . --output /tmp/heldout-candidate-new.json
```

To reproduce labels, run `tools/capture_native_holdout.py --help` with the exact verified Linux GH/Go binaries, pip wheel and trusted local Git/ripgrep versions. It rejects a modified plan and mismatched verified binary checksums. Re-evaluating the original fixed benchmark after fixing a discovered gap is an explicitly marked development replay, not an additional independent held-out score.

### Follow-up development replay (not a new independent held-out score)

The five unadjudicated Buildx findings above motivated a maintenance update. The official Buildx 0.39.1 binary and exact source commit independently attest `build --resource` and `bake --jobs`; the old version's history is unchanged. With the new explicit-plugin-only preset, the same frozen documents yield **98/184 checked (53.26%), zero findings**, compared with 99/184 checked and five findings for the old preset. The one-record coverage reduction is retained; the new preset does not infer a Docker CLI forwarding route. This resolves the five version-sensitive observations under the explicitly selected newer catalog, not proof that the upstream docs declare that version, nor a new independent accuracy result. The original held-out result remains immutable. [Development replay](fixtures/benchmark/heldout-buildx-0391-development-replay.json) is reproducible with `--development-buildx-preset buildx-0.39.1`.


A second explicit development replay adds kind 0.33.0 and replaces ripgrep 15.2.0 with 16.0.0. The exact held-out `kubernetes-sigs/kind` commit `a4c7cd678448e6e8e098151b1213638b8402ae7a` has its README pinned to 0.33.0 and its site shortcode resolves `site.Params.stable` to `v0.33.0` in the same commit's configuration (digests recorded in kind provenance). The previously uncovered four records (`kind help`, three `kind load docker-image` examples) are now matched, with no reported findings. Frozen corpus: **102/184 checked (55.43%), zero findings**, up from 98/184, with 42 uncatalogued and 40 ignored; all native control results are unchanged apart from elapsed time. The 4 additional matches do not establish that the documented commands run. Native controls are still scored separately. [Kind development replay](fixtures/benchmark/heldout-kind-033-development-replay.json) is reproducible with `--development-buildx-preset buildx-0.39.1 --development-preset ripgrep-16.0.0 --development-preset kind-0.33.0`. No previously reported result is overwritten.


Third explicit development replay adds Task 3.55.0. The pinned GoReleaser CI configuration installs a `3.x` range and its Taskfile has schema version `3`; neither proves the exact executable version. The latest exact, checksum-verified 3.55.0 CLI is selected here only for sensitivity, never inferred. Four additional `task` invocations now match the root option catalog; these bare task names are **not verified to exist or run**. Frozen corpus: **106/184 checked (57.61%), zero findings**, 38 uncatalogued and 40 ignored; native controls remain unchanged except timings. [Task development replay](fixtures/benchmark/heldout-task-355-development-replay.json) is reproducible with the preceding selections plus `--development-preset task-3.55.0`. No prior independent score is changed.

### GNU coreutils and shell argument development replay

The previous [curl replay](fixtures/benchmark/heldout-curl-development-replay.json)
checked 109/184 records (59.24%). With the same 31 verified document bytes,
all the same catalog selections plus exact `coreutils-9.7`, and the bounded
literal stdin-redirection parser, the [new replay](fixtures/benchmark/heldout-coreutils-development-replay.json)
checks **118/184 (64.13%)**, zero findings, 34 uncatalogued and 32 ignored.
Nine extra checks consist of three literal `cat` invocations, five
home-directory-path utility invocations, and one input-redirection invocation.
The [interpretation replay](fixtures/benchmark/command-interpretation-coreutils-replay.json)
distinguishes 108 parser-end scans from five opaque-argument stops and five
positional-payload stops (118 attempted). The previous interpretation replay
had 105 parser-end scans and four positional-payload stops. Thus only three
additional examples reached the supported parser end; the other six gained
partial inspection, not proof of validity. No denominator, original score or
independent native labels changed.

The local GNU coreutils 9.7 help-only verification accepts all 243 captured
option spellings across 13 utilities and rejects an invented long option for
each utility. Those authored controls are separate from the held-out native
labels (26/26 invalid detected and 27/27 valid without findings). The new
document replay explicitly selects coreutils 9.7 as a sensitivity, not a proof
that each upstream document targets that version. It is not a new independent
accuracy benchmark. No public-document example was executed.

Reproduce with the previous development selections and
`--development-preset coreutils-9.7`, or
`python tools/replay_interpretation.py --corpus /tmp/new-heldout-corpus --output /tmp/coreutils-interpretation.json --additional-preset coreutils-9.7`.

### Verified scalar arguments and local CLI development replay

Against the same 31 pinned documents and the same 184-record denominator,
the [development replay](fixtures/benchmark/heldout-local-cli-development-replay.json)
with `python-3.13.5` and `procps-4.0.4` added to the previous selections,
and proof-limited quoted Docker/Buildx option values, checks **123/184
(66.85%)**, up from 118/184 (64.13%), with zero findings, 32 uncatalogued
records and 29 ignored. Five additional matches are two quoted Buildx bake
examples, one quoted Docker run example, one CPython venv invocation and one
sysctl invocation. The [interpretation replay](fixtures/benchmark/command-interpretation-local-cli-replay.json)
records 111 parser-end scans, five opaque-argument stops and seven payload
stops, compared with 108 parser-end scans, five opaque-argument stops and
five payload stops before. The 53 independently labelled controls remain
26/26 invalid detected and 27/27 valid without findings; no denominator is changed.

The local CLI versions are exact observed help captures selected explicitly for
this development sensitivity, not inferred target versions. No public-doc
examples were executed. The new closed initial shell getopts recognizer is
tested separately on authored scripts; source files are absent from this
document-only benchmark, so those local-script tests do not inflate its score.
Reproduce by adding `--development-preset python-3.13.5 --development-preset procps-4.0.4`
to the preceding replay's selections.

### System tools and Kustomize development replay

With the previous exact selections plus Bash 5.2.37, dpkg 1.22.22 and
Kustomize 5.4.2, the [development replay](fixtures/benchmark/heldout-system-development-replay.json)
checks **129/184 (70.11%)**, versus 123/184 (66.85%). The 31 pinned documents
are unchanged; there are zero reported findings, 27 uncatalogued records and
28 ignored records. Six additional examples match: two exported-variable
declarations, one directory change, one sourced script, one package-manager
invocation and one Kustomize build with an opaque home-directory path.
The [interpretation replay](fixtures/benchmark/command-interpretation-system-replay.json)
shows 111 parser-end scans (unchanged), six opaque-argument stops and 12
payload stops: all six added matches are partial checks, not full validation.
Its raw 194 records are unchanged, while one formerly opaque candidate is now
an ignored compound; neither changes the fixed 184-record benchmark denominator.

The Kustomize 5.4.2 release archive was independently matched to its official
checksum. All 42 included advertised leaves rejected the invented sentinel
in native help-only probes. Local Bash and dpkg suite help provides exact
version-attested declarations, and separate authored help/unknown-option
controls verify selected response behavior without package operations or
sourced scripts. Confirmed held-out controls remain 26/26 invalid detected
and 27/27 valid without findings. The development replay is not a new
independent accuracy measurement, nor does catalog selection assert the
intended versions of upstream examples.

Reproduce by adding `--development-preset bash-5.2.37 --development-preset dpkg-1.22.22 --development-preset kustomize-5.4.2`
to the preceding development selections.

## Residual audit and source-aware augmentation (2026-12-26)

Instead of changing the denominator or guessing catalog versions, the
[residual review ledger](fixtures/benchmark/heldout-residual-review.json)
manually classifies every one of the 55 still-unmatched records at the
70.11% development baseline. Each entry is anchored to the exact repository
revision, documentation path, line, record ordinal, and line digest.

| Residual category | Records |
| --- | ---: |
| Output or non-command configuration | 11 |
| Usage template or interactive completion | 12 |
| Presentation boundary (prompt / Markdown blockquote) | 2 |
| Missing exact catalog or dispatch route | 8 |
| Repository-local source or build artifact | 9 |
| Dynamic shell argument | 13 |
| **Total** | **55** |

The two presentation cases differ: one is an unlabelled greater-than prompt
followed by version output, the other is a real Markdown-quoted pipeline whose
home-path scalar previously caused the entire compound to abstain. No output,
templates or ambiguous records are silently converted into validated commands.

Three targeted improvements follow this review:

1. The detector now checks the literal, exact Docker/Buildx option prefix before
   an opaque argument boundary, without inspecting the remaining shell. The
   [separate detector replay](fixtures/benchmark/command-interpretation-residual-review-replay.json)
   records 15 prefix-only attempts (zero findings); these are **not included**
   in the original flag benchmark's checked count.
2. The Markdown-quoted pipeline can be split by the detector when the home
   path is an opaque single word. The detector gains two checks (one reaching
   the supported parser end and one partial), and its emitted record total
   increases by one. The ordinary lint benchmark remains **129/184 (70.11%)**.
3. Eight [pinned source files](fixtures/benchmark/heldout-local-source-manifest.json)
   supplement the document-only corpus: seven genuine local scripts and the
   actual Buildx Makefile. A [separate source-aware replay](fixtures/benchmark/heldout-local-source-augmentation.json)
   establishes source digests for eight previously source-absent references.
   No complete argument contract is inferred for those eight complex sources.
   The generated GoReleaser executable was not retrieved at the pinned root
   path. The original source-absent benchmark remains unchanged.

Reproduce the residual review using the original pinned documentation corpus:

```sh
python tools/replay_residual_review.py --corpus /tmp/new-heldout-corpus
```

For the separate source-aware replay, fetch the eight exact files with
`tools/fetch_heldout.py` and the local-source manifest into a new directory,
copy the original corpus and the eight source files into the same
repository-relative layout, and run:

```sh
python tools/replay_local_source_augmentation.py --corpus /tmp/source-enriched --output /tmp/source-evidence.json
```

The evaluator verifies every document and source digest, rejects extra files
or links, and never executes any public script, task or document command.


### Reviewed command scope and verified forwarding

The [complete 184-record ledger](fixtures/benchmark/heldout-command-scope-ledger.json)
freezes the hand-reviewed identities and scope labels for every record, including
all 23 output/configuration and usage/completion examples. The original 70.11%
metric remains available unchanged; the [new replay](fixtures/benchmark/heldout-reviewed-command-scope-replay.json)
uses the same 31 documents and 184 raw records. It does not redefine the old
benchmark or claim that a catalog match establishes runtime validity.

| Metric | Prior | Candidate |
| --- | ---: | ---: |
| Historical raw record matching | 129/184 (70.11%) | 131/184 (71.20%) |
| Reviewed command-example matching | 129/161 (80.12%) | 131/161 (81.37%) |
| Supported parser end on command examples | 111/161 | 112/161 |
| Top-level executable candidate recall | — | 162/162 (100%) |
| Reviewed output/config lines presented as executable candidates | 11 | 0 |

The 162 roots arise from 161 raw command examples, because the home-path
pipeline contains two executable roots. This is a fixed-sample lexical recall
measurement, not universal command recognition or proof of correctness. Usage
and completion templates remain separate from literal validation; the 30 real
unmatched examples still require work. Nested command substitutions and runtime
argument values are not interpreted by this measurement.

* Exact Docker CLI 27.5.1 and Buildx 0.39.1 binaries attest three forwarding
  aliases when `DOCKER_BUILDKIT=1` is written explicitly. Separate help-only
  valid, invalid, hidden-option, and optional-value probes were run with an
  empty configuration and nonexistent daemon socket. Other environments remain
  unresolved. See [native evidence](fixtures/presets/buildx-0-39-1-forwarding-provenance.json).
* The exact Azure 2.94.1 CLI/core wheel sources and 30 native group help routes
  accept `-h` and `--help`. Because Azure help can bypass unknown extra flags,
  only exact three-token group help invocations are checked; they count as an
  early-exit, not a complete leaf parser. See [evidence](fixtures/presets/azure-group-help-provenance.json).
* The detector separates explicit completion candidates, table rows, version
  output and introduced configuration output. Ordinary lint extraction stays
  unchanged, and an exact catalog-resolved command is never hidden by the
  presentation heuristic.

Reproduce the fixed-corpus comparison without executing the examples:

```sh
python tools/replay_residual_review.py --corpus /tmp/new-heldout-corpus --allow-resolved
python tools/replay_command_scope.py --corpus /tmp/new-heldout-corpus --output /tmp/command-scope.json
```


### Windows-native coverage and Azure built-in command identity

The Windows Actions job captured exact `curl.exe` 8.21.0 (Schannel), PowerShell
Core 7.6.11, Windows PowerShell 5.1.26100.34029 and Chocolatey 2.8.0 metadata.
The [native evidence](fixtures/presets/windows-native-provenance.json) includes
binary hashes and fixed help/WhatIf controls. The 8.21.0 curl registration source
is pinned at `68720b4837284335b2d63cb358f8f6ce65f5bc55`; all 274 visible native
help rows agree with its option arities. Its Windows executable is deliberately
separate from the POSIX curl catalog and bare PowerShell `curl` alias.

PowerShell Core `Move-Item` uses an explicit Windows FileSystem binding subset:
case-insensitive parameter names and aliases, unambiguous prefix matching,
literal source/destination paths, no expression evaluation or provider-specific
runtime validation. Chocolatey `install` is only an identity/help and one
literal package-name boundary, not a full option parser or package availability
check. The older Windows PowerShell evidence is retained but its distinct
parameter set is not silently conflated with Core.

The [new fixed corpus replay](fixtures/benchmark/heldout-windows-command-scope-replay.json)
adds these explicit version selections with no document or denominator changes:

| Metric | Prior | Candidate |
| --- | ---: | ---: |
| Historical raw matches | 131/184 (71.20%) | 136/184 (73.91%) |
| Reviewed command examples matched | 131/161 (81.37%) | 136/161 (84.47%) |
| Supported parser end on command examples | 112/161 | 116/161 |
| Top-level executable candidate recall | 162/162 | 162/162 |
| Reviewed output/config lines presented as executable candidates | 0/11 | 0/11 |

Five Windows references are newly matched, four reach the supported parser end,
and Chocolatey is partial. Twenty-five command examples still lack a match.
Reproduce with:

```sh
python tools/replay_command_scope.py --corpus /tmp/new-heldout-corpus --output /tmp/windows-scope.json --additional-preset curl-windows-8.21.0 --additional-preset powershell-windows-7.6.11 --additional-preset choco-windows-2.8.0
```

Separately, [native Azure command inventory evidence](fixtures/presets/azure-command-inventory-provenance.json)
provides 358 immediate built-in child names across 23 exact groups. Fixed unknown
child help requests fail under the isolated extension-disabled configuration.
Seven inconsistent help/registration groups are deliberately excluded; unknown
root commands, installed extensions and nested command scopes are not inferred.
The detector reports `catalog-subcommand-absent-built-in`, never an unconditional
runtime rejection for a possible extension.
