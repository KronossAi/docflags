# Four checks, four different jobs

Markdown style, hyperlink validity, shell grammar, and CLI option compatibility
are different questions. This **synthetic, deliberately selected demonstration**
shows how DocFlags complements three existing checks, rather than replacing them.

The fixture [stale.md](fixtures/stale.md) contains valid Markdown, a working local
link, and syntactically valid shell fences, but three options that are incompatible
with the declared target tool versions:

| Target version | Example flag | Change to consider |
| --- | --- | --- |
| [kubectl 1.35](https://v1-35.docs.kubernetes.io/docs/reference/kubectl/generated/kubectl_run/) | `--generator=run-pod/v1` | Remove the obsolete generator if a Pod is intended. |
| [GitHub CLI 2.108.0](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/pr/list/list.go) | `--reviewer @me` | Use `--search "review-requested:@me"` for outstanding requests; choose a different qualifier for completed reviews. |
| [Helm 3.17.3](https://github.com/helm/helm/blob/v3.17.3/cmd/helm/install.go) | `--name sample` | Make the release name positional: `helm install sample ./chart`. |

## Observed results

Tested 23 December 2026 on Linux, Node 24.24.0, npm 11.21.3,
GNU Bash 5.2.37, Python 3.12.16 for the runner and Python 3.14.11 for the public [DocFlags 1.3.0 PyPI wheel](https://pypi.org/project/docflags/1.3.0/). The wheel SHA-256 verified locally was `9c074202a0342849ee28a74c80450fd0aacf486715cfae7988d58c308c39dee7`.
Each number below is a tool exit code (Bash checks every fence independently):

| Synthetic fixture | markdownlint-cli 0.50.1 | markdown-link-check 3.15.0 | Bash `-n` | DocFlags 1.3.0 |
| --- | ---: | ---: | --- | --- |
| [Stale CLI options](fixtures/stale.md) | 0 | 0 | 0, 0, 0 | 1: 3 matched; 3 findings |
| [Corrected options](fixtures/corrected.md) | 0 | 0 | 0, 0, 0 | 0: 3 matched; 0 findings |
| [Skipped heading level](fixtures/broken-style.md) | 1 (MD001) | 0 | 0 | 0: 1 matched; 0 findings |
| [Missing local link](fixtures/broken-link.md) | 0 | 1 (dead link) | 0 | 0: 1 matched; 0 findings |
| [Unterminated shell quote](fixtures/broken-shell.md) | 0 | 0 | 2 (syntax error) | 2: no supported example matched |

The last row uses DocFlags `--require-match`: a nonzero coverage result is **not**
a shell syntax diagnostic or an unknown-option finding. In the first row,
DocFlags reports the three flags at Markdown lines 8, 12, and 16. The exact
outputs are in [results.json](results.json), with relative fixture paths.
The control cases also demonstrate genuine detections by the other tools.

## Reproduction

Use this folder on Linux with Python 3.10+, Node 24 and GNU Bash. Install the
published wheel from PyPI, not a local development checkout:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: docflags==1.3.0
npm ci --ignore-scripts --no-audit --no-fund
python run-comparison.py > actual-results.json
```

The lockfile pins the two npm direct dependencies and their transitive versions
and integrity hashes. Repeating `npm ci` from the saved local cache and re-running the checks produced a byte-identical result file. The runner asserts all five exact outcome patterns and
prints `All 5 expected outcomes verified.` to stderr upon success. Exit codes
in the report are the checks' actual exit codes, not values invented by the runner.

To reproduce just the stale-option check (it returns 1 intentionally):

```bash
docflags --preset kubectl-1.35 --preset gh-2.108.0 --preset helm-3.17.3 \
  --shell-mode structured --format json --require-match fixtures/stale.md
```

## Scope and limits

- [markdownlint](https://github.com/DavidAnson/markdownlint) via its [CLI](https://github.com/igorshubovych/markdownlint-cli) checks Markdown conventions. The demonstration uses default built-in rules explicitly configured in `markdownlint.json`.
- [markdown-link-check](https://github.com/tcort/markdown-link-check) checks link targets. All fixture links are relative local paths (including a deliberately missing target); no external URL is contacted by this checker in this demonstration.
- GNU Bash [no-exec option](https://www.gnu.org/software/bash/manual/html_node/The-Set-Builtin.html) (`-n`) checks shell grammar. The runner extracts only these simple, explicitly labelled fences and never runs their commands. It is not a general-purpose Markdown parser or evidence about ShellCheck.
- [DocFlags](https://github.com/KronossAi/docflags/releases/tag/v1.3.0) checks recognized CLI options against selected versioned catalogs. Its result does not prove a command will launch, a chart exists, a cluster is accessible, or the command has the intended semantic effect. Commands that cannot be parsed/matched may be skipped. Use the actual target catalog/version and review its advice.

This is a small illustrative reproduction, not a performance benchmark,
comprehensive recall estimate, or comparative ranking of tools. No documented
shell command, network request to a fixture link, workflow, cluster command,
Helm installation, or GitHub API command was executed by the tests.
