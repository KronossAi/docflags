# Repository documentation audit

Run from the repository root and select the releases your docs target:

```bash
docflags audit --preset gh-2.46.0 --preset helm-3.17.3 --exclude generated
docflags audit --preset kubectl-1.35 --format json docs > audit.json
docflags audit --preset kubectl-1.35 --format sarif docs > audit.sarif
```

Directories are searched recursively for Markdown/MDX, skipping symlinks,
hidden directories, and common build/vendor directories. Exclusion globs
apply to discovered files and directories, not explicitly passed files. The audit
root defaults to the current directory; `--root` changes the path anchor and
default discovery directory. Explicit paths are still relative to cwd.
Use the repository root for SARIF uploads and only trusted catalogs/help files.
No examples run.

- **Read:** supported fenced shell records, excluding blank lines, comments,
  and console output. A structured-mode chain may yield multiple records
  on one line; an unsupported logical line yields one ignored record.
- **Checked:** records matched to a catalog command and submitted to flag checking.
  Checking may stop at an unsupported option. It does not validate values,
  side effects, version compatibility beyond the snapshot, or shell behavior.
- **Uncatalogued:** parsed records without a known catalog prefix, grouped by the
  executable rather than guessing subcommands.
- **Ignored:** unsupported records in otherwise supported fences. Prose and
  unsupported fences are outside this denominator, not silently counted as checked.
- **Coverage:** checked divided by read; undefined if nothing was read.

JSON includes all findings, coverage gates, and per-file/per-prefix inventory.
Markdown renders a summary and new finding details; SARIF 2.1.0 includes new
diagnostics and summary properties. The line number is the start of the shell
record, not necessarily the exact token column for a multiline command.

## Incremental selection and identical-document caching

Use `--changed-since REF` to restrict an audit to documentation changed since
an existing local Git reference. `--worktree` additionally includes local
changes. Both ordinary and document-target audits memoize complete identical
UTF-8 documents within a single invocation, with a bounded 64-entry / 4 MiB
serialized result store (128 KiB source and 256 KiB result per entry). The
active scan configuration and format are fixed; target decisions include the
exact declared versions and their catalog digests. Files are still opened and
validated, exact content is hashed rather than trusting timestamps, and
file-specific locations, fingerprints, baselines, coverage and resource gates
are recomputed. There is no on-disk cache, no reusable cached clean status
and no cross-invocation reuse; use `--no-cache` to disable the memo. Partial
version-target results are never cached. The output schema and exit codes do
not change when caching is enabled.

Development builds report `scan_scope.worktree_line_endings` for `--worktree`.
Repository `core.autocrlf` takes precedence. Otherwise a separate, read-only
query accepts a literal user `input`, `true` or `false` setting. Git still
applies repository attributes. A user config with includes, unsupported
values or an unverifiable file stops this comparison. With no setting,
the isolated Git defaults apply. System settings and global attributes
are outside this scope. Committed-only selection does not query user config.

## Resource boundaries

Recursive discovery stops after 50,000 directory entries or 2,048 selected
files, including excluded entries in the traversal budget. Ordinary lint,
audit, migration and review stop when the invocation exceeds 2,048 input
files, 128 MiB of UTF-8 input, 100,000 emitted/analyzed records or 20,000
findings; single documents retain their own byte/line/parser bounds. An exceeded
budget is exit **2**, never a successful partial validation. Narrow the file
selection or use the changed-file scope. Identical-document cache hits consume
all of the same logical input, record and finding budgets. Reported diff
previews are same-physical-line replacements with bounded 8 MiB output and
linear hunk generation, not a fuzzy rewrite. Document-target and discovery
modes retain their separate smaller limits and explicit partial states.

## Understand what was not checked

The additive `coverage_diagnostics` object reconciles with the existing totals:
`record_reasons` counts every ignored or uncatalogued record, and
`check_outcomes` counts every matched record once. JSON includes these counts
per file and globally, plus up to three source locations per reason across the
audit. Markdown and GitHub output summarize reasons; SARIF includes the global
object as run properties. No additional command text or argument values are
copied into the diagnostics.

- `uncatalogued-executable` means the executable has no selected catalog entry;
  `unmatched-command-prefix` means the executable is known but its invocation
  could not be matched (including unsupported subcommands or routing syntax).
- Lexer reasons distinguish unresolved expansions, unsupported operators,
  ambiguous wrappers/control flow, assignments without a command, malformed
  quoting, conservative-mode expansion markers, and parser-specific limits.
  They describe the actual rejection, not a guessed repair.
- `conditional-option-unverified` means a flag has source-attested parsing but conditional availability or unverified runtime semantics. The scan stops rather than declaring it invalid or assuming it is usable. For example, Task 3.55.0 accepts `--force-all` under its Gentle Force experiment, but the default parser rejects it. A literal-looking environment assignment alone does not establish effective configuration; do not treat this partial check as parser-end validation. uv 0.14.0 also recognizes some compatibility spellings to issue a separate runtime rejection; these are not treated as clean, including when a short option is clustered.
- `scanned-to-parser-end` means the option scan reached the end of the record;
  this does **not** certify it. Other outcomes identify a stop at an unknown
  option, unresolved short option, abbreviation, opaque argument, missing
  terminal value, explicit end-of-options marker or positional payload boundary.
  Usage mode may continue after an unresolved declared option.
- `scope_events` separately counts selected extraction events: nonblank lines
  in unsupported Markdown fences, console output, multiline data (including
  delimiters), suppressed shell lines, abandoned continuations, and records
  excluded by usage mode. `aws-rst-ambiguous-blocks` counts explicitly introduced AWS literal blocks rejected by the narrow extraction rule. Logical limit events may also produce an ignored
  record. These are **not** additional command counts. Prose and non-shell
  RST/AsciiDoc blocks are not comprehensively inventoried.

Use this information to choose the right pinned preset or supported parser mode
and review exclusions manually. A high match percentage can coexist with early
stops or excluded content. The existing `--min-coverage` and
`--require-match` gates, finding fingerprints, and exit statuses are unchanged.

## Baselines and CI

Keep a reviewed JSON audit snapshot and pass it with `--baseline prior.json`.
Matching uses a multiset of fingerprints based on repository-relative file,
command prefix, flag, and logical line context; unchanged findings can move
within a file, and additional identical occurrences still count as new.
Renames or edits to command context may reappear. The baseline must use the same shell mode and effective catalog, enforced
by a SHA-256 digest of sorted command prefixes, option names, aliases and
whether options consume an argument. Help prose and local snapshot paths are
not included in the digest or in the report. Keep a consistent root convention.

Exit codes: **0** no new findings or gate failures; **1** new findings;
**2** invalid input/configuration or a coverage gate failure. Reports are
printed for code 1 and coverage gate failures; input errors only go to
stderr. `--require-match` rejects zero checked records.
`--min-coverage PERCENT` compares the unrounded fraction and fails when the
denominator is undefined. Gates are optional; an audit with no findings is not
proof that a repository's examples work.
