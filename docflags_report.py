"""Repository audit reports; totals describe supported fenced shell records only."""
import argparse
from collections import Counter, OrderedDict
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
EXTRA_RULES = {"missing-option-value": ("docflags/missing-option-value", "Missing required CLI option value"),
               "unknown-short-option": ("docflags/unknown-short-option", "Short option absent from captured help"),
               "invalid-option-syntax": ("docflags/invalid-option-syntax", "Invalid syntax for verified option"),
               "invalid-option-value": ("docflags/invalid-option-value", "Value outside verified CLI choices"),
               "invalid-option-type": ("docflags/invalid-option-type", "Value incompatible with verified CLI type"),
               "unknown-subcommand": ("docflags/unknown-subcommand", "Subcommand absent from verified parser"),
               "missing-subcommand": ("docflags/missing-subcommand", "Required subcommand missing"),
               "missing-required-option": ("docflags/missing-required-option", "Required CLI option missing"),
               "conflicting-options": ("docflags/conflicting-options", "Mutually exclusive CLI options"),
               "missing-required-option-group": ("docflags/missing-required-option-group", "Required exclusive CLI option group missing")}
DEFINITION = ("Read = nonblank, noncomment shell records emitted from supported shell blocks (including explicitly introduced AWS RST examples, supported Dockerfile RUN instructions and GitHub workflow run steps in structured mode); "
              "checked = catalog prefix matched and checking attempted; uncatalogued = parsed "
              "record with no catalog prefix; ignored = unsupported record. Prose, unsupported "
              "blocks, and console output are outside this denominator. Covered does not mean "
              "every argument was checked or that the example runs.")


DIAGNOSTICS_DEFINITION = (
    "Record reasons partition uncatalogued and ignored records; check outcomes partition "
    "checked records. A scan reaching its parser end does not prove validity. "
    "Scope events count selected excluded physical lines or extraction events separately, "
    "not commands or a complete inventory of all document text. Non-shell RST/AsciiDoc "
    "blocks and prose are not comprehensively inventoried. Ambiguous AWS RST candidates are counted separately. Logical limit events may also yield an ignored "
    "record. Up to three source locations per reason are retained without command text."
)


CATALOG_DEFINITION = (
    "Counts are attributed only to an exact matched command prefix's selected catalog, "
    "not inferred from unmatched or ignored records. Null preset denotes a custom catalog. "
    "Matched prefixes are distinct catalog entries observed; command prefixes are the selected "
    "catalog scope. Findings include all detected findings, including baselined findings in "
    "repository audits. Parser outcomes describe inspection limits, not runtime validity. "
    "A selected catalog with zero matches has not been validated. Per-file catalog rows omit "
    "catalogs with zero matches; the overall rows include them."
)


class CatalogCoverage:
    """Track exact matched catalog ownership without retaining document content."""

    def __init__(self, specs, scope=None):
        self.owners = getattr(specs, "owners", {})
        self.scope = (Counter(self.owners.get(key) for key in specs)
                      if scope is None else scope)
        self.prefixes = {}
        self.outcomes = {}
        self.findings = Counter()
        self.with_findings = Counter()

    def observe(self, key, status, findings):
        owner = self.owners.get(key)
        self.prefixes.setdefault(owner, set()).add(key)
        self.outcomes.setdefault(owner, Counter())[status] += 1
        self.findings[owner] += findings
        self.with_findings[owner] += bool(findings)

    def rows(self, *, include_zero=True):
        return [
            {"preset": owner,
             "command_prefixes": self.scope[owner],
             "matched_prefixes": len(self.prefixes.get(owner, ())),
             "checked": sum(self.outcomes.get(owner, {}).values()),
             "records_with_findings": self.with_findings[owner],
             "findings": self.findings[owner],
             "check_outcomes": dict(sorted(self.outcomes.get(owner, {}).items()))}
            for owner in sorted(self.scope, key=lambda value: value or "")
            if include_zero or owner in self.outcomes
        ]


    def merge_document(self, rows, matched):
        """Merge only per-document proven coverage, preserving distinct keys."""
        for key in matched:
            key=tuple(key);owner=self.owners.get(key)
            self.prefixes.setdefault(owner,set()).add(key)
        for row in rows:
            owner=row["preset"]
            if not row["checked"]:continue
            self.outcomes.setdefault(owner,Counter()).update(row["check_outcomes"])
            self.findings[owner]+=row["findings"]
            self.with_findings[owner]+=row["records_with_findings"]


class _ExactDocumentCache:
    """Bounded, audit-local memo of complete, path-free analysis results.

    No disk input/output, persistent state, raw source storage or timestamp
    assumptions. The instance is bound to one immutable scan configuration;
    each lookup hashes the exact UTF-8 bytes and includes the document format.
    Returning newly decoded values avoids sharing mutable report rows.
    """
    MAX_BYTES=4*1024*1024
    MAX_ENTRY=256*1024
    MAX_SOURCE=128*1024
    MAX_ENTRIES=64

    def __init__(self,scope,enabled=True,stats=None):
        self.scope=scope;self.enabled=enabled;self.entries=OrderedDict();self.size=0
        self.stats=stats if stats is not None else Counter()
        for key in ("hits","misses","skipped","stored","evicted"):
            self.stats[key]=0

    def lookup(self,text,document_format):
        if not self.enabled or len(text)>self.MAX_SOURCE:
            self.stats["skipped"]+=1;return None,None
        data=text.encode('utf-8')
        if len(data)>self.MAX_SOURCE:
            self.stats["skipped"]+=1;return None,None
        key=(self.scope,document_format,len(data),hashlib.sha256(data).digest())
        if key not in self.entries:
            self.stats["misses"]+=1;return key,None
        self.stats["hits"]+=1;self.entries.move_to_end(key)
        return key,json.loads(self.entries[key])

    def remember(self,key,result):
        if key is None:return
        data=json.dumps(result,ensure_ascii=True,separators=(',',':')).encode('ascii')
        if len(data)>self.MAX_ENTRY or len(data)>self.MAX_BYTES:
            self.stats["skipped"]+=1;return
        if key in self.entries:self.size-=len(self.entries.pop(key))
        while self.entries and (self.size+len(data)>self.MAX_BYTES or len(self.entries)>=self.MAX_ENTRIES):
            _,old=self.entries.popitem(last=False);self.size-=len(old);self.stats["evicted"]+=1
        self.entries[key]=data;self.size+=len(data);self.stats["stored"]+=1


def diagnostics_rows(counts):
    return dict(sorted(counts.items()))


def coverage_diagnostics(reasons, outcomes, events):
    return {"record_reasons": diagnostics_rows(reasons),
            "check_outcomes": diagnostics_rows(outcomes),
            "scope_events": diagnostics_rows(events)}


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
    if item.get("kind"):
        fields.append(item["kind"])
    return hashlib.sha256(json.dumps(fields, ensure_ascii=False).encode("utf-8")).hexdigest()


def _scope_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _routing_scope_json(mapping, cache):
    """Serialize canonical route rows, reusing identical option dictionaries.

    Large catalogs repeat the same global option map at thousands of prefixes.
    The memo lasts only for this digest computation, so mutable catalogs cannot
    retain a stale fingerprint. The generated JSON is byte-for-byte identical
    to serializing the old sorted scope_rows structure.
    """
    rows=[]
    for key,positions in sorted(mapping.items()):
        entries=[]
        for position,options in sorted(positions.items()):
            try:
                # Only memoize the validated ordinary (str, bool) flag
                # representation. Python considers True == 1, whereas JSON
                # encodes them differently; preserve bytes for unusual inputs.
                if not all(type(k) is str and type(v) is tuple and len(v)==2 and type(v[0]) is str and type(v[1]) is bool for k,v in options.items()):
                    raise TypeError("nonstandard route representation")
                signature=frozenset(options.items())
                encoded=cache.get(signature)
                if encoded is None:
                    encoded=_scope_json(sorted(options.items()))
                    cache[signature]=encoded
            except TypeError:
                encoded=_scope_json(sorted(options.items()))
            entries.append("["+_scope_json(position)+","+encoded+"]")
        rows.append("["+_scope_json(list(key))+",["+",".join(entries)+"]]")
    return "["+",".join(rows)+"]"


def catalog_scope(specs, shell_mode="conservative"):
    """Digest sorted effective option names, aliases, and value arities."""
    ordered_specs=sorted(specs.items())
    canonical=_scope_json([[list(prefix), sorted(flags.items())] for prefix,flags in ordered_specs])
    if shell_mode=="structured":
        routes=getattr(specs,"routes",{});drops=getattr(specs,"drop_routes",{})
        prefix_only=[["terraform","-chdir="]] if any(x.startswith("terraform-") for x in getattr(specs,"owners",{}).values()) else []
        if routes or prefix_only or drops:
            cache={}
            canonical='{"options":'+canonical+',"routes":'+_routing_scope_json(routes,cache)
            if prefix_only:canonical+=',"prefix_only":'+_scope_json(prefix_only)
            if drops:canonical+=',"drop_routes":'+_routing_scope_json(drops,cache)
            canonical+="}"
    source_parser_semantics=[[list(prefix),flags.allows_abbrev,flags.source_parent] for prefix,flags in ordered_specs if hasattr(flags,"source_parent")]
    if source_parser_semantics:
        canonical='{"effective_catalog":'+canonical+',"source_parser_semantics":'+_scope_json(source_parser_semantics)+"}"
    contracts=[[list(prefix),flags.argparse_contract] for prefix,flags in ordered_specs if hasattr(flags,"argparse_contract")]
    if contracts:
        canonical='{"effective_catalog":'+canonical+',"argparse_contracts":'+_scope_json(contracts)+"}"
    enums=[[list(prefix),flags.enum_contract] for prefix,flags in ordered_specs if hasattr(flags,"enum_contract")]
    if enums:
        canonical='{"effective_catalog":'+canonical+',"versioned_enum_contracts":'+_scope_json(enums)+"}"
    conditional=[[list(prefix),flags.conditional_options] for prefix,flags in ordered_specs if hasattr(flags,"conditional_options")]
    if conditional:
        canonical='{"effective_catalog":'+canonical+',"conditional_options":'+_scope_json(conditional)+"}"
    return {"digest":"sha256:"+hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
            "prefixes":[" ".join(prefix) for prefix,_ in ordered_specs]}


def read_baseline(path, scope, shell_mode, strict_options=False, prompted_fences=False, quoted_variables=False):
    if path is None:
        return Counter()
    from docflags_io import read_text, MAX_BASELINE_BYTES, reject_duplicate_keys
    data = json.loads(read_text(path,MAX_BASELINE_BYTES),object_pairs_hook=reject_duplicate_keys)
    if (not isinstance(data, dict) or type(data.get("schema_version")) is not int
            or data["schema_version"] != SCHEMA_VERSION or not isinstance(data.get("findings"), list)):
        raise ValueError("baseline must be a DocFlags audit JSON report with supported schema_version")
    if data.get("shell_mode") != shell_mode:
        raise ValueError("baseline shell mode differs from the current audit")
    if type(data.get("strict_options", False)) is not bool or data.get("strict_options", False) != strict_options:
        raise ValueError("baseline strict option mode differs from the current audit")
    if type(data.get("prompted_fences", False)) is not bool or data.get("prompted_fences", False) != prompted_fences:
        raise ValueError("baseline prompted fence mode differs from the current audit")
    if type(data.get("quoted_variables", False)) is not bool or data.get("quoted_variables", False) != quoted_variables:
        raise ValueError("baseline quoted variable mode differs from the current audit")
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


def inspect_document(text, specs, *, shell_mode="conservative", document_format="markdown",
                     strict_options=False, prompted_fences=False, quoted_variables=False,
                     scan_plan=None, source_lint_fn=None, command_records_fn=None,
                     on_prefix=None, lines=None, catalog_summary=None, budget=None):
    """Inspect literal documentation once, with bounded, content-free coverage diagnostics.

    No filesystem or network access. The optional prefix observer is used only
    by repository audit reports; in-memory diagnostics do not expose unknown
    executable names.
    """
    from docflags import compile_scan, command_records, source_lint
    if scan_plan is None:
        scan_plan = compile_scan(specs, shell_mode)
    source_lint_fn = source_lint if source_lint_fn is None else source_lint_fn
    command_records_fn = command_records if command_records_fn is None else command_records_fn
    lines = text.splitlines() if lines is None else lines
    counts, reasons, outcomes, events = Counter(), Counter(), Counter(), Counter()
    samples = {}
    catalogs = CatalogCoverage(specs, catalog_summary.scope if catalog_summary is not None else None)

    def observe(collection, reason, lineno):
        collection[reason] += 1
        locations = samples.setdefault(reason, [])
        if len(locations) < 3:
            locations.append(lineno)

    def checked_status(lineno, status):
        observe(outcomes, status, lineno)

    def checked_record(key, status, finding_count):
        if budget is not None:budget.observe_findings(finding_count)
        catalogs.observe(key, status, finding_count)
        if catalog_summary is not None:
            catalog_summary.observe(key, status, finding_count)

    def observed_records():
        for lineno, tokens, key, reason in command_records_fn(
                text, specs, shell_mode=shell_mode, document_format=document_format,
                prompted_fences=prompted_fences, quoted_variables=quoted_variables,
                scan_plan=scan_plan, with_diagnostics=True, scope_events=events):
            if not tokens and comment_or_blank(lines[lineno - 1]):
                continue
            if budget is not None:budget.observe_records()
            status = "checked" if key else "uncatalogued" if tokens else "ignored"
            counts[status] += 1
            if status != "checked":
                observe(reasons, reason, lineno)
            if on_prefix is not None and status != "ignored":
                on_prefix(bucket(tokens, key), status)
            yield lineno, tokens, key

    findings, matched = source_lint_fn(
        text, specs, shell_mode=shell_mode, records=observed_records(),
        strict_options=strict_options, scan_plan=scan_plan, on_check_status=checked_status,
        on_check_record=checked_record)
    if matched != counts["checked"]:
        raise ValueError("coverage count differs from the linter; cannot report reliable totals")
    if sum(reasons.values()) != counts["uncatalogued"] + counts["ignored"] or sum(outcomes.values()) != matched:
        raise ValueError("coverage diagnostics do not reconcile with record counts")
    catalog_rows = catalogs.rows()
    if sum(row["checked"] for row in catalog_rows) != matched or sum(row["findings"] for row in catalog_rows) != len(findings):
        raise ValueError("catalog diagnostics do not reconcile with findings and matches")
    numbers = count_shape(counts)
    return {
        "findings": findings,
        "summary": {**numbers, "coverage_percent": coverage(numbers)},
        "coverage_diagnostics": {
            **coverage_diagnostics(reasons, outcomes, events),
            "definition": DIAGNOSTICS_DEFINITION,
            "sample_lines": dict(sorted(samples.items())),
            "catalogs": catalog_rows, "catalog_definition": CATALOG_DEFINITION,
        },
    }


def audit_files(paths, root, specs, source_lint, command_records, baseline, shell_mode, scope, strict_options=False, prompted_fences=False, quoted_variables=False, *, cache=True, cache_stats=None):
    files, findings, summary = [], [], Counter()
    all_prefixes = {}
    all_reasons, all_outcomes, all_events = Counter(), Counter(), Counter()
    samples = {}
    from docflags import compile_scan
    scan_plan = compile_scan(specs,shell_mode)
    all_catalogs = CatalogCoverage(specs)
    from docflags_io import DocumentBudget,validate_document_shape
    budget=DocumentBudget()
    from docflags import source_lint as native_lint, command_records as native_records
    # Custom callbacks may have side effects or mutable behavior. Only memoize
    # the deterministic built-in scanner. A direct `python docflags.py` run
    # defines these functions in __main__, not the separately imported module.
    def same_builtin(fn,expected):
        return fn is expected or (getattr(fn,'__module__',None)=='__main__'
            and getattr(fn,'__code__',None)==expected.__code__
            and Path(fn.__globals__.get('__file__','')).resolve()==Path(expected.__globals__['__file__']).resolve())
    memo=_ExactDocumentCache((SCHEMA_VERSION,scope["digest"],shell_mode,strict_options,prompted_fences,quoted_variables,id(scan_plan)),
                            cache and same_builtin(source_lint,native_lint) and same_builtin(command_records,native_records),cache_stats)
    for path in paths:
        real = path.resolve(strict=True)
        if not real.is_relative_to(root):
            raise ValueError(f"{path}: file is outside the audit root")
        file = real.relative_to(root).as_posix()
        text = budget.read(path)
        validate_document_shape(text)
        lines = text.splitlines()
        from docflags_documents import format_for_path
        document_format = format_for_path(path)
        key,cached=memo.lookup(text,document_format)
        if cached is None:
            prefixes={}
            local_catalogs=CatalogCoverage(specs,all_catalogs.scope)
            def on_prefix(name,status):
                prefixes.setdefault(name,Counter())[status]+=1
            # Inventory and lint share the same streaming parse.
            try:
                inspected=inspect_document(
                    text,specs,shell_mode=shell_mode,document_format=document_format,
                    strict_options=strict_options,prompted_fences=prompted_fences,
                    quoted_variables=quoted_variables,scan_plan=scan_plan,
                    source_lint_fn=source_lint,command_records_fn=command_records,
                    on_prefix=on_prefix,lines=lines,catalog_summary=local_catalogs,budget=budget)
            except ValueError as exc:
                raise ValueError(f"{file}: {exc}") from exc
            matched=sorted(key for keys in local_catalogs.prefixes.values() for key in keys)
            memo.remember(key,{"inspected":inspected,"prefixes":prefixes,"matched":matched})
        else:
            inspected=cached["inspected"];prefixes={name:Counter(counts) for name,counts in cached["prefixes"].items()};matched=cached["matched"]
            try:
                budget.observe_records(inspected["summary"]["read"])
                budget.observe_findings(len(inspected["findings"]))
            except ValueError as exc:raise ValueError(f"{file}: {exc}") from exc
        for name,counts in prefixes.items():
            all_prefixes.setdefault(name,Counter()).update(counts)
        all_catalogs.merge_document(inspected["coverage_diagnostics"]["catalogs"],matched)
        unknown = inspected["findings"]
        numbers = {key: inspected["summary"][key] for key in SHAPE}
        counts = Counter({key:numbers[key] for key in SHAPE if key != "read"})
        diagnostics = inspected["coverage_diagnostics"]
        reasons, outcomes, events = (diagnostics[key] for key in
                                    ("record_reasons", "check_outcomes", "scope_events"))
        for reason, line_numbers in diagnostics["sample_lines"].items():
            locations = samples.setdefault(reason, [])
            locations.extend({"file": file, "line": line} for line in line_numbers[:3-len(locations)])
        all_reasons.update(reasons); all_outcomes.update(outcomes); all_events.update(events)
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
        files.append({"file": file, "document_format": document_format, **numbers, "coverage_percent": coverage(numbers),
                      "findings": len(unknown), "new_findings": n_new,
                      "prefixes": prefix_rows(prefixes),
                      "coverage_diagnostics": {**coverage_diagnostics(reasons, outcomes, events),
                                               "catalogs": [row for row in diagnostics["catalogs"] if row["checked"]]}})
    numbers = count_shape(summary)
    new = sum(item["baseline_state"] == "new" for item in findings)
    return {
        "schema_version": SCHEMA_VERSION, "shell_mode": shell_mode, "strict_options": strict_options, "prompted_fences": prompted_fences, "quoted_variables": quoted_variables, "catalog_scope": scope,
        "coverage_definition": DEFINITION,
        "coverage_diagnostics": {**coverage_diagnostics(all_reasons, all_outcomes, all_events),
                                 "definition": DIAGNOSTICS_DEFINITION, "sample_locations": dict(sorted(samples.items())),
                                 "catalogs": all_catalogs.rows(), "catalog_definition": CATALOG_DEFINITION},
        "summary": {"files": len(files), **numbers, "coverage_percent": coverage(numbers),
                    "findings": len(findings), "new_findings": new,
                    "baseline_findings": len(findings) - new},
        "files": files, "prefixes": prefix_rows(all_prefixes), "findings": findings,
    }


def prefix_rows(prefixes):
    return [{"prefix": name, "checked": counts["checked"], "uncatalogued": counts["uncatalogued"]}
            for name, counts in sorted(prefixes.items())]


def message(item):
    if item.get("kind") or item.get("guidance"):
        from docflags import finding_message
        return finding_message(item, short_label="option")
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
    if report.get("scan_scope"):
        scope=report["scan_scope"]
        if scope["mode"]=="git-changed-files":
            out += ["", f"Changed documentation scope: {scope['selected_documents']} of {scope['changed_paths']} changed paths. Base merge commit {scope['merge_base']}. All findings in selected files, not only changed lines."]
        else:out += ["",scope["definition"]]
    if report["checks"]["failures"]:
        out += ["", "Coverage gates: " + "; ".join(report["checks"]["failures"])]
    if diagnostics := report.get("coverage_diagnostics"):
        out += ["", "## Coverage diagnostics", "", DIAGNOSTICS_DEFINITION]
        for heading, key in (("Uncatalogued / ignored records", "record_reasons"),
                             ("Checked record outcomes", "check_outcomes"),
                             ("Separate scope events", "scope_events")):
            out += ["", f"### {heading}", "", "| Reason | Count |", "| --- | ---: |"]
            out += [f"| {cell(reason)} | {count} |" for reason, count in diagnostics[key].items()] or ["| None | 0 |"]
        out += ["", "See JSON for per-file counts and bounded source locations."]
        if "catalogs" in diagnostics:
            out += ["", "### Selected catalog results", "", CATALOG_DEFINITION, "",
                    "| Catalog | Matched prefixes / scope | Checked | Parser end | Records with findings | Findings |",
                    "| --- | ---: | ---: | ---: | ---: | ---: |"]
            for row in diagnostics["catalogs"]:
                out.append(f'| {cell(row["preset"] or "Custom catalog")} | {row["matched_prefixes"]} / {row["command_prefixes"]} | '
                           f'{row["checked"]} | {row["check_outcomes"].get("scanned-to-parser-end", 0)} | '
                           f'{row["records_with_findings"]} | {row["findings"]} |')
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
    out += [f'- {cell(x["file"])}:{x.get("flag_line",x["line"])} {cell(message(x))}' for x in report["findings"]
            if x["baseline_state"] == "new"] or ["No new findings."]
    return "\n".join(out)


def sarif(report):
    rules = [{"id": RULE, "shortDescription": {"text": "Unknown CLI option in Markdown"}}]
    if report.get("strict_options"):
        rules.extend({"id": rule, "shortDescription": {"text": name}} for rule, name in EXTRA_RULES.values())
    indexes = {entry["id"]: i for i, entry in enumerate(rules)}
    results = []
    for item in report["findings"]:
        if item["baseline_state"] == "existing":
            continue
        rule = EXTRA_RULES.get(item.get("kind"), (RULE, ""))[0]
        region={"startLine":item.get("flag_line",item["line"])}
        if item.get("column") is not None:
            region["startColumn"]=item["column"]
            if item.get("end_column") is not None:
                region["endColumn"]=item["end_column"]
        results.append({
            "ruleId": rule, "ruleIndex": indexes[rule], "level": "warning",
            "message": {"text": message(item)},
            "locations": [{"physicalLocation": {
                "artifactLocation": {"uri": quote(item["file"], safe="/")},
                "region": region,
            }}],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
        "runs": [{"columnKind": "unicodeCodePoints", "tool": {"driver": {
            "name": "DocFlags", "informationUri": "https://github.com/KronossAi/docflags",
            "rules": rules,
        }}, "results": results, "properties": {"docflagsCoverage": report["summary"],
                                               "docflagsCoverageGates": report["checks"],
                                               **({"docflagsCoverageDiagnostics":report["coverage_diagnostics"]} if report.get("coverage_diagnostics") else {}),
                                               "docflagsCatalogScope": report["catalog_scope"],
                                               **({"docflagsScanScope":report["scan_scope"]} if report.get("scan_scope") else {})}}],
    }


def codequality(report):
    """Convert a complete ordinary or version-target JSON report to GitLab Code Quality.

    This is data-only conversion; audit gate/exit status remains separate.
    """
    from pathlib import PurePosixPath
    from docflags_io import safe_path_text
    if not isinstance(report,dict):raise ValueError('invalid report')
    target=report.get('schema')=='docflags-target-audit/v1'
    if target:
        if report.get('fingerprint_scope')!='docflags-target-fingerprint/v1':raise ValueError('unsupported target fingerprint scope')
    elif type(report.get('schema_version')) is not int or report['schema_version']!=SCHEMA_VERSION:
        raise ValueError('unsupported audit report schema')
    rows=report.get('findings');summary=report.get('summary');checks=report.get('checks')
    if not isinstance(rows,list) or not isinstance(summary,dict) or not isinstance(checks,dict) or not isinstance(checks.get('failures'),list) or type(summary.get('findings')) is not int or summary['findings']!=len(rows):raise ValueError('invalid audit report fields')
    if len(rows)>200000:raise ValueError('too many findings for Code Quality export')
    issues=[];occurrences=Counter()
    for item in rows:
        if not isinstance(item,dict) or item.get('baseline_state') not in ('existing','new'):raise ValueError('invalid finding state')
        path=item.get('file');line=item.get('flag_line',item.get('line'));fp=item.get('fingerprint')
        if not isinstance(path,str) or not path or len(path)>4096 or safe_path_text(path)!=path or path.startswith('./') or '\\' in path or re.match(r'^[A-Za-z]:',path):raise ValueError('invalid Code Quality path')
        p=PurePosixPath(path)
        if p.is_absolute() or '..' in p.parts or p.as_posix()!=path or path=='.':raise ValueError('Code Quality path must be project-relative')
        if type(line) is not int or line<1 or line>10000000 or not isinstance(fp,str) or not re.fullmatch(r'[0-9a-f]{64}',fp):raise ValueError('invalid finding location or fingerprint')
        occurrences[fp]+=1
        if item['baseline_state']=='existing':continue
        for key in ('command','flag'):
            if not isinstance(item.get(key),str) or not item[key] or len(item[key])>2048 or any(ord(c)<32 for c in item[key]):raise ValueError('invalid diagnostic field')
        description=message(item)
        if target:
            preset=item.get('preset');digest=item.get('catalog_digest')
            if not isinstance(preset,str) or not re.fullmatch(r'[a-z][a-z0-9-]*-[0-9][0-9.]*',preset) or not isinstance(digest,str) or not re.fullmatch(r'sha256:[0-9a-f]{64}',digest):raise ValueError('invalid target identity')
            description=f'[{preset}] '+description
        if len(description)>4096 or any(ord(c)<32 for c in description):raise ValueError('invalid diagnostic description')
        unique=fp if occurrences[fp]==1 else hashlib.sha256(f'{fp}:{occurrences[fp]}'.encode()).hexdigest()
        issues.append({'description':description,'check_name':EXTRA_RULES.get(item.get('kind'),(RULE,''))[0],
                       'fingerprint':unique,'severity':'major','location':{'path':path,'lines':{'begin':line}}})
    if type(summary.get('new_findings')) is not int or summary['new_findings']!=len(issues):raise ValueError('new finding count differs from report')
    return issues


def codequality_main(argv):
    from pathlib import Path
    from docflags_io import read_text,MAX_BASELINE_BYTES,reject_duplicate_keys,workspace_path
    p=argparse.ArgumentParser(prog='docflags codequality',description='Convert audit JSON to GitLab Code Quality JSON; preserves no audit exit status.')
    p.add_argument('report',type=Path);p.add_argument('--workspace-root',type=Path,default=Path('.'));a=p.parse_args(argv)
    try:
        root=a.workspace_root.resolve(strict=True);path=a.report if a.report.is_absolute() else root/a.report
        if '..' in a.report.parts or any(q.is_symlink() for q in (path.absolute(),*path.absolute().parents) if q!=root and q.is_relative_to(root)):raise ValueError('unsafe audit report path')
        data=json.loads(read_text(workspace_path(root,path,file=True),MAX_BASELINE_BYTES),object_pairs_hook=reject_duplicate_keys)
        result=codequality(data)
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError):
        print('docflags codequality: invalid, unsupported or out-of-workspace audit report',file=sys.stderr);return 2


def github(report):
    from docflags_config import _escape
    for item in report['findings']:
        if item['baseline_state']=='new':
            pos=f"line={item.get('flag_line',item['line'])}"
            if item.get('column') is not None:pos+=f",col={item['column']}"
            print(f"::error file={_escape(item['file'],True)},{pos}::{_escape(message(item))}")
    for failure in report['checks']['failures']:print('::error::'+_escape(failure))
    if report['checks'].get('skipped_empty_changed_scope'):
        print('DocFlags: no selected documentation files in scope.')
    else:
        print(f"DocFlags: {report['summary']['checked']} examples checked; {report['summary']['new_findings']} new findings.")
        if diagnostics := report.get("coverage_diagnostics"):
            counts = report["summary"]
            print(f"DocFlags: {counts['uncatalogued']} uncatalogued; {counts['ignored']} ignored. "
                  "Checked does not imply runtime validity.")
            for key, label in (("record_reasons", "Record reasons"), ("check_outcomes", "Check outcomes"),
                               ("scope_events", "Separate scope events")):
                if diagnostics[key]:
                    print(f"DocFlags {label}: " + "; ".join(f"{reason}={count}" for reason, count in diagnostics[key].items()))
            if "catalogs" in diagnostics:
                for row in diagnostics["catalogs"]:
                    print(f'DocFlags catalog {row["preset"] or "custom"}: {row["checked"]} checked, '
                          f'{row["matched_prefixes"]}/{row["command_prefixes"]} prefixes matched, '
                          f'{row["findings"]} findings; ' + ("no matched examples" if not row["checked"] else
                          f'{row["check_outcomes"].get("scanned-to-parser-end", 0)} reached parser end'))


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
    p.add_argument("--workspace-root", type=Path, help="confine all audit inputs to this workspace")
    p.add_argument("--root", type=Path, default=Path("."), help="report path root (default: current directory)")
    p.add_argument("--include-format", choices=("rst", "asciidoc", "dockerfile", "github-workflow"), action="append", default=[])
    p.add_argument("--exclude", action="append", default=[], metavar="GLOB")
    p.add_argument("--format", choices=("markdown", "json", "sarif", "github"), default="markdown")
    p.add_argument("--changed-since", help="select documents changed since merge-base with this Git ref")
    p.add_argument("--worktree", action="store_true", help="include staged/unstaged/untracked files with --changed-since")
    p.add_argument("--empty-selection", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--shell-mode", choices=("conservative", "structured", "usage"), default="conservative")
    p.add_argument("--quoted-variables", action="store_true", help="structured mode: allow simple quoted variable values without expansion")
    p.add_argument("--prompted-fences", action="store_true", help="also inspect $ prompts in unlabelled/text Markdown fences")
    p.add_argument("--strict-options", action="store_true", help="also report missing terminal values, unknown single-letter shorts and verified source or versioned contracts")
    p.add_argument("--baseline", type=Path, help="prior audit JSON; suppress existing findings in Markdown and SARIF")
    p.add_argument("--min-coverage", type=percentage, metavar="PERCENT")
    p.add_argument("--require-match", action="store_true")
    p.add_argument("--no-cache", action="store_true", help="disable audit-local identical-document caching")
    p.add_argument("paths", nargs="*", type=Path, help="files or directories; default: --root")
    args = p.parse_args(argv)
    try:
        if args.quoted_variables and args.shell_mode != "structured":
            raise ValueError("--quoted-variables requires --shell-mode structured")
        root = args.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("--root must be a directory")
        if args.workspace_root is not None:
            from docflags_io import validate_workspace
            validate_workspace(args.workspace_root,args.paths or [args.root],catalog=args.catalog,baseline=args.baseline,audit_root=args.root)
        specs = merge_presets(args.preset, load_preset) if args.preset else normalize_catalog(args.catalog)
        changed_scope=None
        if args.worktree and args.changed_since is None:
            raise ValueError("--worktree requires --changed-since")
        if args.empty_selection:
            if args.paths or args.changed_since is not None or args.worktree:
                raise ValueError("empty selection cannot be combined with paths or Git scope")
            paths=[]
            changed_scope={"mode":"explicit-file-selection","selected_documents":0,"definition":"No explicit files fall within the project configuration."}
        elif args.changed_since is not None:
            from docflags_git import changed_documents
            paths,changed_scope=changed_documents(root,args.changed_since,args.paths,args.exclude,args.include_format,worktree=args.worktree)
        else:
            paths = markdown_files(args.paths or [args.root], recursive=True, exclusions=args.exclude, include_formats=args.include_format)
        scope = catalog_scope(specs, args.shell_mode)
        baseline = read_baseline(args.baseline, scope, args.shell_mode, args.strict_options, args.prompted_fences, args.quoted_variables)
        report = audit_files(paths, root, specs, source_lint, command_records,
                             baseline, args.shell_mode, scope, args.strict_options, args.prompted_fences, args.quoted_variables, cache=not args.no_cache)
        if changed_scope is not None:report["scan_scope"]=changed_scope
    except (OSError, RuntimeError, ValueError) as err:
        print(f"docflags audit: {err}", file=sys.stderr)
        return 2
    s = report["summary"]
    failures = []
    empty_changed=changed_scope is not None and not paths
    if args.require_match and not s["checked"] and not empty_changed:
        failures.append("No supported shell records matched the catalog.")
    minimum = args.min_coverage
    if minimum is not None and not empty_changed and (not s["read"] or s["checked"] * 100 < minimum * s["read"]):
        failures.append(f"Coverage did not meet {minimum}% (zero read records is undefined).")
    report["checks"] = {"minimum_coverage_percent": str(minimum) if minimum is not None else None,
                        "require_match": args.require_match, "failures": failures}
    if empty_changed:report["checks"]["skipped_empty_changed_scope"]=True
    if args.format == "markdown":
        print(markdown(report))
    elif args.format == "github":
        github(report)
    else:
        print(json.dumps(sarif(report) if args.format == "sarif" else report, indent=2))
    return 2 if failures else int(bool(s["new_findings"]))
