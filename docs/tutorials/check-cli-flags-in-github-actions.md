# Catch stale CLI flags in Markdown with GitHub Actions

DocFlags catches unknown long options in fenced Markdown shell examples by comparing them with saved, version-matched CLI help. It does not execute the examples. This walkthrough runs the checker against a known historical typo, then installs it as a repository check.

## Reproduce a known error

From a checkout of [DocFlags v1.0.0](https://github.com/KronossAi/docflags/releases/tag/v1.0.0), with Python 3.10 or later:

```sh
python -m docflags --catalog fixtures/catalog.json --format json --require-match fixtures/known-bugs.md
```

Expect exit status **1**, with findings for `gh ruleset view --no-parents` and `databricks bundle run --select`. The [`gh` issue](https://github.com/cli/cli/issues/14718) documents the corrected spelling `--parents=false`. The [`databricks` issue](https://github.com/databricks/cli/issues/5252) is reproduced with a minimized, reconstructed snapshot. These are historical examples, not current bug reports.

```sh
python -m docflags --catalog fixtures/catalog.json --format json --require-match fixtures/valid.md
```

Expect exit status **0**, and an empty `findings` array. Use `matched_examples` in the same JSON output to confirm what was actually checked.

## Add the check to your repository

1. From a trusted binary of the exact version your docs target, capture the help for each leaf command. For example, with the appropriate `gh` version already installed: `gh ruleset view --help > cli-help/gh-ruleset-view.txt`. Create the directory beforehand. Inspect help for sensitive or host-specific content before committing. Do not copy commands from untrusted docs into your shell.
2. Commit `cli-help.json` at the repository root with this mapping:

```json
{"gh ruleset view": "cli-help/gh-ruleset-view.txt"}
```

3. Review and add this workflow as `.github/workflows/docflags.yml`. It matches that command prefix only; edit the catalog and Markdown paths for your project.

```yaml
name: Check CLI examples
on: [pull_request, push]
permissions:
  contents: read
jobs:
  docflags:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - uses: KronossAi/docflags@a7bf38940fcc95114e6fd92ad919dd1d509b68f6 # v1.0.0
        with:
          catalog: cli-help.json
          files: README.md
```

The action annotates each finding with the file and line. If your repository requires commit-pinned actions, pin checkout and setup-python to reviewed full SHAs too. See GitHub’s [secure-use guidance](https://docs.github.com/en/actions/reference/security/secure-use#using-third-party-actions).

## Interpret the results

- **Exit 0:** no unknown long options found in the covered examples. This is not a guarantee that every example ran, or that its arguments are correct.
- **Exit 1:** an unknown long option was found. Compare it with the versioned help before using a spelling suggestion.
- **Exit 2:** invalid input or configuration, including no matches when `--require-match` is used (the action always enables it). It checks for at least one match across all selected files, not one match per file.

DocFlags v1.0 checks simple commands in supported shell fences (`bash`, `sh`, `shell`, `zsh`, `console`, `shell-session`) against exact command prefixes and recognized Cobra-style option sections. It skips common shell constructs such as pipes and substitutions. It does not check option values, positional arguments, live services, or commands missing from the catalog. Keep snapshots in sync with the CLI release; use command-level integration tests where runtime behavior matters.

[Source and issue tracker](https://github.com/KronossAi/docflags) · [GitHub Marketplace](https://github.com/marketplace/actions/docflags)
