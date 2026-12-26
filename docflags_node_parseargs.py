"""Static recognition of closed, literal Node.js util.parseArgs registrations.

No JavaScript, Node subprocess, package scripts or imports are executed.
Only the initial strict parseArgs call is checked; runtime versions, environment
hooks and application behavior after parsing are not inferred.
"""
import re

from docflags_commander import args_at, lex, string, values
from docflags_clap import group, split
from docflags_discovery import OPAQUE_NAME, safe_name
from docflags_io import read_text
from docflags_local_scripts import _read_local
from docflags_suggest import decode_json
from docflags_shell import OPAQUE
from hashlib import sha256

IDENT = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]{0,63}\Z")
FLAG_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
MAX_OPTIONS = 128
SHEBANG = {"#!/usr/bin/env node", "#!/usr/bin/node", "#!/bin/node"}


def literal_object(tokens, shorthand=()):
    if not tokens or values(tokens[:1]) != ["{"]:
        raise ValueError("not a literal object")
    inner, end = group(tokens, 0)
    if end != len(tokens):
        raise ValueError("object tail")
    result = {}
    for part in split(inner):
        name = string(part[:1]) if part[0][2] == "string" else part[0][0] if part[0][2] == "id" else None
        if name is None or name in result or name in {"__proto__", "constructor", "prototype"}:
            raise ValueError("invalid or duplicate property")
        if len(part) == 1 and name in shorthand:
            result[name] = part
        elif len(part) >= 3 and part[1][0] == ":":
            result[name] = part[2:]
        else:
            raise ValueError("dynamic property")
    return result


def boundary(tokens, end):
    """Require a real statement boundary; never accept a chained call."""
    if end == len(tokens):
        return end
    if tokens[end][0] == ";":
        return end + 1
    # ASI only before a clearly distinct declaration, not a call/operator.
    if (tokens[end][1] > tokens[end-1][1] and tokens[end][2]=="id"
            and tokens[end][0] not in {"in","instanceof","of","as","satisfies"}):
        return end
    raise ValueError("unverified statement boundary")


def module_kind(root, path):
    if path.suffix in {".mjs", ".cjs"}:
        return ("module" if path.suffix == ".mjs" else "commonjs"),None
    if path.suffix != ".js":
        return None
    for folder in path.parents:
        if not folder.is_relative_to(root):
            break
        manifest = folder / "package.json"
        if manifest.is_symlink():
            return None
        if manifest.is_file():
            text=read_text(manifest,256*1024)
            spec = decode_json(text)
            kind = spec.get("type", "commonjs")
            return (kind,{"file":manifest.relative_to(root).as_posix(),"sha256":sha256(text.encode()).hexdigest()}) if kind in {"commonjs","module"} else None
    # There may be an enclosing package outside the bounded workspace.
    return None


def parse_import(tokens, kind):
    v = values(tokens)
    if kind == "module" and v[:3] == ["import","{","parseArgs"]:
        i = 3
        name = "parseArgs"
        if v[i:i+1] == ["as"]:
            name = v[i+1];i += 2
        if not IDENT.fullmatch(name) or v[i:i+2] != ["}","from"] or string(tokens[i+2:i+3]) != "node:util":
            raise ValueError("unverified import")
        return name, boundary(tokens,i+3)
    if kind == "commonjs" and v[:3] == ["const","{","parseArgs"]:
        i = 3
        name = "parseArgs"
        if v[i:i+1] == [":"]:
            name=v[i+1];i += 2
        if not IDENT.fullmatch(name) or name=="require" or v[i:i+4] != ["}","=","require","("] or string(tokens[i+4:i+5]) != "node:util" or v[i+5:i+6] != [")"]:
            raise ValueError("unverified require")
        return name,boundary(tokens,i+6)
    raise ValueError("not a closed builtin import")


def literal_default(value, kind, multiple):
    def item(v):
        return string(v) is not None if kind=="string" else values(v) in (["true"],["false"])
    if multiple:
        if values(value[:1]) != ["["]:
            return False
        body,end=group(value,0)
        return end==len(value) and all(item(x) for x in split(body))
    return item(value)


def extract_options(tokens):
    props = literal_object(tokens)
    if not props or len(props)>MAX_OPTIONS:
        raise ValueError("option limit")
    options={};canonical={};shorts={}
    for name,value in props.items():
        if not FLAG_NAME.fullmatch(name) or not safe_name("x"+name) or OPAQUE_NAME.fullmatch(name):
            raise ValueError("invalid option name")
        config=literal_object(value)
        if set(config)-{"type","short","multiple","default"}:
            raise ValueError("unsupported option setting")
        kind=string(config.get("type",[]))
        if kind not in {"string","boolean"}:
            raise ValueError("unsupported type")
        multiple=values(config.get("multiple",[]))
        if multiple and multiple not in (["true"],["false"]):
            raise ValueError("nonliteral multiple")
        if "default" in config and not literal_default(config["default"],kind,multiple==["true"]):
            raise ValueError("nonliteral default")
        long="--"+name;options[long]=kind=="string";canonical[long]=long
        aliases={name} if len(name)==1 else set()
        if "short" in config:
            short=string(config["short"])
            if not short or not re.fullmatch(r"[A-Za-z0-9]",short):
                raise ValueError("invalid short")
            aliases.add(short)
        for short in aliases:
            if short in shorts and shorts[short]!=name:
                raise ValueError("short collision")
            shorts[short]=name;options["-"+short]=kind=="string";canonical["-"+short]=long
    if len(options)>MAX_OPTIONS*3:
        raise ValueError("option limit")
    return options,canonical


def node_parseargs(root, executable, *, direct=False):
    """Resolve a local, literal parseArgs contract only for explicit Node files."""
    loaded=_read_local(root,executable)
    if loaded is None:
        return None
    path,source=loaded
    try:
        if direct and source.split("\n",1)[0] not in SHEBANG:
            return None
        context=module_kind(root,path)
        if context is None:return None
        kind,module_manifest=context
        tokens,complete=lex(source)
        if not complete or not tokens:return None
        binding,i=parse_import(tokens,kind)
        v=values(tokens)
        static={}
        # Optional literal options declaration immediately before the call.
        if v[i:i+1]==["const"] and i+3<len(v) and IDENT.fullmatch(v[i+1]) and v[i+2:i+4]==["=","{"]:
            key=v[i+1]
            if key==binding:raise ValueError("shadowed parser")
            _,end=group(tokens,i+3)
            static[key]=tokens[i+3:end]
            i=boundary(tokens,end)
        # Accept a direct call, a constant result, or simple destructuring.
        if v[i:i+1]==["const"]:
            i+=1
            if v[i:i+1]==["{"]:
                names,end=group(tokens,i)
                parts=split(names)
                if not parts or any(len(p)!=1 or p[0][0] not in {"values","positionals","tokens"} for p in parts) or len({p[0][0] for p in parts})!=len(parts):
                    raise ValueError("unsupported result destructure")
                if any(p[0][0] in {binding,*static} for p in parts):
                    raise ValueError("shadowed declaration")
                i=end
            elif i<len(v) and IDENT.fullmatch(v[i]) and v[i] not in {binding,*static}:
                i+=1
            else:raise ValueError("invalid result binding")
            if v[i:i+1]!=["="]:raise ValueError("result assignment")
            i+=1
        if v[i:i+2]!=[binding,"("]:
            return None
        line=tokens[i][1]
        args,end=args_at(tokens,i+1)
        if len(args)!=1 or not args[0]:return None
        end=boundary(tokens,end)
        # A later static import executes before the leading call. CJS require
        # can also be shadowed by a hoisted function declaration.
        if any(t[2]=="id" and t[0] in {"import","require"} for t in tokens[end:]):
            return None
        config=literal_object(args[0],static)
        if set(config)-{"options","strict","allowPositionals","tokens","args"} or "options" not in config:
            return None
        if "args" in config:
            # process.argv.slice(2) is the same argv boundary as the implicit
            # default. A hoisted process declaration could change its meaning.
            if values(config["args"])!=["process",".","argv",".","slice","(","2",")"] or sum(t[2]=="id" and t[0]=="process" for t in tokens)!=1:
                return None
        if "strict" in config and values(config["strict"])!=["true"]:return None
        for key in ("allowPositionals","tokens"):
            if key in config and values(config[key]) not in (["true"],["false"]):return None
        option_tokens=config["options"]
        if len(option_tokens)==1 and option_tokens[0][0] in static:
            option_tokens=static[option_tokens[0][0]]
        options,canonical=extract_options(option_tokens)
        contract={"source":{"file":path.relative_to(root).as_posix(),"sha256":sha256(source.encode()).hexdigest(),"line":line},
                "framework":"node-util-parseargs","scope_kind":"initial-strict-parseargs",
                "options":options,"canonical":canonical,"allow_positionals":values(config.get("allowPositionals",[]))==["true"]}
        if module_manifest:contract["module_manifest"]=module_manifest
        return contract
    except (OSError,ValueError,RuntimeError,IndexError,TypeError,RecursionError):
        return None


def _safe_flag(flag):
    return flag if re.fullmatch(r"--?[A-Za-z0-9][A-Za-z0-9_-]{0,63}",flag) and not OPAQUE_NAME.fullmatch(flag.lstrip("-")) else "<redacted>"


def check_node_parseargs(words, contract):
    """Model the strict literal options, clusters and positional policy."""
    options=contract["options"]
    positionals=contract["allow_positionals"]
    index=1
    def separate(flag):
        nonlocal index
        index+=1
        if index>=len(words):return "missing-option-value",flag
        token=str(words[index])
        if OPAQUE in token:return "opaque-argument",None
        if token.startswith("-") and token!="-":return "ambiguous-option-value",flag
        return None
    while index<len(words):
        token=str(words[index])
        if OPAQUE in token:return "opaque-argument",None
        if token=="--":
            if index+1<len(words) and not positionals:return "unexpected-positional","<positional>"
            return "explicit-end-of-options",None
        if token=="-" or not token.startswith("-"):
            if not positionals:return "unexpected-positional","<positional>"
        elif token.startswith("--"):
            name,sep,_=token.partition("=")
            if name not in options:return "unknown-option",_safe_flag(name)
            if options[name]:
                if not sep and (rejected:=separate(name)) is not None:return rejected
            elif sep:return "invalid-option-value",name
        else:
            cluster=token[1:]
            for offset,char in enumerate(cluster):
                name="-"+char
                if name not in options:return "unknown-option",_safe_flag(name)
                if options[name]:
                    if offset==len(cluster)-1 and (rejected:=separate(name)) is not None:return rejected
                    break
        index+=1
    return "scanned-to-parser-end",None


def node_bin_targets(root, declarations):
    """Only explicit package bin names with no conflicting local declaration."""
    from docflags_discovery import _manifest
    try:
        text=_manifest(root,"package.json")
        if text is None:return {}
        package=decode_json(text)
        bins=package.get("bin",{})
        if isinstance(bins,str):
            name=package.get("name")
            if not isinstance(name,str):return {}
            bins={name.rsplit("/",1)[-1]:bins}
        if not isinstance(bins,dict) or len(bins)>32:return {}
        result={}
        for name,path in bins.items():
            if not safe_name(name) or not isinstance(path,str) or len(path)>240 or path.startswith("/") or not path.endswith((".js",".cjs",".mjs")):
                continue
            if sum(row["name"]==name and row["kind"]=="project-cli" for row in declarations)!=1:
                continue
            candidate=path if path.startswith("./") else "./"+path
            if len(candidate[2:].split("/"))>4 or not all(safe_name(x) for x in candidate[2:].split("/")):
                continue
            result[name]={"path":candidate,"manifest":{"file":"package.json","sha256":sha256(text.encode()).hexdigest()}}
        return result
    except (OSError,ValueError,RuntimeError,TypeError,RecursionError):
        return {}
