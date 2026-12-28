# DocFlags development log

## Baseline and priorities

The local branch started clean at `7dd85436687c359a755a17f517472afe7b31a6a0`, identical to the fetched main and v1.6.0 tag. [PyPI](https://pypi.org/project/docflags/1.6.0/) lists 1.6.0 for Python 3.10+. The checkout reports 43 presets. [GitHub Test 222](https://github.com/KronossAi/docflags/actions/runs/52001631849) passed all five jobs on this SHA. Ubuntu covers Python 3.10, 3.12 and 3.14 plus optional integrations. Windows runs only the alternate-shell module. The older roadmap's version statements are historical.

The document adapters feed shell records to discovery, which selects catalogs and project evidence. The interpreter checks only supported scopes. The resolution planner explains missing evidence. The historical 115-case linter corpus does not exercise the detector exit policy. MCP and VS Code use separate audit interfaces. No external adoption is inferred from CI or local tests.

[GitHub CLI #14718](https://github.com/cli/cli/issues/14718) and [Databricks CLI #5252](https://github.com/databricks/cli/issues/5252) illustrate stale flags in help and generated documentation. [ShellCheck](https://github.com/koalaman/shellcheck) covers shell syntax and semantics. [RunDoc](https://github.com/eclecticiq/rundoc) runs documentation blocks. DocFlags can instead expose incomplete evidence and verify versioned flag contracts without running examples. This is a scope comparison, not a head-to-head accuracy study.

| Priority | Observed risk | Evidence and cost |
| --- | --- | --- |
| 1 | An abandoned continuation can leave a clean detector exit | Existing shell boundary signal, high confidence, low cost |
| 2 | Whitespace and comments can block otherwise complete checks | Require literal, standalone non-command evidence, low cost |
| 3 | Windows and Unix results differ for source and reference discovery | Separate real CRLF semantics, path handling and platform-specific fixtures, medium cost |
| 4 | Incomplete version, wrapper and parser graphs | Require versioned proof and independent controls per grammar, higher cost |

## Lot 1 — Preserve abandoned continuations

Review by commit subject `fix(detector): report abandoned shell continuations as incomplete` on `feature/codex-development`. Local review only.

- Changed `docflags.py`, `docflags_discovery.py`, `docflags_resolution_plan.py`, `tests/test_detector_fragments.py`, `docs/command-discovery.md`, `CHANGELOG.md` and this log.
- A known curl example followed by a dangling Bash or PowerShell continuation previously returned 0. It now returns 2 with a bounded source location. Proven findings still return 1. The continuation rules come from the existing lexers. See [Bash §3.1.2.1](https://www.gnu.org/software/bash/manual/bash.pdf#page=12) and [PowerShell parsing](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_parsing#line-continuation). A truncated example is not proof of a runtime syntax error.
- Windows, CPython 3.12.10, UTF-8, Git Bash on PATH. `python -B -m unittest discover -s tests -p test_detector_fragments.py` ran 5 tests successfully after 9 failed subcases and one error on the unmodified engine. The tests cover CLI text/JSON, project aggregation, bounded samples, redaction, source lines, Bash, PowerShell, Markdown, RST and AsciiDoc. `python -B tools/evaluate_fixtures.py --fail-on-regression` matched 115/115 before and after.
- `python -B -m unittest discover -s tests` ran 725 tests in 99.424 s, 677 passed, 26 skipped, 18 failures and 4 errors. All 22 failing test IDs reproduced on an isolated `git archive v1.6.0` replay of the 12 affected modules (86 tests, 3 skips). These cover changed-document selection, paths, local scripts, tasks, help and completions. No claim of a clean Windows suite. Optional MCP SDK absent.
- Compatibility target remains Python 3.10+, JSON v1 with additive reasons. Only 3.12.10 tested locally. Counts and record budgets intentionally include one extra record per abandoned command. Default inventory, audit, release workflows and package versions unchanged. No general inference about unsupported code blocks or arbitrary shell fragments. Next priority is standalone non-command lines.

## Lot 2 — Exclude standalone layout

Lot 1 is `d0e4136`. Review this lot by subject `fix(detector): ignore standalone shell layout without losing context`.

- Changed `docflags.py`, `tests/test_detector_fragments.py`, `docs/command-discovery.md`, `CHANGELOG.md` and this log. Same compatibility and interface boundaries as lot 1. No release metadata changes.
- On the curl control, adding whitespace or a shell comment previously changed exit 0 to 2. Both now preserve 0. Comments alone still return 2. The tests retain command locations inside quotes and pipelines, unresolved assignments, incomplete prompts, continuation bodies and the earlier working-directory barrier. Risk is a change to counts and routing when layout previously disabled lock evidence. A script-style hash comment is interpreted under the declared dialect, not as a root prompt.
- CPython 3.12.10 on Windows. `python -B -m unittest` with the 16 modules listed below ran 99 tests, 98 passed and the optional MCP integration skipped. `python -B tools/evaluate_fixtures.py --fail-on-regression` matched all 115 cases. Node 24.22.1, `node --test --test-concurrency=1 "integrations/vscode/*.test.js" "tests/playground/*.test.mjs"` ran 44 tests, 42 passed and 2 skipped. No installed VSIX or browser claim.

```text
test_detector_fragments test_command_interpretation test_detector_target_resolution test_resolution_plan
test_project_scope_discovery test_detector_execution_files test_audit_diagnostics test_structured_shell
test_powershell test_parser_adversarial test_workflow_format test_mcp test_mcp_document_targets
test_locked_local_invocation test_managed_lock_invocation test_release_preflight
```

Independent static README replay, pinned before implementation. Read each UTF-8 document in memory, check the Git blob ID, then compare `command_records` with empty specs, structured mode, prompted fences, diagnostics, prefix evidence and route context. Only detector mode changes. For the 228 retained records, line, tokens, key, reason and prefix evidence matched. Each removed record was independently checked for a blank or comment line after accounting for Markdown quotation. No example was run. Timings are local medians of nine warm parses excluding network, not an end-to-end speed claim.

| Document | Records before → after | Comments | Blank | Median ms before → after |
| --- | ---: | ---: | ---: | ---: |
| [fzf](https://github.com/junegunn/fzf/blob/d93e5f50dda634a158f4f857a8df397a3e22c4a8/README.md) | 167 → 104 | 45 | 18 | 3.82 → 3.38 |
| [uv](https://github.com/astral-sh/uv/blob/26bb5c78b06c26b55bf29f766eeb5ab703ad0f1d/README.md) | 29 → 25 | 4 | 0 | 0.83 → 0.67 |
| [bat](https://github.com/sharkdp/bat/blob/902b7eb37fd4b14d9820d7aa46dceb53f447d419/README.md) | 128 → 99 | 16 | 13 | 2.53 → 2.33 |

These are three convenience samples, not labeled evidence for general command accuracy. Next priority is Windows parity for preserved source bytes and positive-only reference tables.

## Lot 3 — Preserve generated completion evidence across line endings

Lot 2 is `23e69f5`. Review this lot by subject `fix(discovery): read CRLF completion tables with byte-exact provenance`. All three commits are local review candidates. The test results below do not authorize a release.

- Changed `docflags_generated_completions.py`, `tests/test_generated_completions.py`, `tests/test_help_discovery.py`, `docs/adaptable-catalogs.md`, `CHANGELOG.md` and this log. No global newline conversion. Hashes and input limits still use original bytes. The native help test now computes the expected hash from the saved file, since Windows can translate line endings on write.
- Read the [pinned sing-box table](https://github.com/amnezia-vpn/amnezia-box/blob/16724484cfa00d9b2c14d8280dc055564e2e12ba/release/completions/sing-box.bash) as UTF-8 data only. Compare `cobra_bash_specs` for the upstream LF text and an in-memory CRLF copy. Before, LF returned 34 scopes and 297 per-scope spellings and CRLF returned zero. After, both dictionaries were identical at 34 and 297. This is a known control from the existing reference guide, not a held-out sample.
- Windows CPython 3.12.10 with Git Bash. `python -B -m unittest test_generated_completions test_help_discovery test_cross_reference test_completion_reference test_detector_help_catalog test_detector_fragments` with `tests` on PYTHONPATH ran 40 tests successfully. The new cases check LF, CRLF, mixed endings, bare CR rejection, dynamic tables, raw hashes and unresolved status. `python -B tools/evaluate_fixtures.py --fail-on-regression` matched all 115 cases.
- Cumulative `python -B -m unittest discover -s tests` ran 731 tests in 94.356 s, 687 passed, 26 skipped, 14 failures and 4 errors. All remaining failures and errors match IDs reproduced on v1.6.0. Three completion failures and one expected-hash failure are resolved. No hosted CI run on these commits. Python 3.10+ remains the compatibility target.
- Risk is limited to positive reference evidence. Recognizing more tables can expose conflicts. A completion is never a verified runtime contract. No change to executable scripts, direct shebang handling or publication workflows.
- Next priority is to isolate Windows source and task fixtures that silently write CRLF. Check explicit interpreter calls separately from direct execution, preserve byte-sensitive behavior, and investigate Git worktree selection and path forms independently.

## Lot 4 — Distinguish case aliases from separate task files

Lot 3 is `f89a807`. Review this lot by subject `fix(tasks): disambiguate filename case on insensitive filesystems`.

- Changed `docflags_project_tasks.py`, `tests/test_project_tasks.py`, `docs/adaptable-catalogs.md`, `CHANGELOG.md` and this log. The task failures were traced to filename lookups, independently of newline handling. One `Justfile` and one `Taskfile.yml` both yielded unresolved inventories on Windows. The same test also attributed a `Makefile` declaration to `makefile`.
- When supported names differ only by case and both match, inspect the actual directory entries under a 30,000-entry cap. Preserve distinct candidates and Make precedence. The ambiguity test now creates `justfile` and `.justfile` on all hosts, plus a separate case-only pair where supported. Symlinks remain excluded. No recipe is executed. Risk is extra directory work when case aliases overlap. Missing proof or a directory limit still causes abstention.
- Windows CPython 3.12.10, Git Bash, UTF-8, Python 3.10+ target. `python -B -m unittest test_project_tasks test_project_scope_discovery test_resolution_plan test_detector_fragments test_residual_review` with `tests` on PYTHONPATH passed 38 tests. `python -B tools/evaluate_fixtures.py --fail-on-regression` matched 115/115. Replaying the same 12 modules as the tag now runs 90 tests including new regressions, with 12 failures, 4 errors and 3 skips, down from 18 failures and 4 errors.
- Final `python -B -m unittest discover -s tests` ran 733 tests in 86.270 s. 691 passed, 26 skipped, 12 failed and 4 errored. The remaining 16 IDs all failed on the tag. Treat the branch as ready for review only. No hosted results for the branch and no release actions.

### Remaining Windows failures by module

| Area | Modules | Failures + errors |
| --- | --- | ---: |
| Local script and interpreter contracts | `test_shell_case_discovery`, `test_verified_scalar_local`, `test_node_parseargs`, `test_standalone_python_discovery` | 11 |
| Git worktree selection | `test_changed_documents`, `test_target_audit` | 2 |
| Path representation and invalid filename fixture | `test_docflags`, `test_onboarding`, `test_workspace_safety` | 3 |

Next priority is a byte-controlled LF/CRLF and direct/explicit interpreter matrix for the 11 script cases. Do not normalize executable sources to satisfy fixture expectations. Verify the supported contract for each route.

## Supervision follow-up from db2e44a

Local review only on feature/codex-development, Windows CPython 3.12.10 (target 3.10+), PyYAML 6.0.1. Independent controls 001–005 were copied into development scratch space and replayed against the local engine. Only detector, parser, structured and Git checks were invoked. No release checks or external requests. The following entries identify local commits by subject.

### D1 — fix(powershell): preserve commands after quoted at signs and comments

- Files: docflags.py, docflags_powershell.py, docflags_resolution_plan.py, tests/test_powershell.py, CHANGELOG.md and this log.
- Independent detector control 001 went from 4 discrepancies to 0 across 9 cases. Control 002 powershell went from 3 to 0 across 6 checks (structured CLI, audit and direct MCP function). Quoted suffix now exposes the finding on line 4. Unclosed data yields exit 2. A real here-string hides only its body in the control.
- `python -B -m unittest test_powershell test_audit_diagnostics test_detector_fragments test_mcp test_cloud_shell_examples test_parser_adversarial` ran 41, one optional skip, no failures. No MCP transport test. Risk is confined to the shared reader's literal PowerShell subset. Arbitrary compound statements and dynamic bodies are not evaluated. Next: D4 contract boundaries.

### D4 — fix(argparse): preserve unresolved obligations at the option terminator

- Files: docflags.py, docflags_contracts.py, tests/test_argparse_required_contracts.py, tests/test_argparse_exclusive_contracts.py, CHANGELOG.md and this log.
- Control 003 (python -B ../work/controle-003.py . --scratch ../work) changed from 7 false successes, 10 agreements and 1 abstention to 0 false successes, 10 agreements and 8 abstentions. Both CLI modes returned 2 instead of 0 on the incomplete child case. Two unrelated inventory discrepancies remained for D5.
- python -B -m unittest test_argparse_contracts test_argparse_exclusive_contracts test_argparse_factory_catalog test_argparse_numeric_contracts test_argparse_required_contracts test_command_interpretation test_resolution_plan ran 42 successfully. No change to unverified positional semantics. Prior ambiguous values can now yield an incomplete result even with an explicit end marker. Next: D6 project isolation.

### D6 — fix(discovery): bind nested documents to verified project markers

- Files: docflags_discovery.py, docflags_project_tasks.py, tests/test_project_scope_discovery.py, docs/adaptable-catalogs.md, CHANGELOG.md and this log.
- python -B ../work/controle-004.py . --scratch ../work reduced 8 discrepancies to 0 across 16 direct versus multi-project comparisons. All 8 priority controls passed. The CLI attributed the document to the child and matched its SHA-256.
- python -B -m unittest test_project_scope_discovery test_project_tasks test_resolution_plan passed 25 tests, including unreadable lookup and single document ownership. Case-sensitive Linux was not available locally. Alias lookups use non-following stat calls and fail closed on errors. No change to traversal budgets. Next: D5 inventory completeness.

### D5 — fix(report): flag truncated subcommand lists independently of graph coverage

- Files: docflags_command_detection.py, docflags_command_interpretation.py, docflags_discovery.py, tests/test_command_interpretation.py, docs/command-discovery.md, CHANGELOG.md and this log.
- Control 003 now reports 0 inconsistencies (previously 2 at 33 and 40 names after D4). Lists of 31 and 32 are complete. All last children still resolve and invented children are rejected. Standalone and entrypoint suggestions retain the cap.
- python -B -m unittest test_command_interpretation test_detector_help_catalog test_cross_reference test_azure_command_inventory passed 23 tests. Additive JSON fields, no verdict change for display truncation. Reference evidence remains open. Next: D3 worktree selection.

### D3 — fix(git): isolate worktree autocrlf selection from user config

- Files: docflags_git.py, tests/test_changed_documents.py, docs/audit.md, SECURITY.md, CHANGELOG.md and this log.
- Independent control 002 git_scope went from 2 discrepancies to 0 across six LF/CRLF, tracked and untracked checks. python -B -m unittest test_changed_documents test_target_audit test_resource_limits ran 25, 4 skipped, no failures. Additional controls cover real edits, repository overrides, attributes and unsafe or ambiguous config.
- The first two grouped attempts failed in Git init after a test restored the entire environment, dropping an empty Git value on Windows. The fixture now restores only two settings. No Git setting was written to the user's profile. Git 2.54.0.windows.1 tested. Bounded direct config only, no includes, system policy or global attributes. Unsupported user settings may block worktree selection. Committed-only comparison unchanged. Next: D7 terminal actions.

### D7 — fix(argparse): abstain on unknown options before terminal actions

- Files: docflags_contracts.py, tests/test_argparse_contracts.py, docs/command-discovery.md, CHANGELOG.md and this log.
- python -B work/controle-005.py parser repo (from development workspace) changed 3 divergences to 3 explicit abstentions with 9 decisions unchanged. Missing and invalid values before help still fail. Help following -- does not terminate parsing.
- python -B -m unittest test_argparse_contracts test_argparse_exclusive_contracts test_argparse_factory_catalog test_argparse_numeric_contracts test_argparse_required_contracts test_command_interpretation test_resolution_plan ran 44 successfully. Only adjacent, simple unknown spellings and exact terminal actions in the same scope are covered. Parent routing may already be unresolved.
- Cumulative checks: python -B -m unittest discover -s tests ran 743 tests in 103.770 s, 703 passed, 26 skipped, 10 failures and 4 errors. All 14 remaining IDs were present on db2e44a. The two worktree failures are resolved. python -B tools/evaluate_fixtures.py --fail-on-regression matched 115/115. Node 24.22.1 with --test --test-concurrency=1 for VS Code and playground ran 44 tests, 42 passed and 2 skipped. All detector-related Supervision controls replayed without discrepancies, retaining the Argparse abstentions. No benchmark or release workflow edits. Next: independent review and LF/CRLF controls for the 11 local script cases.

## Windows portability review 008 - local script evidence

- Base 588f3124cda15e6604a6a0a19401a8654cc683ff, feature/codex-development. DocFlags 1.6.0 declarations unchanged, Python 3.10+ target. Local Windows checks used CPython 3.12.10, Node 24.22.1 and Git Bash 5.3.9, with tests on PYTHONPATH and Git bin on PATH.
- Before changes, python -B -m unittest test_shell_case_discovery test_verified_scalar_local test_node_parseargs test_standalone_python_discovery test_docflags test_onboarding test_workspace_safety ran 51 tests, 35 passed, 2 skipped, 10 failures and 4 errors. Eleven affected script tests assumed text mode preserved LF. The getopts native control also assumed /bin/sh existed.
- Files changed: tests/test_node_parseargs.py, tests/test_shell_case_discovery.py, tests/test_standalone_python_discovery.py, tests/test_verified_scalar_local.py, tests/test_script_line_endings.py and this log. Write fixture bytes explicitly, including valid targets for negative symlink tests. Resolve sh on PATH for the locally authored control. No detector, benchmark or release changes.
- python -B -m unittest -v test_shell_case_discovery test_verified_scalar_local test_node_parseargs test_standalone_python_discovery test_script_line_endings ran 29 tests, 27 passed, 2 pre-existing skips for fixed Unix binary paths. The two new tests exercise 66 static checks across LF, CRLF and LF headers with CRLF bodies, including CRLF documents, valid and invented flags, exact source digests where available, and exit 2 with no findings on insufficient proof.
- Low regression risk confined to tests. Shell contracts require LF throughout. Python and Node explicit interpreters support CRLF in these examples. Direct calls and Node bin bindings require an exact header. No assertion of runtime portability or external adoption. Next: path serialization and control characters.

## Windows portability review 008 - paths and handoff

- Based on 3a5906021466a3c47eb3d5fce83b18763988e7b7. Files changed: docflags.py, docflags_onboarding.py, tests/test_onboarding.py, tests/test_workspace_safety.py and this log. DocFlags 1.6.0 declarations and Python 3.10+ target unchanged. Checked on Windows with Python 3.12.10.
- Two production serialization defects used native separators for generated catalog references and GitHub annotation paths. Use pathlib POSIX rendering at those two boundaries. Preserve relative parent traversal, escape annotation properties after conversion and keep diagnostic JSON native. A third failure occurred during test setup before input validation. Check the original newline path without creating it and reject an existing file containing U+2028.
- python -B -m unittest test_docflags test_onboarding test_workspace_safety passed all 25 tests, including a nested catalog round trip, native and slash input, spaces, comma and percent escaping. python -B -m unittest test_shell_case_discovery test_verified_scalar_local test_node_parseargs test_standalone_python_discovery test_docflags test_onboarding test_workspace_safety test_script_line_endings ran 54 tests in 9.354 s, 52 passed, 2 unchanged skips, no failures or errors. All 14 original cases passed. python -B -m unittest discover -s tests -p test_script_line_endings.py also passed both tests without PYTHONPATH.
- python -B tools/evaluate_fixtures.py --fail-on-regression matched 115/115 unchanged local cases. No external accuracy estimate. Low regression risk for Windows consumers comparing serialized paths literally. No Linux, hosted CI or full combined suite run here. Next: Supervision to replay the combined snapshot with Publication handling P7 and Supervision reconstructing C1. No stable release decision.

## Review 014 - verify Dockerfile and workflow YAML comparison probes

- Applied Comparateurs-013.patch to 8f3d5d61e4487d42bd5abfccc8415c1bc0904f61 on feature/codex-development. The six-file Git binary diff has SHA-256 724aeba8d91674f0a5aa89906723f51fd928fa9af646293c71aa91ed35902e9d. Only this tracking entry is additional.
- Files: tools/verified_probe.py, tools/replay_dockerfile_oracle.py, tools/replay_workflow_yaml_oracle.py, tests/test_verified_probe.py, docs/development-roadmap.md and docs/document-formats.md. Require an independently approved binary digest and Go path, main module, dependency version and sum. Reject replacements and duplicate records. Compare literal YAML values exactly and retain checks with optimization enabled.
- Windows, CPython 3.12.10, local PyYAML 6.0.1, tests on PYTHONPATH. Before integration, python -B -m unittest test_dockerfile_format test_workflow_format passed 7/7. After integration, python -B -m unittest -v test_verified_probe test_dockerfile_format test_workflow_format passed 10/10 in 0.704 s. Repeating with -B -O passed 10/10 in 0.940 s. No skips.
- Eight CLI checks across both replay scripts and both modes used tests/test_verified_probe.py as an inert input path. Omitting --expected-sha256 returned 2 and supplying 64 zeros returned 1, all with empty stdout. git diff --cached --check passed.
- DocFlags 1.6.0 and Python 3.10+ target unchanged. Existing replay callers must supply the new option and a trusted Go toolchain. Metadata and parser responses were simulated. No native probes, full suite or CI run here. Next: independent review, then separate qualification of native binaries, pinned PyYAML 6.0.3 and the BuildKit upgrade. BuildKit remains at v0.20.2.

## Review 015 - Dockerfile probe dependencies

- Base f34d30d68ae3c92e8c87530473031f92d5e753b6. Changed tools/dockerfile_oracle/go.mod, tools/dockerfile_oracle/go.sum, tests/test_verified_probe.py, docs/development-roadmap.md and this log. DocFlags 1.6.0, Python 3.10+ and the Python runtime dependencies are unchanged.
- The previous BuildKit v0.20.2 pin predates the fixes for [GHSA-4c29-8rgm-jvjj](https://github.com/advisories/GHSA-4c29-8rgm-jvjj) and [GHSA-4vrq-3vrq-g6gg](https://github.com/advisories/GHSA-4vrq-3vrq-g6gg) in v0.28.1 and [GHSA-7236-3392-c5c6](https://github.com/advisories/GHSA-7236-3392-c5c6) and [GHSA-72x6-4j93-7w86](https://github.com/advisories/GHSA-72x6-4j93-7w86) in v0.31.1. Selected [v0.35.2](https://github.com/moby/buildkit/releases/tag/v0.35.2) for the additional security fixes. The [upstream module](https://github.com/moby/buildkit/blob/v0.35.2/go.mod) requires Go 1.26.8. No runtime exposure assessment or alert closure is implied.
- Used the [Go 1.27.5 Windows amd64 ZIP](https://go.dev/dl/go1.27.5.windows-amd64.zip), SHA-256 `d32fac0b088b92c35df5c230fd5e8a71f3b68c5196c5c53dd349cbcb989e1847`, in a private temporary directory. Local toolchain, workspace disabled, CGO disabled. Ran `go mod edit -go=1.26.8 -require=github.com/moby/buildkit@v0.35.2` then `go mod tidy` against proxy.golang.org and sum.golang.org. All 16 module and go.mod sums matched the public checksum records for eight versions.
- With GOPROXY=off and the same verified cache, initialized a fresh module from main.go alone using `go mod init docflags.example/dockerfileprobe`, then repeated the edit and tidy. Byte-identical go.mod SHA-256 `1012ee98945ab4df861238a156643d9479e5cb8b0e7e9214aa163bbe420e7925` and go.sum SHA-256 `e5e860e6b3e01ec7fd4eddea1f981c89b0b4d5f0e5ab32ced7991d36f922f051`. In the checkout, `go mod tidy -diff` was empty and `go mod verify` reported all modules verified. `go list -mod=readonly -deps` and `go version -m` identified BuildKit and four linked dependencies. typeurl/v2 moved to v2.3.0 and protobuf to v1.36.12. pkg/errors and vtprotobuf stayed pinned. gogo/protobuf dropped out of the selected graph.
- Offline `go build -mod=readonly -buildvcs=false -trimpath` from both source directories with the same cache and GOARCH=amd64 yielded identical binaries per target. Observed SHA-256 values were `1292b04a0239a1dce15d84fa1972078a292b7913f34f44e29ab5097f0d9e94d2` for Windows and `8ebd2dfa81fbd0d8835ca4fc93548556c88c67b38d2266ade7de16f86a20cf2f` for Linux. All five embedded dependency sums matched go.sum. These are local observations only. Neither binary was run or approved.
- Windows CPython 3.12.10, PyYAML 6.0.1, tests on PYTHONPATH. `python -B -m unittest -v test_verified_probe test_dockerfile_format test_workflow_format` passed 11/11. Repeating with `-B -O` passed 11/11. Temporary controls rejected both old directives from the base, Go 1.26.7, BuildKit v0.35.1 and v0.35.2-rc1. The updated manifest passed. No changed comparison expectations.
- Risk is confined to the auxiliary probe and build prerequisites. The newer parser may differ from historical results. Next: independently verify the build and approve the platform-specific digest before native comparison. No hosted CI or full suite run in this lot.
