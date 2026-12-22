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
