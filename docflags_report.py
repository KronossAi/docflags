"""Repository audit reports; totals describe supported fenced shell records only."""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

from docflags_onboarding import markdown_files, merge_presets
from docflags_presets import PRESETS, load_preset


SCHEMA_VERSION = 1
SHAPE = ("read", "checked", "uncatalogued", "ignored")
RULE = "docflags/unknown-cli-option"
DEFINITION = ("Read = nonblank, noncomment shell records emitted from supported fences; "
              "checked = catalog prefix matched and checking attempted; uncatalogued = parsed "
              "record with no catalog prefix; ignored = unsupported record. Prose, unsupported "
              "fences, and console output are outside this denominator. Covered does not mean "
              "every argument was checked or that the example runs.")


def coverage(counts):
    return round(100 * counts["checked"] / counts["read"], 2) if counts["read"] else None


def count_shape(counts):
    result = {key: counts[key] for key in SHAPE if key != "read"}
    return {"read": sum(result.values()), **result}


def bucket(tokens, key):
    if key:
        return " ".join(key)
    if not tokens:
        return "<ignored>"
    name = tokens[0]
    return name if re.fullmatch(r"[A-Za-z0-9_./-]{1,160}", name) else "<other executable>"


def logical_context(lines, start):
    block = [lines[start - 1].strip()]
    while block[-1].endswith(chr(92)) and not block[-1].endswith(chr(92) * 2) and start < len(lines):
        block.append(lines[start].strip())
        start += 1
    return "\n".join(block)


def comment_or_blank(line):
    line = re.sub(r"^(?: {0,3}> ?)+", "", line).strip()
    if line.startswith("$ "):
        line = line[2:].lstrip()
    return not line or line.startswith("#")


def fingerprint(file, item, context):
    fields = [file, item["command"], item["flag"], context]
    return hashlib.sha256(json.dumps(fields, ensure_ascii=False).encode("utf-8")).hexdigest()


def catalog_scope(specs):
    """Digest sorted effective option names, aliases, and value arities."""
    ordered = [[list(prefix), sorted(flags.items())] for prefix, flags in sorted(specs.items())]
    canonical = json.dumps(ordered, ensure_ascii=False, separators=(",", ":"))
    return {"digest": "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
            "prefixes": [" ".join(prefix) for prefix in sorted(specs)]}


def read_baseline(path, scope, shell_mode):
    if path is None:
        return Counter()
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or type(data.get("schema_version")) is not int
            or data["schema_version"] != SCHEMA_VERSION or not isinstance(data.get("findings"), list)):
        raise ValueError("baseline must be a DocFlags audit JSON report with supported schema_version")
    if data.get("shell_mode") != shell_mode:
        raise ValueError("baseline shell mode differs from the current audit")
    prior = data.get("catalog_scope")
    if not isinstance(prior, dict) or prior.get("digest") != scope["digest"]:
        raise ValueError("baseline catalog differs from the current audit")
    counts = Counter()
    for entry in data["findings"]:
        k = entry.get("fingerprint") if isinstance(entry, dict) else None
        if not isinstance(k, str) or not re.fullmatch(r"[0-9a-f]{64}", k):
            raise ValueError("invalid finding fingerprint in audit baseline")
        counts[k] += 1
    return counts


def audit_files(paths, root, specs, source_lint, command_records, baseline, shell_mode, scope):
    files, findings, summary = [], [], Counter()
    all_prefixes = {}
    for path in paths:
        real = path.resolve(strict=True)
        if not real.is_relative_to(root):
            raise ValueError(f"{path}: file is outside the audit root")
        file = real.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        counts, prefixes = Counter(), {}
        unknown, matched = source_lint(text, specs, shell_mode=shell_mode)
        for lineno, tokens, key in command_records(text, specs, shell_mode=shell_mode):
            if not tokens and comment_or_blank(lines[lineno - 1]):
                continue
            status = "checked" if key else "uncatalogued" if tokens else "ignored"
            name = bucket(tokens, key)
            counts[status] += 1
            if status != "ignored":
                for collection in (prefixes, all_prefixes):
                    collection.setdefault(name, Counter())[status] += 1
        if matched != counts["checked"]:
            raise ValueError(f"{file}: coverage count differs from the linter; cannot report reliable totals")
        n_new = 0
        for item in unknown:
            oldkey = fingerprint(file, item, logical_context(lines, item["line"]))
            existing = baseline[oldkey] > 0
            if existing:
                baseline[oldkey] -= 1
            else:
                n_new += 1
            findings.append({"file": file, **item, "fingerprint": oldkey,
                             "baseline_state": "existing" if existing else "new"})
        summary.update(counts)
        numbers = count_shape(counts)
        files.append({"file": file, **numbers, "coverage_percent": coverage(numbers),
                      "findings": len(unknown), "new_findings": n_new,
                      "prefixes": prefix_rows(prefixes)})
    numbers = count_shape(summary)
    new = sum(item["baseline_state"] == "new" for item in findings)
    return {
        "schema_version": SCHEMA_VERSION, "shell_mode": shell_mode, "catalog_scope": scope,
        "coverage_definition": DEFINITION,
        "summary": {"files": len(files), **numbers, "coverage_percent": coverage(numbers),
                    "findings": len(findings), "new_findings": new,
                    "baseline_findings": len(findings) - new},
        "files": files, "prefixes": prefix_rows(all_prefixes), "findings": findings,
    }


def prefix_rows(prefixes):
    return [{"prefix": name, "checked": counts["checked"], "uncatalogued": counts["uncatalogued"]}
            for name, counts in sorted(prefixes.items())]


def message(item):
    text = f'{item["command"]}: unknown option {item["flag"]}'
    return text + (f'; possible fix: {item["suggestion"]}' if item["suggestion"] else "")


def cell(value):
    escaped = html.escape(str(value).replace("\n", " ").replace("\r", " "))
    return escaped.translate(str.maketrans({"|": "&#124;", "[": "&#91;", "]": "&#93;",
                                          chr(96): "&#96;", "*": "&#42;", "_": "&#95;"}))


def markdown(report):
    s = report["summary"]
    pct = s["coverage_percent"]
    amount = "n/a" if pct is None else f"{pct:.2f}%"
    out = ["# DocFlags audit", "",
           f'{s["files"]} files; {s["read"]} shell records; {s["checked"]} checked '
           f'({amount}); {s["uncatalogued"]} uncatalogued; {s["ignored"]} ignored.',
           f'{s["findings"]} findings: {s["new_findings"]} new, {s["baseline_findings"]} baselined.',
           "", DEFINITION]
    if report["checks"]["failures"]:
        out += ["", "Coverage gates: " + "; ".join(report["checks"]["failures"])]
    out += ["", "## Files", "", "| File | Read | Checked | Uncatalogued | Ignored | Findings | New |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in report["files"]:
        out.append("| " + " | ".join(cell(row[k]) for k in ("file", *SHAPE, "findings", "new_findings")) + " |")
    out += ["", "## Command groups", "",
            "Uncatalogued commands are grouped by their executable, not guessed subcommands.",
            "", "| Prefix or executable | Checked | Uncatalogued |", "| --- | ---: | ---: |"]
    out += [f'| {cell(row["prefix"])} | {row["checked"]} | {row["uncatalogued"]} |'
            for row in report["prefixes"]]
    out += ["", "## New findings", ""]
    out += [f'- {cell(x["file"])}:{x["line"]} {cell(message(x))}' for x in report["findings"]
            if x["baseline_state"] == "new"] or ["No new findings."]
    return "\n".join(out)


def sarif(report):
    results = []
    for item in report["findings"]:
        if item["baseline_state"] == "existing":
            continue
        results.append({
            "ruleId": RULE, "ruleIndex": 0, "level": "warning",
            "message": {"text": message(item)},
            "locations": [{"physicalLocation": {
                "artifactLocation": {"uri": quote(item["file"], safe="/")},
                "region": {"startLine": item["line"]},
            }}],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
        "runs": [{"tool": {"driver": {
            "name": "DocFlags", "informationUri": "https://github.com/KronossAi/docflags",
            "rules": [{"id": RULE, "shortDescription": {"text": "Unknown CLI option in Markdown"}}],
        }}, "results": results, "properties": {"docflagsCoverage": report["summary"],
                                               "docflagsCoverageGates": report["checks"],
                                               "docflagsCatalogScope": report["catalog_scope"]}}],
    }


def percentage(text):
    from decimal import InvalidOperation
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("coverage must be a percentage from 0 to 100") from exc
    if not value.is_finite() or not 0 <= value <= 100:
        raise argparse.ArgumentTypeError("coverage must be a percentage from 0 to 100")
    return value


def audit_main(argv, *, source_lint, command_records, normalize_catalog):
    p = argparse.ArgumentParser(prog="docflags audit", description=DEFINITION)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--catalog", type=Path)
    group.add_argument("--preset", choices=sorted(PRESETS), action="append")
    p.add_argument("--root", type=Path, default=Path("."), help="report path root (default: current directory)")
    p.add_argument("--exclude", action="append", default=[], metavar="GLOB")
    p.add_argument("--format", choices=("markdown", "json", "sarif"), default="markdown")
    p.add_argument("--shell-mode", choices=("conservative", "structured"), default="conservative")
    p.add_argument("--baseline", type=Path, help="prior audit JSON; suppress existing findings in Markdown and SARIF")
    p.add_argument("--min-coverage", type=percentage, metavar="PERCENT")
    p.add_argument("--require-match", action="store_true")
    p.add_argument("paths", nargs="*", type=Path, help="files or directories; default: --root")
    args = p.parse_args(argv)
    try:
        root = args.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("--root must be a directory")
        specs = merge_presets(args.preset, load_preset) if args.preset else normalize_catalog(args.catalog)
        paths = markdown_files(args.paths or [args.root], recursive=True, exclusions=args.exclude)
        scope = catalog_scope(specs)
        baseline = read_baseline(args.baseline, scope, args.shell_mode)
        report = audit_files(paths, root, specs, source_lint, command_records,
                             baseline, args.shell_mode, scope)
    except (OSError, RuntimeError, ValueError) as err:
        print(f"docflags audit: {err}", file=sys.stderr)
        return 2
    s = report["summary"]
    failures = []
    if args.require_match and not s["checked"]:
        failures.append("No supported shell records matched the catalog.")
    minimum = args.min_coverage
    if minimum is not None and (not s["read"] or s["checked"] * 100 < minimum * s["read"]):
        failures.append(f"Coverage did not meet {minimum}% (zero read records is undefined).")
    report["checks"] = {"minimum_coverage_percent": str(minimum) if minimum is not None else None,
                        "require_match": args.require_match, "failures": failures}
    if args.format == "markdown":
        print(markdown(report))
    else:
        print(json.dumps(sarif(report) if args.format == "sarif" else report, indent=2))
    return 2 if failures else int(bool(s["new_findings"]))
