"""Bounded lexical discovery of literal Go/Cobra declarations.

The scanner never runs Go, builds a module, resolves imports or executes project
code. Evidence from complex files is not an authoritative audit catalog.
"""
import json
from itertools import islice
from pathlib import Path
import re
from docflags_source_catalog import read_local, valid_flag, MAX_SOURCE_BYTES, MAX_MANIFEST_BYTES, MAX_TOTAL_SOURCE_BYTES, MAX_TOTAL_OPTIONS, MAX_TOTAL_SCOPES
from docflags_discovery import safe_name
from docflags_help import FlagSpecs
from docflags_routes import RoutedCatalog

REPORT_SCHEMA = "docflags-go-source-discovery/v1"
CATALOG_SCHEMA = "docflags-go-source-catalog/v1"
DEFINITION = "Literal Cobra registrations are source evidence, not runtime validation. Only closed main functions and literal local factory graphs qualify for audit export. No project build, import or execution."
MAX_FILES = 128
MAX_ENTRIES = 4000
MAX_TOKENS = 50000
COBRA = "github.com/spf13/cobra"
# Native controlled help/argument probes cover these exact declared versions.
VERIFIED_VERSIONS = {"v1.6.1","v1.8.1","v1.9.1","v1.10.2"}
IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
TOKEN = re.compile(r'(?P<space>\s+)|(?P<line>//[^\n]*)|(?P<block>/\*[\s\S]*?\*/)|(?P<string>"(?:\\.|[^"\\\n])*"|\x60[^\x60]*\x60)|(?P<char>\x27(?:\\.|[^\x27\\\n])*\x27)|(?P<ident>[A-Za-z_][A-Za-z_0-9]*)|(?P<number>[0-9][A-Za-z_0-9.]*)|(?P<symbol>:=|\.\.\.|==|!=|<=|>=|&&|\|\||[{}()[\],.:;=*&+\-/!<>%|^~?])')
VALUE_TYPES = {"String","StringSlice","StringArray","StringToString","StringToInt","StringToInt64","Int","Int8","Int16","Int32","Int64","IntSlice","Int32Slice","Int64Slice","Uint","Uint8","Uint16","Uint32","Uint64","UintSlice","Float32","Float64","Float32Slice","Float64Slice","Duration","DurationSlice","IP","IPSlice","IPNet","IPMask","BytesHex","BytesBase64","BoolSlice","Count"}
SWITCH_TYPES = {"Bool","Count"}


def lex(text):
    """Use a bounded token stream; comments/string contents are not code."""
    values=[];lines=[];i=0;line=1
    while i<len(text):
        m=TOKEN.match(text,i)
        if not m:raise ValueError("unrecognized Go token")
        token=m[0];kind=m.lastgroup
        if kind not in {"space","line","block"}:
            values.append(token);lines.append(line)
            if len(values)>MAX_TOKENS:raise ValueError("Go token limit")
        line+=token.count("\n");i=m.end()
    return values,lines


def string(token):
    if token.startswith(chr(96)) and token.endswith(chr(96)):return token[1:-1]
    if token.startswith('"') and token.endswith('"'):
        try:
            val=json.loads(token)
            return val if isinstance(val,str) else None
        except ValueError:return None
    return None


def pairs(tokens):
    stack=[];ends={}
    for i,t in enumerate(tokens):
        if t in ("(","[","{"):
            stack.append((i,t))
            if len(stack)>128:raise ValueError("Go nesting limit")
        elif t in (")","]","}"):
            if not stack or {"(":")","[":"]","{":"}"}[stack[-1][1]]!=t:raise ValueError("unbalanced Go source")
            start,_=stack.pop();ends[start]=i
    if stack:raise ValueError("unbalanced Go source")
    return ends


def pieces(tokens,ends,start,end):
    """Split at top-level commas, skipping balanced expressions."""
    result=[];i=start;begin=start
    while i<end:
        if i in ends:i=ends[i]+1;continue
        if tokens[i]==",":
            result.append((begin,i));begin=i+1
        i+=1
    if begin<end:result.append((begin,end))
    return result


def import_names(tokens,ends):
    names=set();package=None;positions=set();other=False;i=0
    if len(tokens)>=2 and tokens[0]=="package":
        package=tokens[1];i=2
    while i<len(tokens) and tokens[i] in ("import",";"):
        if tokens[i]==";":i+=1;continue
        begin=i;i+=1
        if i>=len(tokens):break
        limit=ends.get(i) if tokens[i]=="(" else None
        if limit is not None:i+=1
        while i<len(tokens) and (limit is None or i<limit):
            if tokens[i]==";":i+=1;continue
            alias=None
            if string(tokens[i]) is None:
                alias=tokens[i];i+=1
            if i>=len(tokens):break
            path=string(tokens[i]);i+=1
            if path==COBRA and (alias is None or IDENT.fullmatch(alias) and alias!="_"):names.add(alias or "cobra")
            else:other=True
            if limit is None:break
        if limit is not None:i=limit+1
        positions.update(range(begin,i))
    return package,names,other,i


def literal_field(tokens,ends,a,b,bindings=None):
    if b-a==1:return string((bindings or {}).get(tokens[a],tokens[a]))
    return None


def command_fields(tokens,ends,a,b,bindings=None):
    fields={};errors=set()
    for x,y in pieces(tokens,ends,a,b):
        if y-x<3 or tokens[x+1]!=":" or not IDENT.fullmatch(tokens[x]):
            errors.add("dynamic-command-field");continue
        key=tokens[x]
        if key in fields:errors.add("duplicate-command-field")
        fields[key]=(x+2,y)
    use=fields.get("Use");value=literal_field(tokens,ends,*use,bindings) if use else None
    name=value.split()[0] if isinstance(value,str) and value.split() else None
    if not safe_name(name):errors.add("dynamic-command-name");name=None
    aliases=[];alias_range=fields.get("Aliases")
    if alias_range:
        x,y=alias_range
        if tokens[x:x+4]==["[","]","string","{"] and ends.get(x+3)==y-1:
            aliases=[literal_field(tokens,ends,j,k,bindings) for j,k in pieces(tokens,ends,x+4,y-1)]
            if not all(safe_name(v) for v in aliases) or len(set(aliases))!=len(aliases) or name in aliases:
                aliases=[];errors.add("dynamic-command-aliases")
        else:errors.add("dynamic-command-aliases")
    # Other fields may alter parsing or run registration code. Only inert
    # description fields and a literal no-op Run/RunE function qualify.
    for key,(x,y) in fields.items():
        if key in {"Use","Aliases"}:continue
        if key in {"Short","Long","Example","Deprecated","Version"} and literal_field(tokens,ends,x,y,bindings) is not None:
            continue
        if key in {"Hidden","SilenceUsage","SilenceErrors"} and y-x==1 and (bindings or {}).get(tokens[x],tokens[x]) in {"true","false"}:continue
        if key in {"Run","RunE"}:
            brace=next((j for j in range(x,y) if tokens[j]=="{"),None)
            if tokens[x]=="func" and brace is not None and ends.get(brace)==y-1 and tokens[brace+1:y-1] in ([],["return","nil"],["return","nil",";"]):
                # The callback body is inert; the signature contains no
                # expressions evaluated at declaration time in Go.
                continue
        errors.add("unsupported-command-field")
    return name,aliases,fields,errors


def flag_signature(method):
    short=method.endswith("P")
    base=method[:-1] if short else method
    pointer=base.endswith("Var")
    if pointer:base=base[:-3]
    if base in VALUE_TYPES|SWITCH_TYPES:
        return pointer,short,base not in SWITCH_TYPES,base
    if base in {"Var","VarP","Func","BoolFunc","TextVar"} or method in {"Var","VarP","Func","BoolFunc"}:
        return method.startswith("Var"),short,None,base
    return None


def flag_declaration(tokens,ends,a,b,method,bindings=None):
    sig=flag_signature(method)
    if sig is None:return [],None,False
    pointer,short,takes,base=sig
    args=pieces(tokens,ends,a,b)
    offset=int(pointer)
    if len(args)<=offset+int(short):return [],takes,False
    val=literal_field(tokens,ends,*args[offset],bindings)
    if not isinstance(val,str):return [],takes,False
    names=["--"+val]
    if short:
        sh=literal_field(tokens,ends,*args[offset+1],bindings)
        if sh is None:return names,takes,False
        if sh:names.append("-"+sh)
    # Strict export accepts literal basic defaults, simple scalar pointer
    # targets are not exported because the variable could escape.
    known=base in {"String","Bool","Int","Int64","Uint","Uint64","Float32","Float64","Count"}
    rest=args[offset+1+int(short):]
    expected=1 if base=="Count" else 2
    complete=known and not pointer and takes is not None and len(rest)==expected
    if complete:
        # All supported pflag methods take a string usage description. A
        # scalar's type matters even when its value is statically available.
        description=literal_field(tokens,ends,*rest[-1],bindings)
        complete=description is not None
        if base!="Count" and complete:
            x,y=rest[0]
            value=(bindings or {}).get(tokens[x],tokens[x]) if y-x==1 else ""
            if base=="String":complete=string(value) is not None
            elif base=="Bool":complete=value in {"true","false"}
            else:
                if y-x==2 and tokens[x]=="-":value="-"+tokens[x+1]
                # Restrict integer defaults to portable, bounded decimal
                # forms. Other Go literal syntaxes remain positive evidence.
                if base in {"Int","Int64","Uint","Uint64"}:
                    if len(value)>21 or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)",value):complete=False
                    else:
                        bits=32 if base in {"Int","Uint"} else 64
                        low,high=(0,(1<<bits)-1) if base.startswith("Uint") else (-(1<<(bits-1)),(1<<(bits-1))-1)
                        complete=low<=int(value)<=high
                else:
                    complete=len(value)<=32 and bool(re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?",value))
    return names,takes,complete


def scan(text,file):
    tokens,lines=lex(text);ends=pairs(tokens)
    package,aliases,other,body_start=import_names(tokens,ends)
    declarations=[];links=[];pending=[];recognized={};issues=set()
    depth=0;top=set();depth_at={}
    for i,t in enumerate(tokens):
        depth_at[i]=depth
        if depth==0:top.add(i)
        if t in ("(","[","{"):depth+=1
        elif t in (")","]","}"):depth-=1
    global_blocks=[(j+1,ends[j+1]) for j in top if tokens[j]=="var" and j+1<len(tokens) and tokens[j+1]=="(" and j+1 in ends]
    if not aliases:return None
    if len(aliases)!=1:issues.add("ambiguous-cobra-import")
    alias=next(iter(aliases))
    # A direct assignment of a Cobra struct is positive evidence even inside
    # factories. Never infer ownership if the variable is multiply declared.
    for i in range(2,len(tokens)-5):
        if tokens[i:i+5]!=["&",alias,".","Command","{"]:continue
        if tokens[i-1] not in {":=","="} or not IDENT.fullmatch(tokens[i-2]):continue
        var=tokens[i-2];end=ends.get(i+4)
        if end is None:continue
        name,alias_names,fields,errors=command_fields(tokens,ends,i+5,end)
        row={"variable":var,"name":name,"aliases":alias_names,"file":file,"line":lines[i],
             "options":{},"persistent":{},"issues":errors,"fields":fields,"children":[],
             "global":(i>=3 and tokens[i-3]=="var" and i-3 in top) or (depth_at[i-2]==1 and any(a<i-2<b for a,b in global_blocks))}
        declarations.append(row)
        if tokens[i-1]==":=" and var!=alias:recognized[i-2]=end+1
        if len(declarations)>MAX_TOTAL_SCOPES:raise ValueError("command declaration limit")
    by_name={}
    for row in declarations:by_name.setdefault(row["variable"],[]).append(row)
    for i in range(body_start,len(tokens)-3):
        var=tokens[i]
        if var not in by_name or tokens[i+1]!=".":continue
        targets=by_name[var]
        if len(targets)!=1:
            issues.add("ambiguous-command-variable");continue
        row=targets[0]
        if tokens[i+2:i+4]==["AddCommand","("]:
            end=ends.get(i+3)
            if end is None:continue
            refs=pieces(tokens,ends,i+4,end)
            if refs and all(y-x==1 and len(by_name.get(tokens[x],[]))==1 for x,y in refs):
                for x,y in refs:
                    child=by_name[tokens[x]][0];row["children"].append(child)
                    links.append((row,child,lines[i]))
                recognized[i]=end+1
            elif row["global"] and refs and all(y-x==1 and IDENT.fullmatch(tokens[x]) for x,y in refs):
                for x,y in refs:pending.append((row,tokens[x],lines[i]))
                row["issues"].add("cross-file-subcommand-evidence")
            else:row["issues"].add("dynamic-subcommand-registration")
            continue
        if tokens[i+2] not in {"Flags","PersistentFlags","LocalFlags"} or tokens[i+3:i+6]!=["(",")","."] or i+7>=len(tokens) or tokens[i+7]!="(":continue
        end=ends.get(i+7)
        if end is None:continue
        method=tokens[i+6];names,takes,complete=flag_declaration(tokens,ends,i+8,end,method)
        if not names or not all(valid_flag(n) for n in names):
            row["issues"].add("dynamic-or-unsupported-flag-registration");continue
        if not complete or tokens[i+2]=="LocalFlags":row["issues"].add("unsupported-flag-registration")
        bucket=row["persistent"] if tokens[i+2]=="PersistentFlags" else row["options"]
        canonical=names[0]
        for name in names:
            if name in bucket:row["issues"].add("duplicate-flag");continue
            bucket[name]={"flag":name,"canonical":canonical,"takes_value":takes,"line":lines[i],"kind":"cobra-persistent" if bucket is row["persistent"] else "cobra-local"}
        if sum(len(r["options"])+len(r["persistent"]) for r in declarations)>MAX_TOTAL_OPTIONS:raise ValueError("flag declaration limit")
        recognized[i]=end+1
    # Strict shape: one package-main file containing only the Cobra import
    # and a single main() with registrations and terminal Execute().
    eligible=False;root=None
    if not other and package=="main" and len(aliases)==1 and declarations and not re.search(r"(?m)^\s*//\s*(?:go:|\+build)",text):
        start=body_start
        if tokens[start:start+5]==["func","main","(",")","{"] and ends.get(start+4)==len(tokens)-1:
            i=start+5;last=len(tokens)-1
            while i<last:
                if tokens[i]==";":i+=1;continue
                if i in recognized:
                    i=recognized[i];continue
                if tokens[i:i+2]==["_","="]:i+=2
                if i+4<last and tokens[i+1:i+5]==[".","Execute","(",")"] and len(by_name.get(tokens[i],[]))==1:
                    root=by_name[tokens[i]][0];i+=5
                    while i<last and tokens[i]==";":i+=1
                    eligible=i==last
                break
    if not eligible:issues.add("unverified-cobra-registration-flow")
    return {"package":package,"declarations":declarations,"links":links,"pending":pending,"issues":issues,"root":root,"eligible":eligible}


def strict_catalog(scan_result,source):
    if not scan_result["eligible"] or scan_result["issues"]:return {}
    root=scan_result["root"];declarations=scan_result["declarations"]
    if root is None or root["aliases"] or any(r["issues"] or not r["name"] for r in declarations) or len({r["variable"] for r in declarations})!=len(declarations):return {}
    # Reject cycles, overlapping flag spellings, ambiguous parents, and
    # implicit runtime defaults that would invalidate the captured routes.
    visited=set();commands={};root_name=root["name"]
    def visit(row,prefix,inherited,ancestors,active):
        key=id(row)
        if key in active or len(prefix)>8 or len(commands)>=MAX_TOTAL_SCOPES:raise ValueError("command graph limit")
        if set(row["options"])&set(row["persistent"]) or set(inherited)&(set(row["options"])|set(row["persistent"])):raise ValueError("shadowed flags")
        local={**row["options"],**row["persistent"]}
        effective={**inherited,**local}
        if "--help" in effective or "-h" in effective:raise ValueError("ambiguous default help flags")
        effective["--help"]={"flag":"--help","canonical":"--help","takes_value":False}
        effective["-h"]={"flag":"-h","canonical":"--help","takes_value":False}
        # Version introduces implicit flags. Keep the strict subset narrow.
        if "Version" in row["fields"]:raise ValueError("implicit version flags")
        path=" ".join(prefix)
        if path in commands:raise ValueError("duplicate command path")
        commands[path]={"options":{f:[v["canonical"],v["takes_value"]] for f,v in sorted(effective.items())},
                        "persistent":sorted({*inherited,*row["persistent"]}),"is_parent":bool(row["children"]),
                        "source":row.get("source",source)}
        visited.add(key)
        next_persistent={**inherited,**row["persistent"]};child_names=set()
        for child in row["children"]:
            for name in (child["name"],*child["aliases"]):
                if name in child_names or name in {"help","completion","__complete","__completeNoDesc"}:raise ValueError("ambiguous or automatic command")
                child_names.add(name);visit(child,prefix+(name,),next_persistent,ancestors+(key,),active|{key})
    try:
        # A command object cannot be attached to multiple parents.
        incoming={}
        for a,b,_ in scan_result["links"]:incoming[id(b)]=incoming.get(id(b),0)+1
        if id(root) in incoming or any(n!=1 for n in incoming.values()):return {}
        visit(root,(root_name,),{},(),set())
        if len(visited)!=len(declarations) or sum(len(v["options"]) for v in commands.values())>MAX_TOTAL_OPTIONS:return {}
        return commands
    except ValueError:return {}


def analyze(root):
    root=Path(root)
    if root.is_symlink():raise ValueError("symlink root")
    root=root.resolve(strict=True)
    if not root.is_dir():raise ValueError("not a directory")
    manifest=root/"go.mod";sources=[];files=[];issues=set();catalog={};rows=[];links=[]
    def empty(reason):
        return {"schema":REPORT_SCHEMA,"definition":DEFINITION,"manifest":None,"issues":[reason],"sources":[],"file_evidence":[],"declarations":[],"links":[],"exportable_prefixes":[],"summary":{"files":0,"commands":0,"option_spellings":0,"exportable_prefixes":0}},{"schema":CATALOG_SCHEMA,"manifest":None,"sources":[],"commands":{}}
    if not manifest.exists() and not manifest.is_symlink():return empty("no-go-module")
    try:text,sha=read_local(root,manifest,MAX_MANIFEST_BYTES)
    except (OSError,ValueError,RuntimeError):return empty("unreadable-go-module")
    version=re.search(r"(?m)^\s*(?:require\s+)?github\.com/spf13/cobra\s+(v[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.-]+)?)\s*(?://[^\n]*)?$",text)
    module=re.search(r"(?m)^module\s+([^\s]+)\s*(?://[^\n]*)?$",text)
    module_info={"file":"go.mod","sha256":sha,"cobra_version":version[1] if version else None}
    # Scan root and a bounded cmd tree, avoiding symlinks and build/vendor/test trees.
    todo=[(root,0)]
    for base in ("pkg","internal"):
        directory=root/base/"cmd"
        if (root/base).is_symlink() or directory.is_symlink():issues.add("skipped-go-symlink")
        elif directory.is_dir():todo.insert(0,(directory,1))
    visited=0
    while todo:
        path,depth=todo.pop()
        if path!=root and any((ancestor/name).exists() or (ancestor/name).is_symlink() for ancestor in (path,*path.parents) if ancestor!=root and ancestor.is_relative_to(root) for name in ("go.mod","go.work")):
            issues.add("nested-go-module");continue
        entries=list(islice(path.iterdir(),MAX_ENTRIES-visited+1))
        if len(entries)>MAX_ENTRIES-visited:issues.add("go-traversal-limit");break
        for p in sorted(entries,key=lambda x:x.name):
            visited+=1
            if visited>MAX_ENTRIES:issues.add("go-traversal-limit");todo=[];break
            if p.is_symlink():
                if p.suffix==".go" or p.name=="cmd":issues.add("skipped-go-symlink")
                continue
            if p.is_file() and p.suffix==".go" and not p.name.endswith("_test.go") and not p.name.startswith((".","_")):
                if len(files)>=MAX_FILES:issues.add("go-file-limit");todo=[];break
                files.append(p)
            elif p.is_dir() and (depth==0 and p.name=="cmd" or depth>0 and depth<4 and not p.name.startswith((".","_")) and p.name not in {"vendor","testdata","node_modules"}):
                todo.append((p,depth+1))
    total=0;scans=[];factory_units=[]
    for p in files:
        try:
            raw,digest=read_local(root,p,MAX_SOURCE_BYTES);total+=len(raw.encode("utf-8"))
            if total>MAX_TOTAL_SOURCE_BYTES:issues.add("go-source-limit");break
            source={"file":p.relative_to(root).as_posix(),"sha256":digest,"bytes":len(raw.encode("utf-8"))}
            sources.append(source);factory_units.append((raw,source))
            if COBRA not in raw:continue
            r=scan(raw,source["file"])
            if r is None:continue
            if len(rows)+len(r["declarations"])>MAX_TOTAL_SCOPES or sum(len(x["options"])+len(x["persistent"]) for x in rows+r["declarations"])>MAX_TOTAL_OPTIONS:
                issues.add("go-registration-limit");break
            rows.extend(r["declarations"]);links.extend(r["links"]);scans.append((p,source,r))
        except (OSError,ValueError,RuntimeError,RecursionError):issues.add("unreadable-or-unsupported-go-source")
    # Link unique package-scope declarations across files as evidence only.
    # A Go package may use build constraints or runtime registration, so this
    # does not promote a multi-file package to a complete audit catalog.
    globals_by_package={}
    for p,source,r in scans:
        for row in r["declarations"]:
            if row["global"]:globals_by_package.setdefault((p.parent,r["package"],row["variable"]),[]).append(row)
    for p,source,r in scans:
        for parent,name,line in r["pending"]:
            matches=globals_by_package.get((p.parent,r["package"],name),[])
            if len(matches)==1 and parent is not matches[0]:
                links.append((parent,matches[0],line))
    # Require an exact module dependency and no module replacement/workspace
    # overrides; strict export is intentionally limited to an isolated main.go.
    allow_export=not issues and bool(version and version[1] in VERIFIED_VERSIONS and module) and not re.search(r"(?m)^\s*replace\b",text) and not (root/"go.work").exists() and not (root/"go.work").is_symlink()
    if allow_export:
        for p,source,r in scans:
            if p.name!="main.go" or sum(other.parent==p.parent for other in files)!=1:continue
            binary=p.parent.name if p.parent!=root else module[1].split("/")[-1]
            if p.parent==root and re.fullmatch(r"v[2-9][0-9]*",binary):binary=module[1].split("/")[-2]
            if r["root"] is None or binary!=r["root"]["name"]:continue
            entry=strict_catalog(r,source)
            if set(entry)&set(catalog):issues.add("duplicate-go-executable");break
            if len(catalog)+len(entry)>MAX_TOTAL_SCOPES:issues.add("go-catalog-limit");break
            catalog.update(entry)
    from docflags_cobra_factory import analyze_factories
    factory_report,factory_catalog=analyze_factories(factory_units,module[1] if module else "",allow_export and not issues)
    if set(catalog)&set(factory_catalog) or len(catalog)+len(factory_catalog)>MAX_TOTAL_SCOPES or sum(len(x["options"]) for x in [*catalog.values(),*factory_catalog.values()])>MAX_TOTAL_OPTIONS:
        issues.add("ambiguous-or-excess-go-catalog")
    else:catalog.update(factory_catalog)
    if issues:catalog={}
    reasons=set(issues)
    if not version or version[1] not in VERIFIED_VERSIONS:reasons.add("unverified-cobra-version")
    if re.search(r"(?m)^\s*replace\b",text) or (root/"go.work").exists() or (root/"go.work").is_symlink():reasons.add("go-module-overrides")
    if rows and not catalog:reasons.add("no-closed-exportable-go-main")
    report={"schema":REPORT_SCHEMA,"definition":DEFINITION,"manifest":module_info,"issues":sorted(reasons),"exportable_prefixes":sorted(catalog),
            "sources":sources,"factory_discovery":factory_report,"file_evidence":[{"file":source["file"],"issues":sorted(r["issues"]),"closed_main_candidate":r["eligible"]} for _,source,r in scans],"declarations":[{k:v for k,v in r.items() if k not in {"fields","children","options","persistent","issues","global"}}|{"issues":sorted(r["issues"]),"options":sorted(list(r["options"].values())+list(r["persistent"].values()),key=lambda x:x["flag"])} for r in rows],
            "links":[{"parent":a["name"],"child":b["name"],"file":a["file"],"child_file":b["file"],"line":line} for a,b,line in links],
            "summary":{"files":len(sources),"commands":len(rows),"option_spellings":sum(len(r["options"])+len(r["persistent"]) for r in rows),"exportable_prefixes":len(catalog)}}
    return report,{"schema":CATALOG_SCHEMA,"manifest":module_info,"sources":sources,"commands":catalog}


def load_verified(path,document):
    _,expected=analyze(path.parent)
    if not expected["commands"] or document!=expected:raise ValueError("Go source catalog stale, tampered, or empty")
    return _materialize_verified_export(expected)


def _materialize_verified_export(expected):
    """Internal: only call on a fresh trusted analyzer result or verified replay."""
    result=RoutedCatalog()
    for name,row in expected["commands"].items():
        key=tuple(name.split());flags=FlagSpecs({k:tuple(v) for k,v in row["options"].items()})
        flags.allows_abbrev=False;flags.source_parent=row["is_parent"];result[key]=flags
    for name,row in expected["commands"].items():
        key=tuple(name.split())
        for i in range(1,len(key)):
            parent=expected["commands"].get(" ".join(key[:i]),{})
            # Cobra's default traversal rejects parent-local flags even
            # before a child command. Route known parent flags to the matched
            # child instead of silently abandoning the scope, preserving their
            # declared argument arity. A child-local collision with different
            # arity is ambiguous and remains outside this routing subset.
            values={f:tuple(spec) for f,spec in parent.get("options",{}).items()
                    if f not in row["options"] or row["options"][f][1]==spec[1]}
            if values:result.routes.setdefault(key,{})[i]=values
    return result
