"""Reproduce the exact Linux uv 0.14.0 help/option catalog.

Only help and version invocations of checksum-pinned upstream binaries.
Repository programs, package resolution, login, and installs are never invoked.
The exact Rust declarations provide candidate scopes, not a proof of runtime
semantics. Native help-only controls determine option spelling and arity.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from docflags import parse_help
from docflags_clap import scan
from docflags_presets import load_preset

VERSION = "0.14.0"
COMMIT = "5fa93ac02c84eea0a6dd6eb672562b94d79a75a6"
ARCHIVE = "5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9"
BINARIES = {
    "uv": "e930174cfb1365088be3adfe0c11fc34bf7416696210a38d696fc028c9b0d001",
    "uvx": "c009ed955b1ff234c2279e815c71f5e78281cb190b228cb91a215f39b095d917",
}
SOURCES = {
    "crates/uv-cli/src/lib.rs": "af885d62352d88e23a01caba99de33a74afd12d9c00b0144dbc2ed2e9b3d2326",
    "crates/uv-cli/src/compat.rs": "2a4d1d33fabc00bf7b3f8c0f8c2b022f03fec7d2c6de248324c41bae6b53db20",
    "crates/uv-cache/src/cli.rs": "8a69851e1e51a86b424cf85129f61973d0b076c246f04364004b8b82c728251d",
    "crates/uv-cache/src/lib.rs": "5f4ae77c2390d929f6d6d86707a0c326616e9fa091d5b73c571ec3acbf02b6bf",
}
URL = f"https://github.com/astral-sh/uv/releases/download/{VERSION}/uv-x86_64-unknown-linux-gnu.tar.gz"
SOURCE_URL = f"https://github.com/astral-sh/uv/blob/{COMMIT}/"
ALIASES = {
    "uv cache clear": "uv cache clean", "uv clean": "uv cache clean",
    "uv pip ls": "uv pip list", "uv python ls": "uv python list",
    "uv tool ls": "uv tool list", "uv tool update": "uv tool upgrade",
    "uv v": "uv venv", "uv virtualenv": "uv venv",
    "uv python ensurepath": "uv python update-shell",
    "uv tool ensurepath": "uv tool update-shell", "uv tool uvx": "uvx",
}
COMPAT_ERRORS = {
    "PipCompileCompatArgs": {"reuse_hashes", "max_rounds", "client_cert", "emit_trusted_host", "config", "emit_options", "pip_args", "resolver"},
    "PipSyncCompatArgs": {"ask", "python_executable", "user", "client_cert", "config", "pip_args"},
    "PipInstallCompatArgs": {"user"},
}
ABSENT = "--docflags-uv014-absent"
VALUE = "__docflags_probe__"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, note):
    if not condition:
        raise ValueError(note)


def source_graph(directory):
    raw = {}
    for path, sha in SOURCES.items():
        data = (directory / path.replace("/", "_")).read_bytes()
        require(digest(data) == sha, f"source mismatch: {path}")
        raw[path] = data.decode()
    lib = raw["crates/uv-cli/src/lib.rs"]
    require("pub use crate::cli::CacheArgs;" in raw["crates/uv-cache/src/lib.rs"], "cache re-export changed")
    # This particular pinned generic changes long-help prose, not names/types.
    generic = "pub struct ProjectDependencyGroupsArgs<const CHECKS_CONFLICTS: bool = false>"
    require(lib.count(generic) == 1 and "pub type ConflictCheckedDependencyGroupsArgs = ProjectDependencyGroupsArgs<true>;" in lib, "generic binding mismatch")
    normalized = lib.replace(generic, "pub struct ProjectDependencyGroupsArgs")
    rows = {r["type"]: r for r in scan(normalized, "lib.rs")[0]}
    require("ProjectDependencyGroupsArgs" in rows, "dependency group scan incomplete")
    rows["ConflictCheckedDependencyGroupsArgs"] = rows["ProjectDependencyGroupsArgs"]
    rows.update({r["type"]: r for r in scan(raw["crates/uv-cache/src/cli.rs"], "cache-cli.rs")[0]})
    compat = raw["crates/uv-cli/src/compat.rs"].replace("#[clap(", "#[arg(")
    rows.update({r["type"]: r for r in scan(compat, "compat.rs")[0]})
    require(all(re.search(r"#\[command\(flatten\)\]\s+pub " + f + r": Box<" + t + ">", lib)
                for f, t in (("cache_args", "CacheArgs"), ("global_args", "GlobalArgs"))), "boxed flatten mismatch")
    for literal in ("Project(Box<ProjectCommand>)", "Metadata(Box<MetadataArgs>)", "Sync(Box<PipSyncArgs>)"):
        require(literal in lib, "boxed command changed")
    root = {v["name"]: v["target"] for v in rows["Commands"]["variants"]}
    root.update({v["name"]: v["target"] for v in rows["ProjectCommand"]["variants"]})

    def scope(command):
        command = ALIASES.get(command, command)
        parts = command.split()
        if command == "uvx":
            return "UvxArgs", None
        target = root[parts[1]]
        if len(parts) == 2:
            return target, None
        namespace = target
        variants = {v["name"]: v["target"] for v in rows[namespace.removesuffix("Namespace") + "Command"]["variants"]}
        if namespace == "WorkspaceNamespace":
            variants["metadata"] = "MetadataArgs"
        if namespace == "PipNamespace":
            variants["sync"] = "PipSyncArgs"
        return variants[parts[2]], namespace

    def reach(name, visited=()):
        if not name or name in visited:
            return []
        require(name in rows, f"unresolved source scope {name}")
        out = []
        for field in rows[name]["fields"]:
            for option in field["options"]:
                out.append({**option, "owner": name, "field": field["name"]})
            child = field["flatten"]
            if name == "TopLevelArgs" and field["name"] in ("cache_args", "global_args"):
                child = field["type"][2]
            if field["type"][:2] == ["compat", "::"]:
                require(len(field["type"]) == 3 and re.search(r"#\[command\(flatten\)\]\s+(?:pub )?" + field["name"] + r": compat::" + field["type"][2], lib), "compat flatten mismatch")
                child = field["type"][2]
            if child:
                out.extend(reach(child, visited + (name,)))
        return out
    return scope, reach


def encode(flags):
    # All aliases, including additional shorts, map to an exact canonical.
    words, aliases = [], {}
    for spelling, (canonical, takes) in sorted(flags.items()):
        if spelling != canonical:
            require(canonical in flags and flags[canonical] == (canonical, takes), "missing alias canonical")
            aliases[spelling] = canonical
        else:
            require(spelling.startswith("--"), "unexpected canonical short")
            words.append(spelling[2:] + ("=" if takes else ""))
    return " ".join(words), aliases


def classify(result, spelling, known):
    """Only direct native errors for the candidate (or named canonical) count."""
    line = result.stderr.decode(errors="replace").splitlines()
    line = line[0] if line else ""
    if result.returncode == 0 and b"Usage:" in result.stdout:
        return "value", known or spelling
    if result.returncode == 2:
        if m := re.match(r"error: unexpected value .* for '([^']+)' found; no more were expected", line):
            canonical = m[1]
            return "bool", canonical
        if m := re.match(r"error: invalid value .* for '([^ ']+)(?: [^']*)?'", line):
            return "value", m[1]
        if line.startswith("error: unexpected argument") and spelling in line:
            return "rejected", None
    return "unresolved", None


def capture(directory):
    directory = directory.resolve()
    require(digest((directory/"uv.tar.gz").read_bytes()) == ARCHIVE, "archive checksum mismatch")
    for name, sha in BINARIES.items():
        require(digest((directory/"uv-x86_64-unknown-linux-gnu"/name).read_bytes()) == sha, "binary checksum mismatch")
    metadata = (directory/"release.json").read_bytes()
    release = json.loads(metadata)
    assets = [a for a in release["assets"] if a["name"] == "uv-x86_64-unknown-linux-gnu.tar.gz"]
    require(release["tag_name"] == VERSION and not release["draft"] and not release["prerelease"] and len(assets)==1
            and assets[0]["digest"] == "sha256:"+ARCHIVE and assets[0]["browser_download_url"] == URL, "release metadata mismatch")
    scope, reach = source_graph(directory)
    prior = load_preset("uv-0.13.15")
    commands, aliases, sources, routes, conditional, proof = {}, {}, {}, {}, {}, {}
    with tempfile.TemporaryDirectory(prefix="docflags-uv014-") as home:
        env = {"HOME":home, "XDG_CACHE_HOME":home, "XDG_CONFIG_HOME":home, "UV_NO_CONFIG":"1", "UV_OFFLINE":"1", "LC_ALL":"C", "PATH":"/usr/bin:/bin"}
        def native(words):
            require(words[-1] in {"--help", "--version"}, "not a help/version invocation")
            return subprocess.run([str(directory/"uv-x86_64-unknown-linux-gnu"/words[0]),*words[1:]], cwd=home, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=8)
        def help_text(words):
            result=native([*words,"--help"])
            require(result.returncode == 0 and b"Usage:" in result.stdout, "unexpected help error "+str(words))
            return result.stdout.decode()
        for exe in BINARIES:
            result = native([exe,"--version"])
            require(result.returncode==0 and re.match(r"uv(?:x)? 0\.14\.0(?: |\n|$)",result.stdout.decode()), "unexpected version")
        pending=[("uv",),("uvx",)]
        groups, leaves = {}, {}
        while pending:
            words=pending.pop()
            text=help_text(words); children=[]; active=False
            for line in text.splitlines():
                if line=="Commands:":active=True;continue
                if active and not line.startswith("  "):active=False
                if active and (m:=re.match(r"^  ([a-z][a-z-]*)\s+\S",line)) and m[1]!="help":
                    children.append((*words,m[1]))
            command=" ".join(words)
            if children:
                groups[command]=digest(text.encode());pending.extend(children)
            else:leaves[command]=text
            require(len(groups)+len(leaves)<=80,"unexpected tree size")
        require(len(groups)==8 and len(leaves)==54,"unexpected advertised inventory")
        for alias, target in ALIASES.items():
            text=help_text(alias.split())
            require(parse_help(text,"clap")==parse_help(leaves[target],"clap"),"alias help differs: "+alias)
            leaves[alias]=text
        for command, text in sorted(leaves.items()):
            words=command.split();target, parent=scope(command)
            global_options=reach("TopLevelArgs");candidate_rows=global_options+reach(target)+reach(parent)
            from_source={}
            for opt in candidate_rows:
                from_source.setdefault(opt["flag"],[]).append(opt)
            visible=parse_help(text,"clap")
            flags=dict(visible);checks={};uncertain={}
            previous=prior.get(tuple(ALIASES.get(command,command).split()),{})
            candidates=set(from_source)|set(previous)
            absent=native([*words,ABSENT,"--help"])
            require(absent.returncode==2 and ABSENT.encode() in absent.stderr,"unknown option did not reject "+command)
            for spelling in sorted(candidates-set(visible)):
                rows=from_source.get(spelling,[])
                canonicals={r["canonical"] for r in rows}
                known=next(iter(canonicals)) if len(canonicals)==1 else None
                if spelling in {"--version","-V","--help","-h"}:continue
                if spelling.startswith("--"):
                    result=native([*words,spelling+"="+VALUE,"--help"])
                    outcome,canonical=classify(result,spelling,known)
                else:
                    # Only source-attested short candidates; attachment prevents
                    # the probe from becoming a positional argument.
                    if not known:continue
                    result=native([*words,spelling+VALUE,"--help"])
                    outcome,canonical=classify(result,spelling,known)
                    if outcome=="unresolved" and any(r["takes_value"] is False for r in rows):
                        result=native([*words,spelling,"--help"])
                        if result.returncode==0 and result.stdout.decode()==text:outcome,canonical="bool",known
                if outcome in {"bool","value"}:
                    # A different canonical is required to exist independently
                    # in current native/source evidence, never just old catalog.
                    if canonical!=spelling and canonical not in visible and canonical not in from_source:
                        outcome,canonical="unresolved",None
                    else:flags[spelling]=(canonical,outcome=="value")
                checks[spelling]={"result":outcome,"canonical":canonical,"exit":result.returncode,
                                  "stderr_sha256":digest(result.stderr),
                                  "source":[[r["file"],r["line"]] for r in rows]}
            unresolved=[name for name,x in checks.items() if x["result"]=="unresolved"]
            # Exact source declares these as compatibility inputs with runtime
            # rejection or value-dependent semantics. Do not mark as clean.
            for spelling, rows in from_source.items():
                if spelling in flags and any(r["field"] in COMPAT_ERRORS.get(r["owner"],set()) for r in rows):
                    uncertain[spelling]="Compatibility parser input; uv validates it separately and may reject it at runtime."
            if command in {"uv pip compile","uv pip install"} and "--upgrade-group" in flags:
                uncertain["--upgrade-group"]="Source explicitly retains parsing to report an unsupported pip option."
            # A source-supported candidate lacking an independent control must
            # never be treated as a proved nonexistent option.
            for spelling in unresolved:
                rows=from_source.get(spelling,[])
                canonicals={r["canonical"] for r in rows}
                arities={r["takes_value"] for r in rows}
                if len(canonicals)==1 and len(arities)==1 and None not in arities:
                    canonical=next(iter(canonicals));takes=next(iter(arities))
                    if canonical==spelling or flags.get(canonical)==(canonical,takes):
                        flags[spelling]=(canonical,takes)
                        uncertain[spelling]="Source registration found; exact native arity/availability not independently demonstrated."
            # Canonical may be hidden itself. Fail rather than lose aliases.
            for spelling, (canonical,takes) in list(flags.items()):
                require(flags.get(canonical)==(canonical,takes),f"unresolved canonical {command}: {spelling}->{canonical}")
            unknown=[s for s in unresolved if s not in flags]
            require(not unknown, f"unresolved candidate not represented {command}: {unknown}")
            commands[command],aliases[command]=encode(flags)
            sources[command]=(URL,*(SOURCE_URL+p for p in SOURCES))
            if uncertain:conditional[command]=uncertain
            # Verified global names at earlier parent positions only. No
            # inference of local leaf-only options before subcommand tokens.
            route={}
            if words[0]=="uv":
                global_names={r["flag"] for r in global_options if r["global"]}
                for position in range(1,len(words)):
                    candidate_names=global_names | ({r["flag"] for r in reach(parent) if r["global"]} if position>=2 else set())
                    accepted=[]
                    for spelling in sorted(candidate_names & flags.keys() - uncertain.keys() - {"--help","-h"}):
                        canonical,takes=flags[spelling]
                        if spelling.startswith("--"):
                            result=native([*words[:position],spelling+"="+VALUE,*words[position:],"--help"])
                            outcome,native_canonical=classify(result,spelling,canonical)
                            if outcome==("value" if takes else "bool") and native_canonical==canonical:accepted.append(spelling)
                        elif takes:
                            result=native([*words[:position],spelling+VALUE,*words[position:],"--help"])
                            outcome,native_canonical=classify(result,spelling,canonical)
                            if outcome=="value" and native_canonical==canonical:accepted.append(spelling)
                        else:
                            result=native([*words[:position],spelling,*words[position:],"--help"])
                            if result.returncode==0 and result.stdout.decode()==text:accepted.append(spelling)
                    if accepted:route[position]=accepted
            if route:routes[command]=route
            proof[command]={"help_sha256":digest(text.encode()),"source_scope":[target,parent],"visible":len(visible),
                            "options":len(flags),"conditional":sorted(uncertain),"candidate_checks":checks,
                            "absent_stderr_sha256":digest(absent.stderr),"prefix_routes":route}
            print(command,len(flags),len(uncertain),flush=True)
    preset={"uv-"+VERSION:{"sources":sources,"commands":commands,"aliases":aliases,"conditional_options":conditional}}
    evidence={"version":VERSION,"commit":COMMIT,"archive_sha256":ARCHIVE,"binaries":BINARIES,
              "metadata_sha256":digest(metadata),"source_hashes":SOURCES,"groups":groups,"aliases":ALIASES,"leaves":proof,
              "count":len(commands),"option_spellings":sum(x["options"] for x in proof.values()),
              "limitations":"Linux official binaries; exact advertised leaves and independently checked aliases. Help-only evidence, no runtime package operations; compatibility/runtime conditions abstain. Group/help/hidden dispatch not inferred."}
    return preset,routes,evidence


def render_module(preset, routes):
    """Deduplicate repeated provenance and routes without changing the catalog."""
    key = "uv-" + VERSION
    data = preset[key]
    refs = next(iter(data["sources"].values()))
    require(all(x == refs for x in data["sources"].values()), "source reference mismatch")
    lines = ['"""Exact uv 0.14.0 catalog; generated by tools/capture_uv014_catalog.py."""',
             "", "_REFERENCES = " + repr(refs)]
    for name in ("commands", "aliases", "conditional_options"):
        lines.append("_" + name.upper() + " = {")
        lines.extend("    " + repr(k) + ": " + repr(v) + "," for k,v in sorted(data[name].items()))
        lines.append("}")
    route_groups = sorted({tuple(names) for positions in routes.values() for names in positions.values()})
    indexes = {group:i for i,group in enumerate(route_groups)}
    lines.append("_ROUTE_GROUPS = (")
    lines.extend("    " + repr(group) + "," for group in route_groups)
    lines.extend([")", "UV014_ROUTES = {"])
    for command, positions in sorted(routes.items()):
        mappings = ", ".join(str(pos) + ": list(_ROUTE_GROUPS[" + str(indexes[tuple(names)]) + "])" for pos,names in sorted(positions.items()))
        lines.append("    " + repr(command) + ": {" + mappings + "},")
    lines.extend(["}", "UV014_PRESETS = {" + repr(key) + ": {",
                  '    "sources": dict.fromkeys(_COMMANDS, _REFERENCES),',
                  '    "commands": _COMMANDS, "aliases": _ALIASES,',
                  '    "conditional_options": _CONDITIONAL_OPTIONS,', "}}", ""])
    return "\n".join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir",type=Path,required=True)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    preset,routes,evidence=capture(args.input_dir)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    (args.output_dir/"docflags_uv014_presets.py").write_text(render_module(preset,routes))
    (args.output_dir/"uv-014-provenance.json").write_text(json.dumps(evidence,separators=(",",":"),sort_keys=True)+"\n")
    print(evidence["count"], evidence["option_spellings"])


if __name__=="__main__":
    main()
