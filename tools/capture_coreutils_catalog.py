"""Generate exact GNU coreutils 9.7 help-derived catalogs from trusted binaries.

Only version/help invocations of the fixed local utilities are executed.
No documentation, target repository, or user argument is used.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from docflags import parse_help
from docflags_help import option_part

COMMANDS = ("basename", "cat", "chmod", "cp", "dirname", "ln", "mkdir",
            "mv", "readlink", "realpath", "rm", "rmdir", "touch")
VERSION = "9.7"
ENV = {"LC_ALL": "C", "LANG": "C", "PATH": "/usr/bin:/bin"}


def capture(bindir):
    commands, sources, aliases, optional, captures = {}, {}, {}, {}, []
    for command in COMMANDS:
        binary = bindir / command
        version = subprocess.check_output([str(binary), "--version"], env=ENV, timeout=5).decode("utf-8").splitlines()[0]
        if not version.endswith("(GNU coreutils) " + VERSION):
            raise ValueError(f"{command}: expected GNU coreutils {VERSION}")
        raw = subprocess.check_output([str(binary), "--help"], env=ENV, timeout=5)
        help_text = raw.decode("utf-8")
        flags = parse_help(help_text, "gnu")
        # A complex but literal timestamp metavar is deliberately not handled
        # by the generic help parser. Its exact row records one required value.
        if command == "touch" and re.search(r"^  -t \[\[CC\]YY\]MMDDhhmm\[\.ss\]  ", help_text, re.M):
            flags["-t"] = ("-t", True)
        declared, attached = set(), set()
        for line in help_text.splitlines():
            if re.match(r"^ {2,6}-(?:[A-Za-z0-9-])", line):
                part = option_part(line)
                if part:
                    head = part[1]
                    declared.update(re.findall(r"(?<!\S)--[A-Za-z0-9][A-Za-z0-9_-]*|(?<!\S)-[A-Za-z0-9](?![A-Za-z0-9-])", head))
                    attached.update(re.findall(r"(--[A-Za-z0-9][A-Za-z0-9_-]*)\[=", head))
        if declared != set(flags):
            raise ValueError(f"{command}: help spelling mismatch: {declared ^ set(flags)}")
        encoded = []
        alias = {}
        for flag, (canonical, takes) in sorted(flags.items()):
            # Store each option independently, preserving arity even when a
            # long form and a shorthand have different value semantics.
            encoded.append((flag[2:] if flag.startswith("--") else flag) + ("=" if takes else ""))
            if canonical != flag and canonical in flags and flags[canonical][1] == takes:
                alias[flag] = canonical
        commands[command] = " ".join(encoded)
        aliases[command] = alias
        optional[command] = sorted(attached)
        sources[command] = (f"https://github.com/coreutils/coreutils/blob/v{VERSION}/src/{command}.c",)
        captures.append({"command": command, "version": version,
                         "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
                         "help_sha256": hashlib.sha256(raw).hexdigest(),
                         "help_spellings": len(flags), "required_value_spellings": sum(v[1] for v in flags.values())})
    return {"coreutils-" + VERSION: {"commands": commands, "sources": sources,
                                    "aliases": aliases, "optional_attached": optional}}, captures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin-dir", type=Path, default=Path("/usr/bin"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    presets, captures = capture(args.bin_dir)
    args.output.write_text('"""GNU coreutils 9.7, exact local help capture."""\n\nCOREUTILS_PRESETS = '+pprint.pformat(presets, width=100, sort_dicts=True)+"\n")
    args.evidence.write_text(json.dumps({"schema": 1, "version": VERSION,
        "definition": "Fixed local GNU coreutils --version and --help; literal documented options, not runtime availability or undocumented aliases.",
        "captures": captures}, indent=2, sort_keys=True)+"\n")
    print(len(captures), "commands,", sum(x["help_spellings"] for x in captures), "spellings")


if __name__ == "__main__":
    main()
