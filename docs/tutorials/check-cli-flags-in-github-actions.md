# Catch stale CLI flags in Markdown with GitHub Actions

A perfectly formatted README can still contain a command that fails when a user copies it. DocFlags checks the options in fenced CLI examples against versioned help snapshots, without executing the examples, contacting services or requiring the target CLI to be installed.

## Try the interactive example first

[Open the Helm example in your browser](https://kronossai.github.io/docflags/?preset=helm-3.17.3). The verified engine checks it automatically. Select **Try the corrected example** to compare zero findings against the matched scope, then copy the starter CLI commands or CI workflow.

## Try it locally in about a minute

On Linux or macOS with Python 3.10+ and a shell, use a fresh temporary directory. The deliberately incompatible example targets Helm **3.17.3**; no cluster, chart or Helm installation is needed.

~~~~sh
cd "$(mktemp -d)"
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: docflags==1.3.0
printf '%s\n' '# Install' '' '```bash' 'helm install --name sample ./chart' '```' > README.md
docflags --preset helm-3.17.3 --require-match --format json README.md
~~~~

Expected: exit **1**, `matched_examples: 1`, one finding for `--name` at line 4. The diagnostic explains that Helm 3 makes the release name positional before the chart. See the [versioned Helm source](https://github.com/helm/helm/blob/v3.17.3/cmd/helm/install.go). Now correct the example and re-run:

~~~~sh
printf '%s\n' '# Install' '' '```bash' 'helm install sample ./chart' '```' > README.md
docflags --preset helm-3.17.3 --require-match --format json README.md
~~~~

Expected: exit **0**, `matched_examples: 1`, `findings: []`. This is a deliberately selected example, not a newly reported upstream defect. In our [reproducible comparison](../../examples/linter-comparison), Markdown style, local link and Bash grammar checks passed all three stale-option examples, while DocFlags detected all three. Keep those complementary checks: DocFlags does a different job.

### Windows PowerShell (no activation required)

Use a fresh scratch directory with Python 3.10+ installed. The commands create an isolated environment; they do not execute the Helm examples.

~~~~powershell
$demo = Join-Path ([System.IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $demo | Out-Null
Set-Location $demo
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: docflags==1.3.0
@'
# Install

```bash
helm install --name sample ./chart
```
'@ | Set-Content -Encoding utf8 README.md
.\.venv\Scripts\python.exe -m docflags --preset helm-3.17.3 --require-match --format json README.md
~~~~

Expect exit 1 and one finding. Replace the stale line with `helm install sample ./chart`, then repeat the last command; expect exit 0 and one match. This provides a PowerShell setup for review; the exact Windows shell commands have not been tested on Windows. The same published wheel and Python module invocation are tested on Linux.

## Add it to your project

If your documentation targets Helm 3.17.3 and your `README.md` contains supported Helm examples, the following complete `.github/workflows/docflags.yml` workflow uses the same preset. For other tools, run `docflags --list-presets` and select the catalog matching the documented version. Repeat `--preset` locally or provide one preset per line in the workflow. Edit the paths to fit your repository.

```yaml
name: Check CLI examples
on: [pull_request, push]
permissions:
  contents: read
jobs:
  docflags:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@08eba0b27e820071cde6df949e0beb9ba4906955 # v4.3.0
        with:
          persist-credentials: false
      - uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0
        with:
          python-version: '3.12'
      - uses: KronossAi/docflags@6299fca98100a2f9b9b0e91e74e3b1c59b3552df # v1.3.0
        with:
          preset: helm-3.17.3
          files: README.md
          shell-mode: conservative
          require-match: 'true'
```

The action annotates findings at the Markdown file and line. Start with one document and review the findings before making this a required branch check. The released action script has been tested locally with the bad, corrected and unmatched examples above. This example workflow was not run on an external repository.

### No preset for your CLI?

Capture `--help` from a trusted binary of the exact version your docs target, not from copied documentation commands. For example, with the appropriate GitHub CLI version already installed:

```sh
mkdir -p cli-help
gh ruleset view --help > cli-help/gh-ruleset-view.txt
```

Inspect saved help for sensitive or host-specific content before committing. Create `cli-help.json` at repository root:

```json
{"gh ruleset view": "cli-help/gh-ruleset-view.txt"}
```

Use `catalog: cli-help.json` instead of `preset:` in the workflow. Do not combine both. Additional supported help formats and configuration options are in the [README](../../README.md).

For historical regression examples, from a checkout of [DocFlags v1.3.0](https://github.com/KronossAi/docflags/releases/tag/v1.3.0) run `docflags --catalog fixtures/catalog.json --format json --require-match fixtures/known-bugs.md` and the same command with `fixtures/valid.md`. The first gives exit 1 with two findings; the second exit 0 with two matches and no findings. The [GitHub CLI report](https://github.com/cli/cli/issues/14718) documents `--parents=false`; the [Databricks report](https://github.com/databricks/cli/issues/5252) is reproduced using a minimized, reconstructed snapshot. These are historical examples, not current bug reports.

## What the status means

- **0:** no reported option differences among matched examples, not proof that all examples are valid.
- **1:** at least one finding. Review it against the target help before changing documentation.
- **2:** input or configuration error, including zero matches when `--require-match` is enabled. The gate requires at least one match across all selected files, not a match per file.

The conservative mode checks supported simple shell fences. Structured mode handles more simple shell constructs, but dynamic or ambiguous examples may still be skipped. DocFlags does not validate all option values, positional arguments, live resources, runtime behavior or uncatalogued commands. Match the catalog to the CLI version, and use runtime tests where they matter. For GitHub Actions security guidance, see [secure use](https://docs.github.com/en/actions/reference/security/secure-use#using-third-party-actions).

## Maintainers: try a pilot

Do you own or maintain a public open-source repository with CLI examples? We are looking for five independent pilot maintainers. Try the workflow on a branch, or [open a pilot request](https://github.com/KronossAi/docflags/issues/new?template=pilot.yml) with your repository link, target CLI/version and one documentation path (public information only). We can help prepare a minimal configuration, review coverage and investigate false positives. A link to a successful workflow run is welcome, but not required to ask for help. No stars, paid plans or adoption claims are expected.

[Interactive demo](https://kronossai.github.io/docflags/) · [PyPI](https://pypi.org/project/docflags/1.3.0/) · [GitHub Marketplace](https://github.com/marketplace/actions/docflags)
