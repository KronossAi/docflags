"""Lint Markdown shell examples against captured CLI help, without running them."""
import argparse
import difflib
import json
import re
import shlex
import sys
from pathlib import Path

FENCE = re.compile(r"^ {0,3}([~]{3,}|[`]{3,})(.*)$")
QUOTE_PREFIX = re.compile(r"^ {0,3}>[ \t]?")
FLAG_SECTIONS = {"FLAGS", "GLOBAL FLAGS", "INHERITED FLAGS", "OPTIONS"}
FLAG_ROW = re.compile(r"^\s+(?:(-[A-Za-z0-9]),\s+)?(--[a-zA-Z0-9][\w-]*)(\[=true\|false\])?(?:([ \t]+)(.*))?$")
# kubectl renders defaults on their own row and describes them on the next line.
KUBECTL_FLAG_ROW = re.compile(r"^\s+(?:(-[A-Za-z0-9]),\s+)?(--[a-zA-Z0-9][\w-]*)=(.*):[ \t]*$")
KUBECTL_GLOBAL_SECTION = "THE FOLLOWING OPTIONS CAN BE PASSED TO ANY COMMAND"
LONG = re.compile(r"--[a-zA-Z0-9][\w-]*\Z")
SHELL = {"bash", "sh", "shell", "zsh", "console", "shell-session"}
# Docker stops its option parser at IMAGE/CONTAINER for these commands.
DOCKER_PAYLOAD_BOUNDARIES = {
    ("docker", "run"), ("docker", "container", "run"),
    ("docker", "exec"), ("docker", "container", "exec"),
}


def parse_help(text, help_format="auto"):
    """Return flag spelling -> (canonical name, takes separate value)."""
    from docflags_help import FORMATS, infer_format, parse_plain_help

    if help_format not in FORMATS:
        raise ValueError(f"unknown help format {help_format!r}")
    family = infer_format(text) if help_format == "auto" else help_format
    if family not in {"cobra", "kubectl"}:
        return parse_plain_help(text, family)
    flags, section = {}, ""
    for line in text.splitlines():
        if line.strip() and not line[0].isspace():
            section = line.strip().rstrip(":").upper()
        if section not in FLAG_SECTIONS and section != KUBECTL_GLOBAL_SECTION:
            continue
        row = FLAG_ROW.match(line)
        native = KUBECTL_FLAG_ROW.match(line)
        if native:
            short, long, default = native.groups()
            # Unquoted true/false is the native boolean display. A string
            # default such as 'false' must still consume its separate value.
            takes_value = default not in {"true", "false"}
        elif row:
            short, long, explicit_bool, gap, tail = row.groups()
            # Cobra pads descriptions. Its optional boolean suffix only
            # accepts an attached value.
            takes_value = bool(not explicit_bool and tail and gap == " ")
        else:
            continue
        flags[long] = (long, takes_value)
        if short:
            flags[short] = (long, takes_value)
    if not flags:
        raise ValueError("no option rows found in a recognized help section")
    return flags


def shell_lines(text, *, structured=False):
    if structured:
        from docflags_shell import may_open_multiline_data

    fence, active, console, pending, first = "", False, False, [], 0
    fence_depth = 0
    for lineno, line in enumerate(text.splitlines(), 1):
        original = line
        quote_depth = 0
        while prefix := QUOTE_PREFIX.match(line):
            quote_depth += 1
            line = line[prefix.end():]
        if fence and quote_depth < fence_depth:
            # Leaving a blockquote also ends its fence; process this line anew.
            fence, pending = "", []
        if fence and quote_depth > fence_depth:
            # Additional > characters inside a fence are literal code.
            line = original
            for _ in range(fence_depth):
                line = line[QUOTE_PREFIX.match(line).end():]
        m = FENCE.match(line)
        if fence:
            if m and m[1][0] == fence[0] and len(m[1]) >= len(fence) and not m[2].strip():
                fence, pending = "", []
                continue
        elif m:
            fence = m[1]
            fence_depth = quote_depth
            info = m[2].strip().lower().split()
            kind = info[0] if info else ""
            active = kind in SHELL
            console = kind in {"console", "shell-session"} and "docflags-commands" not in info[1:]
            continue
        else:
            continue
        if not active:
            continue
        cmd = line if structured else line.strip()
        if not pending:
            prompt = cmd.lstrip(" \t")
            if console and not prompt.startswith("$ "):
                continue
            if prompt.startswith("$ "):
                cmd = prompt[2:]
            first = lineno
        if structured:
            backslashes = len(cmd) - len(cmd.rstrip("\\"))
            if backslashes % 2:
                pending.append(cmd + "\n")
                continue
            logical = "".join([*pending, cmd])
            yield first, logical
            if may_open_multiline_data(logical):
                active = False
        else:
            if cmd.endswith("\\") and not cmd.endswith("\\\\"):
                pending.append(cmd[:-1])
                continue
            yield first, " ".join([*pending, cmd])
        pending = []


def tokenize(line):
    # Skip expansions and shell control syntax rather than guessing their meaning.
    if any(marker in line for marker in ("$", chr(96))):
        return []
    parser = shlex.shlex(line, posix=True, punctuation_chars=True)
    parser.whitespace_split = True
    try:
        tokens = list(parser)
    except ValueError:
        return []
    return [] if any(re.fullmatch(r"[();<>|&]+", t) for t in tokens) else tokens


def normalize_catalog(catalog_file):
    catalog = json.loads(catalog_file.read_text(encoding="utf-8"))
    if isinstance(catalog, dict) and (catalog.get("schema") == "docflags-help-catalog/v1"
            or isinstance(catalog.get("commands"), dict)):
        from docflags_catalog import parse_manifest

        return parse_manifest(catalog_file, catalog, parse_help)
    if not isinstance(catalog, dict) or not catalog:
        raise ValueError("catalog must be a non-empty JSON object")
    result = {}
    for command, path in catalog.items():
        key = tuple(command.split())
        if not key or not isinstance(path, str):
            raise ValueError("catalog values must be help file paths")
        try:
            result[key] = parse_help((catalog_file.parent / path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            raise ValueError(f"{command}: {err}") from err
    return result


def flag_polarity(name):
    """Distinguish common semantic prefixes before offering typo suggestions."""
    return next((prefix for prefix in ("no-", "enable-", "disable-")
                 if name.startswith(prefix)), "")


def command_records(text, specs, *, shell_mode="conservative"):
    """Yield (line, words, catalog key); empty words mark unsupported input."""
    if shell_mode not in {"conservative", "structured"}:
        raise ValueError(f"unknown shell mode: {shell_mode}")
    if shell_mode == "structured":
        from docflags_shell import command_segments
    prefix_lengths = sorted({len(key) for key in specs}, reverse=True)
    for lineno, line in shell_lines(text, structured=shell_mode == "structured"):
        segments = command_segments(line) if shell_mode == "structured" else [tokenize(line)]
        for tokens in segments or [[]]:
            key = next((prefix for length in prefix_lengths if length <= len(tokens)
                        and (prefix := tuple(tokens[:length])) in specs), None)
            yield lineno, tokens, key


def source_lint(text, specs, *, shell_mode="conservative"):
    if shell_mode == "structured":
        from docflags_shell import short_cluster

    findings, matched = [], 0
    for lineno, tokens, key in command_records(text, specs, shell_mode=shell_mode):
        if key is None:
            continue
        flags = specs[key]
        matched += 1
        args = iter(tokens[len(key):])
        for token in args:
            if token == "--":
                break
            name, sep, _ = token.partition("=")
            if name in flags:
                if flags[name][1] and not sep:
                    next(args, None)
            elif LONG.fullmatch(name):
                positive = name.removeprefix("--no-")
                if name.startswith("--no-") and "--" + positive in flags and not flags["--" + positive][1]:
                    suggestion = "--" + positive + "=false"
                else:
                    # Spelling similarity alone must not invert the requested behavior.
                    polarity = flag_polarity(name[2:])
                    candidates = [flag[2:] for flag in flags if flag.startswith("--")
                                  and flag_polarity(flag[2:]) == polarity]
                    close = difflib.get_close_matches(name[2:], candidates, n=1, cutoff=.77)
                    suggestion = "--" + close[0] if close else None
                findings.append({"line": lineno, "command": " ".join(key),
                                 "flag": name, "suggestion": suggestion})
                # The arity of an unknown option is unknown; don't guess about later tokens.
                break
            elif token.startswith("-") and token != "-":
                # Unknown shorts may consume a following word; do not guess.
                consume = short_cluster(token, flags) if shell_mode == "structured" else None
                if consume is None:
                    break
                if consume:
                    next(args, None)
            elif key in DOCKER_PAYLOAD_BOUNDARIES:
                # The first positional token is IMAGE/CONTAINER. All subsequent
                # tokens are part of the command inside the container.
                break
    return findings, matched


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    argv = list(argv)
    if argv[:1] == ["import-catalog"]:
        from docflags_catalog import import_catalog

        return import_catalog(argv[1:], parse_help)
    if argv[:1] == ["audit"]:
        from docflags_report import audit_main

        return audit_main(argv[1:], source_lint=source_lint, command_records=command_records,
                          normalize_catalog=normalize_catalog)
    if argv[:1] == ["init-catalog"]:
        from docflags_onboarding import init_catalog

        return init_catalog(argv[1:], parse_help)
    if argv == ["--mcp"]:
        try:
            from docflags_mcp import main as mcp_main
        except ModuleNotFoundError as err:
            if err.name != "mcp":
                raise
            print("docflags: MCP requires pip install 'docflags[mcp]'", file=sys.stderr)
            return 2
        return mcp_main()

    from docflags_presets import PRESETS, load_preset

    cli = argparse.ArgumentParser(
        description=__doc__, epilog="Setup: docflags init-catalog --help; docflags import-catalog --help; docflags audit --help"
    )
    catalog_choice = cli.add_mutually_exclusive_group(required=True)
    catalog_choice.add_argument("--catalog", type=Path, help="command -> captured help file (JSON)")
    catalog_choice.add_argument("--preset", choices=sorted(PRESETS), action="append",
                                help="versioned built-in catalog; repeat for distinct commands")
    catalog_choice.add_argument("--list-presets", action="store_true", help="show built-in command coverage")
    cli.add_argument("--shell-mode", choices=("conservative", "structured"), default="conservative",
                     help="opt in to static parsing of simple shell command chains")
    cli.add_argument("--format", choices=("text", "json", "github"), default="text")
    cli.add_argument("--require-match", action="store_true", help="fail if no supported example matched")
    cli.add_argument("--recursive", action="store_true", help="discover Markdown in directory arguments")
    cli.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                     help="exclude discovered entries by root-relative path or basename; repeatable")
    cli.add_argument("files", nargs="*", type=Path)
    args = cli.parse_args(argv)
    if args.exclude and not args.recursive:
        cli.error("--exclude requires --recursive")
    if args.list_presets:
        if args.files or args.recursive:
            cli.error("--list-presets does not accept files")
        for name, metadata in sorted(PRESETS.items()):
            print(f"{name}: {', '.join(metadata['commands'])}")
        return 0
    if not args.files:
        cli.error("the following arguments are required: files")
    findings, matched = [], 0
    try:
        from docflags_onboarding import markdown_files, merge_presets

        specs = merge_presets(args.preset, load_preset) if args.preset else normalize_catalog(args.catalog)

        for file in markdown_files(args.files, args.recursive, args.exclude):
            items, count = source_lint(file.read_text(encoding="utf-8"), specs, shell_mode=args.shell_mode)
            matched += count
            findings += [{"file": str(file), **item} for item in items]
        if args.require_match and not matched:
            raise ValueError("no supported example matched the catalog")
    except (OSError, ValueError) as err:
        print(f"docflags: {err}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps({"matched_examples": matched, "findings": findings}, indent=2))
    elif args.format == "github":
        def escape(value, prop=False):
            value = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            return value.replace(":", "%3A").replace(",", "%2C") if prop else value

        for i in findings:
            location = escape(i["file"], prop=True)
            message = f"{i['command']}: unknown flag {i['flag']}"
            if i["suggestion"]:
                message += f" (possible fix: {i['suggestion']})"
            print(f"::error file={location},line={i['line']}::{escape(message)}")
        print(f"DocFlags: {matched} example(s) checked; {len(findings)} finding(s).")
    else:
        for i in findings:
            hint = f" (possible fix: {i['suggestion']})" if i["suggestion"] else ""
            print(f"{i['file']}:{i['line']}: {i['command']}: unknown flag {i['flag']}{hint}")
        print(f"DocFlags: {matched} example(s) checked; {len(findings)} finding(s).")
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())
