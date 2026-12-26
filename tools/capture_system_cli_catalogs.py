"""Capture Bash builtins and dpkg suite versioned native help; never run operations."""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import tempfile

BASH_BUILTINS = ("cd", "command", "export", ".", "source", "pwd", "unset", "type", "hash", "read")
ENV = {"LC_ALL": "C", "LANG": "C", "PATH": "/usr/bin:/bin"}
BASH_SOURCE = "https://manpages.debian.org/trixie/bash/bash.1.en.html"
DPKG_SOURCE = "https://manpages.debian.org/trixie/dpkg/{}.1.en.html"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(flags):
    # A standalone spelling keeps its actual arity; only aliases with equal
    # arity are represented by a shared canonical name.
    return (" ".join((f[2:] if f.startswith("--") else f) + ("=" if spec[1] else "")
                     for f, spec in sorted(flags.items())),
            {f: canonical for f, (canonical, takes) in flags.items()
             if canonical != f and canonical in flags and flags[canonical][1] == takes})


def bash_capture(home):
    binary = Path("/usr/bin/bash")
    env = {**ENV, "HOME": home, "BASH_ENV": "/dev/null"}

    def run(command):
        return subprocess.run([str(binary), "--noprofile", "--norc", "-c", command],
                              env=env, cwd=home, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=5)

    version = subprocess.check_output([str(binary), "--version"], env=env, timeout=5).decode().splitlines()[0]
    if "version 5.2.37(" not in version:
        raise ValueError("unexpected Bash version")
    commands, sources, evidence, conditional = {}, {}, {}, {}
    for name in BASH_BUILTINS:
        native = run("help " + name)
        if native.returncode:
            raise ValueError("builtin help unavailable")
        raw = native.stdout.decode("utf-8")
        flags = {}
        for line in raw.splitlines():
            if m := re.match(r"^ {6}(-[A-Za-z@])(?: ([a-z]+))?(?=\t| {2,})", line):
                flag, arg = m.groups()
                flags[flag] = (flag, bool(arg))
        probe = run(name + " --help")
        # Bash deliberately returns usage status 2 while displaying help.
        if probe.returncode != 2 or not probe.stdout.startswith((name + ":").encode()):
            raise ValueError("native builtin help option mismatch")
        flags["--help"] = ("--help", False)
        if name == "cd" and "-@" in flags:
            conditional[name] = {"-@": "Extended attributes depend on the platform and filesystem."}
        commands[name], _ = encode(flags)
        sources[name] = (BASH_SOURCE,)
        evidence[name] = {"help_sha256": digest(native.stdout), "option_spellings": len(flags),
                          "native_help_exit": probe.returncode}
    return {"commands": commands, "sources": sources, "conditional_options": conditional}, {
        "preset": "bash-5.2.37", "version": version, "binary_sha256": digest(binary.read_bytes()),
        "commands": evidence}


def parse_dpkg_help(raw):
    flags = {}
    section = None
    for line in raw.splitlines():
        if line == "Commands:":
            section = "command"; continue
        if line == "Options:":
            section = "option"; continue
        if line and not line.startswith(" "):
            section = None
        if section is None or not re.match(r"^ {2,6}-", line):
            continue
        text = line.strip()
        if text.startswith(("--assert-<", "--validate-<", "--force-<", "--no-force-<", "--refuse-<", "-Dh|")):
            continue
        if m := re.match(r"--\[no-\]([a-z0-9-]+)(?=\s|$)", text):
            for flag in ("--" + m[1], "--no-" + m[1]):
                flags[flag] = (flag, False)
            continue
        m = re.match(r"((?:-[A-Za-z?]|--[a-z0-9-]+)(?:(?:\||,\s*)(?:-[A-Za-z?]|--[a-z0-9-]+))*)(?=\s|=|$)", text)
        if m is None:
            raise ValueError("unparsed dpkg help row: " + text[:80])
        names = re.split(r"\||,\s*", m[1])
        tail = text[m.end():]
        takes = section == "option" and (tail.startswith("=") or bool(re.match(r"^ <[^>]+>", tail)))
        canonical = names[-1]
        for flag in names:
            flags[flag] = (canonical, takes)
        # A few root action rows include related modifiers after the operand.
        if section == "command":
            for short, long in re.findall(r"(-[A-Za-z])\|(--[a-z0-9-]+)", tail):
                flags[short] = (long, False)
                flags[long] = (long, False)
    return flags


def dpkg_capture(home):
    commands, aliases, conditional, sources, evidence = {}, {}, {}, {}, {}
    env = {**ENV, "HOME": home}
    primary_help = None
    for command in ("dpkg", "dpkg-deb", "dpkg-query"):
        binary = Path("/usr/bin") / command

        def run(*args):
            return subprocess.check_output([str(binary), *args], env=env, cwd=home,
                                           stdin=subprocess.DEVNULL, timeout=5)

        version = run("--version").decode().splitlines()[0]
        if "version 1.22.22 " not in version:
            raise ValueError("unexpected dpkg suite version")
        raw = run("--help")
        text = raw.decode("utf-8")
        flags = parse_dpkg_help(text)
        cond = {}
        if command == "dpkg":
            primary_help = text
            # Explicitly documented delegating actions retain recognition but
            # never claim a complete parser check of the downstream arguments.
            for f in ("-b","--build","-c","--contents","-e","--control","-I","--info",
                      "-f","--field","-x","--extract","-X","--vextract","--ctrl-tarfile","--fsys-tarfile",
                      "-s","--status","-p","--print-avail","-L","--listfiles","-l","--list","-S","--search"):
                flags.setdefault(f,(f,False))
                cond[f] = "Action delegates to dpkg-deb or dpkg-query; downstream parser not inferred."
            forces = run("--force-help")
            assertions = run("--assert-help")
            force_names = re.findall(r"^  (?:\[[!*]\]|   ) ([a-z][a-z0-9-]+)[ \t]+", forces.decode(), re.M)
            assertion_names = re.findall(r"^  ([a-z][a-z0-9-]+)\s+\d+\.\d+", assertions.decode(), re.M)
            if len(force_names) < 20 or len(assertion_names) < 5:
                raise ValueError("dynamic option inventory not attested")
            for name in force_names:
                for stem in ("--force-","--no-force-","--refuse-"):
                    flags[stem+name]=(stem+name,False)
            for name in assertion_names:
                flags["--assert-"+name]=("--assert-"+name,False)
            if "Validatable things: pkgname, archname, trigname, version." not in primary_help:
                raise ValueError("validation action inventory mismatch")
            for name in ("pkgname","archname","trigname","version"):
                flags["--validate-"+name]=("--validate-"+name,False)
            extra={"force_help_sha256":digest(forces),"assert_help_sha256":digest(assertions),
                   "force_names":force_names,"assertion_names":assertion_names}
        else:
            extra={}
        if "--help" not in flags or "--version" not in flags:
            raise ValueError("help/version missing")
        commands[command], aliases[command] = encode(flags)
        sources[command]=(DPKG_SOURCE.format(command),)
        if cond:conditional[command]=cond
        evidence[command]={"version":version,"help_sha256":digest(raw),"binary_sha256":digest(binary.read_bytes()),
                           "option_spellings":len(flags),**extra}
    return {"commands":commands,"aliases":aliases,"conditional_options":conditional,"sources":sources}, {
        "preset":"dpkg-1.22.22","commands":evidence}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--evidence",type=Path,required=True)
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as home:
        bash,b=bash_capture(home)
        dpkg,d=dpkg_capture(home)
    presets={"bash-5.2.37":bash,"dpkg-1.22.22":dpkg}
    a.output.write_text('"""Exact observed Bash and dpkg help schemas."""\n\nSYSTEM_CLI_PRESETS = '+pprint.pformat(presets,width=100,sort_dicts=True)+"\n")
    a.evidence.write_text(json.dumps({"schema":1,"definition":"Fixed trusted help/version invocations only; no package operations, script sourcing or user commands.","captures":[b,d]},indent=2,sort_keys=True)+"\n")
    for record in (b,d):
        print(record["preset"],len(record["commands"]),sum(x["option_spellings"] for x in record["commands"].values()))


if __name__=="__main__":
    main()
