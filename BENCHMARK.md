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
