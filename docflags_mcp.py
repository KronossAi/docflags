"""Local stdio MCP interface to DocFlags; install the optional mcp extra."""
import re
from dataclasses import dataclass
from typing import Literal

LintMode = Literal["conservative", "structured", "usage"]

from docflags import parse_help
from docflags_report import inspect_document, DEFINITION
from docflags_onboarding import merge_presets
from docflags_presets import PRESETS, load_preset, preset_inventory

MAX_MARKDOWN = 64_000
MAX_HELP_TOTAL = 96_000
MAX_HELP = 24_000
MAX_SNAPSHOTS = 8
MAX_LINE = 2_000
MAX_RESULTS = 100
COMMAND = re.compile(r"[A-Za-z0-9_./-]+(?: [A-Za-z0-9_./-]+)*\Z")


@dataclass
class Finding:
    line: int
    command: str
    flag: str
    suggestion: str | None
    kind: str | None = None
    flag_line: int | None = None
    column: int | None = None
    end_column: int | None = None
    guidance: str | None = None
    reference: str | None = None
    related_options: list[str] | None = None
    expected_type: str | None = None


@dataclass
class Coverage:
    read: int
    checked: int
    uncatalogued: int
    ignored: int
    coverage_percent: float | None
    definition: str


@dataclass
class CatalogStats:
    preset: str | None
    command_prefixes: int
    matched_prefixes: int
    checked: int
    records_with_findings: int
    findings: int
    check_outcomes: dict[str, int]


@dataclass
class CoverageDiagnostics:
    record_reasons: dict[str, int]
    check_outcomes: dict[str, int]
    scope_events: dict[str, int]
    definition: str
    sample_lines: dict[str, list[int]]
    catalogs: list[CatalogStats]
    catalog_definition: str


@dataclass
class Report:
    matched_examples: int
    finding_count: int
    findings: list[Finding]
    truncated: bool
    coverage: Coverage
    coverage_diagnostics: CoverageDiagnostics


def _validate_markdown(markdown):
    if not isinstance(markdown, str) or len(markdown) > MAX_MARKDOWN:
        raise ValueError(f"markdown must be text of at most {MAX_MARKDOWN} characters")
    if any(len(line) > MAX_LINE for line in markdown.splitlines()):
        raise ValueError(f"markdown lines must not exceed {MAX_LINE} characters")


def _lint(markdown, specs, shell_mode="conservative", strict_options=False, document_format="markdown", prompted_fences=False, quoted_variables=False):
    result = inspect_document(markdown, specs, shell_mode=shell_mode, strict_options=strict_options,
                              document_format=document_format, prompted_fences=prompted_fences,
                              quoted_variables=quoted_variables)
    findings = result["findings"]
    coverage = Coverage(**result["summary"], definition=DEFINITION)
    data = result["coverage_diagnostics"]
    diagnostics = CoverageDiagnostics(**{**data, "catalogs": [CatalogStats(**row) for row in data["catalogs"]]})
    return Report(coverage.checked, len(findings), [Finding(**item) for item in findings[:MAX_RESULTS]],
                  len(findings) > MAX_RESULTS, coverage, diagnostics)


@dataclass
class Preset:
    name: str
    commands: list[str]
    command_count: int


@dataclass
class PresetCatalog:
    presets: list[Preset]


def list_presets(preset_name: str | None = None, command_prefix: str | None = None,
                 include_commands: bool = True) -> PresetCatalog:
    """Discover versioned presets. For a compact overview, use include_commands=false.

    Filter with an exact preset_name (e.g. awscli-2.44.8) or a literal
    command_prefix (e.g. aws s3). command_count is the number of matching
    prefixes, even when include_commands is false. No arguments preserves the
    full inventory response; use filters to avoid unnecessary context.
    """
    return PresetCatalog([Preset(name, matches if include_commands else [], len(matches))
                          for name, _, matches in preset_inventory(preset_name, command_prefix)])


@dataclass
class PresetSuggestionsReport:
    schema: str
    definition: str
    sources: list[dict[str, object]]
    tools: list[dict[str, object]]
    suggested_presets: list[str]
    configured_presets: list[str]


def suggest_presets_from_metadata(metadata: dict[str, str]) -> PresetSuggestionsReport:
    """Suggest exact catalog versions from supplied literal project metadata.

    Map only these fixed root filenames to their TEXT CONTENTS: package.json,
    .tool-versions, .terraform-version, .go-version, go.mod, requirements.txt,
    requirements-dev.txt, requirements-ci.txt, .docflags.json. Send only necessary
    version declarations, not secrets. Combined UTF-8 input limit: 262144 bytes;
    at most 128 recognized declarations per file. No paths, URLs, file access,
    network, execution or changes. Invalid documents are explicitly marked skipped.
    Exact declarations are advisory, not proof of installed or documented versions.
    Conflicts, ranges and missing catalogs are never guessed. Review the suggestions
    before passing explicit preset names to the lint tools.
    """
    from docflags_suggest import suggest_from_metadata
    return PresetSuggestionsReport(**suggest_from_metadata(metadata))


def _validate_presets(presets):
    if not isinstance(presets, list) or not 1 <= len(presets) <= len(PRESETS):
        raise ValueError(f"provide 1–{len(PRESETS)} distinct versioned preset names")
    if any(not isinstance(name, str) or name not in PRESETS for name in presets):
        raise ValueError("unknown preset; call list_presets")
    if len(set(presets)) != len(presets):
        raise ValueError("duplicate preset names are not allowed")


def lint_markdown_with_presets(markdown: str, presets: list[str], shell_mode: LintMode = "conservative", strict_options: bool = False, prompted_fences: bool = False, quoted_variables: bool = False) -> Report:
    """Check fenced shell snippets against explicitly selected versioned presets.

    Use list_presets to discover names and coverage. Distinct selected presets
    must not cover the same command; versions are not detected automatically.
    Zero matched_examples means nothing was checked, not that examples are valid.
    Inspect coverage and coverage_diagnostics for unexamined records and parser stops.
    A matched record is not proof of runtime validity.
    Set shell_mode to "structured" for the supported static command-list subset,
    or "usage" for explicitly bracketed option declarations only.
    Enable strict_options for missing terminal values, unknown single-letter shorts and pinned literal choices;
    usage mode checks only short option names, not runtime values.
    prompted_fences adds only literal $ prompts in unlabelled or plaintext Markdown fences
    (not in usage mode).
    quoted_variables (structured mode) treats simple double-quoted variables as opaque values.
    This tool never executes examples, reads files, or sends network requests.
    """
    _validate_markdown(markdown)
    _validate_presets(presets)
    return _lint(markdown, merge_presets(presets, load_preset), shell_mode, strict_options, prompted_fences=prompted_fences, quoted_variables=quoted_variables)


def lint_document_with_presets(document: str, document_format: str, presets: list[str],
                               shell_mode: LintMode = "conservative", strict_options: bool = False, prompted_fences: bool = False, quoted_variables: bool = False) -> Report:
    """Check literal Markdown, reStructuredText or AsciiDoc using explicit preset versions.

    document_format is markdown, rst, asciidoc or dockerfile (structured literal RUN subset). Explicit shell blocks and narrowly
    introduced AWS RST examples (structured mode, selected AWS preset) are interpreted;
    console output and other unlabelled literals are skipped.
    Set shell_mode to "structured" for supported static command lists or "usage"
    for bracketed option declarations only. In usage mode strict_options checks
    unknown short option names, not runtime values. Neither prompted_fences
    nor quoted_variables extends the usage grammar.
    Coverage and coverage_diagnostics explain unexamined records and parser stops.
    No file, network, or command execution access. Returns original line numbers.
    """
    _validate_markdown(document)
    if document_format not in ("markdown", "rst", "asciidoc", "dockerfile", "github-workflow"):
        raise ValueError("unsupported document format")
    _validate_presets(presets)
    return _lint(document, merge_presets(presets, load_preset), shell_mode, strict_options, document_format, prompted_fences, quoted_variables)


def lint_markdown(markdown: str, help_snapshots: dict[str, str], shell_mode: LintMode = "conservative", strict_options: bool = False, prompted_fences: bool = False, quoted_variables: bool = False) -> Report:
    """Check fenced Markdown shell snippets against pasted supported CLI help formats.

    Map exact command prefixes (e.g. "gh ruleset view") to literal captured
    help text, not file paths or URLs. Returns line numbers and possible fixes.
    Zero matched_examples means nothing was checked, not that examples are valid.
    Inspect coverage and coverage_diagnostics for unexamined records and parser stops.
    A matched record is not proof of runtime validity.
    Set shell_mode to "structured" for the supported static command-list subset,
    or "usage" for explicitly bracketed option declarations only.
    Enable strict_options for missing terminal values, unknown single-letter shorts and pinned literal choices;
    usage mode checks only short option names, not runtime values.
    prompted_fences adds only literal $ prompts in unlabelled or plaintext Markdown fences
    (not in usage mode).
    quoted_variables (structured mode) treats simple double-quoted variables as opaque values.
    This tool never runs examples, reads files, or sends network requests.
    """
    _validate_markdown(markdown)
    if not isinstance(help_snapshots, dict) or not 1 <= len(help_snapshots) <= MAX_SNAPSHOTS:
        raise ValueError(f"provide 1–{MAX_SNAPSHOTS} help snapshots")
    specs = {}
    total = 0
    for command, help_text in help_snapshots.items():
        if not isinstance(command, str) or len(command) > 160 or not COMMAND.fullmatch(command):
            raise ValueError("use literal command tokens separated by single spaces")
        if not isinstance(help_text, str) or len(help_text) > MAX_HELP:
            raise ValueError(f"help snapshots must be text of at most {MAX_HELP} characters each")
        total += len(help_text)
        if total > MAX_HELP_TOTAL:
            raise ValueError(f"combined help snapshots must not exceed {MAX_HELP_TOTAL} characters")
        if any(len(line) > MAX_LINE for line in help_text.splitlines()):
            raise ValueError(f"help lines must not exceed {MAX_LINE} characters")
        try:
            flags = parse_help(help_text)
        except ValueError as exc:
            raise ValueError(f"{command}: {exc}") from exc
        specs[tuple(command.split())] = flags
    return _lint(markdown, specs, shell_mode, strict_options, prompted_fences=prompted_fences, quoted_variables=quoted_variables)


@dataclass
class VersionOption:
    canonical: str
    takes_value: bool


@dataclass
class VersionChange:
    command: str
    option: str
    kind: str
    source: VersionOption | None
    target: VersionOption | None
    line: int | None = None
    flag_line: int | None = None
    column: int | None = None
    end_column: int | None = None
    source_contract: dict | None = None
    target_contract: dict | None = None


@dataclass
class VersionComparisonReport:
    source_preset: str
    target_preset: str
    shared_commands: list[str]
    source_only_coverage: list[str]
    target_only_coverage: list[str]
    contract_evidence_gaps: list[VersionChange]
    contract_evidence_gap_count: int
    change_counts: dict[str, int]
    changes: list[VersionChange]
    findings: list[VersionChange]
    summary: dict[str, int] | None
    result_count: int
    truncated: bool
    limitations: str


def compare_cli_versions(source_preset: str, target_preset: str,
                         markdown: str | None = None,
                         shell_mode: str = "structured", prompted_fences: bool = False, quoted_variables: bool = False) -> VersionComparisonReport:
    """Compare two explicitly chosen preset versions, optionally audit Markdown migration.

    Reports only shared command prefixes; coverage gaps aren't removed commands.
    Missing flags are absent from captured target help, not proven runtime failures.
    Markdown mode returns only affected source-recognized option occurrences.
    Uses no files, network, or execution. Output capped at 100 result rows.
    """
    from docflags_migration import compare_catalogs, migration_lint, LIMITATIONS
    if source_preset not in PRESETS or target_preset not in PRESETS:
        raise ValueError("unknown preset; use list_presets")
    if shell_mode not in ("conservative", "structured"):
        raise ValueError("unknown shell mode")
    source, target = load_preset(source_preset), load_preset(target_preset)
    report = compare_catalogs(source, target)
    if not report["shared_commands"]:
        raise ValueError("catalogs have no shared command prefixes")
    if markdown is not None:
        _validate_markdown(markdown)
        scanned = migration_lint(markdown, source, target, shell_mode, prompted_fences=prompted_fences, quoted_variables=quoted_variables)
        rows = scanned["findings"]
        report.pop("changes")
        report.update(summary=scanned["summary"], findings=rows[:MAX_RESULTS])
    else:
        rows = report["changes"]
        report["changes"] = rows[:MAX_RESULTS]
    report.update(source_preset=source_preset,target_preset=target_preset,
                  result_count=len(rows), truncated=len(rows)>MAX_RESULTS, limitations=LIMITATIONS)
    def convert(row):
        return VersionChange(**{**row,
            "source": VersionOption(**row["source"]) if row["source"] else None,
            "target": VersionOption(**row["target"]) if row["target"] else None})
    report["changes"] = [convert(row) for row in report.get("changes", [])]
    report["findings"] = [convert(row) for row in report.get("findings", [])]
    report["contract_evidence_gaps"] = [convert(row) for row in report["contract_evidence_gaps"][:MAX_RESULTS]]
    report.setdefault("summary", None)
    return VersionComparisonReport(**report)


@dataclass
class ReviewFinding:
    line: int
    command: str
    flag: str
    kind: str
    guidance: str
    reference: str
    flag_line: int | None = None
    column: int | None = None
    end_column: int | None = None
    preview_replacement: str | None = None
    preview_status: str | None = None


@dataclass
class DeprecationReviewReport:
    matched_examples: int
    reviewed_examples: int
    review_rule_prefixes: list[str]
    finding_count: int
    preview_edits: int
    findings: list[ReviewFinding]
    truncated: bool
    limitations: str


def review_deprecated_options(document: str, document_format: str, presets: list[str],
                              prompted_fences: bool = False, quoted_variables: bool = False) -> DeprecationReviewReport:
    """Review known deprecated-but-valid options in literal documentation.

    Return only attested deprecations, exact source spans and narrow, static
    preview replacements where available. Never writes, runs examples, reads
    files or sends network requests. Suggestions require human review.
    """
    from docflags_review import review_document, LIMITATIONS
    _validate_markdown(document)
    if document_format not in ('markdown','rst','asciidoc','dockerfile','github-workflow'):
        raise ValueError('unsupported document format')
    _validate_presets(presets)
    result,_=review_document(document,merge_presets(presets,load_preset),document_format=document_format,prompted_fences=prompted_fences,quoted_variables=quoted_variables)
    findings=result['findings']
    return DeprecationReviewReport(result['matched_examples'],result['reviewed_examples'],result['review_rule_prefixes'],len(findings),result['preview_edits'],
                                   [ReviewFinding(**item) for item in findings[:MAX_RESULTS]],len(findings)>MAX_RESULTS,LIMITATIONS)


def create_server():
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations

    server = FastMCP("DocFlags")
    for tool in (lint_markdown, list_presets, lint_markdown_with_presets, compare_cli_versions, lint_document_with_presets, review_deprecated_options, suggest_presets_from_metadata):
        server.add_tool(
            tool,
            annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                        idempotentHint=True, openWorldHint=False),
        )
    return server


def main():
    try:
        server = create_server()
    except ModuleNotFoundError as exc:
        if exc.name != "mcp":
            raise
        import sys
        print("Install the optional MCP support: python -m pip install 'docflags[mcp]'",
              file=sys.stderr)
        return 2
    server.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
