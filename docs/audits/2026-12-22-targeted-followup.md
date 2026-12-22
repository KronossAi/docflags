# Targeted CLI documentation audit: Helm list and GitHub PR review filters

**Result:** DocFlags v1.1.1 identified two flag corrections validated against actual CLI help and official documentation in public documentation. Both corrections were reported upstream as documentation issues; no patch merge, adoption or maintainer endorsement is claimed.

## Scope and method

We screened 60 candidate repositories returned by six GitHub Markdown searches for command names and potentially invalid flags: `kubectl run` + `--replicas` or `--serviceaccount`, `helm list` + `--long` or `--tiller-namespace`, and `gh pr list` + `--status` or `--reviewer`. From these, selected 20 distinct public, nonarchived repositories with a reported push in 2026 (19 since September 1), excluding previously audited repositories, explicitly historical examples and some redundant documents. The pinned files were retrieved via GitHub API and checked by [DocFlags v1.1.1](https://github.com/KronossAi/docflags/tree/v1.1.1), using all four built-in presets. No examples were executed.

| Sampling step | Count |
|---|---:|
| Candidate repositories screened | 60 |
| Distinct selected repositories/documents | 20 |
| Documents with matched examples | 13 |
| Matched examples | 73 |
| Raw findings | 14 |
| Distinct corrections validated against CLI help | 2 |

Only the two validated cases are linked below. The unreviewed candidate findings are not published as defects.

13 files had matches; 12 files had raw findings. This is intentionally a targeted diagnostic sample, not an estimate of defect prevalence. We used repository push dates as an activity indicator, not proof that each document is actively maintained.

## Two verified corrections

### Helm 3

[awesome-kubernetes, lesson line 134](https://github.com/bhagirath00/awesome-kubernetes/blob/0a0835283d9d0b2c849f51e9cd246b3eaac94e8b/Module%2010%20-%20Package%20Management/Chapter%2031%20-%20Helm%20Basics/04-helm-commands.md#L131-L134)

The lesson uses `helm list --all-namespaces --long` to show chart versions. Its companion [architecture lesson](https://github.com/bhagirath00/awesome-kubernetes/blob/0a0835283d9d0b2c849f51e9cd246b3eaac94e8b/Module%2010%20-%20Package%20Management/Chapter%2031%20-%20Helm%20Basics/02-helm-architecture.md#L52) explicitly describes Helm 3 as the current version, but does not pin a patch release. In Helm 3.17.3, the official command's default table already includes the CHART and APP VERSION columns; see [command source](https://github.com/helm/helm/blob/v3.17.3/cmd/helm/list.go#L181-L184) and [flag declarations](https://github.com/helm/helm/blob/v3.17.3/cmd/helm/list.go#L112-L130). Proposed minimal patch:

```diff
-helm list --all-namespaces --long
+helm list --all-namespaces
```

Actual `helm list --help` captured from the [Helm 3.17.3 Linux amd64 release](https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz), checked against the [official SHA-256 checksum](https://get.helm.sh/helm-v3.17.3-linux-amd64.tar.gz.sha256sum): `ee88b3c851ae6466a3de507f7be73fe94d54cbf2987cbaa3d1a3832ea331f2cd`. Capture exited successfully and listed 35 long options, including `--all-namespaces` but not `--long`. DocFlags reported six matched commands and one finding in the original file, and six matched commands and no findings after the proposed one-line edit.

### GitHub CLI PR review filter

[club-unison, git-worktree skill line 751](https://github.com/chronista-club/club-unison/blob/8948105270c13bd8c824f17a15c5e96ca48b022d/.claude/skills/git-worktree/SKILL.md#L748-L753)

The skill attempts to list open PRs needing the logged-in user's review. The captured help for the installed [GitHub CLI 2.46.0](https://github.com/cli/cli/releases/tag/v2.46.0) (Debian 2.46.0-3) lists `--search` and `--state` but not `--reviewer` on `gh pr list`. This remains consistent with the newer [v2.108.0 option declarations](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/pr/list/list.go#L115-L126). [GitHub's reviewer search documentation](https://docs.github.com/en/search-github/searching-on-github/searching-issues-and-pull-requests#search-by-pull-request-review-status-and-reviewer) describes the `review-requested` qualifier; it includes relevant team review requests as well as requests to the user. For directly assigned reviews only, use `user-review-requested:@me` instead.

```diff
-gh pr list --reviewer @me --state open
+gh pr list --search "review-requested:@me" --state open
```

The document did not pin the GitHub CLI version. DocFlags reported two matched commands and one finding using actual 2.46.0 help, then two matched commands and no findings after the edit. The search service's results were not exercised. This validation is a spelling and documented-intent check, not an authenticated GitHub integration test.

Both candidate documents were confirmed identical to their corresponding default-branch files at inspection time. Each project's public contribution guide welcomes documentation improvements ([awesome-kubernetes](https://github.com/bhagirath00/awesome-kubernetes/blob/main/CONTRIBUTING.md), [club-unison](https://github.com/chronista-club/club-unison/blob/main/CONTRIBUTING.md)). Issue and PR searches did not identify duplicate reports for these corrections. Both corrections were reported upstream: [awesome-kubernetes #3](https://github.com/bhagirath00/awesome-kubernetes/issues/3) and [club-unison #154](https://github.com/chronista-club/club-unison/issues/154), opened on December 22, 2026 after the audit.

## Reproduce the two focused results

Using a local checkout of DocFlags v1.1.1 and the exact installed binaries named above, run the following Python script. It fetches pinned documents as data and invokes only trusted CLI help, not any of their example commands. Set the environment variables `HELM_BIN` or `GH_BIN` if needed.

```python
import os
import subprocess
from urllib.parse import quote
from urllib.request import urlopen
from docflags import parse_help, source_lint

cases = [
    (
        "bhagirath00/awesome-kubernetes",
        "0a0835283d9d0b2c849f51e9cd246b3eaac94e8b",
        "Module 10 - Package Management/Chapter 31 - Helm Basics/04-helm-commands.md",
        "helm list", [os.getenv("HELM_BIN", "helm"), "list", "--help"],
        134, " --long", "", 6,
    ),
    (
        "chronista-club/club-unison",
        "8948105270c13bd8c824f17a15c5e96ca48b022d",
        ".claude/skills/git-worktree/SKILL.md",
        "gh pr list", [os.getenv("GH_BIN", "gh"), "pr", "list", "--help"],
        751, "--reviewer @me", '--search "review-requested:@me"', 2,
    ),
]
for repo, revision, path, command, help_cmd, line, old, new, expected in cases:
    url = f"https://raw.githubusercontent.com/{repo}/{revision}/{quote(path)}"
    with urlopen(url, timeout=30) as response:
        original = response.read().decode("utf-8")
    specs = {tuple(command.split()): parse_help(
        subprocess.check_output(help_cmd, text=True)
    )}
    before, matched = source_lint(original, specs)
    lines = original.splitlines(keepends=True)
    assert old in lines[line-1]
    lines[line-1] = lines[line-1].replace(old, new, 1)
    after, corrected = source_lint("".join(lines), specs)
    assert [f["line"] for f in before] == [line]
    assert matched == corrected == expected
    assert not after
    print(repo, matched, len(before), "->", corrected, len(after))
```

Expected results: `awesome-kubernetes 6 1 -> 6 0`, `club-unison 2 1 -> 2 0`.

The broader sample was an exploratory scan, not a fully reproducible benchmark; the two focused cases above are pinned and reproducible.

## Limitations

- Other raw findings are not presented as confirmed defects. Several repeated the same reviewer-filter error across related examples; some involved older Kubernetes deployment syntax whose intended version was unclear. We did not treat each as a separate outreach opportunity.
- The presets are explicitly version-scoped and cover only selected commands. Version skew, intentionally historical examples, deprecated or hidden options and forwarded arguments can produce false positives. A zero result does not mean a file is correct.
- Inline code, some indented fences, promptless console samples, command substitutions and control syntax are skipped by the current scanner; seven retrieved documents had no matching supported examples.
- The lint checks only recognized flag names and approximate argument structure. Search-query semantics, cluster state, authentication, deployment behavior and end-to-end command execution were not tested.
- All suggested edits were tested in copies. No third-party repository files were modified; the two documentation issues linked above were filed after testing.

*Disclosure: AI assisted the audit and preparation of this report. The findings were checked with actual CLI help and official documentation/source, as described above.*
