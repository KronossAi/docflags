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
