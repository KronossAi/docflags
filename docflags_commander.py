"""Bounded, non-executing discovery of literal Commander.js registrations.

Only a closed, exact-version grammar produces a negative-checking catalog.
Everything else is positive evidence, never authority to reject unknown flags.
"""
import json
from pathlib import Path
import re

from docflags_discovery import safe_name
from docflags_help import FlagSpecs
from docflags_io import reject_duplicate_keys
from docflags_routes import RoutedCatalog
from docflags_source_catalog import read_local, valid_flag, MAX_MANIFEST_BYTES, MAX_SOURCE_BYTES, MAX_TOTAL_SOURCE_BYTES, MAX_TOTAL_OPTIONS, MAX_TOTAL_SCOPES

REPORT_SCHEMA = "docflags-javascript-source-discovery/v1"
CATALOG_SCHEMA = "docflags-javascript-source-catalog/v1"
VERIFIED_INTEGRITIES = {
    "14.0.3": "sha512-H+y0Jo/T1RZ9qPP4Eh1pkcQcLRglraJaSLoyOtHxu6AapkjWVCy2Sit1QQ4x3Dng8qDlSsZEet7g5Pq06MvTgw==",
    "15.1.0": "sha512-cgnQ88TRrWcC7pVq46RzJVRMktu3W2RcbnoidnfBsl1bmDCBwJS/udcIZpKoCrbAYYaCqsz1yZCVIgbIaU3ddQ==",
}
VERIFIED_VERSIONS = set(VERIFIED_INTEGRITIES)
DEFINITION = "Literal Commander.js registrations; only a closed, version-verified subset is exportable. No JavaScript, npm scripts, or project code is executed."
TOKEN = re.compile(r"""(?P<space>\s+)|(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|(?P<string>"(?:\\[^\n]|[^"\\\r\n])*"|'(?:\\[^\n]|[^'\\\r\n])*')|(?P<id>[A-Za-z_$][A-Za-z0-9_$]*)|(?P<number>[0-9]+(?:\.[0-9]+)?)|(?P<punct>[.,:;=(){}\[\]<>!+*?&|%-])""")
MAX_TOKENS = 30000
MAX_BINS = 32


def template_end(source,pos,depth=0):
    """Skip entire templates including nested interpolation; never tokenize it."""
    if depth>=12:raise ValueError("template depth")
    i=pos+1
    while i<len(source):
        c=source[i]
        if c=="\\":i+=2;continue
        if c=="`":return i+1
        if source.startswith("${",i):
            i+=2;brace=1
            while i<len(source) and brace:
                c=source[i]
                if c=="`":i=template_end(source,i,depth+1);continue
                match=TOKEN.match(source,i)
                if not match:raise ValueError("ambiguous template expression")
                if match.lastgroup=="punct":
                    if c=="{":brace+=1
                    elif c=="}":brace-=1
                i=match.end()
            if brace:raise ValueError("unterminated interpolation")
            continue
        i+=1
    raise ValueError("unterminated template")


def lex(source):
    """Stop at ambiguous regex/templates or unsupported lexical syntax."""
    result = []
    pos = 0
    line = 1
    if source.startswith("#!"):
        pos = source.find("\n")
        if pos < 0:
            return [], True
    while pos < len(source) and len(result) < MAX_TOKENS:
        if source[pos] == "`":
            try:end=template_end(source,pos)
            except ValueError:return result,False
            raw=source[pos:end]
            result.append((raw,line,"template"));line+=raw.count("\n");pos=end
            continue
        match = TOKEN.match(source, pos)
        if not match:
            return result, False
        raw = match.group()
        if match.lastgroup not in {"space", "comment"}:
            result.append((raw, line, match.lastgroup))
        line += raw.count("\n")
        pos = match.end()
    return result, pos == len(source)


def string(tokens):
    if len(tokens) == 1 and tokens[0][2] == "string" and "\\" not in tokens[0][0]:
        return tokens[0][0][1:-1]
    return None


def values(tokens):
    return [t[0] for t in tokens]


def args_at(tokens, start):
    if start >= len(tokens) or tokens[start][0] != "(":
        raise ValueError("expected call")
    stack = ["("]
    args = []
    current = []
    pairs = {")": "(", "]": "[", "}": "{"}
    for i in range(start + 1, len(tokens)):
        token = tokens[i]
        raw = token[0]
        if token[2] == "punct":
            if raw in {"(", "[", "{"}:
                stack.append(raw)
                if len(stack) > 32:
                    raise ValueError("nesting limit")
            elif raw in pairs:
                if not stack or stack.pop() != pairs[raw]:
                    raise ValueError("unbalanced arguments")
                if not stack:
                    if current or args:
                        args.append(current)
                    return args, i + 1
            elif raw == "," and len(stack) == 1:
                args.append(current)
                current = []
                continue
        current.append(token)
    raise ValueError("unterminated call")


def option_spec(spec):
    if spec is None:
        return None
    match = re.fullmatch(r"(-[A-Za-z0-9]|--[A-Za-z0-9][A-Za-z0-9_-]*)(?:[ ,|]+(--[A-Za-z0-9][A-Za-z0-9_-]*))?(?: +(<[A-Za-z0-9_-]+(?:\.\.\.)?>|\[[A-Za-z0-9_-]+(?:\.\.\.)?\]))?", spec)
    if not match:
        return None
    a, b, arg = match.groups()
    flags = [a] + ([b] if b else [])
    if not all(valid_flag(f) for f in flags) or len(set(flags))!=len(flags):
        return None
    if b and a.startswith("--"):
        return None  # alternate long flags have version-specific semantics
    if any(f.startswith("--no-") for f in flags) and arg:
        return None
    return flags, bool(arg), bool(arg and (arg.startswith("[") or "..." in arg))


def scan(source, executable, path):
    tokens, complete = lex(source)
    scopes = []
    bindings = {}
    command_ctor = None
    issues = set()
    parsed = None
    i = 0

    def new_scope(name, parent=None, line=1):
        if len(scopes) >= MAX_TOTAL_SCOPES:
            raise ValueError("scope limit")
        row = {"name": name, "parent": parent, "line": line, "options": {}, "aliases": [], "children": [], "version": False}
        scopes.append(row)
        if parent is not None:
            parent["children"].append(row)
        return row

    def record(row, spec, line):
        parsed_spec = option_spec(spec)
        if not parsed_spec:
            issues.add("unsupported-option-specification")
            return
        flags, takes, optional = parsed_spec
        if optional:
            issues.add("optional-or-variadic-value-arity")
        for flag in flags:
            if flag in row["options"] or len(row["options"]) >= 512:
                issues.add("duplicate-or-excess-options")
            row["options"][flag] = {"flag": flag, "canonical": flags[-1], "takes_value": takes, "optional_value": optional, "line": line, "file": path}

    def chain(row, start):
        nonlocal parsed
        j = start
        while j + 2 < len(tokens) and tokens[j][0] == "." and tokens[j+2][0] == "(":
            method, line = tokens[j+1][:2]
            args, j = args_at(tokens, j+2)
            first = string(args[0]) if args else None
            if parsed is not None:
                issues.add("mutation-after-parse")
            if method in {"option", "requiredOption"}:
                record(row, first, line)
                if not 1 <= len(args) <= 2 or (len(args)==2 and len(args[1])!=1 or len(args)==2 and args[1][0][2]!="string"):
                    issues.add("dynamic-option-configuration")
            elif method == "command":
                name = first.split()[0] if first and first.split() else ""
                if not safe_name(name) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}(?: +(?:<[A-Za-z0-9_-]+>|\[[A-Za-z0-9_-]+\]))*", first or ""):
                    issues.add("dynamic-subcommand")
                    break
                if len(args)!=1:
                    issues.add("external-or-configured-subcommand")
                    break
                row = new_scope(name, row, line)
            elif method == "addCommand":
                if len(args)!=1 or len(args[0])!=1 or args[0][0][0] not in bindings:
                    issues.add("dynamic-add-command");break
                child=bindings[args[0][0][0]]
                ancestor=row
                while ancestor is not None and ancestor is not child:
                    ancestor=ancestor["parent"]
                if child["parent"] is not None or ancestor is child or not child.get("explicit_name"):
                    issues.add("ambiguous-add-command");break
                child["parent"]=row;row["children"].append(child)
            elif method == "alias":
                if len(args)!=1 or not first or not safe_name(first):
                    issues.add("unsupported-alias")
                else:
                    row["aliases"].append(first)
            elif method == "aliases":
                parts = args[0] if len(args)==1 else []
                raw = values(parts)
                alias_list = [string([t]) for t in parts[1:-1:2]]
                if not raw or raw[0]!="[" or raw[-1]!="]" or raw[2:-1:2]!=[","]*max(0,len(alias_list)-1) or not all(a and safe_name(a) for a in alias_list):
                    issues.add("unsupported-alias")
                else:
                    row["aliases"].extend(alias_list)
            elif method in {"description", "summary", "usage", "argument"}:
                if not 1<=len(args)<=2 or first is None or any(len(a)!=1 or a[0][2]!="string" for a in args):
                    issues.add("dynamic-command-metadata")
            elif method == "name":
                if len(args)!=1 or first!=row["name"]:
                    issues.add("command-name-mismatch")
            elif method == "version":
                if len(args)!=1 or first is None or row["version"]:
                    issues.add("custom-or-dynamic-version")
                else:
                    row["version"]=True
            elif method == "action":
                if len(args)!=1 or values(args[0]) not in (["(",")","=",">","{","}"], ["function","(",")","{","}"]):
                    issues.add("active-or-dynamic-action")
            elif method in {"parse","parseAsync"}:
                if row["parent"] is not None or not (not args or len(args)==1 and values(args[0])==["process",".","argv"]):
                    issues.add("custom-parse")
                if parsed is not None:
                    issues.add("multiple-parses")
                parsed=row
            else:
                issues.add("unsupported-method")
                break
        return row,j

    def consume_end(j):
        if j < len(tokens) and tokens[j][0] == ";":
            return j+1
        if j==len(tokens) or (j>0 and tokens[j][1]>tokens[j-1][1]):
            return j
        raise ValueError("unsupported statement continuation")

    try:
        while i<len(tokens):
            start=i
            raw=values(tokens[i:i+1])[0]
            if raw==";":
                i+=1
                continue
            if raw in {"'use strict'", '"use strict"'} and not bindings and command_ctor is None:
                i=consume_end(i+1);continue
            if parsed is not None:
                issues.add("statements-after-parse")
                break
            # Exact named imports, including aliases. No wildcard or default
            # import, arbitrary module loading, or implicit receiver guessing.
            importing=raw=="import"
            requiring=raw in {"const","let","var"} and values(tokens[i+1:i+2])==["{"]
            if importing or requiring:
                j=i+1
                if j>=len(tokens) or tokens[j][0]!="{":
                    issues.add("unsupported-import");break
                j+=1; names=[]
                while j<len(tokens) and tokens[j][0]!="}":
                    original=tokens[j][0];alias=original;j+=1
                    if j<len(tokens) and tokens[j][0]==("as" if importing else ":"):
                        if j+1>=len(tokens):raise ValueError("alias")
                        alias=tokens[j+1][0];j+=2
                    names.append((original,alias))
                    if j<len(tokens) and tokens[j][0]==",":j+=1
                    elif j>=len(tokens) or tokens[j][0]!="}":raise ValueError("bad import")
                j+=1
                if importing:
                    if values(tokens[j:j+1])!=["from"]:raise ValueError("import")
                    module=string(tokens[j+1:j+2]);j+=2
                else:
                    if values(tokens[j:j+3])!=["=","require","("]:raise ValueError("require")
                    a,j=args_at(tokens,j+2);module=string(a[0]) if len(a)==1 else None
                if module!="commander" or any(n not in {"Command","program"} or not re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*",a) for n,a in names):
                    issues.add("unverified-import");break
                for n,a in names:
                    if a in bindings or a==command_ctor or a in {"require","process"}:raise ValueError("duplicate binding")
                    if n=="Command":
                        if command_ctor is not None:raise ValueError("duplicate constructor")
                        command_ctor=a
                    else:bindings[a]=new_scope(executable,line=tokens[start][1])
                i=consume_end(j);continue
            alias=None
            if raw in {"const","let","var"}:
                if i+2>=len(tokens) or tokens[i+1][2]!="id" or tokens[i+2][0]!="=":
                    issues.add("unsupported-declaration");break
                alias=tokens[i+1][0]
                if alias in bindings or alias==command_ctor or alias in {"process","require"}:raise ValueError("shadowed binding")
                i+=3
            if command_ctor and values(tokens[i:i+2])==["new",command_ctor]:
                a,j=args_at(tokens,i+2)
                name=string(a[0]) if len(a)==1 else None
                if a and not (name and safe_name(name)):
                    issues.add("custom-constructor-name")
                row=new_scope(name if name and safe_name(name) else executable,line=tokens[i][1])
                row["explicit_name"]=bool(name and safe_name(name))
                if alias is None:issues.add("anonymous-root")
            elif i<len(tokens) and tokens[i][0] in bindings:
                row=bindings[tokens[i][0]];j=i+1
            else:
                issues.add("unsupported-statement");break
            row,j=chain(row,j)
            if alias is not None:
                bindings[alias]=row
            i=consume_end(j)
            if i<=start:raise ValueError("no progress")
    except (ValueError,IndexError):
        issues.add("unsupported-or-incomplete-syntax")
    if not complete:
        issues.add("unsupported-lexical-syntax")
    roots=[r for r in scopes if r["parent"] is None]
    if len(roots)!=1 or parsed is not roots[0] or roots[0]["name"]!=executable or roots[0]["aliases"]:
        issues.add("no-unique-terminal-root-parse")
    return scopes,roots,issues


def supplemental_evidence(source, executable, path):
    tokens, _ = lex(source)
    program_names=set()
    # Only explicit named Commander singleton imports at top level.
    depth=0; positions=[]
    for i, t in enumerate(tokens):
        if depth==0:positions.append(i)
        if t[2]=="punct":
            if t[0] in {"{","(","["}:depth+=1
            elif t[0] in {"}",")","]"}:depth=max(0,depth-1)
    for i in positions:
        window=values(tokens[i:i+10])
        if window[:4] in (["import","{","program","}"],):
            if window[4:5]==["from"] and string(tokens[i+5:i+6])=="commander":program_names.add("program")
        if window[:7]==["const","{","program","}","=","require","("] and string(tokens[i+7:i+8])=="commander" and window[8:9]==[")"]:
            program_names.add("program")
    if len(program_names)!=1:return []
    options={}
    for i in positions:
        if tokens[i][0] not in program_names or i>0 and tokens[i-1][0] in {".","=","const","let","var","return"}:continue
        j=i+1
        while j+2<len(tokens) and tokens[j][0]=="." and tokens[j+2][0]=="(":
            method=tokens[j+1][0];line=tokens[j+1][1]
            try:args,j=args_at(tokens,j+2)
            except ValueError:break
            if method in {"command","addCommand","parse","parseAsync","action"}:break
            if method in {"option","requiredOption"} and args:
                parsed=option_spec(string(args[0]))
                if parsed:
                    flags,takes,optional=parsed
                    for flag in flags:
                        if len(options)>=512:return []
                        options[flag]={"flag":flag,"canonical":flags[-1],"takes_value":takes,"optional_value":optional,"file":path,"line":line}
    return sorted(options.values(),key=lambda x:x["flag"])


def build_catalog(root, source):
    result={}
    pending=[(root,(root["name"],),{})]
    while pending:
        row,key,inherited=pending.pop()
        if len(result)>=MAX_TOTAL_SCOPES or len(key)>8 or " ".join(key) in result:
            raise ValueError("ambiguous command tree")
        local={f:[o["canonical"],o["takes_value"]] for f,o in row["options"].items()}
        auto={"-h":["--help",False],"--help":["--help",False]}
        if row["version"]:
            auto.update({"-V":["--version",False],"--version":["--version",False]})
        if set(local)&(set(inherited)|set(auto)) or set(inherited)&set(auto) or any(x["name"]=="help" or "help" in x["aliases"] for x in row["children"]):
            raise ValueError("conflicting flags or implicit help command")
        combined=inherited|local|auto
        result[" ".join(key)]={"options":combined,"is_parent":bool(row["children"]),"source":source}
        # Help flags belong to the invoked command. User-declared global
        # options (including parent version) are accepted at any depth.
        passed=inherited|local|({k:v for k,v in auto.items() if k in {"-V","--version"}})
        for child in row["children"]:
            for name in [child["name"],*child["aliases"]]:
                pending.append((child,key+(name,),passed))
    return result


def analyze(root):
    root=Path(root).resolve(strict=True)
    sources=[];rows=[];catalog={};issues=set();version=None;total=0
    try:
        raw,digest=read_local(root,root/"package.json",MAX_MANIFEST_BYTES)
        manifest=json.loads(raw,object_pairs_hook=reject_duplicate_keys)
        if not isinstance(manifest,dict):raise ValueError("manifest")
        sources.append({"file":"package.json","sha256":digest,"bytes":len(raw.encode())})
        deps=manifest.get("dependencies",{})
        if not isinstance(deps,dict):raise ValueError("dependencies")
        declared=deps.get("commander")
        if isinstance(declared,str) and re.fullmatch(r"\d+\.\d+\.\d+",declared):version=declared
        # Exact direct version, or a verified npm lockfile resolution. Other
        # package managers, override metadata and nested resolutions are partial.
        other_locks=("npm-shrinkwrap.json","yarn.lock","pnpm-lock.yaml","bun.lock","bun.lockb")
        if any((root/f).exists() or (root/f).is_symlink() for f in other_locks) or any(k in manifest for k in ("overrides","resolutions","workspaces")):
            issues.add("dependency-resolution-unverified")
        lock_path=root/"package-lock.json"
        if lock_path.exists() or lock_path.is_symlink():
            try:
                lock_text,lock_hash=read_local(root,lock_path,MAX_MANIFEST_BYTES)
                sources.append({"file":"package-lock.json","sha256":lock_hash,"bytes":len(lock_text.encode())})
                lock=json.loads(lock_text,object_pairs_hook=reject_duplicate_keys)
                packages=lock["packages"]
                resolved=packages["node_modules/commander"];locked=resolved["version"]
                if lock.get("lockfileVersion") not in {2,3} or not isinstance(declared,str) or packages[""].get("dependencies",{}).get("commander")!=declared or (version is not None and version!=locked) or locked not in VERIFIED_VERSIONS or resolved.get("link") or resolved.get("resolved")!=f"https://registry.npmjs.org/commander/-/commander-{locked}.tgz" or resolved.get("integrity")!=VERIFIED_INTEGRITIES.get(locked):
                    raise ValueError("unverified lock")
                if any(k.endswith("/node_modules/commander") and k!="node_modules/commander" for k in packages):raise ValueError("nested commander resolution")
                version=locked
            except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError):issues.add("dependency-resolution-unverified")
        bins=manifest.get("bin",{})
        if isinstance(bins,str):
            name=manifest.get("name")
            bins={name.split("/")[-1]:bins} if isinstance(name,str) else {}
        if not isinstance(bins,dict) or len(bins)>MAX_BINS:raise ValueError("bin limit")
        for name,relative in sorted(bins.items()):
            if not safe_name(name) or not isinstance(relative,str) or len(relative)>240:
                issues.add("invalid-bin");continue
            target=Path(relative)
            if target.is_absolute() or ".." in target.parts or "\\" in relative or target.suffix not in {".js",".mjs",".cjs",""} or len(target.parts)>8 or any(p in {"node_modules",".git"} for p in target.parts):
                issues.add("unsupported-bin-path");continue
            try:
                code,sha=read_local(root,root/target,MAX_SOURCE_BYTES)
                total+=len(code.encode())
                if total>MAX_TOTAL_SOURCE_BYTES:raise ValueError("source limit")
                src={"file":target.as_posix(),"sha256":sha,"bytes":len(code.encode())}
                scopes,roots,reasons=scan(code,name,src["file"])
                row={"command":name,"source":src,"issues":sorted(reasons),"scopes":[]}
                for s in scopes:
                    prefix=[s["name"]];p=s["parent"]
                    while p is not None:prefix.insert(0,p["name"]);p=p["parent"]
                    row["scopes"].append({"prefix":prefix,"aliases":s["aliases"],"line":s["line"],"options":sorted(s["options"].values(),key=lambda x:x["flag"])})
                if reasons:
                    additional=supplemental_evidence(code,name,src["file"])
                    if additional:
                        row["supplemental_literal_options"]=additional
                rows.append(row)
                if any((root.joinpath(*target.parts[:i])/"package.json").exists() or (root.joinpath(*target.parts[:i])/"package.json").is_symlink() for i in range(1,len(target.parts))):
                    reasons.add("nested-package-resolution");row["issues"]=sorted(reasons)
                module_type=manifest.get("type","commonjs")
                esm=target.suffix==".mjs" or target.suffix not in {".cjs",".mjs"} and module_type=="module"
                tokens,_=lex(code)
                has_import=any(t[0]=="import" and t[2]=="id" for t in tokens)
                has_require=any(t[0]=="require" and t[2]=="id" for t in tokens)
                if (esm and has_require or not esm and has_import or module_type not in {"module","commonjs"}):
                    reasons.add("module-mode-unverified");row["issues"]=sorted(reasons)
                if not reasons and version in VERIFIED_VERSIONS and not issues:
                    entry=build_catalog(roots[0],src)
                    if set(entry)&set(catalog):raise ValueError("duplicate entry")
                    catalog.update(entry)
            except (OSError,ValueError,RuntimeError,RecursionError):issues.add("unresolved-or-ambiguous-bin")
    except (OSError,ValueError,RuntimeError,RecursionError):issues.add("unreadable-package-manifest")
    if version not in VERIFIED_VERSIONS:issues.add("unverified-commander-version")
    if sum(len(r["options"]) for r in catalog.values())>MAX_TOTAL_OPTIONS or len(catalog)>MAX_TOTAL_SCOPES:issues.add("catalog-limit")
    if sum(len(r["scopes"]) for r in rows)>MAX_TOTAL_SCOPES or sum(sum(len(s["options"]) for s in r["scopes"])+len(r.get("supplemental_literal_options",[])) for r in rows)>MAX_TOTAL_OPTIONS:
        issues.add("evidence-limit");rows=[]
    if issues:catalog={}
    report={"schema":REPORT_SCHEMA,"definition":DEFINITION,"manifest_sources":sources,"commander_version":version,"issues":sorted(issues),"entrypoints":rows,"exportable_prefixes":sorted(catalog),"summary":{"entrypoints":len(rows),"scopes":sum(len(r["scopes"]) for r in rows),"option_spellings":sum(len(s["options"]) for r in rows for s in r["scopes"]),"exportable_prefixes":len(catalog),"supplemental_option_spellings":sum(len(r.get("supplemental_literal_options",[])) for r in rows)}}
    return report,{"schema":CATALOG_SCHEMA,"manifest_sources":sources,"commander_version":version,"commands":catalog}


def load_verified(path,document):
    _,expected=analyze(path.parent)
    if not expected["commands"] or expected!=document:
        raise ValueError("JavaScript source catalog stale, tampered, or empty")
    return _materialize_verified_export(expected)


def _materialize_verified_export(expected):
    """Internal: only call on a fresh trusted analyzer result or verified replay."""
    result=RoutedCatalog()
    for name,row in expected["commands"].items():
        key=tuple(name.split());flags=FlagSpecs({k:tuple(v) for k,v in row["options"].items()})
        flags.allows_abbrev=False;flags.source_parent=row["is_parent"];result[key]=flags
    for key in result:
        for i in range(1,len(key)):
            if key[:i] in result:
                common={k:v for k,v in result[key[:i]].items() if k in result[key] and result[key][k]==v}
                if common:result.routes.setdefault(key,{})[i]=common
    return result
