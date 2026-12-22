"""Local stdio MCP interface to DocFlags; install the optional mcp extra."""
import re
from dataclasses import dataclass

from docflags import parse_help, source_lint
from docflags_onboarding import merge_presets
from docflags_presets import PRESETS, load_preset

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


@dataclass
class Report:
    matched_examples: int
    finding_count: int
    findings: list[Finding]
    truncated: bool


def _validate_markdown(markdown):
    if not isinstance(markdown, str) or len(markdown) > MAX_MARKDOWN:
        raise ValueError(f"markdown must be text of at most {MAX_MARKDOWN} characters")
    if any(len(line) > MAX_LINE for line in markdown.splitlines()):
        raise ValueError(f"markdown lines must not exceed {MAX_LINE} characters")


def _lint(markdown, specs, shell_mode="conservative"):
    findings, matched = source_lint(markdown, dict(sorted(specs.items())), shell_mode=shell_mode)
    return Report(matched, len(findings), [Finding(**item) for item in findings[:MAX_RESULTS]],
                  len(findings) > MAX_RESULTS)


@dataclass
class Preset:
    name: str
    commands: list[str]


@dataclass
class PresetCatalog:
    presets: list[Preset]


def list_presets() -> PresetCatalog:
    """List the available versioned presets and the exact command prefixes they cover."""
    return PresetCatalog([Preset(name, sorted(metadata["commands"]))
                          for name, metadata in sorted(PRESETS.items())])


def lint_markdown_with_presets(markdown: str, presets: list[str], shell_mode: str = "conservative") -> Report:
    """Check fenced shell snippets against explicitly selected versioned presets.

    Use list_presets to discover names and coverage. Distinct selected presets
    must not cover the same command; versions are not detected automatically.
    Zero matched_examples means nothing was checked, not that examples are valid.
    Set shell_mode to "structured" for the supported static command-list subset.
    This tool never executes examples, reads files, or sends network requests.
    """
    _validate_markdown(markdown)
    if not isinstance(presets, list) or not 1 <= len(presets) <= len(PRESETS):
        raise ValueError(f"provide 1–{len(PRESETS)} versioned preset names")
    if any(not isinstance(name, str) or name not in PRESETS for name in presets):
        raise ValueError("unknown preset; call list_presets to show available versions")
    return _lint(markdown, merge_presets(presets, load_preset), shell_mode)


def lint_markdown(markdown: str, help_snapshots: dict[str, str], shell_mode: str = "conservative") -> Report:
    """Check fenced Markdown shell snippets against pasted supported CLI help formats.

    Map exact command prefixes (e.g. "gh ruleset view") to literal captured
    help text, not file paths or URLs. Returns line numbers and possible fixes.
    Zero matched_examples means nothing was checked, not that examples are valid.
    Set shell_mode to "structured" for the supported static command-list subset.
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
    return _lint(markdown, specs, shell_mode)


def create_server():
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations

    server = FastMCP("DocFlags")
    for tool in (lint_markdown, list_presets, lint_markdown_with_presets):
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
