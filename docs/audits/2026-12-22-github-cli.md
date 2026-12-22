# December 22, 2026: testing GitHub CLI examples against captured help

**Result:** A targeted review of two public repositories identified eight flag corrections supported by the GitHub CLI v2.108.0 source. Seven were in a CloudyPad agent skill and one in a FastAPI boilerplate reference. The corrections cleared their corresponding DocFlags findings in local copies without reducing the number of matched examples. No upstream change, acceptance, or use of DocFlags by either project is implied.

## Scope

- **Initial screening:** searched public repository Markdown for five `gh` commands (pr create, release create, repo create, pr merge, run watch), prioritizing public-facing project documents over agent instruction files. Selected one search-result file each from 50 distinct repositories, ten per query. 40 pinned files were retrieved; ten timed out. Against a 23-command catalog, 23 examples matched across 12 repositories, with zero findings.
- **Targeted follow-up:** selected two additional documents containing candidate invalid flag spellings. Both files were fetched at the pinned revision and confirmed identical to their corresponding default-branch files at inspection time. Against 89 commands, the first matched 332 examples and produced 28 raw findings, the second matched 30 and produced one. This is a targeted sample, not a random survey or an estimate of defect prevalence.
- **Reference environment:** DocFlags [v1.0.0](https://github.com/KronossAi/docflags/tree/v1.0.0) and actual local GitHub CLI `gh --help` captures from [2.46.0](https://github.com/cli/cli/releases/tag/v2.46.0), Debian build 2.46.0-3. For the corrections below, checked the option declarations in the more recent, version-pinned official [v2.108.0 source](https://github.com/cli/cli/tree/v2.108.0). The older binary is the reproducible local baseline, not a claim that the projects target that version.

No third-party Markdown examples were executed. The only CLI invocations were the trusted installed GitHub CLI executable with fixed, built-in command names and `--help` (plus `--version` to identify it). No GitHub authentication or repository mutation was needed for the analysis.

## Verified proposed corrections

### CloudyPad

Upstream report: [CloudyPad #401](https://github.com/PierreBeucher/cloudypad/issues/401) (filed December 22, 2026; no acceptance implied).

Source: [PierreBeucher/cloudypad, pinned skill](https://github.com/PierreBeucher/cloudypad/blob/b5925952099a968610f0abafcc5ac038cf4c1573/.opencode/skills/gh-cli/SKILL.md)

| Lines | Command | Existing option | Proposed replacement |
| --- | --- | --- | --- |
| [565](https://github.com/PierreBeucher/cloudypad/blob/b5925952099a968610f0abafcc5ac038cf4c1573/.opencode/skills/gh-cli/SKILL.md#L565) | gh repo edit | `--disable-issues` | `--enable-issues=false` |
| [567](https://github.com/PierreBeucher/cloudypad/blob/b5925952099a968610f0abafcc5ac038cf4c1573/.opencode/skills/gh-cli/SKILL.md#L567) | gh repo edit | `--disable-wiki` | `--enable-wiki=false` |
| [569](https://github.com/PierreBeucher/cloudypad/blob/b5925952099a968610f0abafcc5ac038cf4c1573/.opencode/skills/gh-cli/SKILL.md#L569) | gh repo edit | `--disable-projects` | `--enable-projects=false` |
| [697](https://github.com/PierreBeucher/cloudypad/blob/b5925952099a968610f0abafcc5ac038cf4c1573/.opencode/skills/gh-cli/SKILL.md#L697) | gh issue create | `--labels` | `--label` |
| [729](https://github.com/PierreBeucher/cloudypad/blob/b5925952099a968610f0abafcc5ac038cf4c1573/.opencode/skills/gh-cli/SKILL.md#L729) | gh issue list | `--labels` | `--label` |
| [921](https://github.com/PierreBeucher/cloudypad/blob/b5925952099a968610f0abafcc5ac038cf4c1573/.opencode/skills/gh-cli/SKILL.md#L921) | gh pr create | `--labels` | `--label` |
| [962](https://github.com/PierreBeucher/cloudypad/blob/b5925952099a968610f0abafcc5ac038cf4c1573/.opencode/skills/gh-cli/SKILL.md#L962) | gh pr list | `--labels` | `--label` |

The official release source declares the enable-style boolean options and singular label options:

- [gh repo edit](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/repo/edit/edit.go#L212-L226)
- [gh issue create](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/issue/create/create.go#L180-L194)
- [gh issue list](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/issue/list/list.go#L109-L120)
- [gh pr create](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/pr/create/create.go#L391-L412)
- [gh pr list](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/pr/list/list.go#L115-L126)

The CloudyPad skill explicitly targets GitHub CLI 2.85.0. The same seven corrections were also checked against that exact version's declarations: [repo edit](https://github.com/cli/cli/blob/v2.85.0/pkg/cmd/repo/edit/edit.go#L181-L183), [issue create](https://github.com/cli/cli/blob/v2.85.0/pkg/cmd/issue/create/create.go#L138), [issue list](https://github.com/cli/cli/blob/v2.85.0/pkg/cmd/issue/list/list.go#L108), [PR create](https://github.com/cli/cli/blob/v2.85.0/pkg/cmd/pr/create/create.go#L343), [PR list](https://github.com/cli/cli/blob/v2.85.0/pkg/cmd/pr/list/list.go#L117).

The comma-separated label values are unchanged. The explicit `=false` on each enable-style option is important to preserve the intended disabling behavior.

### FastAPI Python Boilerplate

Source: [ZyntroAI/fastapi-python-boilerplate, pinned CLI reference line 73](https://github.com/ZyntroAI/fastapi-python-boilerplate/blob/71aa0f379f2b47eda5e0ca760486b4653254ba4c/docs/github-cli-gh-reference.md#L73)

Change `gh pr list --status open` to `gh pr list --state open`. The latter is supported by the [official v2.108.0 declaration](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/pr/list/list.go#L115-L126).

## Reproduce the focused check

From DocFlags v1.0.0, using Python 3.10+ and an installed GitHub CLI 2.46.0, run this script. It fetches the two pinned source files into memory, reads help from five fixed commands, and then compares the original with a copy changed only at the cited lines.

```bash
python - <<'PY'
import subprocess
from urllib.request import urlopen
from docflags import parse_help, source_lint

version = subprocess.check_output(["gh", "--version"], text=True)
if not version.splitlines()[0].startswith("gh version 2.46.0 "):
    raise SystemExit("Use GitHub CLI 2.46.0 to reproduce these counts.")
commands = ("repo edit", "issue create", "issue list", "pr create", "pr list")
specs = {
    tuple(("gh " + command).split()): parse_help(
        subprocess.check_output(["gh", *command.split(), "--help"], text=True)
    )
    for command in commands
}
cases = {
    "CloudyPad": {
        "url": ("https://raw.githubusercontent.com/PierreBeucher/cloudypad/"
                "b5925952099a968610f0abafcc5ac038cf4c1573/"
                ".opencode/skills/gh-cli/SKILL.md"),
        "changes": {
            565: ("--disable-issues", "--enable-issues=false"),
            567: ("--disable-wiki", "--enable-wiki=false"),
            569: ("--disable-projects", "--enable-projects=false"),
            697: ("--labels", "--label"),
            729: ("--labels", "--label"),
            921: ("--labels", "--label"),
            962: ("--labels", "--label"),
        },
        "expected": (66, 11, 4),
    },
    "FastAPI Python Boilerplate": {
        "url": ("https://raw.githubusercontent.com/ZyntroAI/fastapi-python-boilerplate/"
                "71aa0f379f2b47eda5e0ca760486b4653254ba4c/"
                "docs/github-cli-gh-reference.md"),
        "changes": {73: ("--status", "--state")},
        "expected": (5, 1, 0),
    },
}
for name, case in cases.items():
    with urlopen(case["url"], timeout=30) as response:
        original = response.read().decode("utf-8")
    before, count = source_lint(original, specs)
    lines = original.splitlines()
    for line, (old, new) in case["changes"].items():
        assert old in lines[line - 1]
        lines[line - 1] = lines[line - 1].replace(old, new)
    after, new_count = source_lint("\n".join(lines), specs)
    cleared = {f["line"] for f in before} - {f["line"] for f in after}
    assert count == new_count
    assert (count, len(before), len(after)) == case["expected"]
    assert cleared == set(case["changes"])
    print(name, f"{count} examples, {len(before)} -> {len(after)} findings",
          "cleared at", sorted(cleared))
PY
```

Expected focused results:

| Document | Matched examples (before and after) | Findings before | Findings after |
| --- | ---: | ---: | ---: |
| CloudyPad | 66 | 11 | 4 |
| FastAPI Python Boilerplate | 5 | 1 | 0 |

The four remaining CloudyPad results in this smaller catalog were not corrected in this experiment. A clear flag-name check is not proof of correct runtime behavior.

## Limits and false positives

The 29 raw findings from the wider targeted pass are **not** 29 confirmed defects:

- Version skew: the older help flagged `gh auth status --active` and `--json`; both are declared or added by the [v2.108.0 auth status implementation](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/auth/status/status.go#L263-L269). These are not defects against that newer version.
- Hidden/deprecated options: the older help omitted `gh repo list --public`, but [v2.108.0 still registers that option as a deprecated alias](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/repo/list/list.go#L109-L112). Help-only checking cannot establish that an omitted alias is invalid.
- Some commands forward flags to other programs or accept syntax that cannot be inferred safely from a help snapshot. Options with multiple possible intended replacements were not counted among the verified corrections.
- **Do not blindly apply suggestions.** In v1.0.0, a fuzzy suggestion of `--enable-issues` for `--disable-issues` can reverse the writer's intent. The proposed correction above is independently verified and includes `=false`; the same caution applies to wiki and project settings.
- DocFlags v1.0.0 skips unknown fence forms, some shell expansions, pipelines and shell control syntax, and stops checking a command's options when the arity of an unknown option is unclear. Match counts therefore describe the supported example subset, not the total number of commands in those documents.
- Even an accepted spelling can have invalid arguments, wrong permissions, unsafe effects or other semantic problems. The analysis tests reference compatibility and lint behavior only. Neither upstream file was modified during this audit.
