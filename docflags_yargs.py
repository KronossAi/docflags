"""Static Yargs literal registrations. Never run npm or target JavaScript."""
import json
import os
from pathlib import Path
import re

from docflags_commander import lex, args_at, string, values
from docflags_clap import group, split
from docflags_discovery import safe_name
from docflags_help import FlagSpecs
from docflags_io import reject_duplicate_keys
from docflags_routes import RoutedCatalog
from docflags_source_catalog import read_local, valid_flag, MAX_MANIFEST_BYTES, MAX_SOURCE_BYTES, MAX_TOTAL_SOURCE_BYTES, MAX_TOTAL_OPTIONS, MAX_TOTAL_SCOPES

REPORT_SCHEMA="docflags-yargs-source-discovery/v1"
CATALOG_SCHEMA="docflags-yargs-source-catalog/v1"
DEFINITION="Literal Yargs registrations; only a closed strict parser with a verified npm lockfile is exportable. No JavaScript or npm scripts are executed."
VERIFIED={'17.7.2': ('sha512-7dSzzRQ++CKnNI/krKnYRV7JKKPUXMEh61soaHKg9mrWEhzFWhFnxPxGl+69cD1Ou63C13NUPCnmIcrvqCuM6w==', '21.1.1', 'sha512-tVpsJW7DdjecAiFpbIB1e3qxIQsE6NoPc5/eTdrbbIC4h0LVsWhnoa3g+m2HclBIujHzsxZ4VJVA+GUuc2/LBw=='), '18.2.1': ('sha512-0jkW1G4tKoGBS83KX29iv8yjnnfWi2mpl/llURSvX+ldzzowcb7yfhGNWtoInymcYjRSqh1n/ZfcuJZoc/fZfQ==', '22.0.1', 'sha512-gkUDz4TQOR0uDZku22nSnyeaCEpfoKlTKLGH1T5dpNU25rDX185GjC0y2xupfLAX0V+cxwjAoqREmh9XWqv5vQ==')}
IDENT=re.compile(r"[A-Za-z_$][A-Za-z0-9_$]{0,80}\Z")
KEY=re.compile(r"(?:[A-Za-z0-9]|[a-z][a-z0-9]*(?:-[a-z][a-z0-9]*)*|[a-z][a-z0-9]*(?:[A-Z][a-z0-9]+)+)\Z")


def boolval(tokens):
    v=values(tokens)
    return True if v==["true"] else False if v==["false"] else None


def key_token(t):
    return string([t]) if t[2]=="string" else t[0] if t[2]=="id" else None


def obj(tokens):
    props={};issues=set()
    if values(tokens[:1])!=["{"]:return props,{"dynamic-object"}
    try:
        body,end=group(tokens,0)
        if end!=len(tokens):return props,{"dynamic-object"}
        for p in split(body):
            if len(p)<3 or p[1][0]!=":" or (k:=key_token(p[0])) is None or k in props:
                issues.add("spread-or-unsupported-object");continue
            props[k]=p[2:]
    except (ValueError,RecursionError):issues.add("incomplete-object")
    return props,issues


def strings(tokens):
    s=string(tokens)
    if s is not None:return [s]
    if values(tokens[:1])==["["]:
        try:
            body,end=group(tokens,0)
            if end!=len(tokens):return None
            result=[string(p) for p in split(body)]
            return result if all(x is not None for x in result) else None
        except ValueError:return None
    return None


def scalar(tokens):
    return string(tokens) is not None or len(tokens)==1 and (tokens[0][2]=="number" or values(tokens) in (["true"],["false"],["null"]))


def literals(tokens):
    if scalar(tokens):return True
    if values(tokens[:1])==["["]:
        try:
            body,end=group(tokens,0)
            return end==len(tokens) and all(scalar(p) for p in split(body))
        except ValueError:return False
    return False


def valid_key(name):
    return isinstance(name,str) and safe_name(name) and bool(KEY.fullmatch(name)) and valid_flag("--"+name)


def flag_names(keys,camel=True,negation=True):
    names=set(keys)
    if camel:
        for k in keys:
            if "-" in k:names.add(re.sub(r"-([a-z])",lambda m:m[1].upper(),k))
            elif re.search(r"[A-Z]",k[1:]):names.add(re.sub(r"([A-Z])",lambda m:"-"+m[1].lower(),k))
    flags={"--"+n for n in names}
    flags|={"-"+n for n in names if len(n)==1}
    if negation:flags|={"--no-"+n for n in names}
    if not all(valid_flag(f) for f in flags):raise ValueError("invalid derived spelling")
    return flags


def option(name,body,path,line):
    p,issues=obj(body);alias=strings(p["alias"]) if "alias" in p else []
    if alias is None:alias=[];issues.add("dynamic-option-alias")
    keys=[k for k in [name,*alias] if valid_key(k)]
    if not keys or len(keys)!=1+len(alias) or len(set(keys))!=len(keys):issues.add("invalid-option-name")
    if any(k.startswith("no-") for k in keys):issues.add("explicit-negation-key")
    typ=string(p.get("type",[]))
    if typ is None:
        for typ_candidate in ("boolean","string","number","count"):
            if boolval(p.get(typ_candidate,[])) is True:
                if typ is not None:issues.add("ambiguous-option-type")
                typ=typ_candidate
    if sum(boolval(p.get(k,[])) is True for k in ("boolean","string","number","count"))+int("type" in p)>1:issues.add("ambiguous-option-type")
    takes=False if typ in {"boolean","count"} else True if typ in {"string","number"} else None
    if boolval(p.get("array",[])) is True or "nargs" in p and values(p["nargs"])!=["1"]:takes=None;issues.add("unsupported-option-arity")
    if takes is True and boolval(p.get("requiresArg",[])) is not True and values(p.get("nargs",[]))!=["1"]:issues.add("optional-value-arity")
    if takes is False and (boolval(p.get("requiresArg",[])) is True or "nargs" in p):issues.add("conflicting-switch-arity")
    if takes is None:issues.add("unverified-option-arity")
    global_flag=boolval(p["global"]) if "global" in p else True
    if global_flag is None:issues.add("dynamic-scope")
    allowed={"alias","type","boolean","string","number","count","requiresArg","nargs","global","describe","description","default","choices","demandOption","hidden","group"}
    if set(p)-allowed:issues.add("unsupported-option-setting")
    for k in ("global","boolean","string","number","count","requiresArg","hidden"):
        if k in p and boolval(p[k]) is None:issues.add("dynamic-option-setting")
    for k in ("describe","description","default","choices","demandOption","group"):
        if k in p and not literals(p[k]):issues.add("dynamic-option-setting")
    if not keys:canonical=None
    else:canonical="--"+next((k for k in keys if len(k)>1),keys[0])
    literal_flags=set("--"+k for k in keys)|set("-"+k for k in keys if len(k)==1)
    return {"keys":keys,"canonical":canonical,"takes_value":takes,"global":global_flag,"file":path,"line":line,"issues":sorted(issues),"literal_flags":sorted(literal_flags)}


def new_scope(name,aliases,path,line):
    return {"name":name,"aliases":aliases,"file":path,"line":line,"options":[],"children":[],"issues":set()}


def chain(tokens,i):
    while values(tokens[i:i+1])==["."]:
        if i+2>=len(tokens) or tokens[i+1][2]!="id" or tokens[i+2][0]!="(":break
        args,j=args_at(tokens,i+2)
        yield tokens[i+1][0],args,j,tokens[i+1][1]
        i=j


def apply_options(scope,body,line):
    p,issues=obj(body);scope["issues"]|=issues
    for name,value in p.items():
        scope["options"].append(option(name,value,scope["file"],line))


def command_names(tokens):
    names=strings(tokens)
    if not names or not all(safe_name(x) for x in names) or len(set(names))!=len(names):return None
    return names


def builder(scope,body,settings,depth):
    if values(body[:1])==["{"]:
        apply_options(scope,body,scope["line"]);return
    v=values(body)
    if len(v)>=4 and v[0]=="(" and IDENT.fullmatch(v[1]) and v[2:5]==[")","=",">"]:
        alias=v[1];i=5
    elif len(v)>=3 and IDENT.fullmatch(v[0]) and v[1:3]==["=",">"]:
        alias=v[0];i=3
    else:scope["issues"].add("unsupported-command-builder");return
    expr=body[i:]
    if values(expr[:2])==["{","return"]:
        try:
            inner,end=group(expr,0)
            if end!=len(expr):raise ValueError("builder block")
            expr=inner[1:-1] if values(inner[-1:])==[";"] else inner[1:]
        except ValueError:scope["issues"].add("dynamic-builder");return
    if values(expr[:1])!=[alias]:scope["issues"].add("dynamic-builder");return
    end=apply_chain(scope,expr,1,settings,depth=depth+1,root=False)
    if end!=len(expr):scope["issues"].add("dynamic-builder-tail")


def add_command(scope,args,settings,line,depth):
    names=None;b=None;handler=None;issues=set()
    if len(args)==1:
        p,issues=obj(args[0]);names=command_names(p.get("command",[]))
        alias=strings(p.get("aliases",[])) if "aliases" in p else []
        if alias is None:issues.add("dynamic-command-alias")
        elif names:names+=alias
        b=p.get("builder");handler=p.get("handler")
        if set(p)-{"command","aliases","describe","builder","handler"}:issues.add("unsupported-command-object")
        if "describe" in p and not scalar(p["describe"]):issues.add("dynamic-command-description")
    elif 2<=len(args)<=4:
        names=command_names(args[0])
        b=args[2] if len(args)>2 else None;handler=args[3] if len(args)>3 else None
        if not scalar(args[1]):issues.add("dynamic-command-description")
    if not names or not all(safe_name(n) for n in names) or len(set(names))!=len(names):
        scope["issues"].add("dynamic-default-or-positional-command");return
    child=new_scope(names[0],names[1:],scope["file"],line);child["issues"]|=issues
    if handler is not None and values(handler) not in (["(",")","=",">","{","}"],["function","(",")","{","}"]):child["issues"].add("active-handler")
    if b is not None:builder(child,b,settings,depth)
    scope["children"].append(child)


def apply_chain(scope,tokens,i,settings,depth=0,root=True):
    if depth>8:raise ValueError("scope limit")
    for method,args,j,line in chain(tokens,i):
        if settings["parsed"]:scope["issues"].add("post-parse-mutation")
        if method=="option" and len(args)==2:
            scope["options"].append(option(string(args[0]),args[1],scope["file"],line))
        elif method=="options" and len(args)==1:
            apply_options(scope,args[0],line)
        elif method=="command":
            add_command(scope,args,settings,line,depth)
        elif method in {"strict","strictOptions"} and root:
            if not args:settings["strict"]=True
            elif len(args)==1 and boolval(args[0]) is not None:settings["strict"]=boolval(args[0])
            else:scope["issues"].add("dynamic-strict-setting")
        elif method in {"help","version"} and root:
            if not args:settings[method]=True
            elif len(args)==1 and boolval(args[0]) is not None:settings[method]=boolval(args[0])
            elif method=="version" and len(args)==1 and string(args[0]) is not None:settings["version"]=True
            else:scope["issues"].add("custom-help-version")
        elif method=="parserConfiguration" and root and len(args)==1:
            p,issues=obj(args[0]);scope["issues"]|=issues
            if set(p)-{"camel-case-expansion","boolean-negation"}:scope["issues"].add("unsupported-parser-configuration")
            for key,body in p.items():
                val=boolval(body)
                if val is None:scope["issues"].add("dynamic-parser-setting")
                elif key in ("camel-case-expansion","boolean-negation"):settings[key]=val
        elif method=="parse" and root and not args:
            settings["parsed"]=True
        elif method in {"scriptName","usage","epilog","example"} and root and args and all(string(a) is not None for a in args):
            if method=="scriptName" and string(args[0])!=scope["name"]:scope["issues"].add("script-name-mismatch")
        elif method=="demandCommand" and root and 1<=len(args)<=2 and all(len(a)==1 and a[0][2]=="number" for a in args):
            pass
        else:scope["issues"].add("unsupported-yargs-method")
        i=j
        if len(scope["options"])>512 or len(scope["children"])>128:raise ValueError("scope limits")
    return i


def bindings(tokens):
    """Recognize exact ESM/CJS factory imports; never call a project parser."""
    factory=set();hide=set()
    for i,t in enumerate(tokens):
        v=values(tokens[i:i+12])
        if len(v)>=4 and v[0]=="import" and IDENT.fullmatch(v[1]) and v[2]=="from" and string(tokens[i+3:i+4]) in {"yargs","yargs/yargs"}:
            factory.add(v[1])
        if len(v)>=6 and v[:3]==["import","{","hideBin"]:
            if v[3:5]==["}","from"] and string(tokens[i+5:i+6])=="yargs/helpers":hide.add("hideBin")
            elif len(v)>=8 and v[3]=="as" and IDENT.fullmatch(v[4]) and v[5:7]==["}","from"] and string(tokens[i+7:i+8])=="yargs/helpers":hide.add(v[4])
        if len(v)>=7 and v[0]=="const" and IDENT.fullmatch(v[1]) and v[2:5]==["=","require","("] and string(tokens[i+5:i+6])=="yargs/yargs" and v[6]==")":factory.add(v[1])
        if len(v)>=9 and v[:7]==["const","{","hideBin","}","=","require","("] and string(tokens[i+7:i+8])=="yargs/helpers" and v[8]==")":hide.add("hideBin")
    return factory,hide


def fresh_settings():
    return {"strict":False,"help":True,"version":True,"camel-case-expansion":True,"boolean-negation":True,"parsed":False}


def direct_factory(tokens,i,factory,hide):
    if i+1>=len(tokens) or tokens[i][0] not in factory or tokens[i+1][0]!="(":return None
    args,end=args_at(tokens,i+1)
    if len(args)!=1:return None
    v=values(args[0])
    if len(v)==6 and v[0] in hide and v[1:]==["(","process",".","argv",")"]:return end
    if v==["process",".","argv",".","slice","(","2",")"]:return end
    return None


def evidence(source,path,binary):
    tokens,complete=lex(source);factory,hide=bindings(tokens);rows=[]
    if len(factory)!=1:return rows
    for i,t in enumerate(tokens):
        try:end=direct_factory(tokens,i,factory,hide)
        except ValueError:continue
        if end is None or i and tokens[i-1][0] in {".","::"}:continue
        row=new_scope(binary,[],path,t[1]);settings=fresh_settings()
        try:apply_chain(row,tokens,end,settings)
        except (ValueError,RecursionError):row["issues"].add("partial-chain")
        if not complete:row["issues"].add("incomplete-lexical-source")
        rows.append(row)
        if len(rows)>=32:break
    return rows


def closed(source,path,binary,esm):
    tokens,complete=lex(source);factory,hide=bindings(tokens)
    if not complete or len(factory)!=1:raise ValueError("factory binding")
    i=0;seen=set();scope=None;alias=None;settings=fresh_settings()
    def end_statement(j):
        if j<len(tokens) and tokens[j][0]==";":return j+1
        if j==len(tokens) or j>0 and tokens[j][1]>tokens[j-1][1]:return j
        raise ValueError("statement boundary")
    while i<len(tokens):
        v=values(tokens[i:i+12]);before=i
        import_end=None;binding_name=None
        if v[0] in {"'use strict'",'"use strict"'} and not seen:
            i=end_statement(i+1);continue
        if esm and len(v)>=4 and v[:1]==["import"] and v[1] in factory and v[2]=="from" and string(tokens[i+3:i+4]) in {"yargs","yargs/yargs"}:
            binding_name=v[1];import_end=i+4
        elif esm and len(v)>=6 and v[:3]==["import","{","hideBin"]:
            if v[3:5]==["}","from"] and string(tokens[i+5:i+6])=="yargs/helpers":binding_name="hideBin";import_end=i+6
            elif len(v)>=8 and v[3]=="as" and v[4] in hide and v[5:7]==["}","from"] and string(tokens[i+7:i+8])=="yargs/helpers":binding_name=v[4];import_end=i+8
        elif not esm and len(v)>=7 and v[0]=="const" and v[1] in factory and v[2:5]==["=","require","("] and string(tokens[i+5:i+6])=="yargs/yargs" and v[6]==")":
            import_end=i+7;binding_name=v[1]
        elif not esm and len(v)>=9 and v[:7]==["const","{","hideBin","}","=","require","("] and string(tokens[i+7:i+8])=="yargs/helpers" and v[8]==")":
            import_end=i+9;binding_name="hideBin"
        if import_end is not None:
            if scope is not None or binding_name in seen or binding_name in {"require","process"}:raise ValueError("duplicate or late import")
            seen.add(binding_name);i=end_statement(import_end);continue
        if settings["parsed"]:raise ValueError("statements after parse")
        if v[0]=="const" and len(v)>=4 and v[2]=="=" and IDENT.fullmatch(v[1]):
            if scope is not None or v[1] in seen or v[1] in {"process","require"}:raise ValueError("unverified binding")
            alias=v[1];i+=3
        if scope is None:
            end=direct_factory(tokens,i,factory&seen,hide&seen)
            if end is None:raise ValueError("unverified factory call")
            scope=new_scope(binary,[],path,tokens[i][1]);i=end
        elif alias and tokens[i][0]==alias:i+=1
        else:raise ValueError("unsupported statement")
        i=apply_chain(scope,tokens,i,settings)
        if values(tokens[i:i+2])==[".","argv"]:
            settings["parsed"]=True;i+=2
        i=end_statement(i)
        if i<=before:raise ValueError("progress")
    if scope is None or not settings["strict"] or not settings["parsed"]:raise ValueError("strict terminal parse required")
    return scope,settings


def build_catalog(scope,settings,source):
    out={};camel=settings["camel-case-expansion"];neg=settings["boolean-negation"]
    auto={"--help" if k=="help" else "--version":[f"--{k}",False] for k in ("help","version") if settings[k]}
    if neg:auto.update({"--no-"+k[2:]:v for k,v in list(auto.items())})
    def visit(row,prefix,inherited):
        if row["issues"] or len(prefix)>8 or len(out)>=MAX_TOTAL_SCOPES:raise ValueError("incomplete scope")
        local={}
        for option in row["options"]:
            if option["issues"]:raise ValueError("incomplete option")
            for f in flag_names(option["keys"],camel,neg):
                if f in local or f in inherited or f in auto:raise ValueError("alias collision")
                takes=False if f.startswith("--no-") else option["takes_value"]
                local[f]={"value":[option["canonical"],takes],"global":option["global"]}
        effective=inherited|local
        name=" ".join(prefix)
        if name in out:raise ValueError("ambiguous command")
        out[name]={"options":{k:v["value"] for k,v in effective.items()}|auto,"global":sorted(k for k,v in effective.items() if v["global"]),"is_parent":bool(row["children"]),"source":source}
        passed={k:v for k,v in effective.items() if v["global"]}
        for child in row["children"]:
            for n in [child["name"],*child["aliases"]]:
                if not safe_name(n):raise ValueError("invalid command")
                visit(child,prefix+(n,),passed)
    visit(scope,(scope["name"],),{})
    if sum(len(r["options"]) for r in out.values())>MAX_TOTAL_OPTIONS:raise ValueError("catalog limit")
    return out


def display(row):
    return {"name":row["name"],"aliases":row["aliases"],"file":row["file"],"line":row["line"],"issues":sorted(row["issues"]),"options":row["options"],"children":[display(r) for r in row["children"]]}


def totals(row):
    c=1;n=sum(len(o["literal_flags"]) for o in row["options"])
    for child in row["children"]:
        a,b=totals(child);c+=a;n+=b
    return c,n


def has_yargs(root,prefer=False):
    try:
        raw,_=read_local(Path(root).resolve(),Path(root).resolve()/"package.json",MAX_MANIFEST_BYTES)
        dep=json.loads(raw,object_pairs_hook=reject_duplicate_keys).get("dependencies",{})
        return isinstance(dep,dict) and "yargs" in dep and (not prefer or "commander" not in dep)
    except (OSError,ValueError,TypeError,AttributeError):return False


def compatible(requirement,version):
    if not isinstance(requirement,str):return False
    m=re.fullmatch(r"(\^|~)?(\d+)\.(\d+)\.(\d+)",requirement)
    if not m:return False
    op,*parts=m.groups();low=tuple(map(int,parts));actual=tuple(map(int,version.split(".")))
    if op=="^":return actual[0]==low[0] and actual>=low
    if op=="~":return actual[:2]==low[:2] and actual>=low
    return actual==low


def analyze(root):
    root=Path(root)
    if root.is_symlink():raise ValueError("symlink root")
    root=root.resolve(strict=True)
    sources=[];units=[];rows=[];issues=set();version=None;parser_version=None;catalog={};bins={};total=0;manifest={}
    def read(path,limit):
        raw,digest=read_local(root,path,limit)
        return raw,{"file":path.relative_to(root).as_posix(),"sha256":digest,"bytes":len(raw.encode())}
    try:
        raw,src=read(root/"package.json",MAX_MANIFEST_BYTES);sources.append(src)
        manifest=json.loads(raw,object_pairs_hook=reject_duplicate_keys)
        deps=manifest.get("dependencies",{})
        if not isinstance(deps,dict) or not isinstance(deps.get("yargs"),str):raise ValueError("no direct yargs")
        declared=deps["yargs"]
        if any((root/f).exists() or (root/f).is_symlink() for f in ("npm-shrinkwrap.json","yarn.lock","pnpm-lock.yaml","bun.lock","bun.lockb")) or set(manifest)&{"overrides","resolutions","workspaces"}:issues.add("dependency-resolution-unverified")
        try:
            raw,src=read(root/"package-lock.json",MAX_MANIFEST_BYTES);sources.append(src)
            lock=json.loads(raw,object_pairs_hook=reject_duplicate_keys);packages=lock["packages"]
            y=packages["node_modules/yargs"];p=packages["node_modules/yargs-parser"];exact=y["version"];pv=p["version"]
            if lock.get("lockfileVersion") not in {2,3} or packages[""].get("dependencies",{}).get("yargs")!=declared or not compatible(declared,exact) or exact not in VERIFIED or VERIFIED[exact]!=(y.get("integrity"),pv,p.get("integrity")):
                raise ValueError("unverified dependency lock")
            for n,row in (("yargs",y),("yargs-parser",p)):
                if row.get("link") or row.get("resolved")!=f"https://registry.npmjs.org/{n}/-/{n}-{row['version']}.tgz":raise ValueError("unverified npm origin")
                if any(k.endswith("/node_modules/"+n) and k!="node_modules/"+n for k in packages):raise ValueError("nested dependency resolution")
            version=exact;parser_version=pv
        except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError):issues.add("unverified-yargs-lock")
        declared_bins=manifest.get("bin",{})
        if isinstance(declared_bins,str):
            n=manifest.get("name")
            declared_bins={n.split("/")[-1]:declared_bins} if isinstance(n,str) else {}
        if not isinstance(declared_bins,dict) or len(declared_bins)>32:raise ValueError("bin limit")
        for name,relative in sorted(declared_bins.items()):
            if not safe_name(name) or not isinstance(relative,str) or len(relative)>240:issues.add("invalid-bin");continue
            p=Path(relative)
            if p.is_absolute() or ".." in p.parts or "\\" in relative or p.suffix not in {".js",".mjs",".cjs",""} or len(p.parts)>8 or any(x in {"node_modules",".git"} for x in p.parts):issues.add("unsupported-bin");continue
            bins[name]=p
        if not bins:issues.add("no-known-bin")
    except (OSError,ValueError,TypeError,AttributeError,RuntimeError,RecursionError):issues.add("unreadable-package-metadata")
    files=set(root/p for p in bins.values());todo=[(root,0)];seen=0
    while todo:
        d,depth=todo.pop()
        if d.is_symlink():issues.add("source-symlink");continue
        if not d.is_dir():continue
        try:
            for p in sorted(d.iterdir()):
                seen+=1
                if seen>5000 or len(files)>=96:issues.add("source-scan-limit");todo=[];break
                if p.is_symlink():continue
                if p.is_file() and p.suffix in {".js",".mjs",".cjs"}:files.add(p)
                elif p.is_dir() and depth<3 and (depth>0 and not p.name.startswith(".") and p.name not in {"node_modules","test","tests","fixtures"} or depth==0 and p.name in {"src","bin","lib"}):todo.append((p,depth+1))
        except OSError:issues.add("unreadable-source-directory")
    raw_units={};entry_links={}
    for name,p in bins.items():
        try:
            raw,src=read(root/p,MAX_SOURCE_BYTES);tokens,_=lex(raw)
            for i,t in enumerate(tokens):
                if t[0]!="import" or i+3>=len(tokens):continue
                if tokens[i+1][2]=="id" and tokens[i+2][0]=="from":
                    target=string(tokens[i+3:i+4])
                    if not target or not target.startswith(("./","../")):continue
                    dest=Path(os.path.normpath(str((root/p).parent/target)))
                    if dest.is_relative_to(root) and dest in files:
                        entry_links.setdefault(dest,[]).append((name,src))
        except (OSError,ValueError,RuntimeError):continue
    for path in sorted(files):
        try:
            raw,src=read(path,MAX_SOURCE_BYTES);total+=src["bytes"]
            if total>MAX_TOTAL_SOURCE_BYTES:issues.add("source-limit");break
            if "yargs" not in raw:continue
            sources.append(src);raw_units[path]=(raw,src)
            direct_names=[n for n,p in bins.items() if root/p==path]
            linked=entry_links.get(path,[])
            names=direct_names or sorted({n for n,_ in linked})
            found=evidence(raw,src["file"],names[0] if len(names)==1 else None)
            if found:
                unit={"source":src,"scopes":[display(r) for r in found]}
                if direct_names:unit["literal_bin_targets"]=sorted(direct_names)
                if linked:
                    unit["literal_bin_imports"]=[{"command":n,"source":s} for n,s in linked]
                    for _,s in linked:
                        if s not in sources:sources.append(s)
                units.append(unit)
                rows.extend(found)
        except (OSError,ValueError,RuntimeError,RecursionError):issues.add("unreadable-js-source")
    counts=[totals(r) for r in rows];scopes=sum(x[0] for x in counts);options=sum(x[1] for x in counts)
    if scopes>MAX_TOTAL_SCOPES or options>MAX_TOTAL_OPTIONS:issues.add("evidence-limit");units=[];scopes=options=0
    if not issues and version in VERIFIED:
        for name,path in sorted(bins.items()):
            if root/path not in raw_units:continue
            raw,src=raw_units[root/path]
            if any((root.joinpath(*path.parts[:i])/"package.json").exists() or (root.joinpath(*path.parts[:i])/"node_modules").exists() or (root.joinpath(*path.parts[:i])/"package.json").is_symlink() or (root.joinpath(*path.parts[:i])/"node_modules").is_symlink() for i in range(1,len(path.parts))):
                issues.add("nested-package-resolution");break
            module_type=manifest.get("type","commonjs")
            esm=path.suffix==".mjs" or path.suffix not in {".cjs",".mjs"} and module_type=="module"
            if module_type not in {"commonjs","module"} or version=="18.2.1" and not esm:continue
            try:
                row,settings=closed(raw,src["file"],name,esm)
                entry=build_catalog(row,settings,src)
                if set(entry)&set(catalog):raise ValueError("duplicate prefix")
                catalog.update(entry)
            except (ValueError,IndexError,RecursionError):continue
    if len(catalog)>MAX_TOTAL_SCOPES or sum(len(c["options"]) for c in catalog.values())>MAX_TOTAL_OPTIONS:issues.add("catalog-limit")
    if issues:catalog={}
    report={"schema":REPORT_SCHEMA,"definition":DEFINITION,"yargs_version":version,"yargs_parser_version":parser_version,"issues":sorted(issues),"sources":sources,"files":units,"binaries":sorted(bins),"exportable_prefixes":sorted(catalog),"summary":{"files":len(units),"scopes":scopes,"option_spellings":options,"exportable_prefixes":len(catalog)}}
    return report,{"schema":CATALOG_SCHEMA,"yargs_version":version,"yargs_parser_version":parser_version,"sources":sources,"commands":catalog}


def load_verified(path,document):
    _,expected=analyze(path.parent)
    if not expected["commands"] or expected!=document:raise ValueError("Yargs source catalog stale, tampered, or empty")
    return _materialize_verified_export(expected)


def _materialize_verified_export(expected):
    """Internal: only call on a fresh trusted analyzer result or verified replay."""
    result=RoutedCatalog()
    for name,row in expected["commands"].items():
        key=tuple(name.split());flags=FlagSpecs({k:tuple(v) for k,v in row["options"].items()})
        flags.allows_abbrev=False;flags.source_parent=row["is_parent"];result[key]=flags
    for key in result:
        for i in range(1,len(key)):
            p=key[:i]
            # Unlike Cobra/Clap, Yargs' global:false parent options are rejected
            # even before the subcommand. Route them to that child and let the
            # ordinary unknown-option check flag them rather than dropping them.
            if p in result:result.routes.setdefault(key,{})[i]=dict(result[p])
    return result
