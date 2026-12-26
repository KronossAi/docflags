"""Capture two exact local CLI help schemas without performing any operations."""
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

ENV = {"LC_ALL": "C", "LANG": "C", "PATH": "/usr/bin:/bin"}


def encode(flags):
    options = " ".join((f[2:] if f.startswith("--") else f) + ("=" if spec[1] else "")
                       for f, spec in sorted(flags.items()))
    aliases = {f: canonical for f, (canonical, takes) in flags.items()
               if canonical != f and canonical in flags and flags[canonical][1] == takes}
    return options, aliases


def capture():
    entries, evidence = {}, []
    python = Path("/usr/bin/python3")
    version = subprocess.check_output([str(python), "--version"], env=ENV, timeout=5).decode().strip()
    if version != "Python 3.13.5":
        raise ValueError("unexpected Python version")
    raw = subprocess.check_output([str(python), "-I", "-m", "venv", "--help"], env=ENV, timeout=5)
    flags = parse_help(raw.decode("utf-8"), "argparse")
    documented = {"-h", "--help", "--system-site-packages", "--symlinks", "--copies", "--clear",
                  "--upgrade", "--without-pip", "--prompt", "--upgrade-deps", "--without-scm-ignore-files"}
    if set(flags) != documented:
        raise ValueError("venv spelling mismatch")
    options, aliases = encode(flags)
    spellings = ("python3 -m venv", "python3.13 -m venv")
    if Path("/usr/bin/python3.13").resolve() != python.resolve():
        raise ValueError("Python alias identity not verified")
    ref = "https://github.com/python/cpython/blob/v3.13.5/Lib/venv/__init__.py"
    entries["python-3.13.5"] = {"commands": {s: options for s in spellings},
                                   "aliases": {s: aliases for s in spellings},
                                   "sources": {s: (ref,) for s in spellings}}
    evidence.append({"preset": "python-3.13.5", "version": version,
                     "binary_sha256": hashlib.sha256(python.read_bytes()).hexdigest(),
                     "help_sha256": hashlib.sha256(raw).hexdigest(), "spellings": len(flags),
                     "prefixes": list(spellings)})
    binary = Path("/usr/sbin/sysctl")
    version = subprocess.check_output([str(binary), "--version"], env=ENV, timeout=5).decode().strip()
    if version != "sysctl from procps-ng 4.0.4":
        raise ValueError("unexpected procps-ng version")
    raw = subprocess.check_output([str(binary), "--help"], env=ENV, timeout=5)
    text = raw.decode("utf-8")
    # Mixed one/two/six-column rows are not uniformly accepted by the generic
    # help parser. Capture the literal spelling and arity from each exact row.
    flags = {}
    for line in text.splitlines():
        m = re.match(r"^ {1,6}(-[A-Za-z](?:,\s*--[A-Za-z-]+)?|--[A-Za-z-]+)(\[=<file>\]| <expression>)?(?= {2,}|$)", line)
        if not m:
            continue
        decl, arg = m.groups()
        names = decl.split(", ")
        canonical = names[-1]
        for name in names:
            flags[name] = (canonical, arg == " <expression>")
    # The explicitly described aliases may appear as separate rows.
    for name, canonical in {"-A": "--all", "-X": "--all", "-f": "--load", "-d": "--help"}.items():
        if name not in flags or canonical not in flags:
            raise ValueError("sysctl alias mismatch")
        flags[name] = flags[canonical]
    documented = {"-a","--all","-A","-X","--deprecated","--dry-run","-b","--binary",
                  "-e","--ignore","-N","--names","-n","--values","-p","--load","-f",
                  "--system","-r","--pattern","-q","--quiet","-w","--write","-o","-x",
                  "-d","-h","--help","-V","--version"}
    if set(flags) != documented or not flags["--pattern"][1]:
        raise ValueError("sysctl spelling/arity mismatch: "+str(documented ^ set(flags)))
    options, aliases = encode(flags)
    # Loading configuration is a separate dispatch grammar with optional file
    # operands; only the declared flag is attested, and the rest abstains.
    conditional = {f: "Configuration loader has separate optional file operands; do not infer their interpretation."
                   for f in ("-p","--load","-f","--system")}
    entries["procps-4.0.4"] = {"commands": {"sysctl": options}, "aliases": {"sysctl": aliases},
                                 "conditional_options": {"sysctl": conditional},
                                 "sources": {"sysctl": ("https://gitlab.com/procps-ng/procps/-/blob/v4.0.4/src/sysctl.c",)}}
    evidence.append({"preset": "procps-4.0.4", "version": version,
                     "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
                     "help_sha256": hashlib.sha256(raw).hexdigest(), "spellings": len(flags),
                     "prefixes": ["sysctl"]})
    return entries, evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    entries, evidence = capture()
    args.output.write_text('"""Exact observed local CLI help; see capture_local_cli_catalogs.py."""\n\nLOCAL_CLI_PRESETS = '+pprint.pformat(entries, width=100, sort_dicts=True)+"\n")
    args.evidence.write_text(json.dumps({"schema": 1, "definition": "Trusted fixed local --version and --help invocations only; no venv creation, kernel reads/writes or documentation examples.", "captures": evidence}, indent=2, sort_keys=True)+"\n")
    print(sum(len(x["commands"]) for x in entries.values()), "prefixes")


if __name__ == "__main__":
    main()
