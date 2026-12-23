# Audit CLI version migrations

Choose **both** source and target versions explicitly. DocFlags never guesses the CLI version that a repository uses. It compares recognized option spellings in captured help, and can report which source-recognized options in your existing examples no longer appear in target help. It does not execute examples or automatically change them.

## Compare catalogs

```sh
docflags compare-catalogs --from-preset kubectl-1.17.17 --to-preset kubectl-1.35
```

This produces option additions, spellings missing in the target, changes in recorded argument arity or canonical aliases, and coverage gaps. A command in only one catalog is a **coverage gap**, not evidence the executable removed that command. Use `--format json` for machine-readable details.

## Find affected Markdown examples

```sh
docflags migrate --from-preset kubectl-1.17.17 --to-preset kubectl-1.35 --root . --require-match
```

For example, `kubectl run --generator=run-pod/v1` appears in the source help and not in the 1.35 target help. A migration scan flags the spelling at the example's original line. Do not remove flags blindly: consult the CLI release notes and verify the replacement matches the desired behavior. The same mechanism supports custom catalogs via `--from-catalog` and `--to-catalog` using existing captured help files and their manifests.

Exit status: `0` no missing option in matched examples, `1` at least one source-documented option is missing in target help, `2` input or scope error. Arity and alias changes are review findings unless `--fail-on-review` is set. Use `--require-match` to reject a scan with no shared covered examples. Unknown source option arity stops analysis of subsequent arguments, and neither dynamic shell expressions nor payload arguments are guessed. The default migration shell mode is structured; conservative mode is available. `compare-catalogs` itself returns 0 for differences and 2 for invalid inputs or no overlap.

## Versioned inherited options

In structured mode, the built-in kubectl (1.17.17, 1.29.0, 1.35), Helm 3.17.3 and selected gh 2.46/2.108 parent groups can confidently match `kubectl -n demo get pods`, `helm --namespace demo list`, or `gh pr -R owner/repo list`. Only options evidenced by that version's parent help and also present on the leaf are routed. Unknown options before a subcommand, unverified parent flags and arbitrary aliases are not guessed. The verified routes are part of the structured audit baseline digest; recreate old structured-mode baselines after upgrading if the digest changes. Custom catalogs currently use exact literal prefixes only.

## MCP

`compare_cli_versions` accepts `source_preset`, `target_preset`, optional `markdown`, and optional `shell_mode`. It returns bounded results and coverage counts; no network, paths or executable access. If Markdown is omitted it compares the captures; if supplied it reports only affected occurrences.
