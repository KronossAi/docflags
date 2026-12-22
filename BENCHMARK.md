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
