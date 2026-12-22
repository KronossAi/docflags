# DocFlags

**Catch unknown command-line options in Markdown examples before users copy them.**

DocFlags reads Markdown and captured Cobra-style help text. No shell execution,
network, AI, or third-party package is required. Python 3.10+.

## Try it in 30 seconds

~~~sh
python -m docflags --catalog fixtures/catalog.json --require-match fixtures/known-bugs.md
python -m docflags --catalog fixtures/catalog.json --require-match fixtures/valid.md
python -m unittest discover -s tests -v
~~~

The first command reports two historical bugs and exits 1. The second exits 0.

| Command | Incorrect flag | Historical report |
| --- | --- | --- |
| `gh ruleset view` | `--no-parents` | [cli/cli#14718](https://github.com/cli/cli/issues/14718) |
| `databricks bundle run` | `--select` | [databricks/cli#5252](https://github.com/databricks/cli/issues/5252) |

The GitHub CLI fixture is a flags-only excerpt from GitHub CLI 2.46.0 local help,
which was observed to contain the same erroneous example. The Databricks fixture
is a **reduced, reconstructed** help snapshot for the reported v0.299.2 case,
not a new live validation. See the upstream reports for context. Neither case
is presented as an open issue or as evidence of adoption.

## Install locally (optional)

From a checkout, run `python -m pip install .` to install the `docflags` entry
point. The direct script or module invocation needs no installation.

## Use it in your repository

1. Save `--help` output from your trusted, pinned binary for each **leaf command** you want to check. Do not execute commands copied from untrusted documentation.
2. Create a JSON catalog, mapping exact command prefixes to saved help files.
   Relative help paths are relative to the catalog.
3. Run DocFlags on Markdown files in CI. Regenerate trusted snapshots when the CLI changes.

~~~json
{"mycli deploy": "help/deploy.txt"}
~~~

~~~sh
python -m docflags --catalog cli-help.json --require-match README.md
~~~

Use `--format github` for file-and-line annotations in GitHub Actions or
`--format json` for machine-readable findings. Exit codes: `0` clean,
`1` unknown flags found, `2` configuration/input error. `--require-match`
fails when no supported examples matched, rather than silently passing.

### GitHub Actions

After checking out your repository, add a step like this. Pin the action
reference to a reviewed commit SHA for repeatable CI.

~~~yaml
- uses: KronossAi/docflags@v1.0.0
  with:
    catalog: cli-help.json
    files: |
      README.md
      docs/quickstart.md
~~~

Version 1.0 checks simple commands in fenced shell blocks. It recognizes long flags,
inherited options, and continuation lines. It skips common shell constructs
such as pipes and substitutions. It does not interpret prose, execute commands,
validate flag values or combinations, or validate arguments against live APIs.
Uncatalogued commands are not checked. Help from a different release can produce
misleading results; pin the help snapshots to the version your documentation targets.

License: MIT.
