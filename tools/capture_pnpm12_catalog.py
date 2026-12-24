"""Capture pnpm's native Rust CLI help and source-attested bare setting flags.

The archive and source bytes must match pinned SHA-256 digests. Only built-in
help/version and parser-before-help probes run in a disposable empty HOME.
No documentation examples, package operations, scripts or registry calls run.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from docflags_help import parse_head

VERSION = "12.30.1"
COMMIT = "10cf4b1edaee08df8578e4fe84a60e9a42dfcd12"
ARCHIVE = "https://registry.npmjs.org/@pnpm/exe.linux-x64/-/exe.linux-x64-12.30.1.tgz"
ARCHIVE_SHA = "a380c12cb70d0f40b1e632ca1d19d9c1be6b95bfa885df284e11b3e04c9eeeef"
BINARY_SHA = "290f96d4f3d789084fac82d9d5e48d7572bc68c3dfffca2480b974a25672e67c"
SOURCE_PATH = "pnpm/crates/cli/src/config_overrides/tokens.rs"
SOURCE_SHA = "14939d1e02f8f0331bf2bfb579bd7e775c14f3e25bafc317d4843bab27c697d1"
SOURCE_URL = f"https://github.com/pnpm/pnpm/blob/{COMMIT}/{SOURCE_PATH}"
SHORTHANDS_PATH = "pnpm/crates/cli/src/shorthands.rs"
SHORTHANDS_SHA = "d3bc58fa1b78d28e1d6fe31a3d9ff666af9be71ece6f03179f279f091d4b94fb"
SHORTHANDS_URL = f"https://github.com/pnpm/pnpm/blob/{COMMIT}/{SHORTHANDS_PATH}"
# Exclude manually dispatched nested actions, arbitrary script aliases,
# version switching and commands with an independent downstream parser.
LEAVES = """add install install-test update outdated audit change version lane list ll licenses fund why view sbom whoami deprecate undeprecate unpublish star unstar stars ping search pack publish remove patch patch-commit patch-remove peers set-script run exec dlx create bin ci root prefix get set pack-app cat-file cat-index ignored-builds approve-builds approve link import dedupe deploy prune fetch unlink""".split()
GROUPS = {
    "config": ["set", "get", "delete", "list"],
    "pkg": ["get", "set", "delete", "fix"],
    "store": ["status", "add", "prune", "path"],
    "cache": ["list", "list-registries", "path", "view", "delete", "prune"],
    "catalog": ["migrate"],
    "permissions": ["approve", "list"],
}
ALIASES = {"i":"install","it":"install-test","up":"update","upgrade":"update",
           "ls":"list","la":"ll","licences":"licenses","info":"view","show":"view","v":"view",
           "s":"search","se":"search","find":"search","uninstall":"remove","rm":"remove",
           "un":"remove","uni":"remove","ss":"set-script","run-script":"run",
           "clean-install":"ci","ic":"ci","install-clean":"ci","ln":"link","dislink":"unlink"}
ALIASES.update({"c "+leaf: "config "+leaf for leaf in GROUPS["config"]})
PROBES = [
    (["add","--save-types"], 0, "pnpm add"),
    (["install","--minimum-release-age","1440","--minimum-release-age-exclude","demo"], 0, "pnpm install"),
    (["update","--long"], 0, "pnpm update"),
    (["add","--save-type"], 2, "unexpected argument"),
    (["add","--no-no-save-types"], 2, "unexpected argument"),
    (["install","--no-minimum-release-age"], 2, "unexpected argument"),
    (["install","demo"], 0, "pnpm add"),
    (["i","demo"], 0, "pnpm add"),
    (["--minimum-release-age","1440","install"], 0, "pnpm install"),
    (["--filter","demo","add"], 0, "pnpm add"),
    (["install","--config.minimum-release-age=1440"], 0, "pnpm install"),
    (["install","--unknown-docflags-benchmark"], 2, "unexpected argument"),
    (["run","--silent"], 0, "pnpm run"),
    (["--silent","run"], 0, "pnpm run"),
    (["install","-s"], 0, "pnpm install"),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse_help(text):
    """Only explicit native option rows and their attached alias metadata."""
    active = False
    current = None
    flags = {}
    for line in text.splitlines():
        if line and not line.startswith(" "):
            active = line == "Options:"
            current = None
        if not active:
            continue
        row = re.fullmatch(r" {2,6}(-[A-Za-z0-9?].*|--[A-Za-z0-9].*)", line)
        if row:
            parsed = parse_head(row[1], "clap")
            if not parsed:
                raise ValueError(f"unrecognized option declaration: {row[1]}")
            for name, spec in parsed.items():
                if name in flags and flags[name] != spec:
                    raise ValueError("conflicting option declarations")
                flags[name] = spec
            current = next(iter(parsed.values()))
        alias = re.fullmatch(r" {10}\[alias(?:es)?: (.+)\]", line)
        if alias:
            if current is None:
                raise ValueError("alias without option")
            for name in alias[1].split(", "):
                if not re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9-]*|-[A-Za-z0-9?]", name):
                    raise ValueError("unexpected alias")
                if name in flags and flags[name] != current:
                    raise ValueError("alias conflict")
                flags[name] = current
    if not flags:
        raise ValueError("missing native option declarations")
    return flags


def parse_bare_settings(source):
    if sha(source) != SOURCE_SHA:
        raise ValueError("bare setting source hash mismatch")
    text = source.decode("utf-8").split("const BARE_SETTING_FLAGS:", 1)[1].split("];", 1)[0]
    rows = re.findall(r'\(\s*"([a-z0-9-]+)",\s*SettingArity::(BooleanOr|Boolean|Text|Parsed)', text)
    if len(rows) != 51 or len(dict(rows)) != 51:
        raise ValueError("unexpected bare-setting inventory")
    return dict(rows)


def capture(archive, source, shorthands):
    if sha(archive.read_bytes()) != ARCHIVE_SHA:
        raise ValueError("native archive hash mismatch")
    bare = parse_bare_settings(source.read_bytes())
    if sha(shorthands.read_bytes()) != SHORTHANDS_SHA:
        raise ValueError("universal shorthand source hash mismatch")
    with tempfile.TemporaryDirectory() as name:
        work = Path(name)
        binary = work / "pnpm"
        with tarfile.open(archive) as tar:
            member = tar.getmember("package/pnpm")
            if not member.isfile() or member.size > 80 * 1024 * 1024:
                raise ValueError("unexpected native binary")
            binary.write_bytes(tar.extractfile(member).read())
        if sha(binary.read_bytes()) != BINARY_SHA:
            raise ValueError("native binary hash mismatch")
        binary.chmod(0o755)
        home = work / "empty"; home.mkdir()
        env = {"HOME": str(home), "PNPM_HOME": str(home), "PATH": "/usr/bin:/bin",
               "NO_COLOR": "1", "LC_ALL": "C", "CI": "1"}
        def invoke(args):
            return subprocess.run([str(binary), *args], cwd=home, env=env,
                                  capture_output=True, text=True, timeout=10)
        version = invoke(["--version"])
        if version.returncode or version.stdout.strip() != VERSION:
            raise ValueError("native version mismatch")
        root_help = invoke(["--help"])
        if root_help.returncode:
            raise ValueError("root help failed")
        output = {"": root_help.stdout}
        canonical = LEAVES + [group+" "+leaf for group, leaves in GROUPS.items() for leaf in leaves]
        for cmd in [*GROUPS, *canonical, *ALIASES]:
            result = invoke(["help", *cmd.split()])
            if result.returncode or "Usage: pnpm " not in result.stdout:
                raise ValueError(f"help missing: {cmd}")
            output[cmd] = result.stdout
        probes = []
        for args, code, marker in PROBES:
            r = invoke([*args, "--help"])
            if r.returncode != code or marker not in r.stdout+r.stderr:
                raise ValueError(f"parser/help probe failed: {args}")
            probes.append({"arguments":args,"exit":code,"expected_marker":marker,
                           "stdout_sha256":sha(r.stdout.encode()),"stderr_sha256":sha(r.stderr.encode())})
    return bare, output, probes, canonical


def extra_settings(flags, bare):
    result = {}
    for name, kind in bare.items():
        key = "--"+name
        # The command's own option wins over the generic setting.
        if key in flags:
            continue
        boolean = kind in {"Boolean", "BooleanOr"}
        result[key] = (key, not boolean)
        if boolean and "--no-"+name not in flags:
            result["--no-"+name] = ("--no-"+name, False)
    return result


def emit(root, bare, output, probes, canonical):
    parsed = {name:parse_help(help_text) for name, help_text in output.items()}
    for alias, target in ALIASES.items():
        if parsed[alias] != parsed[target]:
            raise ValueError(f"alias option mismatch: {alias}")
    commands, aliases, sources, proof = {}, {}, {}, {}
    root_options = {k:v for k,v in parsed[""].items() if k not in {"--help","-h","--version","-v"}}
    # Routing matches only exact same-arity global/parent declarations and
    # source-attested bare settings not shadowed by a local option.
    routes = {}
    for command in [*canonical, *ALIASES]:
        name = "pnpm "+command
        target = ALIASES.get(command,command)
        original = parsed[command]
        flags = {**original, **extra_settings(original,bare)}
        shorthand = {"--silent": ("--silent", False)}
        if target != "run":
            shorthand["-s"] = ("-s", False)
        elif original.get("-s") != ("--sequential", False):
            raise ValueError("native run shorthand changed")
        flags.update(shorthand)
        if target == "install":
            # Native parser redirects install <pkg> to add (verified probe).
            # Union intentionally does not enforce mode-specific combinations.
            for flag,spec in {**parsed["add"],**extra_settings(parsed["add"],bare)}.items():
                if flag in flags and flags[flag][1]!=spec[1]:
                    # An unrepresentable collision must not invent an arity.
                    raise ValueError(f"install/add arity conflict: {flag}")
                flags.setdefault(flag,spec)
        # Native short/long aliases are facts, not guessed abbreviations.
        flags = {key:spec for key,spec in flags.items()}
        for key,(canonical_name,takes_value) in flags.items():
            if flags.get(canonical_name)!=(canonical_name,takes_value):
                raise ValueError(f"unrepresentable alias {name}: {key}")
        commands[name] = " ".join((key[2:] if key.startswith("--") else key)+("=" if spec[1] else "")
                                   for key,spec in sorted(flags.items()) if key==spec[0])
        aliases[name] = {key:spec[0] for key,spec in flags.items() if key!=spec[0]}
        sources[name] = (ARCHIVE,SOURCE_URL,SHORTHANDS_URL,f"https://github.com/pnpm/pnpm/tree/{COMMIT}/pnpm/crates/cli")
        parents={1: {**root_options,**extra_settings(original,bare),**shorthand}}
        if target == "run":
            parents[1]["-s"] = original["-s"]
        if " " in target:
            group=target.split()[0]
            parents[2]={**parsed[group],**extra_settings(original,bare),**shorthand}
        routes[name]={i:{k:v for k,v in options.items() if flags.get(k)==v and k not in {"--help","-h","--version","-v"}}
                      for i,options in parents.items()}
        proof[name]={"canonical":target,"help_sha256":sha(output[command].encode()),
                     "option_spellings":len(flags),"option_inventory_sha256":sha(json.dumps(sorted(flags.items()),separators=(",",":")).encode())}
    common=set.intersection(*(set(value.split()) for value in commands.values()))
    common_aliases=dict(set.intersection(*(set(value.items()) for value in aliases.values())))
    extras={name:" ".join(sorted(set(value.split())-common)) for name,value in commands.items()}
    alias_extras={name:{k:v for k,v in value.items() if k not in common_aliases} for name,value in aliases.items()}
    # Group equal command-specific inventories and pre-validated route names.
    def group_rows(mapping):
        groups={}
        for name,value in mapping.items():
            key=json.dumps(value,sort_keys=True)
            groups.setdefault(key,[]).append(name)
        return [(names,json.loads(key)) for key,names in groups.items()]
    route_groups=group_rows({name:{str(i):" ".join(sorted(options)) for i,options in positions.items()}
                             for name,positions in routes.items()})
    sources_row=next(iter(sources.values()))
    generated='"""pnpm 12.30.1 native parser help and pinned source overrides."""\n\n'
    generated+="_COMMON = "+repr(" ".join(sorted(common)))+"\n"
    generated+="_ALIASES = "+repr(dict(sorted(common_aliases.items())))+"\n"
    generated+="_COMMAND_GROUPS = "+pprint.pformat(group_rows(extras),width=140)+"\n"
    generated+="_ALIAS_GROUPS = "+pprint.pformat(group_rows(alias_extras),width=140)+"\n"
    generated+="_ROUTE_GROUPS = "+pprint.pformat(route_groups,width=140)+"\n"
    generated+="_SOURCES = "+repr(sources_row)+"\n"
    generated+="""
_COMMANDS = {name: _COMMON + " " + extra for names, extra in _COMMAND_GROUPS for name in names}
PNPM12_PRESETS = {"pnpm-12.30.1": {
    "commands": _COMMANDS,
    "aliases": {name: {**_ALIASES, **extra} for names, extra in _ALIAS_GROUPS for name in names},
    "sources": {name: _SOURCES for name in _COMMANDS},
}}
PNPM12_ROUTES = {name: {int(i): options.split() for i,options in positions.items()}
                 for names,positions in _ROUTE_GROUPS for name in names}
"""
    (root/"docflags_pnpm12_presets.py").write_text(generated)
    evidence={"version":VERSION,"source_commit":COMMIT,"source_url":SOURCE_URL,"source_sha256":SOURCE_SHA,
              "shorthands_url":SHORTHANDS_URL,"shorthands_sha256":SHORTHANDS_SHA,
              "archive_url":ARCHIVE,"archive_sha256":ARCHIVE_SHA,"binary_sha256":BINARY_SHA,
              "bare_setting_arities":bare,"root_help_sha256":sha(output[""].encode()),
              "commands":proof,"parser_help_probes":probes,
              "scope":"Native help and exact source setting registrations only. No package operations, runtime scripts or examples executed. Mode-specific flags and values are not validated."}
    (root/"fixtures/presets/pnpm12-provenance.json").write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n")
    print(len(commands),sum(x["option_spellings"] for x in proof.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("source",type=Path)
    parser.add_argument("shorthands",type=Path)
    parser.add_argument("--root",type=Path,default=Path("."))
    args=parser.parse_args()
    emit(args.root,*capture(args.archive,args.source,args.shorthands))


if __name__=="__main__":
    main()
