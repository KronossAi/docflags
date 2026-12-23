# Adaptable CLI help catalogs

DocFlags can use local help snapshots in Cobra, native kubectl, argparse,
plain Click/Typer, Clap-style, and GNU-style text formats. The automatic
classifier recognizes common layout markers, not every custom help renderer.
Use explicit format names when you know the source family.

The historical map from command prefix to help filename still works:

```json
{"rg": "rg-help.txt"}
```

For reproducible provenance across commands and snapshots, use the offline
manifest importer. Capture a help file yourself using a trusted local CLI
and an exact known version; do not capture or execute commands copied from
untrusted documentation. Import does not run binaries, fetch URLs or install
anything.

```shell
docflags import-catalog --output cli-help.json \
  --entry "rg" rg-help.txt "15.2.0" "local rg 15.2.0 --help" clap \
  --entry "uvicorn" uvicorn-help.txt "0.52.1" "local uvicorn 0.52.1 --help" click
docflags --catalog cli-help.json --recursive --require-match docs/
```

Each entry takes five values: literal command prefix, local UTF-8 snapshot
path, version, provenance description (or source URL), and format. The format
is one of `auto`, `cobra`, `kubectl`, `clap`, `click`, `argparse`, `gnu`.
The importer writes an exclusive new file (never overwrites), relative
snapshot paths and SHA-256 digests, and validates all sources before writing.
The normal linter re-verifies the digests. Source metadata records what the
user provided; it does not certify that source or its version.

Repeat the exact same prefix to combine complementary snapshots (e.g. local
and inherited options) only for the same CLI version/platform and syntax.
The manifest rejects version disagreement and conflicting declarations; it
does not silently mix incompatible versions. Use distinct catalogs for
documented versions with different flags.

## Limits

Plain help files are not machine-readable API schemas. The parser recognizes
structured option rows rather than example commands, supports aliases,
explicit boolean forms and common value metavars, and deliberately avoids
guessing ambiguity. The flag schema represents whether a separate value is
consumed, not complete multi-value arity or validation of values. Multi-value
options, optional separated values, custom parser output, colored/rich
box-rendered help, undocumented options and positional semantics remain
limited. Test the actual version before treating a warning as a confirmed
defect. No automatic installation, inference from untrusted documentation,
or executable capture is provided.

Cobra/pflag count options and optional attached-value declarations do not consume the next option. Boolean `--no-…` to `--…=false` hints are offered only when a Cobra/Go boolean is attested by the captured help (or a narrow verified built-in case); generic argparse, Click, GNU, pip and untyped catalogs do not inherit that assumption. Suggestions remain review hints rather than a runtime guarantee.

GNU help support includes common unsectioned prose headers, indented GNU tar headings, optional short attached values (`-i[SUFFIX]`), optional bare/attached forms (`--time` and `--time=WORD`) and grouped fixed-value aliases. The parser extracted every visibly declared long/short spelling in ten actual local GNU help outputs in a regression check; see [help evidence](../fixtures/benchmark/gnu-help-evidence.json). This does not establish hidden flags, every arity, or GNU find's separate expression grammar.
